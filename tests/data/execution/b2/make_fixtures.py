"""Produce the frozen comparison documents. Run once, from this folder, with the accepted SDK and pinned engines; tests never run it.

The exports were made with Lean 4.35.0 and lean4export 5a9a355:
    lean -o Shapes.olean Shapes.lean;  lean4export Shapes -- <every theorem of Shapes.lean> > Shapes.ndjson
    lean -o Counterfeit.olean Counterfeit.lean;  lean4export Counterfeit -- B2.count_all > Counterfeit.ndjson
"""
import json
from pathlib import Path
from rlt_sdk.lean_backends import compare_engines

for name in ("Shapes", "Counterfeit"):
    doc = compare_engines(f"{name}.ndjson", nanoda_variant="pinned")
    assert set(doc["classes"]) == {"agree_pass"}, doc["classes"]
    Path(f"{name}.comparison.json").write_text(json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n")
    print(name, [(e["engine"], e["status"]) for e in doc["engines"]], doc["classes"])
