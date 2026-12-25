"""First pass of the RLT-OXI-003 impact assessment: read published rlt-rv records and list what G3, G7, I1 and I2 can concern.

    survey.py REPOSITORY OUT.json        reads Git objects only; writes one file; runs no kernel
Refs are pinned in the output. Skipped branches are named and count as UNASSESSED."""
import base64, gzip, hashlib, io, json, re, subprocess, sys, tarfile, zipfile
from collections import Counter
REPO, OUT = sys.argv[1:3]
SKIP = re.compile(r"origin/(HEAD$|rlt-rv-006|rlt-sdk-013|rlt-oxi-003-registrations)")
def git(*a): return subprocess.run(["git", "-C", REPO, *a], capture_output=True, check=True).stdout
sha256 = lambda b: hashlib.sha256(b).hexdigest()
canon = lambda d: json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
reports, requests, compares, cross, regs, unread, count = [], {}, [], [], {}, [], Counter()
matrices, preflight, stated, mention = [], {}, [], {}

def state(b):
    """An O2 preflight entry counts as identified when its build record names the digest that was measured."""
    rec = ((b or {}).get("identity") or {}).get("provenance_document") or {}
    return bool(b) and b.get("available") is True and not b.get("synthetic") and rec.get("executable_sha256") == b.get("executable_sha256") is not None

def visit(d, where):
    if isinstance(d, list):
        for x in d: visit(x, where)
    if not isinstance(d, dict): return
    f = d.get("format")
    if f == "rlt-rv/lean-backend-report/1": reports.append((where, d))
    elif f == "rlt-rv/lean-backend-request/1": requests.setdefault(sha256(canon(d)), []).append((where, d))
    elif f == "rlt-rv/cross-kernel-evidence/1": cross.append((where, d))
    elif isinstance(f, str) and f.startswith("rlt-ws/registration/"): regs.setdefault(where.rsplit("/", 1)[0], d)
    if isinstance(d.get("rows"), list) and isinstance(d.get("engines"), list) and isinstance(d.get("export"), dict): compares.append((where, d))
    if d.get("matrix") and isinstance(d.get("rows"), list): matrices.append((where, d))
    if where.endswith("preflight.json") and "backends" in d: preflight[where.rsplit("/", 1)[0]] = d
    for side in ("developer", "reviewer"):  # rows of a workspace replay
        if isinstance(d.get(side), dict) and d[side].get("test_obligation") == "SATISFIED" and d[side].get("native") in LEAN: stated.append((where, d.get("id") or d.get("obligation"), side, d[side]["native"]))
    t = d.get("test_obligation")  # rows of a workspace report or reconciliation
    if isinstance(t, dict) and t.get("status") == "SATISFIED" and d.get("workflow") == "RLT-OP-003" and d.get("native") in LEAN: stated.append((where, d.get("id"), d.get("executed_by"), d["native"]))
    for x in d.values(): visit(x, where)

LEAN = ("VERIFIED_PASS", "COMPARED")
WORDS = (b"VERIFIED_PASS", b"agree_pass", b"verdict-exit")
PACKED = (".zip", ".gz", ".b64", ".tgz", ".whl")

def classify_g7(assessment, request, registered):
    """The registered classes for one version 1 report. request: export digest of its original request, or None; registered: digests, or None."""
    if assessment is None: return "UNASSESSED: unreadable"
    if assessment != "VERIFIED_PASS": return "CONFIRMED_UNAFFECTED: states no pass"
    if request is None: return "CONFIRMED_AFFECTED: no original request in the record"
    if registered is None: return "UNASSESSED: request present, registered export not identified"
    return "CONFIRMED_UNAFFECTED: bound by its original request" if request in registered else "CONFIRMED_AFFECTED: request names another export"

def classify_g3(states, passes):
    """states: engine -> identified, unidentified or not stated"""
    if not passes: return "CONFIRMED_UNAFFECTED: states no pass"
    return "CONFIRMED_AFFECTED" if any(v != "identified" for v in states.values()) else "CONFIRMED_UNAFFECTED: identified in the record"

if [REPO, OUT] == ["--self-test", "-"]:
    got = [classify_g7("VERIFIED_PASS", None, {"a"}), classify_g7("VERIFIED_PASS", "a", {"a"}), classify_g7("VERIFIED_PASS", "b", {"a"}),
           classify_g7("PROOF_REJECTED", None, None), classify_g3({"oxilean": "identified", "nanoda": "unidentified"}, True), classify_g7(None, None, None)]
    want = ["CONFIRMED_AFFECTED", "CONFIRMED_UNAFFECTED", "CONFIRMED_AFFECTED", "CONFIRMED_UNAFFECTED", "CONFIRMED_AFFECTED", "UNASSESSED"]
    bad = [f"HA0{i + 1}" for i, (g, w) in enumerate(zip(got, want)) if not g.startswith(w)]
    print("HA01-HA06:", bad or "as registered"); sys.exit(bool(bad))

def data(raw, where, depth=0):
    low = where.lower()
    if not low.endswith(PACKED):
        for k in WORDS:
            if k in raw: mention.setdefault(where, set()).add(k.decode())
    try:
        if low.endswith(".whl"): count["wheels, code only"] += 1; return
        if low.endswith(".b64"): return data(base64.b64decode(raw), where[:-4], depth + 1)
        if low.endswith((".tar.gz", ".tgz")):
            with tarfile.open(fileobj=io.BytesIO(raw)) as t:
                for m in t.getmembers():
                    if m.isfile(): data(t.extractfile(m).read(), f"{where}!/{m.name}", depth + 1)
            count["archives opened"] += 1; return
        if low.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for n in z.namelist():
                    if not n.endswith("/"): data(z.read(n), f"{where}!/{n}", depth + 1)
            count["archives opened"] += 1; return
        if low.endswith(".gz"): return data(gzip.decompress(raw), where[:-3], depth + 1)
        if low.endswith((".json", ".jsonl", ".ndjson")) or raw[:1] == b"{":
            count["JSON files read"] += 1
            try: visit(json.loads(raw), where)
            except ValueError:
                for l in raw.splitlines():
                    if b"rlt-rv/" in l or b"evidence_scope" in l:
                        try: visit(json.loads(l), where)
                        except ValueError: pass
            return
        count["other files, not JSON"] += 1
    except Exception as e:
        unread.append({"path": where, "why": f"{type(e).__name__}: {e}"[:120]})

refs = [l.split() for l in git("for-each-ref", "--format=%(refname:short) %(objectname)", "refs/remotes/origin").decode().splitlines()]
use = [r for r in refs if not SKIP.search(r[0]) and r[0] != "origin"]
blobs = {}
for name, _ in use:
    for l in git("ls-tree", "-r", "-z", name).decode().split("\0"):
        if l:
            meta, path = l.split("\t", 1); mode, kind, sha = meta.split()
            if kind == "blob": blobs.setdefault(sha, path)
parts = {}
p = subprocess.Popen(["git", "-C", REPO, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
for sha, path in sorted(blobs.items(), key=lambda x: x[1]):
    p.stdin.write(sha.encode() + b"\n"); p.stdin.flush(); n = int(p.stdout.readline().split()[2]); raw = p.stdout.read(n); p.stdout.read(1)
    m = re.match(r"(.*)\.part-(\d+)\.b64$", path)
    if m: parts.setdefault(m[1], []).append((int(m[2]), raw))
    else: data(raw, path)
for k, v in parts.items(): data(base64.b64decode(b"".join(x for _, x in sorted(v))), k + ".tar.gz")

box = lambda w: w.rsplit("!/", 1)[0] if "!/" in w else "/".join(w.split("/")[:3])
own = re.compile(r"(^|/)(tests?|examples|sdk/src|src)/")
rows = []
for w, d in reports:
    ok, r = d.get("assessment") == "VERIFIED_PASS", [x for x in requests.get(d.get("request_sha256"), []) if box(x[0]) == box(w)]
    rec = {"where": w, "assessment": d.get("assessment"), "id": d.get("id"), "report_sha256": d.get("report_sha256"),
           "request_in_same_record": bool(r), "request_export_sha256": r[0][1]["export"]["sha256"] if r else None}
    reg = next((regs[k] for k in regs if w.startswith(k + "/") or box(k) == box(w) and "!/" in w), None)
    known = {a["sha256"] for a in reg["artifacts"]} if reg else None
    rec["registered_export"] = None if known is None or not r else rec["request_export_sha256"] in known
    rec["G7"] = classify_g7(d.get("assessment"), rec["request_export_sha256"], known)
    rows.append(rec)
g3 = []
for w, d in compares:
    e = [x for x in d["engines"] if isinstance(x, dict) and str(x.get("engine", "")).startswith(("nanoda", "oxilean")) and x.get("status") != "not_run"]
    st = {x["engine"]: "identified" if (x.get("identity") or {}).get("variant") in ("pinned", "patched-candidate") else "unidentified" for x in e}
    g3.append({"where": w, "engines": st, "G3": classify_g3(st, any(r["cells"].get(x["engine"], {}).get("outcome") == "PASS" for r in d["rows"] for x in e))})
for w, d in matrices:
    pre = preflight.get(w.rsplit("/", 1)[0], {}).get("backends") or {}
    st = {x["engine"]: "identified" if state(pre.get(x["engine"])) else "not stated" for x in d["engines"]}
    synthetic = "synthetic" in w
    g3.append({"where": w, "engines": st, "fixture": synthetic, "G3": "CONFIRMED_UNAFFECTED: synthetic engines, a control" if synthetic else classify_g3(st, True)})
known_paths = {x["where"] for x in rows + g3} | {w for w, _ in cross} | {x[0] for x in stated}
code = re.compile(r"^(src|sdk/(src|tests|scripts)|studio|spec|tests|scripts|backends|formal|examples)/|^[^/]*$|\.(md|py|sh|lean|css|js|html)$|/(controls|roster|matrix|criteria)[^/]*\.json$|/(policies|specification|checks|registered)/")
others = sorted(w for w in mention if w not in known_paths and not code.search(w))
i2 = [{"where": w, "id": d["id"], "scope": d["scope"], "status": d["status"], "exit": d["exit"], "dependencies": d["dependencies"]["assessment"],
       "I2": "CONFIRMED_AFFECTED" if d["scope"] == "kernel" and d["status"] == "ACCEPTED" else "CONFIRMED_UNAFFECTED"} for w, d in cross]
doc = {"format": "rlt-oxi-003/impact-survey/1", "refs": {a: b for a, b in use}, "skipped_branches": sorted(a for a, _ in refs if [a, _] not in use and a not in ("origin", "origin/HEAD")),
       "distinct_files": len(blobs), "read": dict(count), "unreadable": unread, "reports": rows, "comparisons": g3, "cross_kernel_evidence": i2, "requests_found": sum(map(len, requests.values())),
       "workspace_successes_without_their_report": [{"where": a, "obligation": b, "by": c, "native": n, "class": "UNASSESSED"} for a, b, c, n in stated],
       "other_records_that_mention_a_success": [{"where": w, "words": sorted(mention[w]), "class": "UNASSESSED"} for w in others]}
open(OUT, "w").write(json.dumps(doc, indent=1, sort_keys=True) + "\n")
print(len(blobs), dict(count), "unreadable", len(unread), "skipped branches", len(doc["skipped_branches"]))
print("G7", dict(Counter(r["G7"] for r in rows))); print("G3", dict(Counter(x["G3"] for x in g3))); print("I2", dict(Counter(x["I2"] for x in i2)))
print("unassessed: workspace successes", len(stated), "in", len({x[0] for x in stated}), "files; other records", len(others))
