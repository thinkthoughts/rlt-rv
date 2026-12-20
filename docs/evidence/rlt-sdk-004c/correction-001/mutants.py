"""RLT-SDK-004C mutation controls M01-M09 (correction 001 adds M09): each mutant must make every control registered for it fail.

    PYTHON -I mutants.py --sdk-src CANDIDATE/sdk/src --roster controls-roster.json --out RESULTS.json [--rlt-root K]

Each mutant copies the candidate's SDK sources, applies one registered text change (which must match exactly once),
and runs controls.py with --sdk-src on the mutated copy, for the registered controls only. A mutant is DETECTED when
every one of them fails or errors; otherwise SURVIVED. The unmutated candidate runs the same controls first and must
pass them all (so a detection is the mutant's doing). Exit: 0 every mutant detected and the reference passed; 1 otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
S, C = "rlt_sdk/workspace/semantic.py", "rlt_sdk/workspace/core.py"
PATCHES = {
    "M01": (S, '''    _validate(policy, ld, rec["validation"]["left"], rec["coverage"], partial=(mode == "expectation"))''',
            '''    if li["canonical_sha256"] == ri["canonical_sha256"]:
        return _finish(rec, "EQUIVALENT", "V5", "mutant M01: canonical identity")
    _validate(policy, ld, rec["validation"]["left"], rec["coverage"], partial=(mode == "expectation"))'''),
    "M02": (S, '''    ka, kb = kind_of(a), kind_of(b)
    if ka != kb:
        out.append''', '''    ka, kb = kind_of(a), kind_of(b)
    if ka != kb and a != b:
        out.append'''),
    "M03": (S, '''    if k == "int":
        return type(v) is int''', '''    if k == "int":
        return isinstance(v, int)'''),
    "M04": (S, '''        if key not in b:
            out.append({"pointer": pointer(here), "status": "MISSING_RIGHT", "rule": i, "left": _value(a[key])})
        elif key not in a:
            out.append({"pointer": pointer(here), "status": "MISSING_LEFT", "rule": i, "right": _value(b[key])})
        else:
            _compare_rule(policy, r, i, a[key], b[key], here, rpath, out)''', '''        _compare_rule(policy, r, i, a.get(key, "(absent)"), b.get(key, "(absent)"), here, rpath, out)'''),
    "M05": (S, '''            out.append({"pointer": pointer(here), "code": "UNKNOWN_FIELD", "rule": None})
            continue''', '''            continue'''),
    "M06": (S, '''        if sha256(data) != ref["sha256"]:''', '''        if False:'''),
    "M07": (C, '''        current = timeline[-1] if timeline else None''',
            '''        current = next((t for t in reversed(timeline) if t[1] == "run" and any(t[2] is x for x, _ in definite)), timeline[-1] if timeline else None)'''),
    "M09": (S, '''    admitted = li["integrity"] != "FAILED" and ri["integrity"] != "FAILED"''',
            '''    admitted = ld is not None and rd is not None'''),
    "M08": (S, '''        if r["comparator"] == "set" and r["duplicates"] == "invalid" and type(v) is list:''', '''        if False:'''),
}
PATCHES_M08B = (S, '''        dup = len(set(ka)) != len(ka) or len(set(kb)) != len(kb)''', '''        dup = False''')


def run_controls(src: Path, ids, out: Path, rlt_root) -> dict:
    argv = [sys.executable, "-I", str(HERE / "controls.py"), "--target", "candidate", "--roster", str(HERE / "controls-roster.json"),
            "--out", str(out), "--sdk-src", str(src), "--only", *ids] + (["--rlt-root", rlt_root] if rlt_root else [])
    cp = subprocess.run(argv, capture_output=True, text=True, cwd="/", timeout=3600)
    doc = json.loads(out.read_text()) if out.is_file() else {"controls": []}
    return {"exit": cp.returncode, "results": {c["id"]: c["result"] for c in doc["controls"]}, "tail": cp.stdout[-1500:]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sdk-src", required=True)
    ap.add_argument("--roster", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rlt-root")
    a = ap.parse_args(argv)
    roster = json.loads(Path(a.roster).read_text())
    reg = {m["id"]: m for m in roster["mutants"]}
    status, rows = 0, []
    mismatch = sorted(set(reg) ^ set(PATCHES))
    if mismatch:
        print(f"roster mismatch: {mismatch}")
        status = 1
    src = Path(a.sdk_src).resolve()
    with tempfile.TemporaryDirectory(prefix="rlt-004c-mutants-") as td:
        td = Path(td)
        every = sorted({c for m in reg.values() for c in m["must_fail"]})
        ref = run_controls(src, every, td / "reference.json", a.rlt_root)
        ref_ok = ref["exit"] == 0 and all(ref["results"].get(c) == "PASS" for c in every)
        print(f"reference (unmutated): {'PASS' if ref_ok else 'FAIL'} {ref['results']}")
        if not ref_ok:
            status = 1
        for mid in sorted(reg):
            if mid not in PATCHES:
                continue
            m = td / mid / "src"
            shutil.copytree(src, m, ignore=shutil.ignore_patterns("__pycache__"))
            applied = True
            for rel, old, new in [PATCHES[mid]] + ([PATCHES_M08B] if mid == "M08" else []):
                text = (m / rel).read_text()
                if text.count(old) != 1:
                    applied = False
                    break
                (m / rel).write_text(text.replace(old, new))
            if not applied:
                rows.append({"id": mid, "result": "NOT_APPLIED", "must_fail": reg[mid]["must_fail"]})
                status = 1
                print(f"{mid}  NOT_APPLIED (the registered text does not match the candidate exactly once)")
                continue
            got = run_controls(m, reg[mid]["must_fail"], td / f"{mid}.json", a.rlt_root)
            survived = [c for c in reg[mid]["must_fail"] if got["results"].get(c) not in ("FAIL", "ERROR")]
            res = "DETECTED" if not survived and got["exit"] == 1 else "SURVIVED"
            if res != "DETECTED":
                status = 1
            rows.append({"id": mid, "description": reg[mid]["description"], "must_fail": reg[mid]["must_fail"], "observed": got["results"],
                         "controls_exit": got["exit"], "survived": survived, "result": res,
                         "patch_sha256": hashlib.sha256(json.dumps(PATCHES[mid]).encode()).hexdigest()})
            print(f"{mid}  {res}  {got['results']}")
    doc = {"format": "rlt-sdk-004c/mutants/1", "roster_mismatch": mismatch, "reference": {"passed": ref_ok, "results": ref["results"]},
           "mutants": rows, "detected": sum(r["result"] == "DETECTED" for r in rows), "exit": status}
    Path(a.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return status


if __name__ == "__main__":
    sys.exit(main())
