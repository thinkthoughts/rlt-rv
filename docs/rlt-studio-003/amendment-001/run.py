#!/usr/bin/env python3
"""Developer tests for amendment 001: 35 new controls, then the published controls and defective readers against the amended reader.

The published files are copied to a scratch folder and never written. Needs jsonschema and node.
"""
import importlib.util, itertools, json, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
A = Path(__file__).resolve().parent; PUB = A.parent; SRC = (A / "record_check.py").read_text(); SCHEMA = A / "correspondence-3-draft.schema.json"
F, I, U, NO = "FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL", "UNREVIEWED"
W = Path(tempfile.mkdtemp()) / "p"; shutil.copytree(PUB, W, ignore=shutil.ignore_patterns("amendment-001", "__pycache__"))
shutil.rmtree(W / "examples/rlt-rl-001a-heat"); shutil.copytree(A / "rlt-rl-001a-heat", W / "examples/rlt-rl-001a-heat"); shutil.copy(A / "derive.js", W / "prototype/derive.js")
def imp(path, name): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P = imp(W / "controls/run.py", "published_run")
def module(src):
    d = Path(tempfile.mkdtemp()) / "a"; d.mkdir(); (d.parent / "schemas").symlink_to(PUB / "schemas"); shutil.copy(SCHEMA, d); (d / "m.py").write_text(src); return imp(d / "m.py", "m")
REAL = module(SRC); P.module = module
ONE = {"SAME": ("SAME",) * 3, "FORMAL_STRONGER": ("STRONGER", "SAME", "SAME"), "FORMAL_WEAKER": ("WEAKER", "SAME", "SAME"), "DIFFERENT": ("DIFFERENT", "SAME", "SAME"), "UNMAPPED": None}
DIM = ("conclusion", "assumptions", "scope"); comp = lambda t: t and dict(zip(DIM, t))
published_review = P.Rec.review
def review(self, role, items, result, agrees=True, entail="NOT_SHOWN", disc=(), items_over=None, **kw):
    """items: (part, relation word) or (part, (conclusion, assumptions, scope)). The published controls use the first form."""
    out = []
    for p, x in items:
        c = comp(ONE[x] if isinstance(x, str) or x is None else x); out.append({"part": p, "relation": REAL.relation(c), "comparison": c, "entailment": {"state": entail, "basis": "synthetic"}, "note": "synthetic"})
    if items_over: items_over(out[0])
    published_review(self, role, [(p, "SAME") for p, _ in items], result, agrees, **kw); ref = self.rec["reviews"][-1]
    d = {**self.j(ref["path"]), "format": "rlt-studio/correspondence/3-draft", "items": out, "discrepancies": list(disc)}
    ref["sha256"] = self.put(ref["path"], d); self.put("record.json", self.rec); return self
P.Rec.review = review; Rec = P.Rec
def D(ref="P1", **o): return {"ref": ref, "claim_says": "synthetic claim text", "statement_says": "synthetic statement text", "why_material": "synthetic consequence", **o}

def amended(M):
    def go(r):
        try: return M.check(r.d if isinstance(r, Rec) else r)
        except M.Refused as e: return e.code
    def get(r, k, n=0): g = go(r); return g if isinstance(g, str) else g["statements"][n][k]
    T, H = "rlt-thirty", "rlt-rl-001a-heat"; word = lambda r, n=0: get(r, "correspondence", n); pair = lambda r: (get(r, "kernel"), word(r)); revs = lambda r: {x["id"]: x for x in get(r, "reviews")} if not isinstance(go(r), str) else {}
    S, same, diff, weak = ("SAME",) * 3, [("P1", "SAME")], [("P1", "DIFFERENT")], [("P1", "FORMAL_WEAKER")]; AU = ("claim-author", "formalization-author"); O = {}
    one = lambda c, res, **k: Rec(T).review("independent", [("P1", c)], res, **k); base = lambda: Rec(T).review("independent", same, F)
    def rel(c, want, res): return word(one(c, res)) == res and M.relation(comp(c)) == want and all(go(one(c, x)) == "RESULT_NOT_DERIVED" for x in (F, I, U) if x != res)
    r = Rec(T).review("claim-author", same, F); O["AM01"] = word(r) == NO and len(revs(r)) == 1
    O["AM02"] = go(Rec(T).review("claim-author", same, F, independent=True)) == "INDEPENDENCE_CONFLICT"
    O["AM03"] = all(word(base().review(a, diff, U, rid="RV-A", disc=[D()])) == "DISPUTED" for a in AU)
    O["AM04"] = word(base().review("claim-author", weak, I, rid="RV-A", disc=[D()])) == "DISPUTED"
    O["AM05"] = all(word(r) == F and revs(r)["RV-A"]["objection"] == "UNSUPPORTED" and revs(r)["RV-A"]["rationale"] == "bare objection" for a in AU for x, w in ((diff, U), (weak, I)) for r in [base().review(a, x, w, rid="RV-A", rationale="bare objection")])
    r = base().review("claim-author", diff, U, rid="RV-A"); r.review("claim-author", diff, U, rid="RV-B", who="RV-A", supersedes=r.digest("RV-A"), disc=[D()]); O["AM06"] = word(r) == "DISPUTED" and len(revs(r)) == 3
    r = base().review("claim-author", diff, U, rid="RV-A", disc=[D()], rationale="first reading"); r.review("claim-author", same, F, rid="RV-B", who="RV-A", supersedes=r.digest("RV-A"))
    x = revs(r).get("RV-A", {}); O["AM07"] = word(r) == F and x.get("active") is False and x["objection"] == "MATERIAL_DISCREPANCY_STATED" and x["rationale"] == "first reading" and len(x["discrepancies"]) == 1
    O["AM08"] = all(go(base().review("claim-author", diff, U, rid="RV-A", disc=[{k: v for k, v in D().items() if k != f}])) == "SCHEMA" for f in D())
    O["AM09"] = [go(base().review("claim-author", x, w, rid="RV-A", disc=[D(ref)])) for x, w, ref in ((same, F, "P1"), (diff, U, "C1"), (diff, U, "P9"))] == ["DISCREPANCY_MISMATCH"] * 3
    O["AM10"] = go(base().review("claim-author", diff, U, rid="RV-A", disc=[D(claim_says="Thirty  equals", statement_says="thirty equals ")])) == "DISCREPANCY_EMPTY"
    O["AM11"] = word(Rec(T).review("independent", diff, U).review("claim-author", same, F, rid="RV-A")) == U
    r = Rec(T).review("claim-author", diff, U, disc=[D()]); O["AM12"] = word(r) == NO and revs(r)["RV-X"]["objection"] == "MATERIAL_DISCREPANCY_STATED"
    O["AM13"] = word(base().review("claim-author", same, U, agrees=False, rid="RV-A", disc=[D("C1")])) == "DISPUTED"
    O["AM14"] = word(base().review("independent", diff, U, rid="RV-2")) == "DISPUTED"
    for k, c, want, res in (("AM15", ("STRONGER", "SAME", "SAME"), "FORMAL_STRONGER", I), ("AM16", ("SAME", "FEWER", "SAME"), "FORMAL_STRONGER", I), ("AM17", ("SAME", "SAME", "WIDER"), "FORMAL_STRONGER", I), ("AM18", ("SAME", "ADDED", "SAME"), "FORMAL_WEAKER", I),
                            ("AM19", ("SAME", "CHANGED", "SAME"), "DIFFERENT", U), ("AM21", ("STRONGER", "ADDED", "SAME"), "MIXED", I)): O[k] = rel(c, want, res)
    O["AM20"] = rel(("SAME", "SAME", "NARROWER"), "FORMAL_WEAKER", I) and rel(("SAME", "SAME", "SHIFTED"), "DIFFERENT", U)
    ALL = list(itertools.product(("SAME", "STRONGER", "WEAKER", "DIFFERENT"), ("SAME", "FEWER", "ADDED", "CHANGED"), ("SAME", "WIDER", "NARROWER", "SHIFTED")))
    O["AM22"] = len(ALL) == 64 and [c for c in ALL if M.review_word([{"relation": M.relation(comp(c))}], []) == F] == [S]
    O["AM23"] = go(one(("STRONGER", "SAME", "SAME"), F)) == "RESULT_NOT_DERIVED"
    O["AM24"] = all(go(one(c, F, items_over=lambda i: i.update(relation="SAME"))) == "RELATION_NOT_DERIVED" for c in (("STRONGER", "SAME", "SAME"), ("SAME", "FEWER", "SAME"), ("SAME", "SAME", "WIDER")))
    O["AM25"] = all(word(one(("STRONGER", "SAME", "SAME"), I, entail=e)) == I and go(one(("STRONGER", "SAME", "SAME"), F, entail=e)) == "RESULT_NOT_DERIVED" for e in ("ARGUED", "KERNEL_CHECKED"))
    O["AM26"] = go(one(("STRONGER", "ADDED", "SAME"), I, entail="ARGUED")) == go(one(("DIFFERENT", "SAME", "SAME"), U, entail="KERNEL_CHECKED")) == "ENTAILMENT_CONFLICT"
    z = zipfile.ZipFile(P.EX / T / "package.zip"); reg = {o["id"]: o for o in json.loads(z.read("workspace/specification/registration.json"))["obligations"]}; rows = {o["id"]: o for o in json.loads(z.read("workspace/results/reconciliation-0001.json"))["obligations"]}
    def general():   # the accepted SDK's own OB-CONDITIONAL result, beside a claim about one number
        r = Rec(T); c = r.j("claim.json"); c.update(text="1 + 30 equals 30 + 1."); c["parts"][0].update(text="1 + 30 = 30 + 1"); c["assumptions"][0].update(text="ROBINSON-Q, with commutativity of addition assumed")
        c["statements"][0].update(obligation="OB-CONDITIONAL", text=reg["OB-CONDITIONAL"]["spec"]["written"]); c["statements"][0]["identity"]["value"] = rows["OB-CONDITIONAL"]["stable"]["statement_sha256"]; b = P.dump(c); new = r.d / "p.zip"
        with zipfile.ZipFile(new, "w") as o:
            for n in z.namelist(): o.writestr(n, b if n == "workspace/inputs/claim.json" else z.read(n))
        new.replace(r.d / "package.zip"); r.rec["package"]["sha256"] = P.sha((r.d / "package.zip").read_bytes()); r.seal("claim", b)
        for k in ("evidence", "requirements"): r.edit(k, lambda d: d.update(claim_sha256=P.sha(b)))
        return r
    O["AM27"] = pair(general()) == ("ESTABLISHED_UNDER_ASSUMPTIONS", NO) and pair(general().review("independent", [("P1", ("SAME", "ADDED", "WIDER"))], I)) == ("ESTABLISHED_UNDER_ASSUMPTIONS", I) and M.relation(comp(("SAME", "ADDED", "WIDER"))) == "MIXED"
    O["AM28"] = pair(base()) == ("ESTABLISHED", F)
    O["AM29"] = M.review_word([{"relation": "SAME"}, {"relation": "FORMAL_STRONGER"}], []) == I
    O["AM30"] = all(go(one(S, F, items_over=lambda i, k=k: i["comparison"].pop(k))) == "SCHEMA" for k in DIM) and go(one(S, U, items_over=lambda i: i.update(relation="UNMAPPED"))) == "RELATION_NOT_DERIVED"
    X = "../controls/thirty-one"; O["AM31"] = pair(Rec(X)) == ("ESTABLISHED", NO) and pair(Rec(X).review("independent", diff, U)) == ("ESTABLISHED", U) and go(Rec(X).review("independent", diff, F)) == "RESULT_NOT_DERIVED"
    O["AM32"] = word(Rec(H)) == word(Rec(H), 1) == NO and get(Rec(H), "open_gaps", 1) == ["R2"] and go(Rec(H).review("independent", [("P2", "SAME")], F, st="S2")) == "OPEN_GAP"
    O["AM33"] = go(PUB / "examples" / H) == "SCHEMA"
    old = imp(PUB / "prototype/record_check.py", "old"); v = lambda g: g if isinstance(g, str) else [(s["kernel"], s["correspondence"]) for s in g["statements"]]
    O["AM34"] = all(v(go(PUB / p)) == v(old.check(PUB / p)) for p in ("examples/rlt-thirty", "examples/rlt-qec-002", "examples/rlt-bh-001b", "examples/rlt-ees-001", "controls/thirty-one", "nonphysical-control/sdk-spoke-count"))
    kinds = [(k, n, w, d) for k, n in (("claim-author", False), ("formalization-author", False), ("independent-reader", True), ("independent-reader", None)) for w in (F, I, U) for d in (0, 1)]; sets = [s for n in (1, 2) for s in itertools.product(kinds, repeat=n)]
    js = (A / "derive.js").read_text() + f"\nconsole.log(JSON.stringify([{json.dumps([comp(c) for c in ALL] + [None])}.map(relation),{json.dumps([[dict(role=k, independent=n, result=w, discrepancies=[1] * d) for k, n, w, d in s] for s in sets])}.map(combinedWord)]))"
    a, b = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    O["AM35"] = a == [M.relation(comp(c)) for c in ALL + [None]] and b == [M.combined([{"reviewer": {"role": k}, "independence": {"independent": n}, "result": w, "discrepancies": [1] * d} for k, n, w, d in s]) for s in sets]
    return O

NEW = [("a stronger statement gives FAITHFUL", ' or {"FORMAL_STRONGER", "MIXED"} & set(rel)', "", "AM15"), ("a bare objection disputes", ' and r.get("discrepancies") for r in active)', " for r in active)", "AM05"), ("a stated objection is ignored", 'return "DISPUTED" if objects else word', "return word", "AM03"),
 ("an added assumption passes", '"assumptions": "ADDED"', '"assumptions": "SAME"', "AM18"), ("a wider scope passes unseen", '"scope": "WIDER"', '"scope": "SAME"', "AM17"), ("a changed assumption passes as different wording", 'return "DIFFERENT"', 'return "FORMAL_WEAKER"', "AM19"),
 ("the stored relation is believed", 'if i["relation"] != relation(i["comparison"])', "if False", "AM24"), ("entailment lifts the result", 'if r["result"] != review_word(r["items"], r["context"])', 'if r["result"] != review_word([{**i, "relation": "SAME"} if i["entailment"]["state"] != "NOT_SHOWN" else i for i in r["items"]], r["context"])', "AM25"),
 ("entailment is claimed freely", 'if i["entailment"]["state"] != "NOT_SHOWN" and', "if False and", "AM26"), ("a discrepancy may point anywhere", 'if d["ref"] not in adverse', "if False", "AM09"), ("an empty discrepancy counts", 'if " ".join(d["claim_says"]', 'if False and " ".join(d["claim_says"]', "AM10"), ("a claim author counts as independent", 'if r["independence"]["independent"] is True}', 'if r["independence"]["independent"] is True or r["reviewer"]["role"] == "claim-author"}', "AM01")]

if __name__ == "__main__":
    P.SRC = SRC; reg = json.loads((A / "controls.json").read_text()); new = amended(REAL); assert {c["id"] for c in reg["controls"]} == set(new)
    first, second = P.controls(REAL), P.additional(REAL); gone = set(reg["supersedes"]); w = lambda v: "PASS" if v else "FAIL"
    assert second["AC08"] is False   # the withdrawn expectation really no longer holds
    old14 = P.readers(P.MUTANTS, P.controls); keep = [m for m in P.FURTHER if m[3] not in gone]; old11 = P.readers(keep, P.additional); mine = P.readers(NEW, amended)
    n = lambda rows: {"total": len(rows), "rejected": sum(m["caught"] for m in rows)}
    res = {"amendment_controls": {"total": len(new), "passed": sum(new.values()), "mandatory": sum(c["mandatory"] for c in reg["controls"])}, "amendment_defective_readers": n(mine),
           "published_prototype_controls": {"total": len(first), "passed": sum(first.values())}, "published_additional_controls": {"total": len(second), "passed": sum(v for k, v in second.items() if k not in gone), "superseded": sorted(gone)},
           "published_defective_readers": n(old14), "published_further_defective_readers": {**n(old11), "superseded": len(P.FURTHER) - len(keep)}, "published_controls_waiting_NOT_RUN": {"needs_studio": 20, "needs_rlt_rv": 7},
           "failed": sorted(k for k, v in {**first, **second, **new}.items() if not v and k not in gone)}
    (A / "results.json").write_text(json.dumps({"kind": "developer result on a prototype; no independent evidence", "summary": res, "amendment": [{"id": k, "result": w(v)} for k, v in sorted(new.items())], "amendment_defective_readers": mine,
        "published": [{"id": k, "result": "SUPERSEDED" if k in gone else w(v)} for k, v in {**first, **second}.items()], "published_defective_readers": old14 + old11}, indent=1) + "\n")
    print(json.dumps(res, indent=1)); bad = [m for m in mine + old14 + old11 if not m["caught"]]; [print(m) for m in bad]; sys.exit(bool(res["failed"] or bad))
