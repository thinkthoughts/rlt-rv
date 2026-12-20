"""O1 diagnostic only: synthetic subprocess records on the unchanged SDK-004C candidate."""
import copy
import json
from pathlib import Path
from unittest.mock import patch

from rlt_rv.backends import engines, lean_export

ROOT = Path(__file__).resolve().parent  # run using a clean root as cwd
p = Path("sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson")
exp = lean_export.read(p)
doc = json.loads(Path("tests/data/oxilean/pass.plain.json").read_text())
base = {"started": True, "timed_out": False, "exit_code": 0, "stderr": b"", "stdout": b""}
target = "simple_add"

def emit(label, run):
    print(json.dumps({"id": label, "run_status": run.status, "cell": run.records[target],
                      "closure": engines.closure_outcomes(exp, run)[target]}, sort_keys=True))

def ox(label, report, code=0):
    with patch.object(engines, "run_backend", return_value={**base, "stdout": json.dumps(report).encode(), "exit_code": code}):
        emit(label, engines.run_oxilean("stub", str(p), exp))

def nanoda(label, verdict):
    lines = "".join(json.dumps({"name": n, "verdict": verdict, "detail": None, "at": None, "kind": "x"}) + "\n"
                    for n in exp.declarations)
    with patch.object(engines, "run_backend", return_value={**base, "stdout": lines.encode()}):
        emit(label, engines.run_nanoda("stub", str(p), exp))

print(json.dumps({"export_sha256": exp.sha256, "target": target}))
ox("O1-P01", doc)
nanoda("O1-P02", "verified")
x = copy.deepcopy(doc)
x["input"]["sha256"] = "0" * 64
ox("O1-N01", x)
x = copy.deepcopy(doc)
x["decls"].insert(0, {**next(r for r in x["decls"] if r["name"] == target), "verdict": "rejected", "detail": "injected rejection"})
ox("O1-N02", x)
ox("O1-N03", doc, 99)
nanoda("O1-N04", "nonsense")
