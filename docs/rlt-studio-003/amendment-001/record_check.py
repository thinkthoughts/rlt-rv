#!/usr/bin/env python3
"""Reference reader with semantics amendment 001. PROTOTYPE: imported by no RLT package, runs no checker.

    python3 record_check.py RECORD_DIR [EVIDENCE_ID=FILE ...]   prints the lanes, exit 0; exit 2 with a stable code when refused
"""
import hashlib, json, re, sys, zipfile
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parent.parent
MAX = 16 << 20
AUTHORS = ("claim-author", "formalization-author")
# (kernel verdict, correspondence) -> the only sentence shown for the pair. A pair outside the table is refused.
KERNEL = ("ESTABLISHED", "ESTABLISHED_UNDER_ASSUMPTIONS", "NOT_ESTABLISHED", "NOT_RUN_HERE")
READING = ("FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL", "DISPUTED", "UNREVIEWED")
FIRST = {"ESTABLISHED": "The kernel proved the formal statement.", "ESTABLISHED_UNDER_ASSUMPTIONS": "The kernel proved the formal statement under its listed assumptions.",
         "NOT_ESTABLISHED": "The kernel did not prove the formal statement.", "NOT_RUN_HERE": "No kernel result is held in this record's own workspace."}
SECOND = {"FAITHFUL": "Independent review reads the formal statement as the written claim.", "FAITHFUL_IN_PART": "Independent review finds that it differs from the written claim in recorded ways, and contradicts no part of it.",
          "UNFAITHFUL": "Independent review finds that it says something else than the written claim.", "DISPUTED": "Reviewers disagree about whether it says what the claim says.",
          "UNREVIEWED": "No independent reviewer has compared it with the written claim."}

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
    p = Path(__file__).resolve().parent / "correspondence-3-draft.schema.json" if kind == "correspondence" else ROOT / "schemas" / f"{kind}-2-draft.schema.json"; s = json.loads(p.read_text())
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

ORDER = ("FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL")   # most to least favourable

LESS = {"conclusion": "WEAKER", "assumptions": "ADDED", "scope": "NARROWER"}
MORE = {"conclusion": "STRONGER", "assumptions": "FEWER", "scope": "WIDER"}

def relation(c):
    """The relation that follows from the three comparisons."""
    if c is None: return "UNMAPPED"
    less, more = any(c[k] == v for k, v in LESS.items()), any(c[k] == v for k, v in MORE.items())
    if any(c[k] not in ("SAME", LESS[k], MORE[k]) for k in LESS): return "DIFFERENT"
    return "MIXED" if less and more else "FORMAL_WEAKER" if less else "FORMAL_STRONGER" if more else "SAME"

def review_word(items, context):
    """The result that follows from one review's answers. A stored result is compared with it."""
    rel = [i["relation"] for i in items]
    if "DIFFERENT" in rel or any(not c["agrees"] for c in context) or set(rel) == {"UNMAPPED"}: return "UNFAITHFUL"
    return "FAITHFUL_IN_PART" if {"FORMAL_WEAKER", "UNMAPPED"} & set(rel) or {"FORMAL_STRONGER", "MIXED"} & set(rel) else "FAITHFUL"

def combined(active):
    """The verdict for one statement. It has no kernel word among its inputs."""
    independent = {r["result"] for r in active if r["independence"]["independent"] is True}
    if not independent: return "UNREVIEWED"
    if len(independent) > 1: return "DISPUTED"
    word = independent.pop()
    objects = any(r["reviewer"]["role"] in AUTHORS and ORDER.index(r["result"]) > ORDER.index(word) and r.get("discrepancies") for r in active)
    return "DISPUTED" if objects else word

def compare(artifact, path):
    """Content-addressed comparison: size and SHA-256. The file's name is never consulted."""
    h, n = hashlib.sha256(), 0
    with open(path, "rb") as f:
        while b := f.read(1 << 20): h.update(b); n += len(b)
    if n != artifact["bytes"] or h.hexdigest() != artifact["sha256"]: raise Refused("REFERENCE_MISMATCH", f"{n} bytes offered")
    return "MATCH"

def sentence(kernel, reading):
    if kernel not in KERNEL or reading not in READING: raise Refused("UNKNOWN_WORD", f"{kernel}, {reading}")
    return f"{FIRST[kernel]} {SECOND[reading]}"

def missing(obs): return [k for k in ("device", "date", "raw_data_sha256", "analysis", "uncertainty") if obs[k] is None]

def check(base, offered=None):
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
    references = {}
    for i in ev["items"]:
        if not set(i["parts"]) <= parts or (i["statement"] and i["statement"] not in st): raise Refused("UNKNOWN_REFERENCE", i["id"])
        if (i["lane"] == "proof") != (i["strength"] is not None): raise Refused("LANE", f"{i['id']}: strength belongs to the proof lane, and is needed there")
        if (i["lane"] == "observation") != (i["observation"] is not None): raise Refused("LANE", f"{i['id']}: observation details belong to the observation lane, and are needed there")
        if i["observation"] and (i["observation"]["instrument"] != "device" or claim["nature"] != "research"): raise Refused("NOT_AN_OBSERVATION", f"{i['id']}: {i['observation']['instrument']} data in a {claim['nature']} record")
        if i["possession"] != "REPORTED" and i["artifact"] is None: raise Refused("NOTHING_HELD", f"{i['id']}: {i['possession']} needs an artifact digest")
        x = i["artifact"]
        if x and x["storage"] == "by-reference" and x["bytes"] is None: raise Refused("REFERENCE_INCOMPLETE", f"{i['id']}: a reference needs the exact size")
        if x and x["storage"] == "embedded" and not rec["package"]: raise Refused("UNKNOWN_REFERENCE", f"{i['id']}: embedded without a package")
        if x and x["storage"] == "by-reference": references[i["id"]] = compare(x, offered[i["id"]]) if i["id"] in (offered or {}) else "NOT_FETCHED"
    for r in req["items"]:
        if r["state"] != "OPEN" and not r["basis"]: raise Refused("NO_BASIS", f"{r['id']}: {r['state']} needs a basis")
        if not set(r["blocks"]) <= set(st): raise Refused("UNKNOWN_REFERENCE", f"{r['id']}: blocks")
    accepted = any(x["decision"] == "ACCEPTED" for x in rec["acceptance"])
    if (rec["standing"]["word"] == "ACCEPTED") != accepted: raise Refused("STANDING", f"{rec['standing']['word']} against the recorded decisions")
    gaps = {k: [r["id"] for r in req["items"] if r["state"] == "OPEN" and k in r["blocks"]] for k in st}
    reviews = [load(base, r, "correspondence") for r in rec["reviews"]]; unique(reviews, "reviews")
    for r in reviews:
        if r["claim_sha256"] != csha: raise Refused("OTHER_CLAIM", f"review {r['id']}")
        s = st.get(r["statement"])
        if s is None: raise Refused("UNKNOWN_REFERENCE", f"review {r['id']}")
        if r["source_version"] != claim["source"]["version"]: raise Refused("OTHER_SOURCE", f"review {r['id']}")
        if (r["reviewer"]["role"] in AUTHORS) and r["independence"]["independent"] is not False: raise Refused("INDEPENDENCE_CONFLICT", f"review {r['id']}: an author reviews their own work")
        if r["statement_version"] != s["version"] or r["statement_text_sha256"] != sha(s["text"].encode()): raise Refused("OTHER_STATEMENT", f"review {r['id']}")
        got = [i["part"] for i in r["items"]]
        if sorted(got) != sorted(s["parts"]): raise Refused("INCOMPLETE_REVIEW", f"review {r['id']}: every part of the statement, once")
        if sorted(r["scope"]["parts"]) != sorted(got): raise Refused("SCOPE_MISMATCH", f"review {r['id']}")
        if not set(r["evidence_refs"]) <= {i["id"] for i in ev["items"]}: raise Refused("UNKNOWN_REFERENCE", f"review {r['id']}: evidence")
        if not {c["ref"] for c in r["context"]} <= ctx: raise Refused("UNKNOWN_REFERENCE", f"review {r['id']}: context")
        adverse = {i["part"] for i in r["items"] if i["relation"] != "SAME"} | {c["ref"] for c in r["context"] if not c["agrees"]}
        for i in r["items"]:
            if i["relation"] != relation(i["comparison"]): raise Refused("RELATION_NOT_DERIVED", f"review {r['id']}: {i['part']}")
            if i["entailment"]["state"] != "NOT_SHOWN" and i["relation"] not in ("SAME", "FORMAL_STRONGER"): raise Refused("ENTAILMENT_CONFLICT", f"review {r['id']}: {i['part']}")
        for d in r["discrepancies"]:
            if d["ref"] not in adverse: raise Refused("DISCREPANCY_MISMATCH", f"review {r['id']}: {d['ref']}")
            if " ".join(d["claim_says"].casefold().split()) == " ".join(d["statement_says"].casefold().split()): raise Refused("DISCREPANCY_EMPTY", f"review {r['id']}: {d['ref']}")
        if r["result"] != review_word(r["items"], r["context"]): raise Refused("RESULT_NOT_DERIVED", f"review {r['id']}")
        if r["result"] == "FAITHFUL" and gaps[r["statement"]]: raise Refused("OPEN_GAP", f"review {r['id']}: {', '.join(gaps[r['statement']])}")
    by_digest = {x["sha256"]: r for x, r in zip(rec["reviews"], reviews)}
    for r in reviews:
        old = by_digest.get(r["supersedes"]) if r["supersedes"] else None
        if r["supersedes"] and (old is None or old["reviewer"]["id"] != r["reviewer"]["id"] or old["statement"] != r["statement"]): raise Refused("SUPERSEDES", f"review {r['id']}")
    replaced = {r["supersedes"] for r in reviews}; active = [r for d, r in by_digest.items() if d not in replaced]
    rows = {}
    if rec["package"]:
        load(base, rec["package"], None)
        with zipfile.ZipFile(base / rec["package"]["path"]) as z:   # the SDK's own `inspect` verifies the package; this only reads it
            if sha(z.read(rec["package"]["claim_path"])) != csha: raise Refused("OTHER_CLAIM", "the package holds another claim text")
            if sha(z.read("workspace/freeze/manifest.json")) != rec["package"]["freeze_manifest_sha256"]: raise Refused("DIGEST_MISMATCH", "freeze manifest")
            reg = parse(z.read("workspace/specification/registration.json")); spec = {o["id"]: o["spec"] for o in reg["obligations"]}
            for i in ev["items"]:
                x = i["artifact"]
                if x and x["storage"] == "embedded" and (x["locator"] not in z.namelist() or sha(z.read(x["locator"])) != x["sha256"]): raise Refused("DIGEST_MISMATCH", f"{i['id']}: embedded artifact")
            last = max(n for n in z.namelist() if re.fullmatch(r"workspace/results/reconciliation-\d+\.json", n)); rows = {o["id"]: o for o in parse(z.read(last))["obligations"]}
    out = []
    for s in claim["statements"]:
        kernel, goal = "NOT_RUN_HERE", None
        if s["obligation"]:
            row = rows.get(s["obligation"])
            if row is None: raise Refused("UNKNOWN_REFERENCE", f"{s['id']}: obligation {s['obligation']}")
            if spec[s["obligation"]].get("written") != s["text"] or not s["identity"] or row["stable"].get("statement_sha256") != s["identity"]["value"]: raise Refused("OTHER_STATEMENT", f"{s['id']}: the obligation is about another statement")
            kernel, goal = row["stable"].get("mathematical") or "NOT_ESTABLISHED", row["stable"].get("proved")
        mine = [r for r in reviews if r["statement"] == s["id"]]; now = [r for r in active if r["statement"] == s["id"]]; word = combined(now)
        out.append({"statement": s["id"], "kernel": kernel, "goal": goal, "correspondence": word, "sentence": sentence(kernel, word),
                    "open_gaps": gaps[s["id"]], "author_concern": any(r["reviewer"]["role"] in AUTHORS and r["result"] != "FAITHFUL" for r in now),
                    "reviews": [{"id": r["id"], "role": r["reviewer"]["role"], "independent": r["independence"]["independent"], "result": r["result"], "active": r in now, "rationale": r["rationale"], "discrepancies": r["discrepancies"],
                                 "objection": None if r["reviewer"]["role"] not in AUTHORS or r["result"] == "FAITHFUL" else "MATERIAL_DISCREPANCY_STATED" if r["discrepancies"] else "UNSUPPORTED"} for r in mine], "imported": [{"id": i["id"], "native": i["native"]["status"], "possession": i["possession"]} for i in ev["items"] if i["statement"] == s["id"]]})
    return {"id": rec["id"], "nature": claim["nature"], "standing": rec["standing"], "references": references, "statements": out,
            "lanes": {l: [i["id"] for i in ev["items"] if i["lane"] == l] or "NONE_RECORDED" for l in ("proof", "execution", "observation")},
            "observations": {i["id"]: {"status": "RECORDED_NOT_ESTABLISHED", "verification": "NOT_INDEPENDENTLY_VERIFIED", "measured_by": i["observation"]["measured_by"], "missing": missing(i["observation"])} for i in ev["items"] if i["lane"] == "observation"},
            "independent_replay": [{"result": r["result"], "possession": r["possession"]} for r in rec["replays"] if r["relation"] == "independent"] or "NONE_RECORDED",
            "open": [r["id"] for r in req["items"] if r["state"] == "OPEN"], "acceptance": [x["decision"] for x in rec["acceptance"]] or "NONE_RECORDED",
            "execution_correspondence": "NOT_AVAILABLE: waits for RLT-RV-006C"}

if __name__ == "__main__":
    try: print(json.dumps(check(sys.argv[1], dict(x.split("=", 1) for x in sys.argv[2:])), indent=1, ensure_ascii=False))
    except Refused as e: print(e, file=sys.stderr); sys.exit(2)
