#!/usr/bin/env python3
"""Developer tests for draft 3: 42 new controls, then every earlier control and defective reader against the draft 3 reader.

Published files are copied to scratch folders and never written. Needs jsonschema and node.
"""
import hashlib, importlib.util, itertools, json, shutil, subprocess, sys, tempfile
from pathlib import Path
C = Path(__file__).resolve().parent; D3 = C.parent; PUB = D3.parent; SRC = (D3 / "prototype/record_check.py").read_text(); F, I, U, NO, X = "FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL", "UNREVIEWED", "DISPUTED"
sha = lambda b: hashlib.sha256(b).hexdigest()
def imp(path, name): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def module(src):
    d = Path(tempfile.mkdtemp()) / "prototype"; d.mkdir(); (d.parent / "schemas").symlink_to(D3 / "schemas"); (d / "m.py").write_text(src); return imp(d / "m.py", "m")
A = imp(PUB / "amendment-001/run.py", "amendment_run"); P = A.P; REAL = module(SRC); A.module = P.module = module; P.EX = D3 / "examples"; A.A = D3 / "prototype"; shutil.copy(D3 / "prototype/derive.js", P.ROOT / "prototype/derive.js"); Rec, disc = P.Rec, A.D
AU, IN = "claim-author", "independent"; same, diff, weak = [("P1", "SAME")], [("P1", "DIFFERENT")], [("P1", "FORMAL_WEAKER")]

def draft3(M):
    O = {}
    def go(r):
        try: return M.check(r.d if isinstance(r, Rec) else r)
        except M.Refused as e: return e.code
    def st(r, n=0): g = go(r); return g if isinstance(g, str) else g["statements"][n]
    def word(r, n=0): s = st(r, n); return s if isinstance(s, str) else s["correspondence"]
    def states(r): s = st(r); return s if isinstance(s, str) else [d["state"] for d in s["disputes"]]
    def base(items=diff, res=U, n=1, rec="rlt-thirty", ind=same, ires=F):   # an independent review RV-I and an author's objection RV-O
        return Rec(rec).review(IN, ind, ires, rid="RV-I", who="reader").review(AU, items, res, rid="RV-O", who="author", disc=[disc(claim_says=f"synthetic claim text {i}") for i in range(n)])
    def dispute(r, answers=None, replies=("MAINTAINED",), adj=None, rid="RV-O", did="D1", **over):
        n = len(r.j(f"reviews/{rid}.json")["discrepancies"]) or 1
        d = {"id": did, "statement": "S1", "objection_sha256": r.digest(rid), "opened": "2026-12-02", "answers": [{"discrepancy": k, "by": "reader", "date": "2026-12-03", "answer": "NOT_ACCEPTED", "reason": "synthetic", "evidence_refs": []} for k in (range(1, n + 1) if answers is None else answers)],
             "replies": [{"invited": "2026-12-03", "date": "2026-12-04", "state": x, "text": None} for x in replies], "adjudications": [adj] if adj else [], **over}
        return r.record(lambda q: q["disputes"].append(d))
    def adj(r, result, findings=("NOT_UPHELD",), who="judge", independent=True, date="2026-12-20", read=None):
        return {"adjudicator": {"id": who, "name": "Synthetic adjudicator", "kind": "person"}, "independence": {"independent": independent, "basis": "synthetic", "recorded_by": "control runner"}, "date": date, "reviews_sha256": read or [x["sha256"] for x in r.rec["reviews"]],
                "findings": [{"discrepancy": k + 1, "finding": f, "reason": "synthetic"} for k, f in enumerate(findings)], "result": result, "rationale": "synthetic"}
    def full(result=F, findings=("NOT_UPHELD",), n=1, b=None, over=None, **k): r = b or base(n=n); return dispute(r, adj=adj(r, result, findings, **k), **(over or {}))
    r = base(); O["DP01"] = word(r) == X and states(r) == ["UNFILED"]
    r = dispute(base()); O["DP02"] = word(r) == X and states(r) == ["OPEN"]
    r = base(); r.review(AU, same, F, rid="RV-W", who="author", supersedes=r.digest("RV-O")); dispute(r, replies=("WITHDRAWN",)); O["DP03"] = word(r) == F and states(r) == ["WITHDRAWN"] and len(st(r)["reviews"]) == 3 and len(r.rec["disputes"][0]["answers"]) == 1
    r = base(); r.review(IN, diff, U, rid="RV-I2", who="reader", supersedes=r.digest("RV-I")); dispute(r); O["DP04"] = word(r) == U and states(r) == ["REVISED"] and len(st(r)["reviews"]) == 3
    r = full(); s = st(r); O["DP05"] = word(r) == F and states(r) == ["ADJUDICATED"] and "maintains" in (s["notice"] or "") and "objection" in s["notice"]
    up = ("UPHELD", "NOT_UPHELD"); O["DP06"] = word(full(I, up, 2)) == I and word(full(U, up, 2)) == U and go(full(F, up, 2)) == "ADJUDICATION_RESULT"
    O["DP07"] = go(full(I)) == go(full(U)) == "ADJUDICATION_RESULT"
    O["DP08"] = go(full(F, ("NOT_UPHELD",) * 2, 2, over={"answers": [1]})) == "ANSWER_INCOMPLETE"
    r = base(n=2); two = adj(r, F, ("NOT_UPHELD",) * 2); two["findings"][1]["discrepancy"] = 1; O["DP09"] = go(full(F, ("NOT_UPHELD",), 2)) == go(dispute(r, adj=two)) == "FINDING_INCOMPLETE"
    O["DP10"] = go(full(over={"replies": ()})) == "REPLY_MISSING"
    O["DP11"] = go(full(over={"replies": ("NO_REPLY",)}, date="2026-12-16")) == "REPLY_MISSING" and word(full(over={"replies": ("NO_REPLY",)}, date="2026-12-17")) == F
    O["DP12"] = go(full(who="reader")) == go(full(who="author")) == "ADJUDICATOR_CONFLICT"
    O["DP13"] = go(full(independent=False)) == go(full(independent=None)) == "ADJUDICATOR_CONFLICT"
    r = full().review(IN, same, F, rid="RV-N", who="reader-2"); O["DP14"] = word(r) == X and states(r) == ["LAPSED"]
    def pair(second): 
        r = base(n=1).review("formalization-author", weak, I, rid="RV-O2", who="author-2", disc=[disc()]); dispute(r, adj=adj(r, U, ("UPHELD",))); return dispute(r, rid="RV-O2", did="D2", adj=adj(r, I, ("UPHELD",)) if second else None)
    O["DP15"] = word(pair(False)) == X; O["DP16"] = word(pair(True)) == U
    r = base().review(IN, diff, U, rid="RV-I2", who="reader-2"); O["DP17"] = word(r) == X and go(full(b=r)) == "ADJUDICATION_SCOPE"
    r = Rec("rlt-thirty").review(IN, same, F, rid="RV-I", who="reader").review(AU, diff, U, rid="RV-O", who="author"); unknown = base()
    O["DP18"] = [go(dispute(r)), go(dispute(base(), rid="RV-I", did="D2")), go(dispute(unknown, objection_sha256="0" * 64))] == ["DISPUTE_REFERENCE"] * 3
    bad = dispute(base()); bad.record(lambda q: q["disputes"][0]["answers"][0].update(by="author")); O["DP19"] = go(bad) == "ANSWER_BY"
    O["DP20"] = go(dispute(base(), replies=("WITHDRAWN",))) == "REPLY_CONFLICT"
    r = Rec("rlt-thirty").review(AU, diff, U, rid="RV-O", who="author", disc=[disc()]); O["DP21"] = word(r) == NO and go(dispute(r, answers=(), adj=adj(r, U, ("UPHELD",)))) == "ADJUDICATION_SCOPE"
    # history: a later record is a copy that names its predecessor
    def later(r, f=lambda q: None): n = Rec("rlt-thirty"); shutil.rmtree(n.d); shutil.copytree(r.d, n.d); n.rec = json.loads(json.dumps(r.rec)); n.rec["previous_record_sha256"] = sha((r.d / "record.json").read_bytes()); return n.record(f)
    def succ(a, b):
        try: return M.check_successor(a.d, b.d)
        except M.Refused as e: return e.code
    r = base(); n = later(r, lambda q: q["reviews"].pop()); (n.d / "reviews/RV-O.json").unlink(); O["DP22"] = succ(r, n) == "HISTORY_LOST"
    r = full(); cut = [lambda q: q["disputes"][0]["adjudications"].pop(), lambda q: q["disputes"][0]["adjudications"][0].update(rationale="altered"), lambda q: q["disputes"][0]["answers"][0].update(reason="altered"), lambda q: q["disputes"][0]["replies"][0].update(text="altered"), lambda q: q["disputes"].pop()]
    r2 = dispute(base()); cut2 = [lambda q: q["disputes"][0]["answers"].pop(), lambda q: q["disputes"][0]["replies"].pop()]; O["DP23"] = all(succ(r, later(r, f)) == "HISTORY_LOST" for f in cut) and all(succ(r2, later(r2, f)) == "HISTORY_LOST" for f in cut2)
    n = later(r2, lambda q: q["disputes"][0]["adjudications"].append(adj(r2, F))); O["DP24"] = succ(r2, n) == "CONTINUED" and word(n) == F
    def version(named):
        n = later(dispute(base()) if False else r2, lambda q: q.update(reviews=[], disputes=[], package=None, open_disputes_before=["D1"] if named else [])); shutil.rmtree(n.d / "reviews"); (n.d / "package.zip").unlink()
        n.edit("claim", lambda d: (d.update(text="A corrected claim.", amends_sha256=r2.rec["claim"]["sha256"]), d["statements"][0].update(obligation=None))); c = n.rec["claim"]["sha256"]
        for k in ("evidence", "requirements"): n.edit(k, lambda d: d.update(claim_sha256=c))
        return n
    O["DP25"] = succ(r2, version(False)) == "HISTORY_LOST" and succ(r2, version(True)) == "NEW_VERSION" and word(version(True)) == NO
    O["DP26"] = succ(r2, later(r2, lambda q: q.update(previous_record_sha256="0" * 64))) == "HISTORY_LOST"
    T31 = "../controls/thirty-one"; one = Rec(T31).review(IN, same, F, rid="RV-I", who="reader"); three = [one, base(rec=T31), full(U, ("UPHELD",), b=base(rec=T31))]; O["DP27"] = [(st(r)["kernel"], word(r)) if not isinstance(st(r), str) else st(r) for r in three] == [("ESTABLISHED", w) for w in (F, X, U)]
    r = Rec("rlt-thirty").review(IN, same, F, rid="RV-I", who="reader").review(AU, diff, U, rid="RV-O", who="author"); s = st(r); O["DP28"] = word(r) == F and s["disputes"] == [] and [x["objection"] for x in s["reviews"]] == [None, "UNSUPPORTED"]
    r = Rec("rlt-thirty").review(IN, [("P1", ("STRONGER", "SAME", "SAME"))], I, entail="KERNEL_CHECKED"); O["DP29"] = word(r) == I and [(e["part"], e["state"]) for e in st(r)["entailment"]] == [("P1", "KERNEL_CHECKED")]
    two = Rec("rlt-thirty").review(AU, same, F, rid="RV-A").review("formalization-author", same, F, rid="RV-B"); alone = word(two) == NO and st(two)["readings"] == {"authors": 2, "independent": 0, "uncounted": 0}; two.review(IN, same, F, rid="RV-I"); O["DP30"] = alone and st(two)["readings"] == {"authors": 2, "independent": 1, "uncounted": 0} and word(two) == F
    O["DP31"] = AC08["original_reader_today"] == AC08["original_result"] == "PASS" and word(Rec("rlt-thirty").review(IN, same, F).review(AU, diff, U, rid="RV-A")) == F
    dd = D3 / "controls/dispute"; cp = Rec("../controls/dispute"); cp.record(lambda q: q["disputes"][0].update(adjudications=[])); a, b = st(cp), st(dd); O["DP32"] = not isinstance(a, str) and not isinstance(b, str) and [(x["kernel"], x["correspondence"]) for x in (a, b)] == [("ESTABLISHED", X), ("ESTABLISHED", I)]
    v = lambda g: g if isinstance(g, str) else [(s["kernel"], s["correspondence"]) for s in g["statements"]]; O["DP33"] = all(v(go(D3 / k)) == w for k, w in BEFORE.items())
    kinds = [(k, n, w, d) for k, n in ((AU, False), ("formalization-author", False), ("independent-reader", True), ("independent-reader", None)) for w in (F, I, U) for d in (0, 1)]; sets = [s for n in (1, 2, 3) for s in itertools.product(kinds[::1 if n < 3 else 5], repeat=n)]
    ALL = [A.comp(c) for c in itertools.product(("SAME", "STRONGER", "WEAKER", "DIFFERENT"), ("SAME", "FEWER", "ADDED", "CHANGED"), ("SAME", "WIDER", "NARROWER", "SHIFTED"))] + [None]
    js = (D3 / "prototype/derive.js").read_text() + f"\nconsole.log(JSON.stringify([{json.dumps(ALL)}.map(relation),{json.dumps([[dict(role=k, independent=n, result=w, discrepancies=[1] * d) for k, n, w, d in s] for s in sets])}.map(combinedWord)]))"
    a, b = json.loads(subprocess.run(["node", "-"], input=js, capture_output=True, text=True, check=True).stdout); page = {x["claim"]["id"]: x["view"] for x in PAGE["records"]}
    O["DP34"] = a == [M.relation(c) for c in ALL] and b == [M.combined([{"reviewer": {"role": k}, "independence": {"independent": n}, "result": w, "discrepancies": [1] * d} for k, n, w, d in s]) for s in sets] and len(page) == 8 and all(page[g["id"]]["statements"] == json.loads(json.dumps(g["statements"])) for g in (go(D3 / k) for k in [*BEFORE, "controls/dispute"]) if not isinstance(g, str))
    O["DP35"] = all((D3 / "schemas" / n).read_bytes() == p.read_bytes() for n, p in (("claim-2-draft.schema.json", PUB / "schemas/claim-2-draft.schema.json"), ("evidence-2-draft.schema.json", PUB / "schemas/evidence-2-draft.schema.json"), ("requirements-2-draft.schema.json", PUB / "schemas/requirements-2-draft.schema.json"), ("correspondence-3-draft.schema.json", PUB / "amendment-001/correspondence-3-draft.schema.json")))
    h = Rec("rlt-rl-001a-heat"); h.rec["reviews"][0]["sha256"] = h.put("reviews/RV-S1.json", (PUB / "examples/rlt-rl-001a-heat/reviews/RV-S1.json").read_bytes()); h.put("record.json", h.rec); O["DP36"] = go(PUB / "examples/rlt-thirty") == go(h) == "SCHEMA"
    # addendum 002A
    same_id = Rec("rlt-thirty").review(AU, same, F, rid="RV-A", who="one").review(IN, same, F, rid="RV-I", who="one"); later_id = Rec("rlt-thirty").review(AU, same, F, rid="RV-A", who="one"); later_id.review(IN, same, F, rid="RV-I", who="one", supersedes=later_id.digest("RV-A")); O["DP37"] = go(same_id) == go(later_id) == "INDEPENDENCE_CONFLICT"
    def heat():
        h = Rec("rlt-rl-001a-heat"); shutil.rmtree(h.d / "reviews"); return h.record(lambda q: q.update(reviews=[]))
    W2 = [("P2", "FORMAL_WEAKER")]; both = lambda role: heat().review(role, weak, I, rid="RV-A", who="one").review(IN, W2, I, rid="RV-I", st="S2", who="one"); O["DP38"] = go(both(AU)) == "INDEPENDENCE_CONFLICT"
    O["DP39"] = go(heat().review("formalization-author", weak, I, rid="RV-A", who="one").review(IN, weak, I, rid="RV-I", who="one")) == "INDEPENDENCE_CONFLICT" and word(both("formalization-author"), 1) == I
    def other(who):
        h = heat().review(AU, weak, I, rid="RV-A", who="one").review(IN, W2, I, rid="RV-I", st="S2", who="reader").review("formalization-author", [("P2", "DIFFERENT")], U, rid="RV-O", st="S2", who="author", disc=[disc(ref="P2")]); return dispute(h, statement="S2", adj=adj(h, I, who=who, read=[h.digest("RV-I"), h.digest("RV-O")]))
    O["DP40"] = go(other("one")) == "ADJUDICATOR_CONFLICT" and word(other("judge"), 1) == I
    def dated(day, answered, invited, reply): r = base(n=2); dispute(r, replies=(reply,), adj=adj(r, F, ("NOT_UPHELD",) * 2, date=day)); return r.record(lambda q: (q["disputes"][0]["answers"][1].update(date=answered), q["disputes"][0]["replies"][0].update(invited=invited, date=max(invited, "2026-12-04"))))
    O["DP41"] = go(dated("2026-12-20", "2026-12-21", "2026-12-04", "MAINTAINED")) == "ANSWER_INCOMPLETE"
    O["DP42"] = go(dated("2026-12-18", "2026-12-10", "2026-12-04", "NO_REPLY")) == "REPLY_MISSING" and word(dated("2026-12-24", "2026-12-10", "2026-12-10", "NO_REPLY")) == F
    return O

# what earlier readers say about the earlier files, read afresh
old1, old2 = imp(PUB / "prototype/record_check.py", "old1"), imp(PUB / "amendment-001/record_check.py", "old2"); v = lambda g: [(s["kernel"], s["correspondence"]) for s in g["statements"]]
BEFORE = {k: v(old1.check(PUB / k)) for k in ("examples/rlt-thirty", "examples/rlt-qec-002", "examples/rlt-bh-001b", "examples/rlt-ees-001", "controls/thirty-one", "nonphysical-control/sdk-spoke-count")}; BEFORE["examples/rlt-rl-001a-heat"] = v(old2.check(PUB / "amendment-001/rlt-rl-001a-heat"))
line = next(x for x in (D3 / "prototype/index.html").read_text().splitlines() if x.startswith("const DATA=")); PAGE = json.loads(line[len("const DATA="):].rstrip(";"))
first = json.loads((PUB / "controls/results.json").read_text()); fresh = imp(PUB / "controls/run.py", "original_run")
AC08 = {"original_result": next(x["result"] for x in first["additional"] if x["id"] == "AC08"), "original_reader_today": "PASS" if fresh.additional(fresh.module(fresh.SRC))["AC08"] else "FAIL"}

DEFECTIVE = [("adjudication is unnecessary", 'if not last: return "DISPUTED"', "if not last: return base", "DP01"), ("an unanswered point is overlooked", '!= numbers: raise bad("ANSWER_INCOMPLETE"', '- numbers: raise bad("ANSWER_INCOMPLETE"', "DP08"), ("the objector need not be heard", "if not heard or", "if heard and", "DP10"), ("silence counts at once", "WAIT = timedelta(days=14)", "WAIT = timedelta(days=0)", "DP11"),
 ("a reviewer may judge", '{r["reviewer"]["id"] for r in here.values()} | claim_authors', "claim_authors", "DP12"), ("adjudicator independence is presumed", 'j["independence"]["independent"] is not True or', "", "DP13"), ("an old adjudication lasts for ever", ' and set(d["adjudications"][-1]["reviews_sha256"]) == set(active)]', "]", "DP14"),
 ("the best adjudication wins", "return max(results, key=ORDER.index)", "return min(results, key=ORDER.index)", "DP16"), ("an adjudicator outvotes an independent reader", 'if len(words) != 1: raise bad("ADJUDICATION_SCOPE"', 'if not words: raise bad("ADJUDICATION_SCOPE"', "DP17"), ("an upheld point can still be FAITHFUL", 'j["result"] == "FAITHFUL" or ', "", "DP06"),
 ("a dropped review goes unnoticed", 'raise lost("a review is missing")', "pass", "DP22"), ("altered history passes", 'raise lost(f"dispute {d[\'id\']} is missing or altered")', "pass", "DP23"), ("an open dispute is lost with a new version", 'raise lost("an open dispute of the earlier version is unnamed")', "pass", "DP25"), ("the notice is dropped", '"notice": None if not settled else', '"notice": None if True else', "DP05"),
 ("authors are counted as independent", '"independent": sum(independent_reader(r) for r in now)', '"independent": len(now)', "DP30"),
 ("an author under one id is also counted as independent", 'raise Refused("INDEPENDENCE_CONFLICT", f"review {r[\'id\']}: this id is an author\'s")', "pass", "DP37"), ("only the same statement is looked at", 'if x["reviewer"]["role"] == "claim-author" or x["statement"] == r["statement"]', 'if x["statement"] == r["statement"]', "DP38"), ("a claim author may judge elsewhere", '| claim_authors', "", "DP40"), ("a later answer counts backwards", 'if a["date"] <= j["date"]', "if True", "DP41"), ("the wait starts before the answers", 'x["invited"] >= ready and ', "", "DP42")]

if __name__ == "__main__":
    P.SRC = SRC; reg = json.loads((C / "controls.json").read_text()); reg["controls"] += json.loads((C / "additional.json").read_text())["controls"]; new = draft3(REAL); assert [c["id"] for c in reg["controls"]] == sorted(new)
    one, two, am = P.controls(REAL), P.additional(REAL), A.amended(REAL); am["AM34"] = new["DP33"]   # its registered inputs carry the older record format; DP33 repeats it on the converted files
    gone = {"AC08"}; w = lambda v: "PASS" if v else "FAIL"; n = lambda rows: {"total": len(rows), "rejected": sum(m["caught"] for m in rows)}
    mine = P.readers(DEFECTIVE, draft3); m1 = P.readers(P.MUTANTS, P.controls); m2 = P.readers([m for m in P.FURTHER if m[3] not in gone], P.additional); m3 = P.readers(A.NEW, A.amended)
    res = {"draft3_controls": {"total": len(new), "passed": sum(new.values()), "mandatory": sum(c["mandatory"] for c in reg["controls"])}, "draft3_defective_readers": n(mine), "reviewed_prototype_controls": {"total": len(one), "passed": sum(one.values())}, "reviewed_controls_NOT_RUN": {"needs_studio": 20, "needs_rlt_rv": 7},
           "roadmap_controls": {"total": len(two), "passed": sum(v for k, v in two.items() if k not in gone), "superseded": sorted(gone)}, "amendment_001_controls": {"total": len(am), "passed": sum(am.values())}, "earlier_defective_readers": {**n(m1 + m2 + m3), "superseded": 1}, "failed": sorted(k for k, v in {**one, **two, **am, **new}.items() if not v and k not in gone)}
    case = next(c for c in json.loads((PUB / "controls/additional.json").read_text())["controls"] if c["id"] == "AC08")
    (C / "history.json").write_text(json.dumps({"superseded": [{**{k: case[k] for k in ("id", "case", "expected")}, "registered_at": "9d0c8a8", "original_result": {"result": AC08["original_result"], "commit": "6f0b44df7120f0e31ab96e725284222569fb908c", "file": "controls/results.json", "sha256": sha((PUB / "controls/results.json").read_bytes())}, "original_reader_run_again": AC08["original_reader_today"],
        "superseded_on": "2026-12-24", "superseded_by": ["AM03", "AM04", "AM05"], "reason": "Dan's clarification of C1: an objection disputes only when it states a material discrepancy.", "draft_3_result": "SUPERSEDED: the bare objection leaves FAITHFUL and is listed as UNSUPPORTED"}]}, indent=1, ensure_ascii=False) + "\n")
    (C / "results.json").write_text(json.dumps({"kind": "developer result on a prototype; no independent evidence", "summary": res, "draft3": [{"id": k, "result": w(v)} for k, v in sorted(new.items())], "draft3_defective_readers": mine, "earlier": [{"id": k, "result": "SUPERSEDED" if k in gone else w(v)} for k, v in {**one, **two, **am}.items()], "earlier_defective_readers": m1 + m2 + m3}, indent=1) + "\n")
    print(json.dumps(res, indent=1)); bad = [m for m in mine + m1 + m2 + m3 if not m["caught"]]; [print(m) for m in bad]; sys.exit(bool(res["failed"] or bad))
