"""RV-DEV-018 probe: the accepted adapter at 5b8a95e on a proof that rests on `sorryAx` through a string literal.

    python -I probe.py OXILEAN_VERIFY BUILD_PROVENANCE      with rlt-rv and rlt-sdk of 5b8a95e installed

LitSorry.ndjson is Lit.ndjson with four expressions added and the value of String.ofList replaced by `sorryAx _ false`.
"""
import json, os, sys
from pathlib import Path
os.environ["RLT_SDK_OXILEAN_VERIFY"], os.environ["RLT_SDK_OXILEAN_PROVENANCE"] = sys.argv[1:]
from rlt_rv.backends import lean_export as L
from rlt_sdk.lean_backends import OxiLean, statement_digest
out = {}
for n in ("Lit", "LitSorry"):
    p = Path(__file__).parent / f"{n}.ndjson"
    x = L.read(p)
    c, _ = x.closure(["Fx.target"])
    r = OxiLean().verify(p, ["Fx.target"], statement_digests={"Fx.target": statement_digest(p, "Fx.target")}).report
    out[n] = {"assessment": r["assessment"], "axioms_reported": r["targets"]["Fx.target"]["axiom_policy"]["axioms"],
              "String.ofList in closure": "String.ofList" in c, "axioms behind String.ofList": sorted(x.axioms_in(x.closure(["String.ofList"])[0]))}
print(json.dumps(out, indent=1))
