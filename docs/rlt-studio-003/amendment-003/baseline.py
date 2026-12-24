#!/usr/bin/env python3
"""Runs the 27 reader controls of amendment 003 against the UNMODIFIED draft 3 reader and records what it does today.

A departure is an observation, expected wherever the policy is newer than the reader. Nothing in ../draft-3 is written. Needs jsonschema.
"""
import hashlib, importlib.util, json, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; D3 = H.parent / "draft-3"
s = importlib.util.spec_from_file_location("draft3_run", D3 / "controls/run.py"); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
M, Rec, disc = R.REAL, R.Rec, R.disc; AU, IN, FO = "claim-author", "independent", "formalization-author"; F, I, U, X = "FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL", "DISPUTED"
same, diff, weak = [("P1", "SAME")], [("P1", "DIFFERENT")], [("P1", "FORMAL_WEAKER")]

def go(r):
    try: return M.check(r.d)
    except M.Refused as e: return e.code
def see(r, n=0):
    g = go(r)
    if isinstance(g, str): return g
    s = g["statements"][n]; return ", ".join([s["correspondence"], *(d["state"] for d in s["disputes"])])
def notice(r): return go(r)["statements"][0]["notice"]
def base(ind=(same, F), obj=(diff, U), n=1, rec="rlt-thirty"):
    return Rec(rec).review(IN, *ind, rid="RV-I", who="reader").review(AU, *obj, rid="RV-O", who="author", disc=[disc(claim_says=f"synthetic claim text {i}") for i in range(n)])
def judged(r, result, findings=("NOT_UPHELD",), who="judge", independent=True, date="2026-12-20", reply="MAINTAINED", invited="2026-12-03", answers=None, st="S1", read=None, adjudicate=True):
    n = len(findings); d = {"id": "D1", "statement": st, "objection_sha256": r.digest("RV-O"), "opened": "2026-12-02", "answers": [{"discrepancy": k, "by": "reader", "date": "2026-12-03", "answer": "NOT_ACCEPTED", "reason": "synthetic", "evidence_refs": []} for k in (answers or range(1, n + 1))],
        "replies": [{"invited": invited, "date": max(invited, "2026-12-04"), "state": reply, "text": None}], "adjudications": []}
    if adjudicate: d["adjudications"].append(verdict(r, result, findings, who, independent, date, read))
    return r.record(lambda q: q["disputes"].append(d))
def verdict(r, result, findings=("NOT_UPHELD",), who="judge", independent=True, date="2026-12-20", read=None):
    return {"adjudicator": {"id": who, "name": "Synthetic adjudicator", "kind": "person"}, "independence": {"independent": independent, "basis": "synthetic", "recorded_by": "baseline"}, "date": date, "reviews_sha256": read or [x["sha256"] for x in r.rec["reviews"]], "findings": [{"discrepancy": k + 1, "finding": f, "reason": "synthetic"} for k, f in enumerate(findings)], "result": result, "rationale": "synthetic"}
def update(r, old, new, f=lambda d: None):
    """The same reviewer supersedes their review with a copy; `f` makes the changes."""
    d = r.j(f"reviews/{old}.json"); d.update(id=new, date="2026-12-24", supersedes=r.digest(old)); f(d); p = f"reviews/{new}.json"
    sha = r.put(p, d); return r.record(lambda q: q["reviews"].append({"path": p, "sha256": sha}))
def admin(d): d["reviewer"]["name"] = "Corrected name"; d["independence"]["recorded_by"] = "corrected recorder"
def both(r): return " | ".join(r)

O = {}
O["AP10"] = see(judged(base(), F, reply="NO_REPLY", date="2026-12-16")), "REPLY_MISSING"
O["AP11"] = see(judged(base(), F, reply="NO_REPLY", date="2026-12-17")), "FAITHFUL, ADJUDICATED"
r = judged(base(), F, reply="NO_REPLY", adjudicate=False); r.record(lambda q: q["disputes"][0]["replies"][0].update(date="2028-01-07")); O["AP12"] = see(r), "DISPUTED, OPEN"
O["AP13"] = see(judged(base(), F)), "INVITATION_UNDOCUMENTED"
t = notice(judged(base(), F, reply="NO_REPLY")); O["AP14"] = "gave no reply" in t and not any(w in t.lower() for w in ("agree", "withdr", "accept")), True
r = judged(base(), F); r.record(lambda q: q["disputes"][0]["replies"].append({"invited": "2026-12-03", "date": "2026-12-18", "state": "NO_REPLY", "text": None})); O["AP15"] = see(r), "REPLY_CONFLICT"
O["AP16"] = both(see(judged(base(), F, independent=v)) for v in (False, None)), both(["ADJUDICATOR_CONFLICT"] * 2)
O["AP17"] = both(see(judged(base(), F, who=v)) for v in ("reader", "author")), both(["ADJUDICATOR_CONFLICT"] * 2)
O["AP18"] = see(judged(base(n=2), F, ("NOT_UPHELD",) * 2, answers=[1])), "ANSWER_INCOMPLETE"
blank = [lambda d: d["answers"][0].update(reason=" "), lambda d: d["adjudications"][0]["findings"][0].update(reason=" "), lambda d: d["adjudications"][0].update(rationale=" ")]
O["AP19"] = both(see(judged(base(), F).record(lambda q, f=f: f(q["disputes"][0]))) for f in blank), both(["SCHEMA"] * 3)
O["AP20"] = see(judged(base(ind=(weak, I)), F)), "ADJUDICATION_RESULT"
two = lambda: base().review(IN, diff, U, rid="RV-I2", who="reader-2"); O["AP21"] = both([see(two()).split(",")[0], see(judged(two(), F))]), "DISPUTED | ADJUDICATION_SCOPE"
r = judged(base(), I, ("UPHELD",)); r.record(lambda q: q["disputes"][0]["adjudications"].append(verdict(r, F, who="judge-2", date="2026-12-21"))); O["AP22"] = see(r), "ADJUDICATION_REPEATED"
r = judged(base(rec="../controls/thirty-one"), U, ("UPHELD",)); g = go(r); O["AP23"] = g if isinstance(g, str) else f"{g['statements'][0]['kernel']}, {g['statements'][0]['correspondence']}", "ESTABLISHED, UNFAITHFUL"
done = lambda **k: judged(base(), F, **k); L = "DISPUTED, LAPSED"; A = "FAITHFUL, ADJUDICATED"
O["AP24"] = see(done().review(IN, same, F, rid="RV-N", who="reader-2")), L
O["AP25"] = see(done().review(IN, weak, I, rid="RV-N", who="reader-2")), L
r = done(); O["AP26"] = see(r.review(IN, weak, I, rid="RV-N", who="reader", supersedes=r.digest("RV-I"))), L
O["AP27"] = see(update(done(), "RV-I", "RV-I2", admin)), A
O["AP28"] = see(update(done(), "RV-O", "RV-O2", admin)), A
O["AP29"] = both(see(update(done(), "RV-I", "RV-I2", f)) for f in (lambda d: d.update(rationale="reworded"), lambda d: d["items"][0].update(note="reworded"), lambda d: d["independence"].update(basis="reworded"))), both([L] * 3)
h = Rec("rlt-rl-001a-heat"); shutil.rmtree(h.d / "reviews"); h.record(lambda q: q.update(reviews=[]))
h.review(IN, [("P2", "FORMAL_WEAKER")], I, rid="RV-I", st="S2", who="reader").review(FO, [("P2", "DIFFERENT")], U, rid="RV-O", st="S2", who="author", disc=[disc(ref="P2")]); judged(h, I, st="S2"); h.review(IN, weak, I, rid="RV-N", who="reader-2"); O["AP30"] = see(h, 1), "FAITHFUL_IN_PART, ADJUDICATED"
O["AP31"] = both([see(done().review(FO, weak, I, rid="RV-N", who="author-2")), see(done().review(FO, same, F, rid="RV-N", who="author-2")), see(done().review("independent-reader", weak, I, rid="RV-N", who="passer-by", independent=None))]), both([A] * 3)
O["AP32"] = see(done().review(FO, weak, I, rid="RV-N", who="author-2", disc=[disc()])), "DISPUTED, LAPSED, UNFILED"
r = done(); d = r.j("reviews/RV-I.json"); d.update(id="RV-C"); d["reviewer"]["id"] = "reader-2"; k = r.put("reviews/RV-C.json", d); r.record(lambda q: q["reviews"].append({"path": "reviews/RV-C.json", "sha256": k})); O["AP33"] = see(r), L
r = done(); r.review(IN, same, F, rid="RV-N", who="reader-2"); r.record(lambda q: q["disputes"][0]["adjudications"].append(verdict(r, F, date="2026-12-28"))); O["AP34"] = see(r), "REPLY_MISSING"
r = done(reply="NO_REPLY"); r.record(lambda q: q["disputes"][0]["replies"].append({"invited": "2026-12-03", "date": "2026-12-22", "state": "MAINTAINED", "text": "late"})); O["AP35"] = see(r) + ("; maintains" if "maintains" in str(notice(r)) else ""), A + "; maintains"
r = done(); r.review(IN, same, F, rid="RV-N", who="reader-2"); n = Rec("rlt-thirty"); shutil.rmtree(n.d); shutil.copytree(r.d, n.d); n.rec = json.loads(json.dumps(r.rec)); n.rec["previous_record_sha256"] = hashlib.sha256((r.d / "record.json").read_bytes()).hexdigest(); n.record(lambda q: q["disputes"][0].update(adjudications=[]))
try: got = M.check_successor(r.d, n.d)
except M.Refused as e: got = e.code
O["AP36"] = got, "HISTORY_LOST"

reg = json.loads((H / "controls.json").read_text())["controls"]; assert [c["id"] for c in reg if c["checked_on"] == "reader"] == list(O)
rows = [{"id": c["id"], "state": "NOT_RUN", "why": f"checked on: {c['checked_on']}"} if c["id"] not in O else {"id": c["id"], "state": "AS_POLICY" if O[c["id"]][0] == O[c["id"]][1] else "DEPARTS", "observed": O[c["id"]][0], "expected": O[c["id"]][1]} for c in reg]
count = {k: sum(x["state"] == k for x in rows) for k in ("AS_POLICY", "DEPARTS", "NOT_RUN")}
(H / "baseline.json").write_text(json.dumps({"kind": "developer observation of the unmodified draft 3 reader; no acceptance result", "candidate": "502b1754125fc29d00a5eed91e4e94f19dd6d696", "reader_sha256": hashlib.sha256((D3 / "prototype/record_check.py").read_bytes()).hexdigest(), "summary": count, "controls": rows}, indent=1, ensure_ascii=False) + "\n")
print(count); [print(x["id"], x["observed"], "| expected:", x["expected"]) for x in rows if x["state"] == "DEPARTS"]
