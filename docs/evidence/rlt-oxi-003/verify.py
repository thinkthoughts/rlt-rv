"""RLT-OXI-003 part A: controls, mutants and live targets as JSON records.

    python3 verify.py controls OUT.json                     registered controls, stand-in engines
    python3 verify.py mutants  OUT.json                     each wrong version must be caught
    python3 verify.py live     OUT_DIR  NAME=EXECUTABLE ... registered targets on real kernels
Exit 0 only when everything is as registered, or differs exactly by the recorded KNOWN_DEVIATIONS.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KNOWN_DEVIATIONS = ["L08"]  # a registration error, kept: both kernels reject that proof, as the accepted O2 matrix says
CORE = "src/rlt_rv/crosskernel/core.py"
# id -> [(accepted text, wrong text)]; every text must occur exactly once
EDITS = {
    "X01": [('if x["role"] == "required" and out[e] != "PASS")', 'if x["role"] == "required" and out[e] == "FAIL")')],
    "X02": [("close = {e: closures[e][rec] for e in runs}", "close = {e: runs[e].records[rec] for e in runs}")],
    "X03": [("    elif lacking:\n", "    elif lacking and not accepts:\n")],
    "X04": [("    if exe_sha != pin:\n", "    if False:\n")],
    "X05": [('return "NOT_ESTABLISHED", f"no {profile', 'return "ESTABLISHED", f"no {profile'),
            ("_self_report(p, exe, rec) if rec else None", 'None')],
    "X06": [('if cap["process"]["changed"]:', "if False:")],
    "X07": [('rejects = sorted(e for e in out if out[e] == "PASS"), sorted(e for e in out if out[e] == "FAIL")',
             'rejects = sorted(e for e in out if out[e] == "PASS"), sorted(e for e in out if out[e] == "FAIL" and req["engines"][e]["role"] == "required")')],
    "X08": [("next(s for s in STATUSES if", "next(s for s in reversed(STATUSES) if")],
    "X09": [("    if lean_export.SORRY_AXIOM in axioms:\n", "    if False:\n")],
    "X10": [("if told is not None and set(told) != set(axioms):", "if False:")],
    "X11": [('elif scope == "full" and opened:', "elif False:")],
    "X12": [("    elif not registered:\n", "    elif False:\n")],
    "X13": [("if canonical(again) != canonical(doc):", "if False:")],
    "X14": [('if canonical(strict_loads(data["request.json"])) != canonical(req) or doc.get("request_sha256") != _sha(canonical(req)):', "if False:"),
            ('"request_sha256": _sha(canonical(req)), "outcome_spec"', '"request_sha256": "-", "outcome_spec"')],
    "X15": [('engines.cell("ERROR", f"exit {r[\'exit_code\']}", "a whole-file result names no declaration", "missing_evidence")',
             'engines.cell("PASS", f"exit {r[\'exit_code\']}", "a whole-file result")')],
    "X16": [('if exp.declarations[name].kind == "axiom":', "if False:")],
    "X17": [("    if unsafe:\n", "    if False:\n")],
}
RUNNER = """
import json, sys, tempfile
from pathlib import Path
sys.path[:0] = [sys.argv[1] + "/src", sys.argv[1]]
from tests import test_crosskernel as T
rows = {}
for table, fn in ((T.CONTROLS, lambda i, w, d: T.judge(i, w, d)), (T.EVIDENCE, lambda i, w, d: [] if (g := T.evidence_case(i, d)) == w else [f"{g}, registered {w}"])):
    for i, w in table.items():
        with tempfile.TemporaryDirectory() as td:
            try: rows[i] = fn(i, w, Path(td))
            except Exception as exc: rows[i] = [f"{type(exc).__name__}: {str(exc).replace(td, '<dir>')}"]
print(json.dumps(rows))
"""


def controls(root: Path) -> dict:
    cp = subprocess.run([sys.executable, "-B", "-c", RUNNER, str(root)], capture_output=True, text=True, cwd="/")
    if cp.returncode:
        raise SystemExit(cp.stderr[-3000:])
    return json.loads(cp.stdout)


def write(path, doc):
    Path(path).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")


def main() -> int:
    what, out, rest = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    if what == "controls":
        rows = controls(ROOT)
        doc = {"controls": len(rows), "as_registered": sum(not d for d in rows.values()), "deviations": {i: d for i, d in rows.items() if d}, "ids": sorted(rows)}
        write(out, doc)
        print(f"controls: {doc['as_registered']} of {doc['controls']} as registered")
        return int(bool(doc["deviations"]))
    if what == "mutants":
        reg, rows = {m["id"]: m for f in ("controls.json", "controls-amendment-003.json") for m in json.loads((HERE / f).read_text())["mutants"]}, {}
        assert set(reg) == set(EDITS)
        for i, edits in EDITS.items():
            with tempfile.TemporaryDirectory() as td:
                t = Path(td) / "tree"
                for part in ("src", "tests", "sdk/src/rlt_sdk/demos/data", "docs/evidence/rlt-oxi-003"):
                    shutil.copytree(ROOT / part, t / part)
                s = (t / CORE).read_text()
                for a, b in edits:
                    assert s.count(a) == 1, (i, s.count(a), a)
                    s = s.replace(a, b)
                (t / CORE).write_text(s)
                hit = sorted(k for k, d in controls(t).items() if d)
            rows[i] = {"wrong_rule": reg[i]["wrong_rule"], "registered": reg[i]["caught_by"], "caught_by": hit, "caught": set(reg[i]["caught_by"]) <= set(hit)}
            print(i, "caught" if rows[i]["caught"] else "MISSED", hit, flush=True)
        write(out, rows)
        return int(not all(r["caught"] for r in rows.values()))
    # live
    sys.path.insert(0, str(ROOT / "src"))
    from rlt_rv.backends.oxilean import sha256_file
    from rlt_rv.crosskernel import check, core, run
    exes = dict(x.split("=", 1) for x in rest)
    rows, out = {}, out.resolve()
    out.mkdir(parents=True)
    for c in [c for f in ("live.json", "live-amendment-002.json") for c in json.loads((HERE / f).read_text())["cases"]]:
        use = {n: exes[c.get("offer", {}).get(n, n)] for n in c["engines"]}
        req = {"format": core.REQUEST_FORMAT, "id": c["id"], "export": {"path": c["export"], "sha256": sha256_file(ROOT / c["export"])},
               "targets": [{"name": c["target"]}], "scope": c["scope"], "permitted_axioms": c["permitted_axioms"],
               "engines": {n: {"role": "required", "executable_sha256": sha256_file(p)} for n, p in use.items()}}
        d = run(req, use, out / c["id"], base=ROOT)
        cells = {e: x["local"] for e, x in d["targets"][c["target"]]["engines"].items()}
        ok = d["status"] == c["expect"]["status"] and all(cells[e] == w for e, w in c["expect"]["cells"].items())
        again = check(out / c["id"], req, base=ROOT)["status"]
        rows[c["id"]] = {"registered": c["expect"]["status"], "observed": d["status"], "cells": cells, "evidence": again, "as_registered": ok and again == "CONSISTENT"}
        print(c["id"], d["status"], cells, "as registered" if rows[c["id"]]["as_registered"] else "DEVIATES")
    write(out / "live-result.json", rows)
    known = sorted(i for i, r in rows.items() if not r["as_registered"])
    print(f"live: {len(rows) - len(known)} of {len(rows)} as registered, deviations {known}")
    return int(known != KNOWN_DEVIATIONS)


if __name__ == "__main__":
    sys.exit(main())
