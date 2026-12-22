"""Write the two altered exports from exports/Chain.ndjson. Text edits only; no checker is run.

ChainBadProof:    the proof term of O3.base is replaced by the term of its own statement, which is ill-typed as a proof.
ChainUndeclared:  the record of O3.base is removed; O3.mid still names it.
"""
import json
from pathlib import Path

D = Path(__file__).resolve().parent / "exports"
lines = (D / "Chain.ndjson").read_text().splitlines()
names = {0: ""}
hit = None
for i, line in enumerate(lines):
    r = json.loads(line)
    if "in" in r:
        part = r.get("str") or r["num"]
        names[r["in"]] = (names[part["pre"]] + "." + str(part.get("str", part.get("i")))).lstrip(".")
    if "thm" in r and names[r["thm"]["name"]] == "O3.base":
        assert hit is None
        hit = i
rec = json.loads(lines[hit])
rec["thm"]["value"] = rec["thm"]["type"]
bad = lines[:hit] + [json.dumps(rec, separators=(",", ":"), sort_keys=True)] + lines[hit + 1:]
(D / "ChainBadProof.ndjson").write_text("\n".join(bad) + "\n")
(D / "ChainUndeclared.ndjson").write_text("\n".join(lines[:hit] + lines[hit + 1:]) + "\n")
