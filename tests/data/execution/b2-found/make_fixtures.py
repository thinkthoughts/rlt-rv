"""Produce the frozen comparison document, as ../b2/make_fixtures.py does. Run once, from this folder; tests never run it.

    lean -o Alias.olean Alias.lean;  lean4export Alias -- B2.count_all B2.count_other B2.greet_line > Alias.ndjson

Pinned Nanoda alone: OxiLean's report writes `«Option.some»` without its marks, so the accepted SDK refuses to admit that report.
"""
import json
from pathlib import Path
from rlt_sdk.lean_backends import compare_engines

doc = compare_engines("Alias.ndjson", nanoda_variant="pinned")
assert {r["closure"]["nanoda"]["outcome"] for r in doc["rows"]} == {"PASS"}
Path("Alias.comparison.json").write_text(json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n")
print([(e["engine"], e["status"]) for e in doc["engines"]], doc["classes"])
