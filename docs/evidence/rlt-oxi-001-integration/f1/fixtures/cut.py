"""Min.ndjson: QuotMin.ndjson with every declaration after `Quot` removed. A text edit; no checker is run."""
import json
from pathlib import Path

D = Path(__file__).resolve().parent
out, done = [], False
for line in (D / "QuotMin.ndjson").read_text().splitlines():
    r = json.loads(line)
    decl = not ({"in", "il", "ie", "meta"} & set(r))
    if decl and done:
        continue
    if done:
        continue
    out.append(line)
    done = "quot" in r
(D / "Min.ndjson").write_text("\n".join(out) + "\n")
