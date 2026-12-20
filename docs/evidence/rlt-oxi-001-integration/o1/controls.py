"""RLT-OXI-001 O1 control harness: run the registered report-admission controls against one source tree.

    python3 -I controls.py --src TREE/src --controls REGISTRATION_ROOT --out RESULTS.jsonl [--only ID ...]

--src is the rlt_rv source under test; --controls is the checkout holding tests/o1_controls.py and its fixtures
(the registration commit or later). Writes one JSON line per control, then a summary line. Exit 0 when every
selected control passes, 1 otherwise.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--controls", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--only", nargs="*")
a = ap.parse_args()
sys.path[:0] = [str(Path(a.src).resolve()), str(Path(a.controls).resolve())]
from rlt_rv.backends import engines  # noqa: E402
from tests import o1_controls as C  # noqa: E402

eng_path = Path(engines.__file__).resolve()
assert str(eng_path).startswith(str(Path(a.src).resolve())), f"engines imported from {eng_path}"
rows = [C.evaluate(engines, c) for c in C.ROSTER if not a.only or c["id"] in a.only]
roster_sha = hashlib.sha256(json.dumps(C.roster_document(), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
summary = {"summary": True, "engines_py_sha256": hashlib.sha256(eng_path.read_bytes()).hexdigest(), "roster_sha256": roster_sha,
           "controls": len(rows), "pass": sum(r["result"] == "PASS" for r in rows),
           "not_pass": [r["id"] for r in rows if r["result"] != "PASS"]}
with open(a.out, "w") as f:
    for r in rows:
        f.write(json.dumps(r, sort_keys=True) + "\n")
    f.write(json.dumps(summary, sort_keys=True) + "\n")
print(json.dumps(summary, sort_keys=True))
sys.exit(0 if not summary["not_pass"] else 1)
