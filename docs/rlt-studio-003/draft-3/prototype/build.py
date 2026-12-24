#!/usr/bin/env python3
"""Puts the example records and the derivation rules into page.html, giving index.html."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import record_check as M
R = pathlib.Path(__file__).resolve().parent.parent; X = R / "examples"; out = []
for n, short, kind in (("rlt-thirty", "Thirty", "Finite relationship, run here"), ("rlt-qec-002", "90-qubit complex", "Finite relationship, bounds"), ("rlt-rl-001a-heat", "Heat equation", "Classical equation"), ("rlt-bh-001b", "Gate scrambling", "Numerical experiment"), ("rlt-ees-001", "Measured energy", "Provisional observation, another author's"), ("../controls/thirty-one", "Thirty-one", "Mandatory negative control"), ("../controls/dispute", "A dispute settled", "Worked example, synthetic reviewers"), ("../nonphysical-control/sdk-spoke-count", "Spoke count", "Synthetic, nonphysical control")):
    j = lambda p: json.loads((X / n / p).read_text()); r = j("record.json")
    out.append({"control": n.startswith(".."), "short": short, "kind": kind, "record": r, "claim": j("claim.json"), "evidence": j("evidence.json"), "requirements": j("requirements.json"), "reviews": [j(v["path"]) for v in r["reviews"]], "view": M.check(X / n)})
data = json.dumps({"records": out, "first": M.FIRST, "second": M.SECOND}, ensure_ascii=False).replace("<", "\\u003c")
page = (R / "prototype/page.html").read_text().replace("/*DATA*/", f"const DATA={data};").replace("/*DERIVE*/", (R / "prototype/derive.js").read_text())
(R / "prototype/index.html").write_text(page); print(len(page))
