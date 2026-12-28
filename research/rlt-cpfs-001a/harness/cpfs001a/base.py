"""Strict JSON, digests, seals, launch log and configuration."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]          # research/rlt-cpfs-001a
REPO = HERE.parents[4]          # rlt-rv checkout

from rlt_rv import strictjson  # noqa: E402  (PYTHONPATH=<checkout>/src, see run.sh)


class Refusal(Exception):
    """Usage or environment error: nothing was measured."""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canonical(obj) -> bytes:
    """UTF-8 sorted-key compact JSON + LF."""
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n").encode()


def digest(obj) -> str:
    return sha(canonical(obj))


def load(p: Path):
    return strictjson.loads(Path(p).read_bytes())


def dump(p: Path, obj) -> Path:
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return p


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ seals
SEAL = "SHA256SUMS"


def _files(d: Path, exclude=()) -> dict:
    out = {}
    for p in sorted(d.rglob("*")):
        rel = p.relative_to(d).as_posix()
        if rel == SEAL or any(rel == e or rel.startswith(e + "/") for e in exclude):
            continue
        if p.is_symlink() or not (p.is_file() or p.is_dir()):
            raise ValueError(f"{rel}: only regular files may be sealed")
        if p.is_file():
            out[rel] = sha_file(p)
    return out


def seal(d: Path, exclude=()) -> str:
    text = "".join(f"{h}  {rel}\n" for rel, h in sorted(_files(d, exclude).items()))
    (d / SEAL).write_text(text, encoding="utf-8")
    return sha(text.encode())


def verify_seal(d: Path, exclude=(), expect: str | None = None) -> list:
    """Problems found (empty: MATCH). Missing, added and altered files are all problems."""
    raw = (d / SEAL).read_bytes()
    problems = []
    if expect is not None and sha(raw) != expect:
        problems.append(f"{SEAL}: digest {sha(raw)} differs from expected {expect}")
    listed = {}
    for line in raw.decode("utf-8").splitlines():
        h, sep, rel = line.partition("  ")
        if not sep or len(h) != 64 or rel in listed:
            return problems + [f"{SEAL}: malformed or duplicate line"]
        listed[rel] = h
    try:
        actual = _files(d, exclude)
    except ValueError as exc:
        return problems + [str(exc)]
    for rel in sorted(set(listed) | set(actual)):
        if rel not in actual:
            problems.append(f"missing: {rel}")
        elif rel not in listed:
            problems.append(f"unlisted: {rel}")
        elif listed[rel] != actual[rel]:
            problems.append(f"altered: {rel}")
    return problems


# ------------------------------------------------------------------ processes
class Launches:
    """Every process the harness starts is logged here before it starts (kind: compare, holdout-case, lean, git)."""

    def __init__(self):
        self.rows = []

    def count(self, *kinds) -> int:
        return sum(r["kind"] in kinds for r in self.rows)

    def note(self, control: str, kind: str, argv: list) -> dict:
        row = {"control": control, "kind": kind, "argv": [str(a) for a in argv], "started": now()}
        self.rows.append(row)
        return row

    def run(self, control, kind, argv, *, cwd, env, timeout):
        row = self.note(control, kind, argv)
        t0 = time.monotonic()
        try:
            cp = subprocess.run([str(a) for a in argv], cwd=cwd, env=env, timeout=timeout, capture_output=True,
                                stdin=subprocess.DEVNULL)
            row["exit"], out, err = cp.returncode, cp.stdout, cp.stderr
        except subprocess.TimeoutExpired as exc:
            row["exit"], out, err = "timeout", exc.stdout or b"", exc.stderr or b""
        row["seconds"] = round(time.monotonic() - t0, 3)
        return row, out, err


def git(args: list, cwd: Path | None = None, env: dict | None = None) -> bytes:
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    cp = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *map(str, args)], cwd=cwd, env=e, capture_output=True,
                        timeout=300, stdin=subprocess.DEVNULL)
    if cp.returncode:
        raise RuntimeError(f"git {args[0]}: {cp.stderr.decode('utf-8', 'replace').strip()[:400]}")
    return cp.stdout


class Config:
    """The fixture set under test. Only the registered one is reachable from the command line; the test suite
    builds a toy set with the same layout so that no registered control runs before the pre-execution seal."""

    def __init__(self, root: Path = ROOT, example: Path = REPO / "examples" / "rv004-synthetic", repo: Path = REPO):
        self.root, self.example, self.repo = Path(root), Path(example), Path(repo)
        self.fixtures = self.root / "fixtures"
        self.pins = load(self.root / "frozen" / "pins.json")
        self.policy = load(self.root / "frozen" / "policy.json")
        self.roster = load(self.root / "frozen" / "controls.json")
        self.variants = load(self.fixtures / "variants.json")

    def stage(self, dst: Path, variant: str | None = None) -> Path:
        """A disposable experiment directory: the original one, or the same harness, claims, cases and recipe with a
        registered variant as candidate. Returns the registry path."""
        dst.mkdir(parents=True)
        for rel in ["run_case.py", *sorted(p.relative_to(self.example).as_posix() for p in (self.example / "claims").iterdir())]:
            (dst / rel).parent.mkdir(exist_ok=True)
            shutil.copyfile(self.example / rel, dst / rel)
        if variant is None:
            shutil.copyfile(self.example / "experiment.json", dst / "experiment.json")
            shutil.copyfile(self.example / "subject.bundle", dst / "subject.bundle")
        else:
            shutil.copyfile(self.fixtures / variant / "experiment.json", dst / "experiment.json")
            shutil.copyfile(self.fixtures / "variants.bundle", dst / "subject.bundle")
        return dst / "experiment.json"
