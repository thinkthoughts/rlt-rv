"""Read-only assessment of SDK-002 packages under impact amendment 001. Runs no kernel: stored raw output is read through the accepted adapters.

    assess.py CHECKOUT_5b8a95e OUT.json NAME=PACKAGE_DIR ..."""
import copy, hashlib, json, os, re, shutil, sys, tempfile
from pathlib import Path
from unittest import mock
W, OUT = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path[:0] = [str(W / "src"), str(W / "sdk/src")]; sys.dont_write_bytecode = True
from rlt_rv.backends import engines, lean_export, oxilean
from rlt_sdk.workspace import Workspace
sha = lambda b: hashlib.sha256(b).hexdigest()
load = lambda p: json.loads(p.read_bytes())

def proc(d, raw, stem):
    r = d["resources"]
    return {"started": True, "exit_code": r["exit_code"], "timed_out": r["timed_out"], "wall_s": r["wall_s"], "max_rss_kib_children": r["max_rss_kib_children"],
            "stdout": (raw / f"{stem}.stdout").read_bytes(), "stderr": (raw / f"{stem}.stderr").read_bytes()}

def integrity(ws):
    """The workspace's own manifest, and the accepted SDK's check of its history, on a copy."""
    m = ws / "freeze/manifest.json"
    listed = {f["path"]: f["sha256"] for f in load(m)["files"]}
    bad = [p for p, s in listed.items() if not (ws / p).is_file() or sha((ws / p).read_bytes()) != s]
    ok = (ws / "freeze/manifest.sha256").read_text().split()[0] == sha(m.read_bytes())
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(ws, Path(t) / "w")
        try: w = Workspace(Path(t) / "w"); w.verify(); comp = w.compute(); hist = "VERIFIED"
        except Exception as e: comp, hist = None, f"{type(e).__name__}: {e}"[:200]
    return listed, {"freeze_manifest_sha256": sha(m.read_bytes()), "files_listed": len(listed), "files_bad": bad, "manifest_digest_holds": ok, "history": hist}, comp

def rebuilt_request(o, arts, x, doc, pkg):
    """A request rebuilt from recorded facts. Corroboration only: it was not stored by the run."""
    ident, inp = doc["requirements"]["backend_identity"], json.loads((x / "raw/oxilean.stdout").read_bytes())
    stage = inp["input"]["path"].split("/inputs/")[0]
    at = lambda a: f"{stage}/{arts[a]['path']}"
    exe = "/home/runner/work/_temp/oxi-build/oxilean-verify"
    s = o["spec"]
    q = {"format": "rlt-rv/lean-backend-request/1", "backend": {"executable": exe, "sha256": ident["executable_sha256"], "version": "0.1.7",
         "lean4export_commit": inp["pins"]["lean4export_commit"], "provenance": str(Path(exe).with_name("build-provenance.json")), "source": ident["source"]},
         "export": {"path": at(s["export"]), "sha256": arts[s["export"]]["sha256"]}, "targets": [{"name": t} for t in s["targets"]], "permitted_axioms": s["permitted_axioms"],
         "limits": {"wall_timeout_s": doc["resources"]["limits"]["wall_timeout_s"]}}
    if "challenge" in s: q["challenge"] = {"path": at(s["challenge"]), "sha256": arts[s["challenge"]]["sha256"]}
    return q

def verify_row(ws, o, arts, x, e, listed, rel):
    doc, raw = load(x / "native.json")["document"], x / "raw"
    native = json.loads((raw / "oxilean.stdout").read_bytes())
    s, L, notes = o["spec"], {}, []
    L["L1 request"] = "ABSENT: the package holds no request; only its digest is recorded"
    bound = [i["sha256"] for i in e["bindings"]["inputs"]]
    want = [arts[s[k]]["sha256"] for k in ("export", "challenge") if k in s]
    L["L2 export"] = "HOLDS" if native["input"]["sha256"] == want[0] and bound == want and native["compare"]["challenge_sha256"] == want[1] else "BROKEN"
    L["L3 execution"] = "HOLDS" if doc["invocation"]["argv"] and doc["requirements"]["backend_identity"].get("executable_sha256") and doc["resources"]["exit_code"] is not None else "BROKEN"
    q = rebuilt_request(o, arts, x, doc, ws)
    match = sha(oxilean.canonical(q)) == doc["request_sha256"]
    # L4: derive the report again from the stored raw output, on the stored inputs, with the recorded identity result
    q2 = copy.deepcopy(q)
    for k in ("export", "challenge"): q2[k]["path"] = str(ws / arts[s[k]]["path"])
    with mock.patch.object(oxilean, "run_backend", lambda *a, **k: proc(doc, raw, "oxilean")), mock.patch.object(oxilean, "check_identity", lambda b: doc["requirements"]["backend_identity"]):
        again = oxilean.verify(q2)
    drop = ("request_sha256", "report_sha256", "resources", "invocation")
    diff = sorted(k for k in set(again) | set(doc) if k not in drop and again.get(k) != doc.get(k))
    core = {k: v for k, v in doc.items() if k not in ("resources", "report_sha256")}
    L["L4 report"] = "HOLDS" if not diff and sha(oxilean.canonical(core)) == doc["report_sha256"] else f"BROKEN: {diff}"
    argv = doc["invocation"]["argv"]; th = argv[argv.index("--theorems") + 1].split(","); ax = argv[argv.index("--axioms") + 1].split(",")
    reg = sha((ws / "specification/registration.json").read_bytes()) == e["bindings"]["registration_sha256"]
    L["L5 obligation"] = "HOLDS" if reg and th == s["targets"] and ax == s["permitted_axioms"] else "BROKEN"
    return L, {"rebuilt_request_matches_recorded_digest": match}, doc["assessment"]

def compare_row(ws, o, arts, x, e):
    doc, raw = load(x / "native.json")["document"], x / "raw"
    path = ws / arts[o["spec"]["export"]]["path"]; exp = lean_export.read(str(path)); reg = arts[o["spec"]["export"]]["sha256"]
    ck = {"document names the registered export": doc["export"]["sha256"] == reg, "staged bytes recorded by the run": [i["sha256"] for i in e["bindings"]["inputs"]] == [reg]}
    runs = []
    ran = [v for v in doc["engines"] if v["status"] != "not_run"]
    for n, v in enumerate(ran, 1):
        r = proc(v, raw, f"engine-{n}")
        with mock.patch.object(engines, "run_backend", lambda *a, **k: r):
            f = engines.run_oxilean if v["engine"] == "oxilean" else engines.run_nanoda
            runs.append(f("x", str(path), exp, timeout_s=300))
    ox = json.loads((raw / "engine-1.stdout").read_bytes())
    ck["OxiLean output names the registered export"] = ox["input"]["sha256"] == reg
    ck["Nanoda link"] = "run record only: its output names no input"
    clo = {r.engine: engines.closure_outcomes(exp, r) for r in runs}; rows = {r["record"]: r for r in doc["rows"]}
    ck["outcomes follow from raw output"] = len(rows) == len(exp.records) and all(rows[k]["cells"][r.engine] == r.records[k] and rows[k]["closure"][r.engine] == clo[r.engine][k] for r in runs for k, _ in exp.records)
    ids = {v["engine"]: {k: v["identity"].get(k) for k in ("variant", "executable_sha256", "version")} for v in ran}
    return ck, ids

rows, packs = [], {}
for spec in sys.argv[3:]:
    name, d = spec.split("=", 1); d = Path(d)
    sums = [l.split("  ", 1) for l in (d / "SHA256SUMS").read_text().splitlines()]
    miss = [(s, p.lstrip("*")) for s, p in sums if not (d / p).is_file()]
    packs[name] = {"manifest_sha256": sha((d / "SHA256SUMS").read_bytes()), "listed": len(sums), "verified": sum((d / p).is_file() and sha((d / p).read_bytes()) == s for s, p in sums),
                   "absent": len(miss), "absent_all_empty_lock_files": all(p.endswith("/.lock") and s == sha(b"") for s, p in miss),
                   "files_named_request": sum("request" in p.name for p in d.rglob("*")), "workspaces": {}}
    for w in ("lean", "lean-backend-absent"):
        for side, sub in (("developer", "developer"), ("reviewer", "reviewer/workspace")):
            ws = d / "workspaces" / w / sub
            listed, integ, comp = integrity(ws); packs[name]["workspaces"][f"{w}/{side}"] = integ
            g = load(ws / "specification/registration.json"); arts = {a["id"]: a for a in g["artifacts"]}; state = {r["id"]: r["test_obligation"]["status"] for r in (comp or {}).get("obligations", [])}
            for o in g["obligations"]:
                if o["workflow"] != "RLT-OP-003": continue
                i, act = o["id"], o["spec"]["action"]; x = ws / "evidence/run-0001" / i
                e = load(x / "execution.json"); st = state.get(i)
                row = {"package": name, "workspace": f"{w}/{side}", "obligation": i, "action": act, "role": o["role"], "native": e["native"], "status": st, "dependencies": "NOT_ASSESSED",
                       "I1": "NOT_APPLICABLE: made before part B", "I2": "NOT_APPLICABLE: made before part A"}
                whole = not integ["files_bad"] and integ["manifest_digest_holds"] and integ["history"] == "VERIFIED"
                if act == "correspond": row.update(G1="NOT_APPLICABLE: structural comparison", G3="NOT_APPLICABLE: no engine ran", G7="NOT_APPLICABLE: no verify report")
                elif st != "SATISFIED": row.update({k: f"NOT_APPLICABLE: no success rests on it ({st})" for k in ("G1", "G3", "G7")})
                elif act == "verify":
                    L, extra, a = verify_row(ws, o, arts, x, e, listed, i)
                    row.update(links=L, corroboration=extra, G1="NOT_APPLICABLE: no comparison", G3="NOT_APPLICABLE: this route refuses a build without a record",
                               G7="UNASSESSED: record incomplete" if not whole else "CONFIRMED_UNAFFECTED" if all(v == "HOLDS" for v in L.values()) else "CONFIRMED_AFFECTED: " + ", ".join(k for k, v in L.items() if v != "HOLDS") + " missing")
                else:
                    ck, ids = compare_row(ws, o, arts, x, e); good = all(v is True for k, v in ck.items() if k != "Nanoda link")
                    row.update(checks=ck, identities=ids, G7="NOT_APPLICABLE: no verify report", G1="UNASSESSED: record incomplete" if not whole else "CONFIRMED_UNAFFECTED" if good else "CONFIRMED_AFFECTED",
                               G3="UNASSESSED: Nanoda states pinned with a measured digest, OxiLean only a version; the package holds neither build record")
                rows.append(row)
doc = {"format": "rlt-oxi-003/impact-sdk-002/1", "rules": "impact amendment 001 at aa22a1b", "packages": packs, "rows": rows}
Path(OUT).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
for n, p in packs.items(): print(n, {k: v for k, v in p.items() if k != "workspaces"}); [print("  ", k, v) for k, v in p["workspaces"].items()]
for r in rows:
    if r["action"] != "correspond": print(r["package"], r["workspace"], r["obligation"], r["native"], r["status"], "| G1", r["G1"][:40], "| G3", r["G3"][:24], "| G7", r["G7"][:60], r.get("corroboration", ""), {k: v for k, v in r.get("links", r.get("checks", {})).items() if v not in ("HOLDS", True)} if r["status"] == "SATISFIED" else "")
