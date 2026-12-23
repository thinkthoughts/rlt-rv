"""LiftFirst.ndjson: QuotMin.ndjson cut to Eq and Quot.lift, whose type names Eq. A text edit; no checker is run."""
import json
from pathlib import Path

D = Path(__file__).resolve().parent
out = []
for line in (D / "QuotMin.ndjson").read_text().splitlines():
    r = json.loads(line)
    if {"in", "il", "ie", "meta", "inductive"} & set(r) or r.get("quot", {}).get("kind") == "lift":
        out.append(line)
(D / "LiftFirst.ndjson").write_text("\n".join(out) + "\n")
