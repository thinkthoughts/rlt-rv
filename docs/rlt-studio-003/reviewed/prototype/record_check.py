#!/usr/bin/env python3
"""Reference reader for a draft research record. PROTOTYPE: imported by no RLT package, runs no checker.

    python3 record_check.py RECORD_DIR            prints the lanes, exit 0; exit 2 with a stable code when refused
"""
import hashlib, json, re, sys, zipfile
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parent.parent
MAX = 16 << 20
COUNTED = ("claim-author", "independent")
# (kernel verdict, correspondence) -> the only sentence shown for the pair. A pair outside the table is refused.
KERNEL = ("ESTABLISHED", "ESTABLISHED_UNDER_ASSUMPTIONS", "NOT_ESTABLISHED", "NOT_RUN_HERE")
READING = ("FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL", "DISPUTED", "UNREVIEWED")
FIRST = {"ESTABLISHED": "The kernel proved the formal statement.", "ESTABLISHED_UNDER_ASSUMPTIONS": "The kernel proved the formal statement under its listed assumptions.",
         "NOT_ESTABLISHED": "The kernel did not prove the formal statement.", "NOT_RUN_HERE": "No kernel result is held in this record's own workspace."}
SECOND = {"FAITHFUL": "A counted reviewer reads the formal statement as the written claim.", "FAITHFUL_IN_PART": "A counted reviewer finds that it covers part of the written claim.",
          "UNFAITHFUL": "A counted reviewer finds that it says something else than the written claim.", "DISPUTED": "Counted reviewers disagree about whether it says what the claim says.",
          "UNREVIEWED": "No counted reviewer has compared it with the written claim."}

class Refused(Exception):
    def __init__(self, code, message): super().__init__(f"{code}: {message}"); self.code = code

def sha(b): return hashlib.sha256(b).hexdigest()

def parse(data):
    def pairs(p):
        if len({k for k, _ in p}) != len(p): raise Refused("DUPLICATE_KEY", "a key occurs twice")
        return dict(p)
    def bad(x): raise Refused("NOT_JSON", f"{x} is no number")
    try: return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=bad)
    except (ValueError, RecursionError) as e: raise Refused("NOT_JSON", str(e)[:80])

def valid(doc, kind):
    s = json.loads((ROOT / "schemas" / f"{kind}-1.schema.json").read_text())
    err = next(iter(jsonschema.Draft202012Validator(s).iter_errors(doc)), None)
    if err: raise Refused("SCHEMA", f"{kind}: {'/'.join(map(str, err.absolute_path)) or 'document'}: {err.message[:120]}")
    return doc

def load(base, ref, kind):
    p = base / ref["path"]
    if any(x.is_symlink() for x in (p, *p.parents) if base in x.parents or x == p): raise Refused("LINK", ref["path"])
    if not p.is_file(): raise Refused("MISSING_FILE", ref["path"])
    data = p.read_bytes()
    if len(data) > MAX: raise Refused("TOO_LARGE", ref["path"])
    if sha(data) != ref["sha256"]: raise Refused("DIGEST_MISMATCH", ref["path"])
    return valid(parse(data), kind) if kind else data

def unique(rows, what):
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids): raise Refused("DUPLICATE_ID", what)
    return set(ids)

def review_word(items, context):
    """The word that follows from the items. Used to check the stored word, never replaced by it."""
    rel = [i["relation"] for i in items]
    if "DIFFERENT" in rel or any(not c["agrees"] for c in context) or set(rel) == {"UNMAPPED"}: return "UNFAITHFUL"
    return "FAITHFUL_IN_PART" if {"FORMAL_WEAKER", "UNMAPPED"} & set(rel) else "FAITHFUL"

def combined(reviews):
    words = {r["result"] for r in reviews if r["reviewer"]["relation"] in COUNTED}
    return "UNREVIEWED" if not words else words.pop() if len(words) == 1 else "DISPUTED"

def sentence(kernel, reading):
    if kernel not in KERNEL or reading not in READING: raise Refused("UNKNOWN_WORD", f"{kernel}, {reading}")
    return f"{FIRST[kernel]} {SECOND[reading]}"

def missing(obs): return [k for k in ("device", "date", "raw_data_sha256", "analysis", "uncertainty") if obs[k] is None]

def check(base):
    base = Path(base).resolve(); rf = base / "record.json"
    if not rf.is_file(): raise Refused("MISSING_FILE", "record.json")
    rec = valid(parse(rf.read_bytes()), "research-record")
    refs = [rec["claim"], rec["evidence"], rec["requirements"], *rec["reviews"], *([rec["package"]] if rec["package"] else [])]
    listed = {"record.json", *(r["path"] for r in refs)}
    if extra := {str(p.relative_to(base)) for p in base.rglob("*") if not p.is_dir()} - listed: raise Refused("UNEXPECTED_FILE", sorted(extra)[0])
    claim, ev, req = load(base, rec["claim"], "claim"), load(base, rec["evidence"], "evidence"), load(base, rec["requirements"], "requirements")
    csha = rec["claim"]["sha256"]
    parts = unique(claim["parts"], "parts"); ctx = unique(claim["conventions"] + claim["definitions"] + claim["assumptions"], "context")
    assumed = {x["id"] for x in claim["assumptions"]}; unique(claim["statements"], "statements"); unique(ev["items"], "evidence"); unique(req["items"], "requirements")
    st = {s["id"]: s for s in claim["statements"]}
    for s in claim["statements"]:
        if not set(s["parts"]) <= parts or not set(s["assumptions"]) <= assumed: raise Refused("UNKNOWN_REFERENCE", s["id"])
        if s["obligation"] and not rec["package"]: raise Refused("UNKNOWN_REFERENCE", f"{s['id']}: an obligation without a package")
    if ev["claim_sha256"] != csha or req["claim_sha256"] != csha: raise Refused("OTHER_CLAIM", "evidence or requirements belong to another claim text")
    for i in ev["items"]:
        if not set(i["parts"]) <= parts or (i["statement"] and i["statement"] not in st): raise Refused("UNKNOWN_REFERENCE", i["id"])
        if (i["lane"] == "proof") != (i["strength"] is not None): raise Refused("LANE", f"{i['id']}: strength belongs to the proof lane, and is needed there")
        if (i["lane"] == "observation") != (i["observation"] is not None): raise Refused("LANE", f"{i['id']}: observation details belong to the observation lane, and are needed there")
        if i["observation"] and i["observation"]["instrument"] != "device": raise Refused("NOT_AN_OBSERVATION", f"{i['id']}: a {i['observation']['instrument']} is an execution")
        if i["possession"] != "REPORTED" and i["artifact"] is None: raise Refused("NOTHING_HELD", f"{i['id']}: {i['possession']} needs an artifact digest")
    for r in req["items"]:
        if r["state"] != "OPEN" and not r["basis"]: raise Refused("NO_BASIS", f"{r['id']}: {r['state']} needs a basis")
    reviews = [load(base, r, "correspondence") for r in rec["reviews"]]; unique(reviews, "reviews")
    for r in reviews:
        if r["claim_sha256"] != csha: raise Refused("OTHER_CLAIM", f"review {r['id']}")
        s = st.get(r["statement"])
        if s is None: raise Refused("UNKNOWN_REFERENCE", f"review {r['id']}")
        if r["statement_text_sha256"] != sha(s["text"].encode()): raise Refused("OTHER_STATEMENT", f"review {r['id']}")
        got = [i["part"] for i in r["items"]]
        if sorted(got) != sorted(s["parts"]): raise Refused("INCOMPLETE_REVIEW", f"review {r['id']}: every part of the statement, once")
        if not {c["ref"] for c in r["context"]} <= ctx: raise Refused("UNKNOWN_REFERENCE", f"review {r['id']}: context")
        if r["result"] != review_word(r["items"], r["context"]): raise Refused("RESULT_NOT_DERIVED", f"review {r['id']}")
    rows = {}
    if rec["package"]:
        load(base, rec["package"], None)
        with zipfile.ZipFile(base / rec["package"]["path"]) as z:   # the SDK's own `inspect` verifies the package; this only reads it
            if sha(z.read(rec["package"]["claim_path"])) != csha: raise Refused("OTHER_CLAIM", "the package holds another claim text")
            if sha(z.read("workspace/freeze/manifest.json")) != rec["package"]["freeze_manifest_sha256"]: raise Refused("DIGEST_MISMATCH", "freeze manifest")
            reg = parse(z.read("workspace/specification/registration.json")); spec = {o["id"]: o["spec"] for o in reg["obligations"]}
            last = max(n for n in z.namelist() if re.fullmatch(r"workspace/results/reconciliation-\d+\.json", n)); rows = {o["id"]: o for o in parse(z.read(last))["obligations"]}
    out = []
    for s in claim["statements"]:
        kernel, goal = "NOT_RUN_HERE", None
        if s["obligation"]:
            row = rows.get(s["obligation"])
            if row is None: raise Refused("UNKNOWN_REFERENCE", f"{s['id']}: obligation {s['obligation']}")
            if spec[s["obligation"]].get("written") != s["text"] or not s["identity"] or row["stable"].get("statement_sha256") != s["identity"]["value"]: raise Refused("OTHER_STATEMENT", f"{s['id']}: the obligation is about another statement")
            kernel, goal = row["stable"].get("mathematical") or "NOT_ESTABLISHED", row["stable"].get("proved")
        mine = [r for r in reviews if r["statement"] == s["id"]]; word = combined(mine)
        out.append({"statement": s["id"], "kernel": kernel, "goal": goal, "correspondence": word, "sentence": sentence(kernel, word),
                    "self_reviews": sum(r["reviewer"]["relation"] not in COUNTED for r in mine), "imported": [{"id": i["id"], "native": i["native"]["status"], "possession": i["possession"]} for i in ev["items"] if i["statement"] == s["id"]]})
    return {"id": rec["id"], "statements": out,
            "lanes": {l: [i["id"] for i in ev["items"] if i["lane"] == l] or "NONE_RECORDED" for l in ("proof", "execution", "observation")},
            "observations": {i["id"]: {"status": "RECORDED_NOT_ESTABLISHED", "missing": missing(i["observation"])} for i in ev["items"] if i["lane"] == "observation"},
            "independent_replay": [{"result": r["result"], "possession": r["possession"]} for r in rec["replays"] if r["relation"] == "independent"] or "NONE_RECORDED",
            "open": [r["id"] for r in req["items"] if r["state"] == "OPEN"], "acceptance": [x["decision"] for x in rec["acceptance"]] or "NONE_RECORDED",
            "execution_correspondence": "NOT_AVAILABLE: waits for RLT-RV-006C"}

if __name__ == "__main__":
    try: print(json.dumps(check(sys.argv[1]), indent=1, ensure_ascii=False))
    except Refused as e: print(e, file=sys.stderr); sys.exit(2)
