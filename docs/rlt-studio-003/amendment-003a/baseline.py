#!/usr/bin/env python3
"""Runs the 12 reader controls of addendum 003A against the UNMODIFIED draft 3 reader and records what it does today. Needs jsonschema."""
import hashlib, importlib.util, json, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; D3 = H.parent / "draft-3"
def load(p, n): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
src = (H.parent / "amendment-003/baseline.py").read_text().split("\nO = {}\n")[0]   # the published helpers, without their runs
B = {"__file__": str(H.parent / "amendment-003/baseline.py"), "__name__": "helpers"}; exec(compile(src, "helpers", "exec"), B)
M, Rec, disc, see, base, judged, update, go, same, diff, weak, IN, AU, F, I, U = (B[k] for k in "M Rec disc see base judged update go same diff weak IN AU F I U".split())
name = lambda d: d["reviewer"].update(name="Corrected name")
def later(r, f, reviews=None):
    """A successor record: a copy that names `r` as predecessor, changed by `f(copy)`."""
    n = Rec("rlt-thirty"); shutil.rmtree(n.d); shutil.copytree(r.d, n.d); n.rec = json.loads(json.dumps(r.rec)); n.rec["previous_record_sha256"] = hashlib.sha256((r.d / "record.json").read_bytes()).hexdigest(); n.record(lambda q: None); f(n)
    try: return M.check_successor(r.d, n.d)
    except M.Refused as e: return e.code
def rewrite(n, path, f, slot):
    d = n.j(path); f(d); k = n.put(path, d); n.record(lambda q: slot(q).update(sha256=k))
done = lambda: judged(base(), F); A, L, O = "FAITHFUL, ADJUDICATED", "DISPUTED, LAPSED", {}

r = update(done(), "RV-I", "RV-C", name); O["SG01"] = see(r) + ("; original listed" if any(x["id"] == "RV-I" for x in go(r)["statements"][0]["reviews"]) else ""), A + "; original listed"
r = update(base(), "RV-I", "RV-C", name); (r.d / "reviews/RV-I.json").unlink(); r.record(lambda q: q.update(reviews=[x for x in q["reviews"] if "RV-I" not in x["path"]])); O["SG02"] = see(r), "SUPERSEDES"
O["SG03"] = later(base(), lambda n: rewrite(n, "reviews/RV-I.json", name, lambda q: q["reviews"][0])), "HISTORY_LOST"
O["SG04"] = see(update(base(), "RV-I", "RV-C", lambda d: (name(d), d.update(date="2026-01-01")))), "CHRONOLOGY"
O["SG05"] = see(update(base(), "RV-I", "RV-C", lambda d: d["reviewer"].update(id="reader-9"))), "SUPERSEDES"
HEAT = "rlt-rl-001a-heat"
def heat():
    h = Rec(HEAT); shutil.rmtree(h.d / "reviews"); h.record(lambda q: q.update(reviews=[])); return h
h = heat().review(IN, weak, I, rid="RV-I", who="reader").review(AU, diff, U, rid="RV-O", who="author", disc=[disc()]); judged(h, I); O["SG06"] = see(update(h, "RV-I", "RV-C", lambda d: d.update(evidence_refs=["E1"]))), L
O["SG07"] = " | ".join(see(update(base(), "RV-I", "RV-C", f)) for f in (lambda d: d.update(claim_sha256="0" * 64), lambda d: d.update(statement_version=d["statement_version"] + 1 if isinstance(d["statement_version"], int) else d["statement_version"] + "x"))), "OTHER_CLAIM | OTHER_STATEMENT"
h = Rec(HEAT); ref = h.j(h.rec["reviews"][0]["path"])["evidence_refs"][0]
def swap(e): next(i for i in e["items"] if i["id"] == ref)["artifact"].update(sha256="1" * 64)
O["SG08"] = later(h, lambda n: rewrite(n, "evidence.json", swap, lambda q: q["evidence"])), "EVIDENCE_BINDING"
O["SG09"] = later(base(), lambda n: n.record(lambda q: q["reviews"].reverse())), "HISTORY_LOST"
O["SG10"] = later(done(), lambda n: n.record(lambda q: q["disputes"][0]["answers"][0].update(date="2026-12-02"))), "HISTORY_LOST"
O["SG11"] = see(update(update(done(), "RV-I", "RV-C", name), "RV-C", "RV-D", lambda d: d["independence"].update(recorded_by="corrected recorder"))), A
O["SG19"] = see(update(done(), "RV-O", "RV-P", lambda d: d["discrepancies"].append(disc(claim_says="a further synthetic text")))).split(",")[0], "DISPUTED"

reg = json.loads((H / "controls.json").read_text())["controls"]; assert [c["id"] for c in reg if c["checked_on"] == "reader"] == list(O)
rows = [{"id": c["id"], "state": "NOT_RUN", "why": f"checked on: {c['checked_on']}"} if c["id"] not in O else {"id": c["id"], "state": "AS_POLICY" if O[c["id"]][0] == O[c["id"]][1] else "DEPARTS", "observed": O[c["id"]][0], "expected": O[c["id"]][1]} for c in reg]
count = {k: sum(x["state"] == k for x in rows) for k in ("AS_POLICY", "DEPARTS", "NOT_RUN")}
(H / "baseline.json").write_text(json.dumps({"kind": "developer observation of the unmodified draft 3 reader; no acceptance result", "candidate": "502b1754125fc29d00a5eed91e4e94f19dd6d696", "reader_sha256": hashlib.sha256((D3 / "prototype/record_check.py").read_bytes()).hexdigest(), "summary": count, "controls": rows}, indent=1) + "\n")
print(count); [print(x) for x in rows if x["state"] != "NOT_RUN"]
