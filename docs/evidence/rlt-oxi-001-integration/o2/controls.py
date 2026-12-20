"""RLT-OXI-001 O2 registered controls (docs/RLT-OXI-001-O2-CONTROLS.md §4).

    python3 -I controls.py --out controls.jsonl [--rlt-root RLT_CHECKOUT_AT_06763c7] [--only ID ...]

Writes one JSON line per control ({"id", "result": PASS|FAIL|ERROR, "observed", "required"}) and a final summary
line; exit 0 when every control passes. Synthetic engines only: these are controls of the O2 harness and its
validator, never live evidence about any kernel. Needs the accepted rlt-rv and rlt-sdk installed (venv python).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import stat
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CHECKOUT = HERE.parents[3]

from o2study import registration as R  # noqa: E402
from o2study.corpus import CorpusError, load  # noqa: E402
from o2study.runner import UsageError, run  # noqa: E402
from o2study.synthetic import prepare  # noqa: E402
from o2study.util import read_json, seal, sha256_file, write_json  # noqa: E402
from o2study.validate import validate  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="o2-controls-"))
_ENTRIES = None
_CACHE: dict = {}
RLT_ROOT = None


def entries():
    global _ENTRIES
    if _ENTRIES is None:
        _ENTRIES = load(CHECKOUT)[1]
    return _ENTRIES


def synth(scenario="clean", omit=(), root=CHECKOUT, timeout=2, key=None):
    key = key or (scenario, tuple(omit), str(root))
    if key in _CACHE:
        return _CACHE[key]
    base = Path(tempfile.mkdtemp(dir=TMP))
    sd = prepare(base / "synthetic", entries(), scenario=scenario, engines=[e for e in R.ENGINES if e not in omit])
    out = base / "evidence"
    doc = run(out, root=root, synthetic_dir=sd, timeout_s=timeout)
    _CACHE[key] = (out, doc)
    return out, doc


def copy_root() -> Path:
    """A minimal checkout copy: the roster and every corpus file (with aliases) at their registered paths."""
    r = Path(tempfile.mkdtemp(dir=TMP)) / "root"
    doc = json.loads((CHECKOUT / R.ROSTER_PATH).read_text())
    for rel in [R.ROSTER_PATH] + [p for e in doc["exports"] for p in [e["path"], *e["aliases"]]]:
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CHECKOUT / rel, r / rel)
    return r


def no_executions(out: Path) -> bool:
    return not (out / "observations").exists() and not (out / "jobs").exists()


def tamper(src: Path, fn, *, reseal=True):
    d = Path(tempfile.mkdtemp(dir=TMP)) / "evidence"
    shutil.copytree(src, d)
    fn(d)
    if reseal:
        seal(d)
    return validate(d, root=CHECKOUT, synthetic=True)


def edit_json(path, fn):
    doc = read_json(path)
    fn(doc)
    write_json(path, doc)


def detected(rep, fragment) -> tuple[bool, dict]:
    hit = [p for p in rep["problems"] if fragment in p]
    return rep["exit"] == 1 and bool(hit), {"exit": rep["exit"], "matching": hit[:3], "problems": rep["problems"][:6]}


# ------------------------------------------------------------------ positive and run controls
def P01():
    out, doc = synth("clean")
    s = read_json(out / "summary.json")
    rep = validate(out, root=CHECKOUT, synthetic=True)
    n_obs = len([p for p in (out / "observations").iterdir()])
    raw = all((p / "stdout.bin").is_file() and (p / "stderr.bin").is_file() for p in (out / "observations").iterdir())
    cases = all(v == "AS_REGISTERED" for c in s["registered_cases"] for v in c["engines"].values())
    ok = (doc["status"] == "COMPLETE" and n_obs == 45 and raw and s["counts"]["records_per_matrix"] == {"primary": 263, "sensitivity": 263}
          and s["counts"]["local_cells"] == 789 and s["counts"]["closure_cells"] == 789 and rep["exit"] == 0 and cases)
    return ok, {"status": doc["status"], "observations": n_obs, "raw_streams": raw, "counts": s["counts"], "validator": rep["exit"],
                "registered_cases_as_registered": cases, "primary": s["primary"]["classes"], "sensitivity": s["sensitivity"]["classes"]}


def _row(out, matrix, path, record):
    m = read_json(out / f"matrix-{matrix}.json")
    return next(r for r in m["rows"] if r["export_path"] == path and r["record"] == record)


def P02():
    out, doc = synth("faults")
    s = read_json(out / "summary.json")
    rep = validate(out, root=CHECKOUT, synthetic=True)
    sdk = "sdk/src/rlt_sdk/demos/data/lean/"
    m = read_json(out / "matrix-primary.json")
    rr = [r for r in m["rows"] if r["export_path"] == sdk + "upstream.RecRuleJunk.ndjson"]
    refused = all((r["cells"]["oxilean"]["outcome"], r["cells"]["oxilean"].get("subkind")) == ("ERROR", "export_incompatibility") for r in rr)
    kg = [r for r in m["rows"] if r["export_path"] == sdk + "upstream.KGuardCollision.ndjson"]
    timeout = all(r["cells"]["nanoda"]["outcome"] == "TIMEOUT" for r in kg)
    panic = _row(out, "sensitivity", sdk + "simple_add.solution.ndjson", "instAddNat")["cells"][R.NANODA_PATCHED]
    dis = [(x["export_path"], x["record"]) for x in s["primary"]["disagreements"]]
    ok = (refused and timeout and (panic["outcome"], panic.get("subkind")) == ("ERROR", "execution_failure")
          and (sdk + "simple_add.challenge-wrong.ndjson", "Nat.add") in dis and doc["status"] == "COMPLETE" and rep["exit"] == 0)
    return ok, {"refusal_all_records": refused, "timeout_all_records": timeout, "panic_cell": panic, "disagreements": dis,
                "status": doc["status"], "validator": rep["exit"], "primary": s["primary"]["classes"]}


def P03():
    out, doc = synth("clean", omit=(R.NANODA_PATCHED,))
    m = read_json(out / "matrix-sensitivity.json")
    cells = {(r["cells"][R.NANODA_PATCHED]["outcome"], r["cells"][R.NANODA_PATCHED].get("subkind")) for r in m["rows"]}
    rep = validate(out, root=CHECKOUT, synthetic=True)
    ok = doc["status"] == "INCOMPLETE" and len(m["rows"]) == 263 and cells == {("NOT_RUN", "engine_unavailable")} and rep["exit"] == 3 \
        and {r["class"] for r in m["rows"]} == {"not_run"}
    return ok, {"status": doc["status"], "rows": len(m["rows"]), "patched_cells": sorted(cells), "validator": rep["exit"],
                "classes": sorted({r["class"] for r in m["rows"]})}


def P04():
    from rlt_rv.backends import engines
    bad, checked = [], 0
    for scen in ("clean", "faults"):
        out, _ = synth(scen)
        mats = {k: read_json(out / f"matrix-{k}.json") for k in R.MATRICES}
        for e in entries():
            res, exe = {}, {}
            for eng in R.ENGINES:
                o = read_json(out / "observations" / f"{e.index:02d}-{eng}" / "observation.json")
                p = o["process"]
                d = out / "observations" / o["id"]
                res[o["executable"]["path"]] = {"started": True, "exit_code": p["exit_code"], "timed_out": p["timed_out"],
                                                "wall_s": p["wall_s"], "max_rss_kib_children": p["max_rss_kib_children"],
                                                "stdout": (d / "stdout.bin").read_bytes(), "stderr": (d / "stderr.bin").read_bytes()}
                exe[eng] = o["executable"]["path"]
            acc = engines.run_backend
            engines.run_backend = lambda argv, *, wall_timeout_s, memory_mib: dict(res[argv[0]])
            try:
                for k, pair in R.MATRICES.items():
                    c = engines.compare_engines(e.abspath, {eng: exe[eng] for eng in pair}, timeout_s=2)
                    mine = [{x: r[x] for x in ("record", "kind", "class", "cells", "closure")} for r in mats[k]["rows"] if r["export_index"] == e.index]
                    theirs = [{x: r[x] for x in ("record", "kind", "class", "cells", "closure")} for r in c["rows"]]
                    checked += len(theirs)
                    if mine != theirs:
                        bad.append(f"{scen}/{k}/{e.path}")
            finally:
                engines.run_backend = acc
    return not bad and checked == 4 * 263, {"rows_compared": checked, "differing": bad}


def P05():
    out, doc = synth("deviation")
    s = read_json(out / "summary.json")
    rep = validate(out, root=CHECKOUT, synthetic=True)
    c = next(x for x in read_json(out / "registered-cases.json")["cases"] if x["case"] == "IndexedProj.ndjson")
    j = c["engines"][R.NANODA]
    ok = doc["status"] == "UNEXPECTED" and j["status"] == "UNEXPECTED" and "Idx.get" in j["unexpected"] and rep["exit"] == 3
    return ok, {"status": doc["status"], "case": c["case"], "nanoda": {k: j[k] for k in ("status", "unexpected")},
                "status_reasons": s["status_reasons"], "validator": rep["exit"]}


# ------------------------------------------------------------------ preflight controls
def _synth_dir():
    base = Path(tempfile.mkdtemp(dir=TMP))
    return prepare(base / "synthetic", entries(), scenario="clean")


def _preflight_refused(root, fragment):
    out = Path(tempfile.mkdtemp(dir=TMP)) / "evidence"
    doc = run(out, root=root, synthetic_dir=_synth_dir(), timeout_s=2)
    hit = [p for p in doc["preflight"]["problems"] if fragment in p]
    return doc["status"] == "INVALID" and bool(hit) and no_executions(out), \
        {"status": doc["status"], "matching": hit[:2], "executions": not no_executions(out)}


def F01():
    r = copy_root()
    p = r / "src/rlt_rv/data/nanoda/IndexedProj.ndjson"
    with open(p, "ab") as f:
        f.write(b"\n")
    return _preflight_refused(r, "src/rlt_rv/data/nanoda/IndexedProj.ndjson")


def F02():
    r = copy_root()
    p = r / R.ROSTER_PATH
    p.write_text(p.read_text().replace('"kind": "def"', '"kind": "thm"', 1))
    return _preflight_refused(r, "roster SHA-256")


def _altered_roster(fn):
    r = copy_root()
    p = r / R.ROSTER_PATH
    doc = json.loads(p.read_text())
    fn(doc, r)
    p.write_text(json.dumps(doc, indent=1))
    try:
        load(r, expect_sha256=sha256_file(p))
        return None
    except CorpusError as exc:
        return exc.problems


def F03():
    def fn(doc, r):
        rec = next(x for x in doc["exports"][0]["records"] if x["record"] == "Nat")
        rec["members"][1] = "Nat.recursor"
    pr = _altered_roster(fn)
    hit = [p for p in pr or [] if "'Nat'" in p and "members" in p and "Nat.recursor" in p]
    return bool(hit), {"problems": (pr or [])[:3]}


def F04():
    res = {}

    def dup_path(doc, r):
        doc["exports"][1]["aliases"].append(doc["exports"][0]["path"])

    def dup_sha(doc, r):
        doc["exports"][2]["sha256"] = doc["exports"][1]["sha256"]

    def dup_rec(doc, r):
        doc["exports"][0]["records"].append(dict(doc["exports"][0]["records"][0]))
    for name, fn, frag in (("path", dup_path, "duplicate path"), ("digest", dup_sha, "duplicate export digest"),
                           ("record", dup_rec, "duplicate record")):
        pr = _altered_roster(fn) or []
        res[name] = [p for p in pr if frag in p][:1]
    return all(res.values()), res


def F05():
    res = {}

    def absolute(doc, r):
        doc["exports"][3]["path"] = str(r / doc["exports"][3]["path"])

    def dotdot(doc, r):
        doc["exports"][3]["path"] = "sdk/../" + doc["exports"][3]["path"]

    def symlink(doc, r):
        src = r / doc["exports"][3]["path"]
        lk = r / "lnk"
        lk.symlink_to(src.parent)
        doc["exports"][3]["path"] = "lnk/" + src.name
    for name, fn in (("absolute", absolute), ("dotdot", dotdot), ("symlink", symlink)):
        pr = _altered_roster(fn) or []
        res[name] = [p for p in pr if "unsafe" in p][:1]
    return all(res.values()), res


def F06():
    pr = _altered_roster(lambda doc, r: doc["exports"].pop(7)) or []
    hit = [p for p in pr if "14 exports" in p and "omission" in p]
    return bool(hit), {"problems": pr[:3]}


def _live(env, out):
    try:
        return run(out, root=CHECKOUT, env=env)
    except UsageError as exc:
        return {"status": "USAGE", "error": str(exc)}


def _clean_env():
    env = {k: v for k, v in os.environ.items() if k not in (*R.ENV.values(), R.OXILEAN_PROVENANCE_ENV, "RLT_SDK_NANODA_PERDECL",
                                                          "RLT_O2_SYNTH_PLAN")}
    return env


def F07():
    d = Path(tempfile.mkdtemp(dir=TMP))
    fake = d / "oxilean-verify"
    fake.write_text("#!/bin/sh\ntouch " + str(d / "EXECUTED") + "\necho oxilean-verify 0.1.7\n")
    fake.chmod(0o755)
    (d / "build-provenance.json").write_text("{}")
    env = _clean_env()
    env.update({R.ENV[R.OXILEAN]: str(fake), R.OXILEAN_PROVENANCE_ENV: str(d / "build-provenance.json")})
    out = d / "evidence"
    doc = _live(env, out)
    hit = [p for p in doc.get("preflight", {}).get("problems", []) if "executable SHA-256" in p]
    return doc["status"] == "INVALID" and bool(hit) and no_executions(out) and not (d / "EXECUTED").exists(), \
        {"status": doc["status"], "matching": hit[:1], "executions": not no_executions(out), "fake_executed": (d / "EXECUTED").exists()}


def F08():
    d = Path(tempfile.mkdtemp(dir=TMP))
    bind = d / "bin"
    bind.mkdir()
    for n in ("oxilean-verify", "rlt-oxi-nanoda-perdecl"):
        p = bind / n
        p.write_text("#!/bin/sh\ntouch " + str(d / "EXECUTED") + "\n")
        p.chmod(0o755)
    env = _clean_env()
    env["PATH"] = f"{bind}:{env.get('PATH', '')}"
    out = d / "evidence"
    doc = _live(env, out)
    pre = read_json(out / "preflight.json")
    unavailable = all(not pre["backends"][e]["available"] for e in R.ENGINES)
    obs_ok = all(read_json(out / "observations" / f"01-{e}" / "observation.json").get("unavailable") for e in R.ENGINES)
    return doc["status"] == "INCOMPLETE" and unavailable and obs_ok and not (d / "EXECUTED").exists(), \
        {"status": doc["status"], "all_unavailable": unavailable, "path_executable_ran": (d / "EXECUTED").exists()}


def F09():
    d = Path(tempfile.mkdtemp(dir=TMP))
    res = {}
    try:
        run(d / "a", root=CHECKOUT, env=_clean_env(), timeout_s=5)
        res["timeout_override"] = "accepted"
    except UsageError as exc:
        res["timeout_override"] = f"refused: {exc}"
    env = _clean_env()
    env["RLT_O2_SYNTH_PLAN"] = str(d / "plan.json")
    try:
        run(d / "b", root=CHECKOUT, env=env)
        res["synthetic_plan"] = "accepted"
    except UsageError as exc:
        res["synthetic_plan"] = f"refused: {exc}"
    return all(v.startswith("refused") for v in res.values()) and not (d / "a").exists() and not (d / "b").exists(), res


def R01():
    r = copy_root()
    rel = "sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson"
    original = (r / rel).read_bytes()
    out, doc = synth("mutate_input", root=r)
    o = read_json(out / "observations" / "08-oxilean" / "observation.json")
    (r / rel).write_bytes(original)  # a reviewer validates against the clean bytes
    rep = validate(out, root=r, synthetic=True)
    ok = doc["status"] == "INVALID" and o["export"]["sha256_before"] != o["export"]["sha256_after"] and rep["exit"] == 3 \
        and rep["recomputed_status"] == "INVALID"
    return ok, {"status": doc["status"], "before": o["export"]["sha256_before"][:16], "after": o["export"]["sha256_after"][:16],
                "validator": rep["exit"], "recomputed": rep["recomputed_status"]}


# ------------------------------------------------------------------ tampering controls (validator)
def _obs(d, oid):
    return d / "observations" / oid / "observation.json"


def V(src_scenario, fn, fragment, *, omit=(), reseal=True):
    out, _ = synth(src_scenario, omit=omit)
    return detected(tamper(out, fn, reseal=reseal), fragment)


def _flip_byte(p: Path):
    b = bytearray(p.read_bytes())
    i = b.find(b'"verified"')
    b[i + 1:i + 9] = b"rejected"
    p.write_bytes(bytes(b))


def _update_stdout_digest(d, oid):
    from o2study.util import sha256_bytes
    data = (d / "observations" / oid / "stdout.bin").read_bytes()
    edit_json(_obs(d, oid), lambda o: o["process"].update(stdout_sha256=sha256_bytes(data), stdout_bytes=len(data)))


def _first_row(d, m, fn):
    edit_json(d / f"matrix-{m}.json", lambda x: fn(x["rows"]))


CONTROLS = {
    "O2-P01": P01, "O2-P02": P02, "O2-P03": P03, "O2-P04": P04, "O2-P05": P05,
    "O2-F01": F01, "O2-F02": F02, "O2-F03": F03, "O2-F04": F04, "O2-F05": F05, "O2-F06": F06, "O2-F07": F07,
    "O2-F08": F08, "O2-F09": F09, "O2-R01": R01,
    "O2-V01": lambda: V("faults", lambda d: edit_json(_obs(d, "03-oxilean"), lambda o: o["export"].update(sha256_before="0" * 64)), "input digest"),
    "O2-V02": lambda: V("faults", lambda d: (d / "corpus.json").write_text((d / "corpus.json").read_text() + " "), "roster digest"),
    "O2-V03": lambda: V("faults", lambda d: _first_row(d, "primary", lambda rows: rows[0]["members"].append("Eq.bogus")), "members"),
    "O2-V04": lambda: V("faults", lambda d: _first_row(d, "primary", lambda rows: rows.insert(1, json.loads(json.dumps(rows[0])))), "duplicate row"),
    "O2-V05": lambda: V("faults", lambda d: _first_row(d, "sensitivity", lambda rows: rows.pop(40)), "missing row"),
    "O2-V06": lambda: V("faults", lambda d: _first_row(d, "primary", lambda rows: rows[5]["cells"]["oxilean"].update(outcome="MAYBE")), "unknown outcome"),
    "O2-V07": lambda: V("faults", lambda d: edit_json(_obs(d, "02-nanoda"), lambda o: o["executable"].update(sha256="f" * 64)), "engine identity"),
    "O2-V08": lambda: V("faults", lambda d: (d / "observations" / "04-nanoda" / "stdout.bin").unlink(), "missing raw report"),
    "O2-V09": lambda: V("faults", lambda d: _flip_byte(d / "observations" / "05-oxilean" / "stdout.bin"), "raw report digest"),
    "O2-V10": lambda: V("faults", lambda d: (_flip_byte(d / "observations" / "05-oxilean" / "stdout.bin"), _update_stdout_digest(d, "05-oxilean")),
                        "re-derived cells differ"),
    "O2-V11": lambda: V("faults", lambda d: edit_json(d / "summary.json", lambda s: (s["primary"]["classes"].__setitem__("agree_pass", s["primary"]["classes"]["agree_pass"] - 1),
                                                                                     s["primary"]["classes"].__setitem__("kernel_disagreement", s["primary"]["classes"].get("kernel_disagreement", 0) + 1))),
                        "summary counts"),
    "O2-V12": lambda: V("faults", lambda d: edit_json(d / "summary.json", lambda s: s["engine_totals"]["oxilean"]["local"].__setitem__("PASS", 999)), "engine totals"),
    "O2-V13": lambda: V("faults", lambda d: edit_json(d / "matrix-primary.json", lambda m: m["engines"][0].update(evidence_basis="native_source")), "evidence basis"),
    "O2-V14": lambda: V("faults", lambda d: edit_json(d / "matrix-sensitivity.json", lambda m: m["engines"][1].update(engine="nanoda")), "pooled/misnamed engine"),
    "O2-V15": lambda: V("faults", lambda d: _first_row(d, "sensitivity", lambda rows: rows[30]["observations"].update(oxilean="03-oxilean")), "shared OxiLean observation"),
    "O2-V16": lambda: V("faults", lambda d: edit_json(d / "summary.json", lambda s: s.__setitem__("pooled_nanoda", {"classes": {}})), "pooled results"),
    "O2-V17": lambda: V("faults", lambda d: _first_row(d, "primary", lambda rows: rows[2]["closure"]["nanoda"].update(outcome="FAIL")), "closure"),
    "O2-V18": lambda: V("faults", lambda d: _first_row(d, "primary", lambda rows: rows[2].update({"class": "agree_fail"})), "row class"),
    "O2-V19": lambda: V("faults", lambda d: edit_json(d / "summary.json", lambda s: s["primary"]["disagreements"].pop()), "disagreement list"),
    "O2-V20": lambda: V("faults", lambda d: edit_json(d / "summary.json", lambda s: s["transitions"]["pinned_to_patched"].pop()), "transitions"),
    "O2-V21": lambda: V("clean", lambda d: (edit_json(d / "summary.json", lambda s: s.update(status="COMPLETE", status_reasons=[])),
                                            edit_json(d / "run.json", lambda r: r.update(status="COMPLETE"))), "status", omit=(R.NANODA_PATCHED,)),
    "O2-V22": lambda: V("deviation", lambda d: edit_json(d / "summary.json", lambda s: next(c for c in s["registered_cases"] if c["case"] == "IndexedProj.ndjson")["engines"].update(nanoda="AS_REGISTERED")),
                        "registered case"),
    "O2-V23": lambda: _V23(),
    "O2-V24": lambda: V("faults", lambda d: edit_json(d / "matrix-primary.json", lambda m: m["engines"].append({"engine": "lean", "evidence_basis": "native_source"})),
                        "native source in replay matrix"),
    "O2-V25": lambda: _V25(),
    "O2-N01": lambda: _N("N01"), "O2-N02": lambda: _N("N02"), "O2-N03": lambda: _N("N03"), "O2-N04": lambda: _N("N04"),
    "O2-N05": lambda: _N("N05"),
}


def _V23():
    out, _ = synth("faults")
    d = Path(tempfile.mkdtemp(dir=TMP)) / "evidence"
    shutil.copytree(out, d)
    edit_json(d / "run.json", lambda r: r.update(mode="live", synthetic=False))
    seal(d)
    rep = validate(d, root=CHECKOUT, synthetic=False)
    hit = [p for p in rep["problems"] if "engine identity" in p] and [p for p in rep["problems"] if "synthetic label" in p]
    return rep["exit"] == 1 and bool(hit), {"exit": rep["exit"], "problems": rep["problems"][:4]}


def _V25():
    out, _ = synth("faults")
    res = {}
    for name, fn, frag in (("unlisted", lambda d: (d / "extra.txt").write_text("x"), "present but not listed"),
                           ("absent", lambda d: (d / "matrix-primary.tsv").unlink(), "listed but absent"),
                           ("digest", lambda d: (d / "registered-cases.json").write_text((d / "registered-cases.json").read_text() + "\n"),
                            "digest differs from the listed digest")):
        ok, obs = detected(tamper(out, fn, reseal=False), frag)
        res[name] = obs["matching"][:1] if ok else obs
    return all(isinstance(v, list) and v for v in res.values()), res


# ------------------------------------------------------------------ native companion controls
_LEAN_STANDIN = """#!/bin/sh
if [ "$1" = "--version" ]; then echo 'Lean (version 4.37.0-rc1, x86_64-unknown-linux-gnu, commit 0b77e12952ad39077d80d8bd6b66d601f225c321, Release)'; exit 0; fi
echo "stand-in lean checked $1"; exit 0
"""


def _standin(d: Path) -> Path:
    p = d / "bin" / "lean"
    p.parent.mkdir(parents=True)
    p.write_text(_LEAN_STANDIN)
    p.chmod(0o755)
    return p


def _N(which):
    from o2study.native import NativeRefusal, observe, supplement
    d = Path(tempfile.mkdtemp(dir=TMP))
    if which == "N04":
        doc = supplement(d / "sup", lean=None, rlt_root=RLT_ROOT, checkout=CHECKOUT)
        return doc["status"] == "NOT_RUN" and any("gate stays open" in p for p in doc["problems"]), \
            {"status": doc["status"], "problems": doc["problems"]}
    if RLT_ROOT is None:
        return False, {"error": "--rlt-root (thinkthoughts/rlt at 06763c7) is required for this control"}
    root = copy_root()
    for s in R.NATIVE_SOURCES:
        if s["root"] == "checkout":
            (root / s["path"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CHECKOUT / s["path"], root / s["path"])
    lean = _standin(d)
    leanexport = d / "bin" / "leanexport"  # Correction 001 amendment 002: the leanexport identity is required
    leanexport.write_text("#!/bin/sh\necho stand-in leanexport\n")
    leanexport.chmod(0o755)
    doc = supplement(d / "sup", lean=str(lean), leanexport=str(leanexport), rlt_root=RLT_ROOT, checkout=root)
    sha = doc["supplement_sha256"]
    sp = d / "sup" / "supplement.json"
    if doc["status"] != "READY":
        return False, {"supplement": doc["status"], "problems": doc["problems"]}
    if which == "N01":
        try:
            observe(d / "obs", supplement=sp, expect_sha256="0" * 64)
            return False, {"observed": "ran"}
        except NativeRefusal as exc:
            return "is not the reviewer-verified" in str(exc) and not (d / "obs").exists(), {"refusal": str(exc)}
    if which == "N02":
        lean.write_text(_LEAN_STANDIN + "# changed\n")
        try:
            observe(d / "obs", supplement=sp, expect_sha256=sha)
            return False, {"observed": "ran"}
        except NativeRefusal as exc:
            return "differs from the supplement" in str(exc) and not (d / "obs").exists(), {"refusal": str(exc)}
    if which == "N03":
        p = root / "src/rlt_rv/data/nanoda/IndexedProj.lean"
        p.write_text(p.read_text() + "\n-- altered\n")
        o = observe(d / "obs", supplement=sp, expect_sha256=sha)
        x = {y["id"]: y for y in o["observations"]}
        ok = x["IndexedProj"]["module_verdict"] == "NOT_RUN" and o["status"] != "OBSERVED" and x["RLT001"].get("exit_code") == 0
        return ok, {"IndexedProj": x["IndexedProj"]["module_verdict"], "status": o["status"]}
    if which == "N05":
        o = observe(d / "obs", supplement=sp, expect_sha256=sha)
        out, _ = synth("clean")
        engs = [e["engine"] for k in R.MATRICES for e in read_json(out / f"matrix-{k}.json")["engines"]]
        ok = (len(o["observations"]) == 3 and all(y["evidence_basis"] == "native_source" and y["scope"] == "module" for y in o["observations"])
              and o["status"] == "OBSERVED" and "lean" not in engs)
        return ok, {"observations": [(y["id"], y["module_verdict"]) for y in o["observations"]], "matrix_engines": sorted(set(engs))}
    raise ValueError(which)


def main(argv=None) -> int:
    global RLT_ROOT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--rlt-root")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    RLT_ROOT = a.rlt_root
    ids = a.only or list(CONTROLS)
    passed = 0
    with open(a.out, "w") as f:
        for cid in ids:
            try:
                ok, observed = CONTROLS[cid]()
                res = "PASS" if ok else "FAIL"
            except Exception:
                res, observed = "ERROR", {"traceback": traceback.format_exc()[-1500:]}
            passed += res == "PASS"
            f.write(json.dumps({"id": cid, "result": res, "observed": observed}, sort_keys=True, default=str) + "\n")
            print(f"{cid:8s} {res}", flush=True)
        f.write(json.dumps({"summary": {"controls": len(ids), "passed": passed}}) + "\n")
    print(f"{passed}/{len(ids)} controls passed")
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if passed == len(ids) else 1


if __name__ == "__main__":
    sys.exit(main())


__all__ = ["CONTROLS", "contextlib", "stat"]
