"""RLT-CPFS-001A command line (see run.py)."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from rlt_rv.compare import rltbridge, sandbox

from . import variants
from .base import REPO, ROOT, Config, Refusal, canonical, digest, dump, load, now, seal, sha, sha_file, verify_seal
from .controls import Run
from .lean import identity as lean_identity

MANIFEST = "PRE-EXECUTION-MANIFEST.json"
POST = {MANIFEST, "DEVELOPER-REPORT.md", "INDEPENDENT-ACCEPTANCE.md"}
ACCEPTED = ("src/rlt_rv", "examples/rv004-synthetic")


def _git(*a, check=True) -> str:
    cp = subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True)
    if check and cp.returncode:
        raise Refusal(f"git {a[0]}: {cp.stderr.strip()[:300]}")
    return cp.stdout.strip() if cp.returncode == 0 else ""


# ------------------------------------------------------------------ pre-execution manifest
def manifest_files() -> dict:
    out = {}
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if p.is_file() and rel not in POST and not rel.startswith("evidence/") and "__pycache__" not in rel:
            out[f"research/rlt-cpfs-001a/{rel}"] = sha_file(p)
    for base in ACCEPTED:
        for p in sorted((REPO / base).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                out[p.relative_to(REPO).as_posix()] = sha_file(p)
    return out


def check_manifest() -> str:
    m = load(ROOT / MANIFEST)
    got = manifest_files()
    bad = sorted(k for k in set(got) | set(m["files"]) if got.get(k) != m["files"].get(k))
    if bad:
        raise Refusal(f"frozen files differ from {MANIFEST}: {', '.join(bad[:8])}")
    return sha_file(ROOT / MANIFEST)


def cmd_manifest(a) -> int:
    pins = load(ROOT / "frozen" / "pins.json")
    dump(ROOT / MANIFEST, {"schema": "rlt-cpfs/pre-execution-manifest/v1", "experiment": "RLT-CPFS-001A",
                           "statement": "Exact bytes frozen before any registered control ran. Host identities are frozen separately in each host's sealed preflight.",
                           "base": pins["base"], "registration": pins["registration"], "files": manifest_files()})
    print(sha_file(ROOT / MANIFEST))
    return 0


# ------------------------------------------------------------------ preflight
def host_identity(cfg: Config, rlt_root: str | None, lean: str | None) -> tuple:
    """Everything pinned per host before a run. Deterministic on an unchanged host."""
    pins = cfg.pins
    head = _git("rev-parse", "HEAD")
    if _git("status", "--porcelain"):
        raise Refusal("the checkout is not clean")
    if _git("diff", "--name-only", pins["base"]["commit"], head, "--", ".", ":!research/rlt-cpfs-001a"):
        raise Refusal("files outside research/rlt-cpfs-001a differ from the accepted base")
    if _git("rev-parse", pins["base"]["commit"] + "^{tree}") != pins["base"]["tree"]:
        raise Refusal("accepted base tree")
    for d in pins["registration"]["documents"]:
        cp = subprocess.run(["git", "-C", str(REPO), "show", f"{pins['registration']['head']}:{d['path']}"], capture_output=True)
        if cp.returncode or sha(cp.stdout) != d["sha256"]:
            raise Refusal(f"registration document {d['path']} unavailable or altered (fetch origin rlt-cpfs-001a-registration)")
    try:
        iso, sandbox_ok = sandbox.probe(), True
    except sandbox.IsolationUnavailable as exc:
        iso, sandbox_ok = {"unavailable": str(exc)}, False
    try:
        if not rlt_root:
            raise FileNotFoundError("no --rlt-root selected")
        # explicit selection only: the environment overrides of the accepted locator are not consulted
        root, binary = rltbridge.locate(rlt_root, str(Path(rlt_root).resolve() / "target" / "release" / "rlt"))
        rlt = {"path": str(root), **rltbridge.identity(root, binary), "cargo_lock_sha256": sha_file(root / "Cargo.lock")}
        rlt_ok = rlt["commit"] == pins["rlt_audit"]["commit"] and rlt["tracked_files_clean"] is True
    except FileNotFoundError as exc:
        rlt, rlt_ok = {"unavailable": str(exc)}, False
    ln = lean_identity(lean, pins["lean"])
    inv = ln.pop("inventory_text", "")
    one = lambda *c: subprocess.run(c, capture_output=True, text=True).stdout.strip().splitlines()[:1]  # noqa: E731
    tool = lambda n: {"path": shutil.which(n), "sha256": sha_file(Path(shutil.which(n)))} if shutil.which(n) else None  # noqa: E731
    osr = dict(x.split("=", 1) for x in Path("/etc/os-release").read_text().splitlines() if "=" in x)
    pre = Path("/etc/ld.so.preload")
    ident = {
        "candidate": {"commit": head, "tree": _git("rev-parse", "HEAD^{tree}")}, "manifest_sha256": check_manifest(),
        "python": {"path": sandbox.interpreter(), "sha256": sha_file(Path(sandbox.interpreter())), "version": platform.python_version(),
                   "implementation": platform.python_implementation(), "build": list(platform.python_build())},
        "git": {"version": one("git", "--version"), **(tool("git") or {})},
        "unshare": {"version": one("unshare", "--version"), **(tool("unshare") or {})},
        "os": {"name": osr.get("PRETTY_NAME", "").strip('"'), "kernel": platform.release(), "machine": platform.machine(), "libc": list(platform.libc_ver()),
               "uid": os.getuid(), "ld_so_preload": pre.read_text() if pre.exists() else None},
        "sandbox": iso, "rlt_audit": rlt, "lean": ln, "usable": {"sandbox": sandbox_ok, "rlt": rlt_ok, "lean": ln["usable"]}}
    return ident, inv


def empty_dir(p: str) -> Path:
    d = Path(p).resolve()
    if d == REPO or REPO in d.parents:
        raise Refusal("output must be outside the checkout")
    d.mkdir(parents=True, exist_ok=True)
    if any(d.iterdir()):
        raise Refusal(f"{d} must be empty")
    return d


def cmd_preflight(a) -> int:
    d = empty_dir(a.out)
    ident, inv = host_identity(Config(), a.rlt_root, a.lean)
    (d / "lean-inventory.txt").write_text(inv, encoding="utf-8")
    dump(d / "preflight.json", {"schema": "rlt-cpfs/preflight/v1", "stage": a.stage, "recorded": now(), "identity": ident,
                                "selection": {"rlt_root": a.rlt_root, "lean": a.lean}})
    print(f"usable: {ident['usable']}\npreflight seal {seal(d)}")
    return 0 if all(ident["usable"].values()) else 3


# ------------------------------------------------------------------ run
def status_md(m: dict, meta: dict, roster: dict) -> str:
    n = {v: sum(c["verdict"] == v for c in m["controls"]) for v in ("PASS", "FAIL", "BLOCKED", "NOT_RUN")}
    L = [f"# RLT-CPFS-001A status matrix: {meta['stage']} stage", "",
         f"Candidate `{meta['candidate']['commit']}` (tree `{meta['candidate']['tree']}`). " + ", ".join(f"{k} {v}" for k, v in n.items()) + ".", "",
         "| Control | Verdict | Reason | Title |", "|---|---|---|---|"]
    L += [f"| {c['id']} | {c['verdict']} | {', '.join(c['reasons'])} | {roster['controls'][c['id']]['title']} |" for c in m["controls"]]
    return "\n".join(L) + "\n"


def execute(cfg: Config, out: Path, *, stage: str, usable: dict, rlt_root, lean, holdout, meta: dict) -> dict:
    m = Run(cfg, out, stage=stage, python=sys.executable, rlt_root=rlt_root, lean=lean, usable=usable, holdout=holdout).all()
    (out / "matrix.canonical.json").write_bytes(canonical(m))
    n = {v: sum(c["verdict"] == v for c in m["controls"]) for v in ("PASS", "FAIL", "BLOCKED", "NOT_RUN")}
    dump(out / "run.json", {**meta, "schema": "rlt-cpfs/run/v1", "stage": stage, "finished": now(), "counts": n,
                            "matrix_sha256": sha_file(out / "matrix.canonical.json"), "evidence_seal_sha256": sha_file(out / "evidence" / "SHA256SUMS")})
    (out / "STATUS-MATRIX.md").write_text(status_md(m, {**meta, "stage": stage}, cfg.roster), encoding="utf-8")
    n["seal"] = seal(out, exclude=("private-holdout",))
    return n


def cmd_run(a) -> int:
    if not a.allow_exec:
        raise Refusal("execution of the synthetic fixtures was not authorized (pass --allow-exec)")
    if a.stage == "developer" and a.holdout:
        raise Refusal("the held-out fixture is never supplied to the developer stage")
    pf = Path(a.preflight).resolve()
    if verify_seal(pf, expect=a.preflight_seal):
        raise Refusal("preflight seal does not verify")
    pre = load(pf / "preflight.json")
    if pre["stage"] != a.stage:
        raise Refusal("preflight was recorded for another stage")
    cfg, sel = Config(), pre["selection"]
    ident, _ = host_identity(cfg, sel["rlt_root"], sel["lean"])
    if digest(ident) != digest(pre["identity"]):
        raise Refusal("this host, checkout or toolchain differs from its sealed preflight; record a new preflight")
    out = empty_dir(a.out)
    shutil.copytree(pf, out / "evidence" / "preflight")
    meta = {"started": now(), "candidate": ident["candidate"], "manifest_sha256": ident["manifest_sha256"],
            "preflight_seal_sha256": sha_file(pf / "SHA256SUMS"), "operator": a.operator}
    n = execute(cfg, out, stage=a.stage, usable=ident["usable"], rlt_root=sel["rlt_root"], lean=sel["lean"], holdout=a.holdout and Path(a.holdout), meta=meta)
    print(f"PASS {n['PASS']}  FAIL {n['FAIL']}  BLOCKED {n['BLOCKED']}  NOT_RUN {n['NOT_RUN']}\nrun seal {n['seal']}")
    return 1 if n["FAIL"] else 3 if n["BLOCKED"] else 0


# ------------------------------------------------------------------ verification and A20
def read_run(d: Path, roster: dict, expect: str | None = None) -> tuple:
    """(run.json, matrix, problems). The matrix is re-derived from the control records."""
    problems = [f"run seal: {p}" for p in verify_seal(d, exclude=("private-holdout",), expect=expect)]
    problems += [f"evidence seal: {p}" for p in verify_seal(d / "evidence")]
    run, m = load(d / "run.json"), load(d / "matrix.canonical.json")
    if canonical(m) != (d / "matrix.canonical.json").read_bytes():
        problems.append("matrix is not in canonical form")
    ids = [c["id"] for c in m["controls"]]
    if ids != [f"A{i:02d}" for i in range(1, 21)]:
        return run, m, problems + ["matrix does not hold exactly A01-A20"]
    for c in m["controls"][:19]:
        rec = load((d / "a19" if c["id"] == "A19" else d / "evidence" / "controls" / c["id"]) / "record.json")
        same = {k: c[k] for k in ("dispositions", "reasons", "outcomes")}
        if rec["id"] != c["id"] or rec["verdict"] != c["verdict"] or rec["observed"] != same or rec["stage"] != run["stage"]:
            problems.append(f"{c['id']}: matrix and record disagree")
        if c["verdict"] == "PASS" and (same != roster["controls"][c["id"]]["expect"] or not all(rec["checks"].values())):
            problems.append(f"{c['id']}: PASS without the registered observation")
    if m["controls"][19]["verdict"] != "NOT_RUN":
        problems.append("A20 is decided only by adjudication")
    return run, m, problems


def cmd_verify(a) -> int:
    _, m, problems = read_run(Path(a.dir).resolve(), load(ROOT / "frozen" / "controls.json"), a.seal)
    print("\n".join(problems) or "VERIFIED: seals, canonical matrix and control records agree")
    return 1 if problems else 0


def adjudicate(roster: dict, dev_dir: Path, ind_dir: Path, dev_seal: str) -> dict:
    dr, dm, p1 = read_run(dev_dir, roster, dev_seal)
    ir, im, p2 = read_run(ind_dir, roster)
    diffs = [f"developer {p}" for p in p1] + [f"independent {p}" for p in p2]
    if (dr["stage"], ir["stage"]) != ("developer", "independent"):
        diffs.append("stages are not developer and independent")
    for k in ("candidate", "manifest_sha256"):
        if dr[k] != ir[k]:
            diffs.append(f"{k} differs between the runs")
    compared, closed = [], []
    for d, i in zip(dm["controls"][:19], im["controls"][:19]):
        if i["verdict"] != "PASS":
            diffs.append(f"{i['id']}: independent verdict {i['verdict']}")
        if d["verdict"] == "PASS":
            compared.append(d["id"])
            if canonical(d) != canonical(i):
                diffs.append(f"{d['id']}: canonical entries differ")
        elif d["verdict"] == "BLOCKED" and d["id"] in ("A05", "A07"):
            closed.append(d["id"])
        else:
            diffs.append(f"{d['id']}: developer verdict {d['verdict']}")
    hosts = [load(x / "evidence" / "preflight" / "preflight.json")["identity"] if (x / "evidence" / "preflight").is_dir() else {} for x in (dev_dir, ind_dir)]
    host_diff = {k: {"developer": hosts[0].get(k), "independent": hosts[1].get(k)} for k in sorted(set(hosts[0]) | set(hosts[1])) if hosts[0].get(k) != hosts[1].get(k)}
    gate = "REPLAY_MATCH" if not diffs else "REPLAY_DIFFERS"
    passed = sum(c["verdict"] == "PASS" for c in im["controls"][:19]) + (gate == "REPLAY_MATCH")
    return {"schema": "rlt-cpfs/adjudication/v1", "id": "A20", "verdict": "PASS" if gate == "REPLAY_MATCH" else "FAIL", "gate": gate, "differences": diffs,
            "compared_with_developer": compared, "closed_only_by_independent_stage": closed, "independent_controls_passed": f"{passed}/20",
            "developer_run_seal_sha256": dev_seal, "independent_run_seal_sha256": sha_file(ind_dir / "SHA256SUMS"), "host_differences_reported": host_diff,
            "scope": "Equality covers the canonical fields only. Meeting 20/20 is evidence for acceptance; the acceptance decision is the owner's and the independent operator's."}


def cmd_adjudicate(a) -> int:
    check_manifest()
    out = empty_dir(a.out)
    r = adjudicate(load(ROOT / "frozen" / "controls.json"), Path(a.developer).resolve(), Path(a.independent).resolve(), a.developer_seal)
    dump(out / "A20-record.json", {**r, "operator": a.operator, "recorded": now()})
    print(f"A20 {r['verdict']} {r['gate']}; independent controls {r['independent_controls_passed']}")
    print("\n".join(r["differences"]))
    print(f"adjudication seal {seal(out)}")
    return 0 if r["gate"] == "REPLAY_MATCH" else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rlt-cpfs-001a")
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("variants", help="developer: build the frozen subject variants")
    p.add_argument("out")
    s.add_parser("manifest", help="developer: write the pre-execution manifest")
    p = s.add_parser("preflight", help="record and seal this host's identities; runs no registered control")
    p.add_argument("--stage", choices=["developer", "independent"], required=True)
    p.add_argument("--rlt-root")
    p.add_argument("--lean", help="absolute path of the selected Lean v4.21.0 executable")
    p.add_argument("--out", required=True)
    p = s.add_parser("run", help="run A01-A19")
    p.add_argument("--stage", choices=["developer", "independent"], required=True)
    p.add_argument("--preflight", required=True)
    p.add_argument("--preflight-seal", required=True)
    p.add_argument("--operator", required=True)
    p.add_argument("--holdout", help="independent stage only: the committed private fixture")
    p.add_argument("--allow-exec", action="store_true")
    p.add_argument("--out", required=True)
    p = s.add_parser("verify", help="verify a run directory")
    p.add_argument("dir")
    p.add_argument("--seal")
    p = s.add_parser("adjudicate", help="independent stage: A20")
    p.add_argument("--developer", required=True)
    p.add_argument("--developer-seal", required=True)
    p.add_argument("--independent", required=True)
    p.add_argument("--operator", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "variants":
            print(digest(variants.build(REPO / "examples" / "rv004-synthetic", Path(a.out))))
            return 0
        return {"manifest": cmd_manifest, "preflight": cmd_preflight, "run": cmd_run, "verify": cmd_verify, "adjudicate": cmd_adjudicate}[a.cmd](a)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
