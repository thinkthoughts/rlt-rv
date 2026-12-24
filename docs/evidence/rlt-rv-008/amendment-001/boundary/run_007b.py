"""Run the five example records through RLT-RV-007B's reference model, beside the boundary rules.   python3 -B run_007b.py DIR_WITH_007B_MODEL"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [sys.argv[1], str(H.parent)]
from check_amendment import decide
from model import evaluate
rules = json.loads((H.parent / "effective.json").read_text())["boundary_rules"]; out = []
for p in sorted(H.glob("*.record.json")):
    b = json.loads((H / p.name.replace(".record.", ".boundary.")).read_text()); x = b["numbers"][0]; r = evaluate(json.loads(p.read_text()))
    out.append({"example": p.name.split(".")[0], "007B": {k: r[k] for k in ("result", "reason", "strength")}, "boundary": decide(dict(claim_kind=b["claim_kind"], claim_form=b["claim_form"], number_from=x["from"], linked=x["observation_sha256"] is not None), rules)[0]})
print(json.dumps({"model": "ae3a71b0374bf987f66d84e61c463893a068e43d", "examples": out}, indent=1))
