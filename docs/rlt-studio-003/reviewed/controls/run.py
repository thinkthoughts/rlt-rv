#!/usr/bin/env python3
"""Runs every control that the prototype can answer, then 14 deliberately wrong readers. Studio and RLT-RV controls stay NOT_RUN."""
import copy, hashlib, importlib.util, itertools, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; EX = ROOT / "examples"; SRC = (ROOT / "prototype/record_check.py").read_text()
sha = lambda b: hashlib.sha256(b).hexdigest(); dump = lambda d: (json.dumps(d, indent=1, ensure_ascii=False) + "\n").encode()
def module(src):
    d = Path(tempfile.mkdtemp()) / "prototype"; d.mkdir(); (d.parent / "schemas").symlink_to(ROOT / "schemas"); (d / "m.py").write_text(src)
    s = importlib.util.spec_from_file_location("m", d / "m.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

class Rec:
    """A working copy of one example; `seal` updates digests, as somebody editing a record consistently would."""
    def __init__(self, name): self.d = Path(tempfile.mkdtemp()) / name; shutil.copytree(EX / name, self.d); self.rec = self.j("record.json")
    def j(self, p): return json.loads((self.d / p).read_text())
    def put(self, p, doc): b = doc if isinstance(doc, bytes) else dump(doc); (self.d / p).parent.mkdir(exist_ok=True); (self.d / p).write_bytes(b); return sha(b)
    def seal(self, key, doc): self.rec[key]["sha256"] = self.put(self.rec[key]["path"], doc); self.put("record.json", self.rec)
    def edit(self, key, f): d = self.j(self.rec[key]["path"]); f(d); self.seal(key, d); return self
    def record(self, f): f(self.rec); self.put("record.json", self.rec); return self
    def review(self, relation, items, result, agrees=True, st="S1", rid="RV-X", **over):
        c = self.j("claim.json"); s = next(x for x in c["statements"] if x["id"] == st)
        r = {"format": "rlt-studio/correspondence/1-draft", "id": rid, "claim_sha256": self.rec["claim"]["sha256"], "statement": st, "statement_text_sha256": sha(s["text"].encode()), "date": "2026-12-24",
             "reviewer": {"name": "Synthetic reviewer", "relation": relation}, "items": [{"part": p, "relation": x, "note": "synthetic"} for p, x in items], "context": [{"ref": "C1", "agrees": agrees, "note": "synthetic"}], "result": result, "basis": "synthetic", **over}
        p = f"reviews/{rid}.json"; self.rec["reviews"].append({"path": p, "sha256": self.put(p, r)}); self.put("record.json", self.rec); return self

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
    r = Rec(T).review("formalization-author", [("P1", "SAME")], "FAITHFUL"); O["CO01"] = pair(r) == ("ESTABLISHED", "UNREVIEWED") and st(r, "self_reviews") == 1
    O["CO02"] = pair(Rec(T).review("independent", [("P1", "SAME")], "FAITHFUL")) == ("ESTABLISHED", "FAITHFUL")
    O["CO03"] = pair(Rec(T).review("independent", [("P1", "DIFFERENT")], "UNFAITHFUL")) == ("ESTABLISHED", "UNFAITHFUL")
    O["CO04"] = pair(Rec(T).review("claim-author", [("P1", "FORMAL_WEAKER")], "FAITHFUL_IN_PART")) == ("ESTABLISHED", "FAITHFUL_IN_PART")
    O["CO05"] = pair(Rec(T).review("independent", [("P1", "SAME")], "UNFAITHFUL", agrees=False)) == ("ESTABLISHED", "UNFAITHFUL")
    O["CO06"] = st(Rec(T).review("independent", [("P1", "SAME")], "FAITHFUL").review("claim-author", [("P1", "DIFFERENT")], "UNFAITHFUL", rid="RV-Y")) == "DISPUTED"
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
    obs = lambda **kw: (lambda g: g if isinstance(g, str) else g["observations"]["E1"])(go(Rec(E).edit("evidence", first("items", lambda i: i["observation"].update({**full, **kw})))))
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
    kinds = [[k, w] for k in ("formalization-author", "claim-author", "independent") for w in ("FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL")]; sets = [list(x) for n in range(4) for x in itertools.combinations_with_replacement(kinds, n)]
    js = (ROOT / "prototype/derive.js").read_text() + f"\nconsole.log(JSON.stringify([{json.dumps(cases)}.map(([r,a])=>reviewWord(r,a)),{json.dumps(sets)}.map(s=>combinedWord(s.map(([relation,result])=>({{relation,result}}))))]))"
    a, b = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    O["PR07"] = a == [M.review_word([{"relation": x} for x in r], [{"agrees": g}]) for r, g in cases] and b == [M.combined([{"reviewer": {"relation": k}, "result": w} for k, w in s]) for s in sets]
    return O
MUTANTS = [("a self-review counts", 'COUNTED = ("claim-author", "independent")', 'COUNTED = ("claim-author", "independent", "formalization-author")', "CO01"),
 ("the better of two results wins", 'else "DISPUTED"', 'else "FAITHFUL"', "CO06"), ("a weaker formal statement passes", '{"FORMAL_WEAKER", "UNMAPPED"}', '{"UNMAPPED"}', "CO04"), ("a disagreeing convention is ignored", 'any(not c["agrees"] for c in context)', "False", "CO05"),
 ("the stored result is believed", 'if r["result"] != review_word(r["items"], r["context"])', "if False", "CO07"), ("missing parts are accepted", "if sorted(got) != sorted(s[\"parts\"])", "if False", "CO08"), ("an old review is kept", 'if r["statement_text_sha256"] != sha(s["text"].encode())', "if False", "CO09"),
 ("a correspondence word replaces the kernel's", "kernel, goal = row[", 'kernel, goal = "ESTABLISHED" if word_of(s, reviews) else row[', "CO13"), ("a simulator counts as a device", 'i["observation"]["instrument"] != "device"', "False", "EV03"), ("complete fields give OBSERVED", '"status": "RECORDED_NOT_ESTABLISHED", "missing": missing(i["observation"])', '"status": "RECORDED_NOT_ESTABLISHED" if missing(i["observation"]) else "OBSERVED", "missing": missing(i["observation"])', "EV05"),
 ("the obligation's statement is not compared", 'if spec[s["obligation"]].get("written") != s["text"] or', "if False and", "EV08"), ("digests are not checked", 'if sha(data) != ref["sha256"]', "if False", "PR01"), ("unlisted files are ignored", "if extra :=", "if False and (extra :=", "PR02"), ("a developer replay counts as independent", 'if r["relation"] == "independent"', "if True", "RQ02")]
if __name__ == "__main__":
    doc = json.loads((ROOT / "controls/controls.json").read_text()); got = controls(module(SRC)); out = []
    want = {c["id"] for c in doc["controls"] if c["runs_on"] == "prototype"}
    assert want == set(got), want ^ set(got)
    for c in doc["controls"]: out.append({"id": c["id"], "result": ("PASS" if got[c["id"]] else "FAIL") if c["id"] in got else "NOT_RUN"})
    mut = []
    for name, a, b, catch in MUTANTS:
        assert SRC.count(a) == 1, (name, SRC.count(a)); src = SRC.replace(a, b)
        if "(extra :=" in b: src = src.replace('- listed: raise Refused("UNEXPECTED_FILE"', '- listed): raise Refused("UNEXPECTED_FILE"')
        if "word_of" in b: src = src.replace("def missing(obs)", 'def word_of(s, rv): return combined([r for r in rv if r["statement"] == s["id"]]) == "FAITHFUL"\n\ndef missing(obs)')
        g = controls(module(src)); failed = [k for k, v in g.items() if not v]; mut.append({"reader": name, "must_fail": catch, "failed": failed, "caught": catch in failed})
    res = {"prototype": sum(o["result"] == "PASS" for o in out), "of": len(got), "failed": [o["id"] for o in out if o["result"] == "FAIL"], "not_run": sum(o["result"] == "NOT_RUN" for o in out), "wrong_readers_caught": sum(m["caught"] for m in mut), "wrong_readers": len(mut)}
    (ROOT / "controls/results.json").write_text(json.dumps({"summary": res, "controls": out, "wrong_readers": mut}, indent=1) + "\n"); print(json.dumps(res)); [print(m) for m in mut if not m["caught"]]; sys.exit(bool(res["failed"]) or not all(m["caught"] for m in mut))
