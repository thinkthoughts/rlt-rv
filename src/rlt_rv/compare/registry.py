"""RLT-RV-004 experiment registry: `rlt-rv/experiment/v1`.

A comparative experiment is registered before anything runs. It pins:

* the subject repository (a git bundle, by SHA-256) and the baseline and
  candidate commits (full 40-hex ids, optionally their tree ids);
* the harness files (by SHA-256) and the exact argv that runs one case;
* requirements, each with optional RLT `rlt-claim/1` files (by SHA-256);
* cases with identical inputs for both versions, an oracle, and the outcome
  expected on each version, so expectations precede observations.

Loading is strict: unknown keys, duplicate keys, non-integer numbers, unsafe
paths and inconsistent expectations are refused. Nothing here executes code.
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

from ..util import RvError, sha256_bytes, sha256_file

SCHEMA = "rlt-rv/experiment/v1"
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
OUTCOMES = ("PASS", "FAIL", "EXECUTION_ERROR")

# Each case kind fixes what a registered expectation must say.
KIND_EXPECT = {
    # the defect: the baseline deviates from the oracle, the candidate agrees
    "counterexample": ("FAIL", "PASS"),
    # behaviour both versions must keep
    "regression": ("PASS", "PASS"),
    # a deliberately wrong oracle: the harness must be able to report FAIL
    "negative-control": ("FAIL", "FAIL"),
    # a deliberately failing execution: errors must be reported as errors
    "execution-control": ("EXECUTION_ERROR", "EXECUTION_ERROR"),
}
PLACEHOLDERS = ("{python}", "{harness}", "{subject}", "{case}")
LIMITS = {"timeout_seconds": (1, 600), "memory_mb": (64, 16384), "max_output_bytes": (1024, 16 << 20)}


class RegistryError(RvError):
    pass


def _no_dupes(pairs: list[tuple[str, Any]]) -> dict:
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise RegistryError(f"duplicate key {k!r}")
        out[k] = v
    return out


def _no_float(s: str) -> Any:
    raise RegistryError(f"non-integer number {s!r}")


def strict_loads(data: bytes) -> Any:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RegistryError("not UTF-8") from exc
    try:
        return json.loads(text, object_pairs_hook=_no_dupes, parse_float=_no_float,
                          parse_constant=_no_float)
    except json.JSONDecodeError as exc:
        raise RegistryError(f"invalid JSON: {exc}") from exc


def canonical(obj: Any) -> str:
    """Compact, key-sorted JSON (the digest preimage used throughout RV-004)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(obj: Any) -> str:
    return sha256_bytes(canonical(obj).encode("utf-8"))


def safe_rel(p: Any, where: str) -> str:
    if not isinstance(p, str) or not p or "\\" in p or p.startswith("/") or "\x00" in p:
        raise RegistryError(f"{where}: expected a relative POSIX path")
    parts = PurePosixPath(p).parts
    if any(c in ("", ".", "..") for c in p.split("/")) or not parts:
        raise RegistryError(f"{where}: path {p!r} must consist of plain components")
    return p


def resolve_file(base: Path, rel: str, where: str) -> Path:
    """The regular file `base/rel`, refusing symlinks at every level."""
    safe_rel(rel, where)
    cur = base
    for part in PurePosixPath(rel).parts:
        cur = cur / part
        if cur.is_symlink():
            raise RegistryError(f"{where}: {rel} passes through a symbolic link")
    if not cur.is_file():
        raise RegistryError(f"{where}: {rel} is missing or not a regular file")
    return cur


def _keys(d: Any, where: str, required: tuple, optional: tuple = ()) -> dict:
    if not isinstance(d, dict):
        raise RegistryError(f"{where}: expected an object")
    for k in d:
        if k not in required and k not in optional:
            raise RegistryError(f"{where}: unknown key {k!r}")
    for k in required:
        if k not in d:
            raise RegistryError(f"{where}: missing key {k!r}")
    return d


def _str(v: Any, where: str) -> str:
    if not isinstance(v, str) or not v or any(ord(c) < 0x20 for c in v):
        raise RegistryError(f"{where}: expected a non-empty single-line string")
    return v


def _ident(v: Any, where: str) -> str:
    if not isinstance(v, str) or not ID_RE.match(v):
        raise RegistryError(f"{where}: expected an identifier")
    return v


def _fileref(d: Any, where: str) -> dict:
    _keys(d, where, ("path", "sha256"))
    safe_rel(d["path"], f"{where}.path")
    if not isinstance(d["sha256"], str) or not HEX64_RE.match(d["sha256"]):
        raise RegistryError(f"{where}.sha256: expected 64 lower-case hex digits")
    return d


def validate(doc: Any) -> dict:
    """Validate an experiment document; return it unchanged or raise."""
    _keys(doc, "experiment", ("schema", "id", "title", "subject", "harness", "execution", "requirements", "cases"),
          ("note",))
    if doc["schema"] != SCHEMA:
        raise RegistryError(f"experiment.schema: must be {SCHEMA!r}")
    _ident(doc["id"], "experiment.id")
    _str(doc["title"], "experiment.title")

    sub = _keys(doc["subject"], "subject", ("bundle", "baseline", "candidate"), ("description",))
    _fileref(sub["bundle"], "subject.bundle")
    for side in ("baseline", "candidate"):
        v = _keys(sub[side], f"subject.{side}", ("commit",), ("tree", "label"))
        if not isinstance(v["commit"], str) or not COMMIT_RE.match(v["commit"]):
            raise RegistryError(f"subject.{side}.commit: expected a full 40-hex commit id")
        if "tree" in v and (not isinstance(v["tree"], str) or not COMMIT_RE.match(v["tree"])):
            raise RegistryError(f"subject.{side}.tree: expected a full 40-hex tree id")
    if sub["baseline"]["commit"] == sub["candidate"]["commit"]:
        raise RegistryError("subject: baseline and candidate must be different commits")

    h = _keys(doc["harness"], "harness", ("files", "argv"))
    if not isinstance(h["files"], list) or not h["files"]:
        raise RegistryError("harness.files: expected a non-empty array")
    names = set()
    for i, f in enumerate(h["files"]):
        _fileref(f, f"harness.files[{i}]")
        if f["path"] in names:
            raise RegistryError(f"harness.files[{i}]: duplicate path")
        names.add(f["path"])
    if not isinstance(h["argv"], list) or not h["argv"] or not all(isinstance(a, str) for a in h["argv"]):
        raise RegistryError("harness.argv: expected a non-empty array of strings")
    if "{case}" not in " ".join(h["argv"]):
        raise RegistryError("harness.argv: must pass {case}")
    for a in h["argv"]:
        for m in re.findall(r"\{[^}]*\}", a):
            if m not in PLACEHOLDERS:
                raise RegistryError(f"harness.argv: unknown placeholder {m}")

    ex = _keys(doc["execution"], "execution", ("timeout_seconds", "memory_mb", "max_output_bytes", "network"),
               ())
    for k, (lo, hi) in LIMITS.items():
        if not isinstance(ex[k], int) or isinstance(ex[k], bool) or not lo <= ex[k] <= hi:
            raise RegistryError(f"execution.{k}: expected an integer in [{lo}, {hi}]")
    if ex["network"] != "denied":
        raise RegistryError("execution.network: only \"denied\" is supported")

    if not isinstance(doc["requirements"], list) or not doc["requirements"]:
        raise RegistryError("requirements: expected a non-empty array")
    req_ids = set()
    for i, r in enumerate(doc["requirements"]):
        _keys(r, f"requirements[{i}]", ("id", "statement"), ("rlt_claims",))
        rid = _ident(r["id"], f"requirements[{i}].id")
        if rid in req_ids:
            raise RegistryError(f"requirements[{i}]: duplicate id {rid}")
        req_ids.add(rid)
        _str(r["statement"], f"requirements[{i}].statement")
        claims = r.get("rlt_claims", [])
        if not isinstance(claims, list):
            raise RegistryError(f"requirements[{i}].rlt_claims: expected an array")
        for j, c in enumerate(claims):
            _fileref(c, f"requirements[{i}].rlt_claims[{j}]")

    if not isinstance(doc["cases"], list) or not doc["cases"]:
        raise RegistryError("cases: expected a non-empty array")
    case_ids = set()
    kinds = set()
    for i, c in enumerate(doc["cases"]):
        w = f"cases[{i}]"
        _keys(c, w, ("id", "kind", "requirement", "input", "oracle", "expect"), ("note",))
        cid = _ident(c["id"], f"{w}.id")
        if cid in case_ids:
            raise RegistryError(f"{w}: duplicate id {cid}")
        case_ids.add(cid)
        if c["kind"] not in KIND_EXPECT:
            raise RegistryError(f"{w}.kind: one of {sorted(KIND_EXPECT)}")
        kinds.add(c["kind"])
        if c["requirement"] not in req_ids:
            raise RegistryError(f"{w}.requirement: unknown requirement {c['requirement']!r}")
        e = _keys(c["expect"], f"{w}.expect", ("baseline", "candidate"))
        for side in ("baseline", "candidate"):
            if e[side] not in OUTCOMES:
                raise RegistryError(f"{w}.expect.{side}: one of {OUTCOMES}")
        if (e["baseline"], e["candidate"]) != KIND_EXPECT[c["kind"]]:
            raise RegistryError(
                f"{w}.expect: a {c['kind']} case expects baseline {KIND_EXPECT[c['kind']][0]} and "
                f"candidate {KIND_EXPECT[c['kind']][1]}")
    for needed in ("counterexample", "regression", "negative-control"):
        if needed not in kinds:
            raise RegistryError(f"cases: at least one {needed} case is required")
    return doc


def load(path: Path) -> tuple[dict, str]:
    """Load and validate an experiment file; return (document, experiment digest)."""
    if path.is_symlink() or not path.is_file():
        raise RegistryError(f"{path}: not a regular file")
    doc = validate(strict_loads(path.read_bytes()))
    return doc, digest(doc)


def verify_inputs(doc: dict, base: Path) -> list[dict]:
    """Check every pinned input file; return their identities, or raise on the first problem."""
    refs = [("subject.bundle", doc["subject"]["bundle"])]
    refs += [(f"harness:{f['path']}", f) for f in doc["harness"]["files"]]
    for r in doc["requirements"]:
        refs += [(f"rlt_claim:{r['id']}:{c['path']}", c) for c in r.get("rlt_claims", [])]
    out = []
    for role, ref in refs:
        p = resolve_file(base, ref["path"], role)
        actual = sha256_file(p)
        if actual != ref["sha256"]:
            raise RegistryError(f"{role}: {ref['path']} has sha256 {actual}, registered {ref['sha256']}")
        out.append({"role": role, "path": ref["path"], "sha256": actual})
    return out
