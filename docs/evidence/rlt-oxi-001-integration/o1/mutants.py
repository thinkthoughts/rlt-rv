"""RLT-OXI-001 O1 mutation controls M01-M10: each removes one report-admission check from the candidate.

    python3 -I mutants.py --src CANDIDATE/src --controls REGISTRATION_ROOT --out RESULTS.json

Each mutant copies the candidate's source tree, applies its registered text changes to
rlt_rv/backends/engines.py (each must match exactly once), and runs controls.py on the copy for the
controls registered for it (docs/RLT-OXI-001-O1-CONTROLS.md). DETECTED: every one of them fails or errors.
The unmutated candidate runs the union of those controls first and must pass them all. Exit 0 when the
reference passes and every mutant is detected; 1 otherwise.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENG = "rlt_rv/backends/engines.py"
OFF = lambda cond: (f"    if {cond}:\n", "    if False:\n")
MUTANTS = {
    "M01": (["O1-N01", "O1-A01", "O1-A02"],
            [OFF('doc["input"]["sha256"] != exp.sha256'), OFF('doc["input"]["size_bytes"] != exp.size_bytes')]),
    "M02": (["O1-N02", "O1-A03"],
            [("    if dup:\n        p.append(", "    if False:\n        p.append(")]),
    "M03": (["O1-N03", "O1-A07", "O1-A08"], [OFF("code != expected")]),
    "M04": (["O1-A04", "O1-A05", "O1-A11", "O1-A12", "O1-A14"],
            [("    p = report_schema_errors(doc, expect_compare=False)\n    if p:\n        return p\n", "    p = []\n")]),
    "M05": (["O1-A06", "O1-A13"],
            [OFF("any(doc[\"totals\"][k] != counts[k] for k in counts)"),
             OFF('[r["name"] for r in doc["rejected"]] != [d["name"] for d in decls if d["verdict"] == "rejected"]'),
             OFF('sum(g["count"] for g in doc["unsupported_features"]) != counts["unsupported"]')]),
    "M06": (["O1-A09", "O1-A10"], [OFF("unknown"), OFF("known != sorted(known)")]),
    "M07": (["O1-N04", "O1-B01"],
            [('        if x["verdict"] not in _NANODA_VERDICTS:\n', '        if False:\n')]),
    "M08": (["O1-B02", "O1-B03"],
            [("    if dup:\n        problems.append(", "    if False:\n        problems.append(")]),
    "M09": (["O1-B07", "O1-B08"],
            [('    if finished and r["exit_code"] == 0 and', '    if False and r["exit_code"] == 0 and'),
             ('    if finished and r["exit_code"] == 1 and', '    if False and r["exit_code"] == 1 and')]),
    "M10": (["O1-B04", "O1-B05", "O1-B06", "O1-B09", "O1-B10", "O1-B11"],
            [('''            if i == len(raw) and not finished:
                continue  # a torn last line after an abort or a timeout carries no verdict
            problems.append(f"line {i}: not a JSON verdict record")
            continue
''', "            continue\n"),
             ('''        if shape:
            problems.append(f"line {i}: {shape}")
            continue
''', "        if shape:\n            continue\n")]),
}


def run_controls(src: Path, ids, controls: str, out: Path) -> dict:
    argv = [sys.executable, "-I", str(HERE / "controls.py"), "--src", str(src), "--controls", controls, "--out", str(out), "--only", *ids]
    cp = subprocess.run(argv, capture_output=True, text=True, cwd="/", timeout=600)
    rows = [json.loads(l) for l in out.read_text().splitlines()] if out.is_file() else []
    return {"exit": cp.returncode, "results": {r["id"]: r["result"] for r in rows if "id" in r},
            "summary": next((r for r in rows if r.get("summary")), None), "stderr": cp.stderr[-800:]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--controls", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src = Path(a.src).resolve()
    controls = str(Path(a.controls).resolve())
    original = (src / ENG).read_text()
    doc = {"format": "rlt-rv/oxi-001-o1-mutants/1", "engines_py_sha256": hashlib.sha256(original.encode()).hexdigest(),
           "mutants": {}}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        every = sorted({i for ids, _ in MUTANTS.values() for i in ids})
        ref = run_controls(src, every, controls, td / "reference.jsonl")
        doc["reference"] = {"controls": every, "results": ref["results"],
                            "passed": ref["exit"] == 0 and len(ref["results"]) == len(every)
                            and all(v == "PASS" for v in ref["results"].values())}
        for m, (ids, patches) in MUTANTS.items():
            text, applied = original, []
            for old, new in patches:
                n = text.count(old)
                applied.append(n)
                if n == 1:
                    text = text.replace(old, new)
            entry = {"controls": ids, "matches": applied}
            if applied != [1] * len(patches):
                entry.update(status="NOT_APPLIED")
            else:
                copy = td / m / "src"
                shutil.copytree(src, copy, ignore=shutil.ignore_patterns("__pycache__"))
                (copy / ENG).write_text(text)
                entry["mutated_sha256"] = hashlib.sha256(text.encode()).hexdigest()
                r = run_controls(copy, ids, controls, td / f"{m}.jsonl")
                entry["results"] = r["results"]
                entry["status"] = "DETECTED" if len(r["results"]) == len(ids) and all(v != "PASS" for v in r["results"].values()) \
                    else "SURVIVED"
                if not r["results"]:
                    entry["stderr"] = r["stderr"]
            doc["mutants"][m] = entry
    doc["all_detected"] = all(e["status"] == "DETECTED" for e in doc["mutants"].values())
    Path(a.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"reference_passed": doc["reference"]["passed"], "all_detected": doc["all_detected"],
                      "status": {m: e["status"] for m, e in doc["mutants"].items()}}))
    return 0 if doc["reference"]["passed"] and doc["all_detected"] else 1


if __name__ == "__main__":
    sys.exit(main())
