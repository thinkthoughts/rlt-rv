"""O2 VPS procedure checker (Correction 001 P02/P05; registration 003 §2). Stdlib only.

    python3 -I procedure.py stages STAGES.tsv --pass 1|2     reconcile a stage table alone
    python3 -I procedure.py finish OUT --pass 1|2            reconcile, verify every stage record, write result
    python3 -I procedure.py seal OUT                         seal OUT: every regular file (nested SHA256SUMS
                                                             included), no symlinks or other file types; verify

finish exits 0 PASS (pass 2 only, every stage PASS with its record verified), 3 INCOMPLETE (the only non-PASS
stages are registered NOT_RUN ones), 1 FAIL. seal exits 0 when the manifest and every nested manifest verify.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from o2study import registration as R  # noqa: E402


def _sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_stages(path) -> tuple[list[dict], list[str]]:
    rows, problems = [], []
    lines = Path(path).read_text(encoding="utf-8").splitlines() if Path(path).is_file() else []
    if not lines or lines[0].split("\t")[:4] != ["stage", "expected", "observed", "status"]:
        return [], ["stage table missing or without its header"]
    for i, ln in enumerate(lines[1:], 2):
        f = ln.split("\t")
        if len(f) < 4:
            problems.append(f"stage table line {i}: malformed")
            continue
        rows.append({"stage": f[0], "expected": f[1], "observed": f[2], "status": f[3], "detail": f[4] if len(f) > 4 else ""})
    return rows, problems


def reconcile(rows: list[dict], pass_no: int) -> tuple[list[str], list[str]]:
    """(problems, not_run): every registered stage exactly once, in order, with a consistent row."""
    problems, not_run = [], []
    names = [r["stage"] for r in rows]
    for s in sorted(set(names) - set(R.PROCEDURE_STAGES)):
        problems.append(f"unknown stage {s}")
    for s in R.PROCEDURE_STAGES:
        n = names.count(s)
        if n == 0:
            problems.append(f"stage {s} omitted")
        elif n > 1:
            problems.append(f"stage {s} recorded {n} times")
    if not problems and names != list(R.PROCEDURE_STAGES):
        problems.append("stages out of registered order")
    for r in rows:
        s, e, o, st = r["stage"], r["expected"], r["observed"], r["status"]
        if st not in R.STAGE_STATUSES:
            problems.append(f"{s}: unknown status {st!r}")
        elif st == "PASS" and (e != o or e == "-"):
            problems.append(f"{s}: PASS with expected {e} / observed {o}")
        elif st == "FAIL":
            problems.append(f"{s}: FAIL ({r['detail'][:160]})")
        elif st == "BLOCKED":
            problems.append(f"{s}: BLOCKED ({r['detail'][:160]})")
        elif st == "NOT_RUN":
            if (e, o) != ("-", "-"):
                problems.append(f"{s}: NOT_RUN with an exit recorded")
            elif s not in R.NOT_RUN_ALLOWED:
                problems.append(f"{s}: NOT_RUN outside the registered native companion stages")
            else:
                not_run.append(s)
    if pass_no == 2 and not_run:
        problems.append(f"pass 2 with native companion stages NOT_RUN: {not_run}")
    return problems, not_run


def _json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _last_jsonl(p):
    try:
        lines = [x for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]
        return json.loads(lines[-1]) if lines else None
    except (OSError, ValueError):
        return None


def records(out: Path, rows: list[dict]) -> list[str]:
    """Semantic verification of the record behind every PASS stage."""
    rec, p = out / "records", []
    passed = {r["stage"] for r in rows if r["status"] == "PASS"}

    def need(stage, ok, what):
        if stage in passed and not ok:
            p.append(f"{stage}: record does not establish {what}")
    k = _json(rec / "S01-kernels.json") or {}
    need("S01-KERNELS", k.get("status") == "PASS" and sorted(k.get("roots", {})) == sorted(R.KERNELS)
         and all(v.get("commit") == R.KERNELS[n]["commit"] and v.get("executable_sha256") == R.KERNELS[n]["executable_sha256"]
                 for n, v in k.get("roots", {}).items()), "the three inherited RLT roots")
    s = _json(out / "comparison" / "summary.json") or {}
    need("S03-COMPARISON", s.get("status") == "COMPLETE", "a COMPLETE comparison")
    v = _json(rec / "S04-validate.json") or {}
    need("S04-VALIDATE", v.get("verdict") == "VERIFIED" and v.get("exit") == 0 and v.get("recomputed_status") == "COMPLETE"
         and not v.get("problems"), "verified COMPLETE evidence")
    sup = _json(out / "native-supplement" / "supplement.json") or {}
    need("S05-NATIVE-SUPPLEMENT", sup.get("status") == "READY", "a READY supplement")
    nat = _json(out / "native" / "native.json") or {}
    need("S06-NATIVE-OBSERVE", nat.get("status") == "OBSERVED" and len(nat.get("observations", [])) == len(R.NATIVE_SOURCES),
         "three module observations")
    nv = _json(rec / "S06-native-validate.json") or {}
    need("S06-NATIVE-VALIDATE", nv.get("verdict") == "VERIFIED" and nv.get("status") == "OBSERVED"
         and nv.get("observations") == len(R.NATIVE_SOURCES) and not nv.get("problems"), "validated native records")
    c = (_last_jsonl(rec / "S07-o2-controls.jsonl") or {}).get("summary") or {}
    need("S07-O2-CONTROLS", c.get("controls") == R.O2_CONTROLS and c.get("passed") == R.O2_CONTROLS, f"{R.O2_CONTROLS}/{R.O2_CONTROLS} O2 controls")
    c = (_last_jsonl(rec / "S07-procedure-controls.jsonl") or {}).get("summary") or {}
    need("S07-PROCEDURE-CONTROLS", c.get("controls") == R.PROCEDURE_CONTROLS and c.get("passed") == R.PROCEDURE_CONTROLS,
         f"{R.PROCEDURE_CONTROLS}/{R.PROCEDURE_CONTROLS} procedure controls")
    c = _last_jsonl(rec / "S09-o1-controls.jsonl") or {}
    need("S09-O1-CONTROLS", c.get("controls") == R.O1_CONTROLS and c.get("pass") == R.O1_CONTROLS and not c.get("not_pass"), "46/46 O1 controls")
    m = _json(rec / "S10-o1-mutants.json") or {}
    muts = m.get("mutants") or {}
    need("S10-O1-M01-M10", (m.get("reference") or {}).get("passed") is True and m.get("all_detected") is True
         and sorted(muts) == [f"M{i:02d}" for i in range(1, 11)] and all(v.get("status") == "DETECTED" for v in muts.values()),
         "reference passed and M01-M10 detected (o1/mutants.py record)")
    m = _json(rec / "S11-o1-m11.json") or {}
    need("S11-O1-M11", m.get("status") == "DETECTED", "M11 detected")
    n = [(_json(rec / f"S13-nanoda-{x}.json") or {}).get("status") for x in ("pinned", "patched-candidate")]
    need("S13-NANODA-CASES", n == ["AS_REGISTERED", "AS_REGISTERED"], "both variants AS_REGISTERED")
    for stage, want in R.SUITES.items():
        d = _json(rec / f"{stage.split('-')[0]}-suite.json") or {}
        need(stage, d.get("status") == "PASS" and d.get("producer_exit") == 0 and d.get("ran") == want["ran"]
             and not d.get("problems") and set(d.get("skip_reasons", {})) <= set(want["allow_skip"]), f"suite {want['ran']} with its producer exit 0")
    md = out / "O2-SUMMARY.md"
    need("S17-SUMMARY", md.is_file() and md.stat().st_size > 0, "a rendered summary")
    return p


def structure(out: Path) -> list[str]:
    """Evidence holds only directories and regular files (no symlinks, devices or pipes)."""
    p = []
    for dirpath, dirnames, filenames in os.walk(out, followlinks=False):
        for n in dirnames + filenames:
            f = Path(dirpath) / n
            mode = os.lstat(f).st_mode
            if stat.S_ISLNK(mode) or not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                p.append(f"evidence holds a symlink or non-regular file: {f.relative_to(out).as_posix()}")
    return p


def finish(out, pass_no: int) -> int:
    out = Path(out)
    rows, problems = read_stages(out / "stages.tsv")
    problems += structure(out)
    rp, not_run = reconcile(rows, pass_no)
    problems += rp
    problems += records(out, rows)
    fails = list(problems)
    if pass_no not in (1, 2):
        fails.append("pass must be 1 or 2")
    if fails:
        result = "FAIL"
    elif not_run or pass_no == 1:
        result = "INCOMPLETE"
    else:
        result = "PASS"
    doc = {"result": result, "pass": pass_no, "stages": len(rows), "registered_stages": len(R.PROCEDURE_STAGES),
           "not_run": not_run, "problems": problems}
    (out / "result.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    (out / "result.txt").write_text(result + "\n")
    for p in problems:
        print(f"  {p}")
    print(f"procedure result: {result}")
    return {"PASS": 0, "INCOMPLETE": 3}.get(result, 1)


def _verify_manifest(root: Path, manifest: Path, expect_all: bool) -> list[str]:
    problems, listed = [], {}
    for i, ln in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        h, sep, rel = ln.partition("  ")
        if not sep or len(h) != 64:
            problems.append(f"{manifest}: line {i} malformed")
            continue
        if rel in listed:
            problems.append(f"{manifest}: {rel} listed twice")
        listed[rel] = h
    for rel, h in listed.items():
        p = root / rel
        if p.is_symlink() or not p.is_file():
            problems.append(f"{manifest}: {rel} listed but absent or not a regular file")
        elif _sha(p) != h:
            problems.append(f"{manifest}: {rel} digest differs")
    if expect_all:
        present = {x.relative_to(root).as_posix() for x in root.rglob("*") if x.is_file() and not x.is_symlink()} - {manifest.name}
        for rel in sorted(present - set(listed)):
            problems.append(f"{manifest}: {rel} present but not listed")
    return problems


def seal(out) -> int:
    out = Path(out)
    problems, files = [], []
    for dirpath, dirnames, filenames in os.walk(out, followlinks=False):
        for n in dirnames + filenames:
            p = Path(dirpath) / n
            mode = os.lstat(p).st_mode
            rel = p.relative_to(out).as_posix()
            if stat.S_ISLNK(mode):
                problems.append(f"symlink in evidence: {rel}")
            elif not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                problems.append(f"non-regular file in evidence: {rel}")
            elif stat.S_ISREG(mode) and rel != "SHA256SUMS":
                files.append(rel)
    if problems:
        for p in problems:
            print(f"  {p}")
        print("seal: REFUSED")
        return 1
    (out / "SHA256SUMS").write_text("".join(f"{_sha(out / rel)}  {rel}\n" for rel in sorted(files)), encoding="utf-8")
    problems += _verify_manifest(out, out / "SHA256SUMS", True)
    for nested in sorted(out.rglob("SHA256SUMS")):
        if nested != out / "SHA256SUMS":
            problems += _verify_manifest(nested.parent, nested, True)
    for p in problems:
        print(f"  {p}")
    print("seal: " + ("VERIFIED" if not problems else "FAILED") + f" ({len(files)} files)")
    return 0 if not problems else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("stages"); p.add_argument("table"); p.add_argument("--pass", dest="pass_no", type=int, required=True)
    p = sub.add_parser("finish"); p.add_argument("out"); p.add_argument("--pass", dest="pass_no", type=int, required=True)
    p = sub.add_parser("seal"); p.add_argument("out")
    a = ap.parse_args(argv)
    if a.cmd == "stages":
        rows, problems = read_stages(a.table)
        rp, _nr = reconcile(rows, a.pass_no)
        problems += rp
        for x in problems:
            print(f"  {x}")
        print("stage table: " + ("CONSISTENT" if not problems else "INCONSISTENT"))
        return 0 if not problems else 1
    if a.cmd == "finish":
        return finish(a.out, a.pass_no)
    return seal(a.out)


if __name__ == "__main__":
    sys.exit(main())
