#!/usr/bin/env python3
"""Runs the 40 reviewed prototype controls and the 14 reviewed defective readers, then the 30 additional controls and 12 further readers.

Both groups are reported apart. Controls that need Studio code or an RLT-RV acceptance stay NOT_RUN."""
import copy, hashlib, importlib.util, itertools, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; EX = ROOT / "examples"; SRC = (ROOT / "prototype/record_check.py").read_text()
sha = lambda b: hashlib.sha256(b).hexdigest(); dump = lambda d: (json.dumps(d, indent=1, ensure_ascii=False) + "\n").encode()
def module(src):
    d = Path(tempfile.mkdtemp()) / "prototype"; d.mkdir(); (d.parent / "schemas").symlink_to(ROOT / "schemas"); (d / "m.py").write_text(src)
    s = importlib.util.spec_from_file_location("m", d / "m.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

class Rec:
    """A working copy of one example; `seal` updates digests, as somebody editing a record consistently would."""
    def __init__(self, name): self.d = Path(tempfile.mkdtemp()) / "r"; shutil.copytree(EX / name, self.d); self.rec = self.j("record.json")
    def j(self, p): return json.loads((self.d / p).read_text())
    def put(self, p, doc): b = doc if isinstance(doc, bytes) else dump(doc); (self.d / p).parent.mkdir(exist_ok=True); (self.d / p).write_bytes(b); return sha(b)
    def seal(self, key, doc): self.rec[key]["sha256"] = self.put(self.rec[key]["path"], doc); self.put("record.json", self.rec)
    def edit(self, key, f): d = self.j(self.rec[key]["path"]); f(d); self.seal(key, d); return self
    def record(self, f): f(self.rec); self.put("record.json", self.rec); return self
    def review(self, role, items, result, agrees=True, st="S1", rid="RV-X", independent=0, who=None, name="Synthetic reviewer", supersedes=None, drop=None, **over):
        """independent=0 means: true for an independent reader, false for an author."""
        c = self.j("claim.json"); s = next(x for x in c["statements"] if x["id"] == st); role = "independent-reader" if role == "independent" else role; ref = (c["conventions"] or c["assumptions"])[0]["id"]
        r = {"format": "rlt-studio/correspondence/2-draft", "id": rid, "claim_sha256": self.rec["claim"]["sha256"], "source_version": c["source"]["version"], "statement": st, "statement_text_sha256": sha(s["text"].encode()), "statement_version": s["version"], "date": "2026-12-24", "supersedes": supersedes,
             "reviewer": {"id": who or rid, "name": name, "kind": "person", "role": role}, "independence": {"independent": role == "independent-reader" if independent == 0 and independent is not False else independent, "basis": "synthetic", "recorded_by": "control runner"},
             "scope": {"parts": [p for p, _ in items], "left_out": None}, "items": [{"part": p, "relation": x, "note": "synthetic"} for p, x in items], "context": [{"ref": ref, "agrees": agrees, "note": "synthetic"}], "result": result, "rationale": "synthetic", "evidence_refs": [], **over}
        if drop: (r[drop[0]] if len(drop) == 2 else r).pop(drop[-1])
        p = f"reviews/{rid}.json"; self.rec["reviews"].append({"path": p, "sha256": self.put(p, r)}); self.put("record.json", self.rec); return self
    def digest(self, rid): return next(x["sha256"] for x in self.rec["reviews"] if x["path"] == f"reviews/{rid}.json")

def controls(M):
    def go(r):
        try: return M.check(r.d if isinstance(r, Rec) else r)
        except M.Refused as e: return e.code
    st = lambda r, k="correspondence", n=0: (lambda g: g if isinstance(g, str) else g["statements"][n][k])(go(r))
    T, H, Q, B, E = "rlt-thirty", "rlt-rl-001a-heat", "rlt-qec-002", "rlt-bh-001b", "rlt-ees-001"
    pair = lambda r: (st(r, "kernel"), st(r))
    def first(k, f): return lambda d: f(d[k][0])
    O = {}
    O["CL01"] = all(isinstance(go(EX / n), dict) for n in (T, H, Q, B, E))
    O["CL02"] = all(go(Rec(T).edit("claim", lambda d, k=k: d.update({k: "VERIFIED"}))) == "SCHEMA" for k in ("status", "verdict", "accepted"))
    r = Rec(T); r.put("claim.json", (r.d / "claim.json").read_bytes().replace(b"Thirty", b"Forty ")); O["CL03"] = go(r) == "DIGEST_MISMATCH"
    O["CL04"] = go(Rec(B).edit("claim", lambda d: d.update(text="Another claim."))) == "OTHER_CLAIM"
    O["CL05"] = go(Rec(Q).edit("claim", lambda d: d["parts"][1].update(id="P1"))) == "DUPLICATE_ID"
    O["CL06"] = go(Rec(Q).edit("claim", lambda d: d["statements"][0].update(parts=["P9"]))) == go(Rec(Q).edit("claim", lambda d: d["statements"][0].update(assumptions=["C1"]))) == "UNKNOWN_REFERENCE"
    res = []
    for k in ("claim", "evidence", "requirements"):
        r = Rec(T); b = (r.d / r.rec[k]["path"]).read_bytes(); r.seal(k, b.replace(b'{\n "format"', b'{\n "format": "x",\n "format"', 1)); res.append(go(r))
    r = Rec(T); r.put("record.json", (r.d / "record.json").read_bytes().replace(b'{\n "format"', b'{\n "format": "x",\n "format"', 1)); res.append(go(r)); O["CL07"] = all(x == "DUPLICATE_KEY" for x in res)
    O["CL08"] = go(Rec(T).edit("claim", lambda d: d.update(parts=[]))) == go(Rec(T).edit("claim", lambda d: d.pop("source"))) == "SCHEMA"
    r = Rec(T).review("formalization-author", [("P1", "SAME")], "FAITHFUL"); O["CO01"] = pair(r) == ("ESTABLISHED", "UNREVIEWED") and st(r, "reviews")[0]["role"] == "formalization-author"
    O["CO02"] = pair(Rec(T).review("independent", [("P1", "SAME")], "FAITHFUL")) == ("ESTABLISHED", "FAITHFUL")
    O["CO03"] = pair(Rec(T).review("independent", [("P1", "DIFFERENT")], "UNFAITHFUL")) == ("ESTABLISHED", "UNFAITHFUL")
    O["CO04"] = pair(Rec(T).review("independent", [("P1", "FORMAL_WEAKER")], "FAITHFUL_IN_PART")) == ("ESTABLISHED", "FAITHFUL_IN_PART")
    O["CO05"] = pair(Rec(T).review("independent", [("P1", "SAME")], "UNFAITHFUL", agrees=False)) == ("ESTABLISHED", "UNFAITHFUL")
    O["CO06"] = st(Rec(T).review("independent", [("P1", "SAME")], "FAITHFUL").review("independent", [("P1", "DIFFERENT")], "UNFAITHFUL", rid="RV-Y")) == "DISPUTED"
    O["CO07"] = go(Rec(T).review("independent", [("P1", "FORMAL_WEAKER")], "FAITHFUL")) == "RESULT_NOT_DERIVED"
    r = Rec(Q).edit("claim", lambda d: d["statements"][0].update(parts=["P2", "P3"])); cs = r.rec["claim"]["sha256"]
    for k in ("evidence", "requirements"): r.edit(k, lambda d: d.update(claim_sha256=cs))
    O["CO08"] = go(r.review("independent", [("P3", "SAME")], "FAITHFUL")) == "INCOMPLETE_REVIEW"
    O["CO09"] = go(Rec(T).review("independent", [("P1", "SAME")], "FAITHFUL", statement_text_sha256="0" * 64)) == "OTHER_STATEMENT"
    O["CO10"] = go(Rec(T).review("independent", [("P1", "SAME")], "FAITHFUL", claim_sha256="0" * 64)) == "OTHER_CLAIM"
    s = [M.sentence(k, w) for k in M.KERNEL for w in M.READING]; O["CO11"] = len(set(s)) == 20 and not any(re.search(r"claim (is|was) (proved|proven|true|verified)|proved the (written )?claim|verified", x, re.I) for x in s)
    def word(a, b):
        try: M.sentence(a, b); return "OK"
        except M.Refused as e: return e.code
        except KeyError: return "CRASH"
    O["CO12"] = word("VERIFIED", "FAITHFUL") == word("ESTABLISHED", "CORRESPONDS") == "UNKNOWN_WORD"
    # an unproved row: the package's own CT-EXHAUSTED obligation, named with its own text and digest
    import zipfile; z = zipfile.ZipFile(EX / T / "package.zip"); reg = {o["id"]: o for o in json.loads(z.read("workspace/specification/registration.json"))["obligations"]}
    rows = {o["id"]: o for o in json.loads(z.read("workspace/results/reconciliation-0001.json"))["obligations"]}
    def rebind(ob, text=None, ident=None):
        r = Rec(T); c = r.j("claim.json"); c["statements"][0].update(obligation=ob, text=text or reg[ob]["spec"]["written"]); c["statements"][0]["identity"]["value"] = ident or rows[ob]["stable"]["statement_sha256"]
        b = dump(c); new = r.d / "p.zip"
        with zipfile.ZipFile(r.d / "package.zip") as a, zipfile.ZipFile(new, "w") as o:
            for n in a.namelist(): o.writestr(n, b if n == "workspace/inputs/claim.json" else a.read(n))
        new.replace(r.d / "package.zip"); r.rec["package"]["sha256"] = sha((r.d / "package.zip").read_bytes()); r.seal("claim", b)
        for k in ("evidence", "requirements"): r.edit(k, lambda d: d.update(claim_sha256=sha(b)))
        return r
    O["CO13"] = pair(rebind("CT-EXHAUSTED").review("independent", [("P1", "SAME")], "FAITHFUL")) == ("NOT_ESTABLISHED", "FAITHFUL")
    g = go(Rec(H)); O["EV01"] = isinstance(g, dict) and g["statements"][0]["kernel"] == "NOT_RUN_HERE" and g["statements"][0]["imported"] == [{"id": "E1", "native": "PASS, local and closure", "possession": "INSPECTED"}]
    O["EV02"] = all(go(Rec(B).edit("evidence", first("items", lambda i, p=p: i.update(possession=p, artifact=None)))) == "NOTHING_HELD" for p in ("RECEIVED", "INSPECTED"))
    O["EV03"] = all(go(Rec(E).edit("evidence", first("items", lambda i, k=k: i["observation"].update(instrument=k)))) == "NOT_AN_OBSERVATION" for k in ("simulator", "model"))
    full = {"raw_data_sha256": "0" * 64, "uncertainty": "± 1 W (synthetic)"}
    obs = lambda **kw: (lambda g: g if isinstance(g, str) else {k: g["observations"]["E1"][k] for k in ("status", "missing")})(go(Rec(E).edit("evidence", first("items", lambda i: i["observation"].update({**full, **kw})))))
    O["EV04"] = all(obs(**{k: None}) == {"status": "RECORDED_NOT_ESTABLISHED", "missing": [k]} for k in ("device", "date", "raw_data_sha256", "analysis", "uncertainty"))
    O["EV05"] = obs() == {"status": "RECORDED_NOT_ESTABLISHED", "missing": []}
    g = go(Rec(Q)); O["EV06"] = isinstance(g, dict) and g["lanes"]["observation"] == "NONE_RECORDED"
    O["EV07"] = go(Rec(Q).edit("evidence", first("items", lambda i: i.update(strength=None)))) == go(Rec(B).edit("evidence", first("items", lambda i: i.update(strength="KERNEL_CHECKED")))) == "LANE"
    O["EV08"] = go(rebind("OB-PROVE", text="31 = 2 × 3 × 5")) == go(rebind("OB-PROVE", ident="0" * 64)) == go(rebind("OB-CONDITIONAL", text="30 = 2 × 3 × 5")) == "OTHER_STATEMENT"
    O["RQ01"] = all(go(Rec(T).edit("requirements", first("items", lambda i, s=s: i.update(state=s)))) == "NO_BASIS" for s in ("MET", "OUT_OF_SCOPE"))
    g = go(Rec(B).record(first("replays", lambda x: x.update(relation="developer")))); O["RQ02"] = isinstance(g, dict) and g["independent_replay"] == "NONE_RECORDED"
    g = go(Rec(B).record(first("replays", lambda x: x.update(result="DIFFERS", differences=["synthetic"])))); O["RQ03"] = isinstance(g, dict) and g["independent_replay"][0]["result"] == "DIFFERS" and g["acceptance"] == ["ACCEPTED"]
    g = go(Rec(E)); O["RQ04"] = isinstance(g, dict) and g["acceptance"] == "NONE_RECORDED"
    res = []
    for n in (T, H):
        for ref in [x["path"] for x in (lambda q: [q["claim"], q["evidence"], q["requirements"], *q["reviews"], *([q["package"]] if q["package"] else [])])(Rec(n).rec)]:
            r = Rec(n); b = bytearray((r.d / ref).read_bytes()); b[len(b) // 2] ^= 1; (r.d / ref).write_bytes(bytes(b)); res.append(go(r))
    O["PR01"] = all(x == "DIGEST_MISMATCH" for x in res) and len(res) == 9
    r = Rec(T); r.put("note.txt", b"x"); O["PR02"] = go(r) == "UNEXPECTED_FILE"
    r = Rec(H); (r.d / "reviews/RV-S1.json").unlink(); O["PR03"] = go(r) == "MISSING_FILE"
    r = Rec(T); b = (r.d / "claim.json").read_bytes(); (r.d.parent / "outside.json").write_bytes(b); (r.d / "claim.json").unlink(); (r.d / "claim.json").symlink_to(r.d.parent / "outside.json")
    O["PR04"] = go(r) == "LINK" and all(go(Rec(T).record(lambda q, p=p: q["claim"].update(path=p))) == "SCHEMA" for p in ("../claim.json", "/etc/passwd"))
    r = Rec(T).edit("claim", lambda d: d.update(text="Thirty-one is the product of 2, 3 and 5.")); cs = r.rec["claim"]["sha256"]
    for k in ("evidence", "requirements"): r.edit(k, lambda d: d.update(claim_sha256=cs))
    O["PR05"] = go(r) == "OTHER_CLAIM"
    O["PR06"] = all(go(Rec(T).record(lambda q, k=k: q.update({k: "VERIFIED"}))) == "SCHEMA" for k in ("overall", "verdict", "status"))
    rel = ("SAME", "FORMAL_STRONGER", "FORMAL_WEAKER", "DIFFERENT", "UNMAPPED"); cases = [(list(x), a) for n in (1, 2, 3) for x in itertools.product(rel, repeat=n) for a in (True, False)]
    kinds = [[k, n, w] for k, n in (("formalization-author", False), ("claim-author", False), ("independent-reader", True), ("independent-reader", False), ("independent-reader", None)) for w in ("FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL")]; sets = [list(x) for n in range(4) for x in itertools.combinations_with_replacement(kinds, n)]
    js = (ROOT / "prototype/derive.js").read_text() + f"\nconsole.log(JSON.stringify([{json.dumps(cases)}.map(([r,a])=>reviewWord(r,a)),{json.dumps(sets)}.map(s=>combinedWord(s.map(([role,independent,result])=>({{role,independent,result}}))))]))"
    a, b = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    O["PR07"] = a == [M.review_word([{"relation": x} for x in r], [{"agrees": g}]) for r, g in cases] and b == [M.combined([{"reviewer": {"role": k}, "independence": {"independent": n}, "result": w} for k, n, w in s]) for s in sets]
    return O

def additional(M):
    def go(r, offered=None):
        try: return M.check(r.d if isinstance(r, Rec) else r, offered)
        except M.Refused as e: return e.code
    T, H, E, X, S = "rlt-thirty", "rlt-rl-001a-heat", "rlt-ees-001", "../controls/thirty-one", "../nonphysical-control/sdk-spoke-count"
    def get(r, k, n=0): g = go(r); return g if isinstance(g, str) else g["statements"][n][k]
    word = lambda r, n=0: get(r, "correspondence", n); pair = lambda r: (get(r, "kernel"), word(r)); O = {}
    F, U, I = "FAITHFUL", "UNFAITHFUL", "FAITHFUL_IN_PART"; same, diff, weak = [("P1", "SAME")], [("P1", "DIFFERENT")], [("P1", "FORMAL_WEAKER")]
    # AC01: the reader's own step, with each kernel word forced into the package row
    import zipfile
    def forced(k):
        r = Rec(T); new = r.d / "p.zip"
        with zipfile.ZipFile(r.d / "package.zip") as a, zipfile.ZipFile(new, "w") as o:
            for n in a.namelist():
                b = a.read(n)
                if n == "workspace/results/reconciliation-0001.json": d = json.loads(b); next(x for x in d["obligations"] if x["id"] == "OB-PROVE")["stable"]["mathematical"] = k; b = dump(d)
                o.writestr(n, b)
        new.replace(r.d / "package.zip"); r.rec["package"]["sha256"] = sha((r.d / "package.zip").read_bytes()); r.put("record.json", r.rec); return r
    O["AC01"] = all(pair(forced(k)) == (k, "UNREVIEWED") for k in M.KERNEL[:3]) and pair(Rec(H)) == ("NOT_RUN_HERE", "UNREVIEWED")
    O["AC02"] = pair(Rec(X)) == ("ESTABLISHED", "UNREVIEWED")
    O["AC03"] = pair(Rec(X).review("independent", diff, U)) == ("ESTABLISHED", U)
    O["AC04"] = go(Rec(X).review("independent", diff, F)) == "RESULT_NOT_DERIVED"
    O["AC05"] = all(go(Rec(T).review(a, same, F, independent=v)) == "INDEPENDENCE_CONFLICT" for a in ("claim-author", "formalization-author") for v in (True, None))
    O["AC06"] = all(word(r) == "UNREVIEWED" and len(get(r, "reviews")) == 1 for r in (Rec(T).review("independent", same, F, independent=v) for v in (False, None)))
    O["AC07"] = word(Rec(T).review("independent", same, F, name="Claude, developer session", who="claude-developer")) == F and word(Rec(T).review("independent", same, F, name="Somebody new", independent=None)) == "UNREVIEWED"
    O["AC08"] = all(word(Rec(T).review("independent", same, F).review(a, x, w, rid="RV-A")) == "DISPUTED" for a in ("claim-author", "formalization-author") for x, w in ((diff, U), (weak, I)))
    O["AC09"] = word(Rec(T).review("independent", diff, U).review("claim-author", same, F, rid="RV-A")) == U
    r = Rec(T).review("claim-author", diff, U); O["AC10"] = word(r) == "UNREVIEWED" and get(r, "author_concern") is True
    three = lambda: Rec(T).review("independent", same, F, rid="RV-1").review("independent", same, F, rid="RV-2").review("independent", diff, U, rid="RV-3")
    O["AC11"] = word(three()) == "DISPUTED"
    r = three(); r.review("independent", same, F, rid="RV-4", who="RV-3", supersedes=r.digest("RV-3")); O["AC12"] = word(r) == F and [x["active"] for x in get(r, "reviews")] == [True, True, False, True]
    r = three(); r.review("independent", same, F, rid="RV-4", supersedes=r.digest("RV-3")); O["AC13"] = go(r) == go(Rec(T).review("independent", same, F, supersedes="0" * 64)) == "SUPERSEDES"
    O["AC14"] = go(Rec(T).review("independent", same, F, source_version="another")) == "OTHER_SOURCE"
    O["AC15"] = go(Rec(T).review("independent", same, F, statement_version="another")) == "OTHER_STATEMENT"
    O["AC16"] = all(go(Rec(T).review("independent", same, F, drop=d)) == "SCHEMA" for d in (("reviewer", "id"), ("reviewer", "role"), ("independence",), ("scope",), ("rationale",), ("evidence_refs",), ("source_version",), ("statement_version",)))
    O["AC17"] = go(Rec(T).review("independent", same, F, scope={"parts": ["P2"], "left_out": None})) == "SCOPE_MISMATCH"
    O["AC18"] = go(Rec(T).review("independent", same, F, evidence_refs=["E9"])) == "UNKNOWN_REFERENCE"
    two = [("P2", "SAME")]; O["AC19"] = go(Rec(H).review("independent", two, F, st="S2")) == "OPEN_GAP"
    r = Rec(H).edit("requirements", lambda d: next(x for x in d["items"] if x["id"] == "R2").update(state="MET", basis="synthetic")).review("independent", two, F, st="S2")
    g = go(r); O["AC20"] = "DISPUTED" == word(r, 1)   # the author's recorded FAITHFUL_IN_PART still objects
    old = r.digest("RV-S2"); r.review("formalization-author", two, F, st="S2", rid="RV-S2b", who="claude-developer", supersedes=old); O["AC20"] = O["AC20"] and word(r, 1) == F and get(r, "kernel", 1) == "NOT_RUN_HERE"
    O["AC21"] = word(Rec(H)) == word(Rec(H), 1) == "UNREVIEWED" and get(Rec(H), "open_gaps", 1) == ["R2"]
    g = go(Rec(E)); O["AC22"] = isinstance(g, dict) and g["standing"]["word"] == "PROVISIONAL" and g["observations"]["E1"]["missing"] == ["raw_data_sha256", "uncertainty"] and "Raphael Fischer" in g["observations"]["E1"]["measured_by"] and g["observations"]["E1"]["verification"] == "NOT_INDEPENDENTLY_VERIFIED"
    O["AC23"] = go(Rec(E).record(lambda q: q["standing"].update(word="ACCEPTED"))) == "STANDING" and all(go(Rec(H).record(lambda q, w=w: q["standing"].update(word=w))) == "STANDING" for w in ("PROVISIONAL", "NO_DECISION"))
    real = Rec(E).j("evidence.json")["items"][0]
    def observe(d): d["items"][0].update(lane="observation", observation={**real["observation"]})
    g = go(Rec(S)); O["AC24"] = isinstance(g, dict) and g["lanes"]["observation"] == "NONE_RECORDED" and go(Rec(S).edit("evidence", observe)) == "NOT_AN_OBSERVATION"
    O["AC25"] = go(Rec(E).edit("evidence", lambda d: d["items"][0]["observation"].update(instrument="synthetic"))) == "NOT_AN_OBSERVATION"
    O["AC26"] = go(Rec(H).edit("evidence", lambda d: d["items"][3]["artifact"].update(bytes=None))) == "REFERENCE_INCOMPLETE"
    g = go(Rec(H)); O["AC27"] = isinstance(g, dict) and g["references"]["E4"] == "NOT_FETCHED"
    data = b"synthetic export\n" * 4096; t = Path(tempfile.mkdtemp())
    def ref(b, name="export.ndjson"): (t / name).write_bytes(b); r = Rec(H).edit("evidence", lambda d: d["items"][3]["artifact"].update(sha256=sha(data), bytes=len(data))); return go(r, {"E4": t / name})
    O["AC28"] = all(ref(b) == "REFERENCE_MISMATCH" for b in (data[:99] + b"X" + data[100:], data[:-1], data + b"\n"))
    g = ref(data, "renamed.bin"); O["AC29"] = isinstance(g, dict) and g["references"]["E4"] == "MATCH"
    O["AC30"] = go(ROOT / "reviewed/examples/rlt-thirty") == "SCHEMA" and go(Rec(T).edit("claim", lambda d: d.update(format="rlt-studio/claim/1-draft"))) == "SCHEMA"
    return O
MUTANTS = [("a self-review counts", 'if r["independence"]["independent"] is True}', 'if True}', "CO01"),
 ("the better of two results wins", 'if len(independent) > 1: return "DISPUTED"', 'if len(independent) > 1: return min(independent, key=ORDER.index)', "CO06"), ("a weaker formal statement passes", '{"FORMAL_WEAKER", "UNMAPPED"}', '{"UNMAPPED"}', "CO04"), ("a disagreeing convention is ignored", 'any(not c["agrees"] for c in context)', "False", "CO05"),
 ("the stored result is believed", 'if r["result"] != review_word(r["items"], r["context"])', "if False", "CO07"), ("missing parts are accepted", "if sorted(got) != sorted(s[\"parts\"])", "if False", "CO08"), ("an old review is kept", 'r["statement_text_sha256"] != sha(s["text"].encode())', "False", "CO09"),
 ("a correspondence word replaces the kernel's", "kernel, goal = row[", 'kernel, goal = "ESTABLISHED" if word_of(s, reviews) else row[', "CO13"), ("a simulator counts as a device", 'i["observation"]["instrument"] != "device"', "False", "EV03"), ("complete fields give OBSERVED", '"status": "RECORDED_NOT_ESTABLISHED"', '"status": "RECORDED_NOT_ESTABLISHED" if missing(i["observation"]) else "OBSERVED"', "EV05"),
 ("the obligation's statement is not compared", 'if spec[s["obligation"]].get("written") != s["text"] or', "if False and", "EV08"), ("digests are not checked", 'if sha(data) != ref["sha256"]', "if False", "PR01"), ("unlisted files are ignored", "if extra :=", "if False and (extra :=", "PR02"), ("a developer replay counts as independent", 'if r["relation"] == "independent"', "if True", "RQ02")]
FURTHER = [("a proof gives FAITHFUL", "word = combined(now)", 'word = "FAITHFUL" if goal else combined(now)', "AC02"),
 ("unrecorded independence counts", 'if r["independence"]["independent"] is True}', 'if r["independence"]["independent"] is not False}', "AC06"), ("independence is guessed from the name", 'if r["independence"]["independent"] is True}', 'if r["reviewer"]["name"] != "Claude, developer session"}', "AC07"),
 ("an author may call themselves independent", 'if (r["reviewer"]["role"] in AUTHORS) and', "if False and", "AC05"), ("an author's objection is ignored", 'return "DISPUTED" if objects else word', "return word", "AC08"),
 ("the majority decides", 'if len(independent) > 1: return "DISPUTED"', 'if len(independent) > 1: return max(ORDER, key=[r["result"] for r in active].count)', "AC11"), ("anybody can replace a review", 'old["reviewer"]["id"] != r["reviewer"]["id"]', "False", "AC13"),
 ("an open gap is ignored", 'if r["result"] == "FAITHFUL" and gaps[r["statement"]]', "if False", "AC19"), ("standing is believed", 'if (rec["standing"]["word"] == "ACCEPTED") != accepted', "if False", "AC23"),
 ("synthetic data become an observation", ' or claim["nature"] != "research"', "", "AC24"), ("a reference is compared by size", ' or h.hexdigest() != artifact["sha256"]', "", "AC28"), ("an unfetched reference passes", 'else "NOT_FETCHED"', 'else "MATCH"', "AC27")]

def readers(rows, run):
    out = []
    for name, a, b, catch in rows:
        assert SRC.count(a) == 1, (name, SRC.count(a)); src = SRC.replace(a, b)
        if "(extra :=" in b: src = src.replace('- listed: raise Refused("UNEXPECTED_FILE"', '- listed): raise Refused("UNEXPECTED_FILE"')
        if "word_of" in b: src = src.replace("def missing(obs)", 'def word_of(s, rv): return combined([r for r in rv if r["statement"] == s["id"]]) == "FAITHFUL"\n\ndef missing(obs)')
        failed = [k for k, v in run(module(src)).items() if not v]; out.append({"reader": name, "must_fail": catch, "failed": failed, "caught": catch in failed})
    return out

if __name__ == "__main__":
    load = lambda n: json.loads((ROOT / "controls" / n).read_text())["controls"]; M = module(SRC); reviewed, extra = load("controls.json"), load("additional.json"); got, more = controls(M), additional(M)
    assert {c["id"] for c in reviewed if c["runs_on"] == "prototype"} == set(got) and {c["id"] for c in extra} == set(more)
    old, new = readers(MUTANTS, controls), readers(FURTHER, additional); w = lambda v: "PASS" if v else "FAIL"; kind = lambda c: {"prototype": "developer_tested", "Studio": "needs_studio"}.get(c["runs_on"], "needs_rlt_rv")
    count = lambda k: sum(kind(c) == k for c in reviewed)
    res = {"reviewed_controls": {"total": len(reviewed), "developer_tested": count("developer_tested"), "passed": sum(got.values()), "needs_studio_NOT_RUN": count("needs_studio"), "needs_rlt_rv_NOT_RUN": count("needs_rlt_rv")}, "reviewed_defective_readers": {"total": len(old), "rejected": sum(m["caught"] for m in old)},
           "additional_controls": {"total": len(extra), "passed": sum(more.values()), "mandatory": sum(c["mandatory"] for c in extra)}, "additional_defective_readers": {"total": len(new), "rejected": sum(m["caught"] for m in new)}, "failed": [k for k, v in {**got, **more}.items() if not v]}
    (ROOT / "controls/results.json").write_text(json.dumps({"kind": "developer result on a prototype; no independent evidence", "summary": res, "reviewed": [{"id": c["id"], "result": w(got[c["id"]]) if c["id"] in got else "NOT_RUN", "waits_for": None if c["id"] in got else c["runs_on"]} for c in reviewed], "reviewed_defective_readers": old,
        "additional": [{"id": c["id"], "result": w(more[c["id"]])} for c in extra], "additional_defective_readers": new}, indent=1) + "\n")
    print(json.dumps(res, indent=1)); [print(m) for m in old + new if not m["caught"]]; sys.exit(bool(res["failed"]) or not all(m["caught"] for m in old + new))
