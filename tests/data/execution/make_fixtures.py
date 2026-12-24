"""Produce the frozen proof documents. Run once, from this folder, with the accepted SDK and pinned engines; tests never run it.

    RLT_SDK_OXILEAN_VERIFY=... RLT_SDK_OXILEAN_PROVENANCE=... RLT_SDK_NANODA_PERDECL=... python make_fixtures.py
"""
import hashlib, json, os, re
from pathlib import Path
from rlt_sdk.lean_backends import compare_engines
from rlt_rv.outcomes import load_spec

for name in ("Exec", "VelvetC16", "ChainBadProof"):
    doc = compare_engines(f"o3/{name}.ndjson", nanoda_variant="pinned")
    Path(f"o3/{name}.comparison.json").write_text(json.dumps(doc, indent=None, sort_keys=True, separators=(",", ":")) + "\n")
    print(name, [(e["engine"], e["status"]) for e in doc["engines"]], doc["classes"])

# C10 needs a theorem that PASSes in its own cell while its closure FAILs. OxiLean fails such a theorem in its own cell
# as well, so this document comes from Nanoda alone.
saved = {k: os.environ.pop(k) for k in ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE")}
doc = compare_engines("o3/ChainBadProof.ndjson", nanoda_variant="pinned")
os.environ.update(saved)
mid = next(r for r in doc["rows"] if r["record"] == "O3.mid")
assert "oxilean" not in {e["engine"] for e in doc["engines"] if e["status"] != "not_run"}
assert (mid["cells"]["nanoda"]["outcome"], mid["closure"]["nanoda"]["outcome"]) == ("PASS", "FAIL")
Path("o3/ChainBadProof.nanoda.comparison.json").write_text(json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n")

# Velvet S3: Lean's own check, read from the sealed Velvet 001A log. No export of this theorem exists.
log = [json.loads(x) for x in Path("velvet/statements.log").read_text().splitlines() if x.startswith("{")]
assert not [m for m in log if m["severity"] == "error"], "the sealed Lean run reports an error"
ax = [re.search(r"\[(.*)\]", m["data"])[1].split(", ") for m in log if m["data"].startswith("'RLT.Velvet001A.S3' depends on axioms")]
assert ax == [["propext", "Classical.choice", "Quot.sound"]]
Path("velvet/S3.outcomes.json").write_text(json.dumps({"format": "rlt-rv/declaration-outcomes/1", "basis": "native_source", "engine": "lean",
    "source_sha256": hashlib.sha256(Path("velvet/Statements.lean").read_bytes()).hexdigest(), "outcome_spec": load_spec().identity(),
    "outcomes": {"RLT.Velvet001A.S3": {"outcome": "PASS"}}}, indent=1, sort_keys=True) + "\n")
