"""Axiom identities of historical exports, by the corrected rule.   python identities.py EXPORT...   (rlt-rv of the candidate installed)

Prints one JSON object per export: digest, and identity and basis of every axiom."""
import hashlib, json, sys
from rlt_rv.backends import axiom_identity as ai

for p in sys.argv[1:]:
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    try:
        f = ai.identities(p)
        print(json.dumps({"sha256": h, "axioms": {n: [r["basis"], r["identity"]] for n, r in ai.judge(sorted(f), f, {}, {}).items()}}))
    except ai.reader.ExportError as e:
        print(json.dumps({"sha256": h, "unreadable": str(e)[:150]}))
