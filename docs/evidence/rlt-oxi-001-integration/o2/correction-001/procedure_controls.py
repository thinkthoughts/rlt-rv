"""RLT-OXI-001 O2 Correction 001 controls (docs/RLT-OXI-001-O2-CORRECTION-001-CONTROLS.md).

    python3 -I procedure_controls.py --tree CHECKOUT --out RESULTS.jsonl [--rlt-root RLT@06763c7] [--only ID ...]

Runs every registered control against the O2 procedure and components of CHECKOUT (a clean git checkout;
the baseline 1d8b0ce or a replacement), with identical control code. Needs the accepted rlt-rv installed
(run with the venv's python). Procedure-level controls run CHECKOUT's vps-acceptance.sh with the stand-in
interpreter stub.py; everything they produce is synthetic. Exit 0 when every control passes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
O2REL = "docs/evidence/rlt-oxi-001-integration/o2"
TREE: Path = None  # type: ignore
RLT_ROOT: str | None = None
TMP = Path(tempfile.mkdtemp(prefix="o2-c001-"))
REAL_PY = sys.executable
KERNELS = {"rlt": ("06763c72114953a9b1f2251b8e7d993aae9674a6", "cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87"),
           "rv": ("58f1d40b3e07fb0e2681e5208da319a1f388a7ce", "1513390b2c03e9f06f1e70d9480da2a256e7cb6e2e5e362824445e6129c0ebc8"),
           "audit": ("5b89f97a32f0628e5a810e3e47eb049352535107", "cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87")}
RV_SKIP = "RLT_RV_EXTRA_PYTHONS not set"


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ synthetic unittest logs
def suite_log(n: int, skips=(), *, fail=False, skipped_claim=None, duplicate=False, truncate=False) -> str:
    lines = []
    for i in range(n - len(skips)):
        lines.append(f"test_{i:03d} (stand_in.Case.test_{i:03d}) ... " + ("FAIL" if fail and i == 3 else "ok"))
    for j, reason in enumerate(skips):
        lines.append(f"test_skip_{j} (stand_in.Case.test_skip_{j}) ... skipped '{reason}'")
    if fail:
        lines += ["", "=" * 70, "FAIL: test_003 (stand_in.Case.test_003)", "-" * 70, "AssertionError: stand-in failure"]
    lines += ["", "-" * 70, f"Ran {n} tests in 1.000s", ""]
    k = len(skips) if skipped_claim is None else skipped_claim
    if not truncate:
        lines.append(f"OK (skipped={k})" if k else "OK")
    text = "\n".join(lines) + "\n"
    if duplicate:
        text = "test_a (x.Y.test_a) ... ok\n\n" + "-" * 70 + "\nRan 1 test in 0.1s\n\nOK\n" + text
    return text


def reference(pass_no: int) -> dict:
    return {"pass": pass_no, "exits": {}, "logs": {"rltrv": suite_log(285, [RV_SKIP]), "sdk": suite_log(139), "studio": suite_log(60),
                                                   "o2tests": suite_log(10), "f01": suite_log(2)}}


# ------------------------------------------------------------------ procedure runner
def run_procedure(sc: dict, *, candidate=None, tar_fails=False) -> dict:
    w = Path(tempfile.mkdtemp(dir=TMP))
    b = w / "bin"
    b.mkdir()
    stub = b / "python3"
    stub.write_text(f"#!{REAL_PY} -I\n" + (HERE / "stub.py").read_text())
    stub.chmod(0o755)
    (b / "id").write_text("#!/bin/sh\necho 1000\n")
    (b / "id").chmod(0o755)
    if tar_fails:
        (b / "tar").write_text("#!/bin/sh\necho 'tar: stand-in failure' >&2\nexit 1\n")
        (b / "tar").chmod(0o755)
    k = w / "kernels"
    for n in KERNELS:
        (k / n).mkdir(parents=True)
    fake = w / "fake"
    fake.mkdir()
    for n in ("oxilean-verify", "build-provenance.json", "nanoda-pinned", "nanoda-patched", "lean", "leanexport", "supplement.json"):
        (fake / n).write_text("stand-in\n")
    (w / "scenario.json").write_text(json.dumps(sc))
    env = {"PATH": f"{b}:{os.environ.get('PATH', '/usr/bin:/bin')}", "HOME": str(w), "LANG": "C.UTF-8",
           "STUB_REAL_PY": REAL_PY, "STUB_SCENARIO": str(w / "scenario.json"), "STUB_LOG": str(w / "invocations.jsonl"),
           "PYTHON": "python3",
           "RLT_O2_CANDIDATE": candidate or subprocess.run(["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
           "RLT_SDK_OXILEAN_VERIFY": str(fake / "oxilean-verify"), "RLT_SDK_OXILEAN_PROVENANCE": str(fake / "build-provenance.json"),
           "RLT_SDK_NANODA_PINNED": str(fake / "nanoda-pinned"), "RLT_SDK_NANODA_PATCHED": str(fake / "nanoda-patched"),
           "RLT_O2_KERNELS": str(k), "RLT_O2_LEAN": str(fake / "lean"), "RLT_O2_LEANEXPORT": str(fake / "leanexport")}
    if sc["pass"] == 2:
        env.update({"RLT_O2_NATIVE_SUPPLEMENT": str(fake / "supplement.json"), "RLT_O2_NATIVE_SUPPLEMENT_SHA256": "a" * 64})
    out = w / "out"
    cp = subprocess.run(["sh", str(TREE / O2REL / "vps-acceptance.sh"), str(out)], env=env, capture_output=True, text=True,
                        cwd=str(TREE), timeout=600)
    stages = {}
    if (out / "stages.tsv").is_file():
        for ln in (out / "stages.tsv").read_text().splitlines()[1:]:
            f = ln.split("\t")
            stages.setdefault(f[0], []).append({"expected": f[1], "observed": f[2], "status": f[3], "detail": f[4] if len(f) > 4 else ""})
    inv = [json.loads(x) for x in (w / "invocations.jsonl").read_text().splitlines()] if (w / "invocations.jsonl").is_file() else []
    o2 = [x for x in inv if any(Path(y).name == "o2.py" for y in x)]
    subs = [x[x.index(next(y for y in x if Path(y).name == "o2.py")) + 1] for x in o2]
    return {"exit": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr, "stages": stages, "out": out, "o2_subcommands": subs,
            "printed_pass": "O2_ACCEPTANCE=PASS" in cp.stdout, "result": (out / "result.txt").read_text().strip() if (out / "result.txt").is_file() else None}


def st(r, stage) -> str | None:
    rows = r["stages"].get(stage) or []
    return rows[0]["status"] if len(rows) == 1 else (None if not rows else "DUPLICATE")


def brief(r, *stages) -> dict:
    return {"exit": r["exit"], "result": r["result"], "printed_pass": r["printed_pass"],
            "stages": {s: st(r, s) for s in stages}, "o2_subcommands": r["o2_subcommands"],
            "tail": r["stdout"].strip().splitlines()[-3:]}


_CACHE: dict = {}


def ref_run(pass_no):
    if pass_no not in _CACHE:
        _CACHE[pass_no] = run_procedure(reference(pass_no))
    return _CACHE[pass_no]


def C1_REF2():
    r = ref_run(2)
    return r["result"] == "PASS" and r["exit"] == 0 and r["printed_pass"], brief(r)


def C1_REF1():
    r = ref_run(1)
    return r["result"] == "INCOMPLETE" and r["exit"] == 3 and not r["printed_pass"], brief(r)


def _suite_case(suite, stage, **kw):
    sc = reference(2)
    sc["logs"].update(kw.pop("logs", {}))
    sc["exits"].update(kw.pop("exits", {}))
    r = run_procedure(sc)
    return st(r, stage) == "FAIL" and r["result"] == "FAIL" and r["exit"] != 0 and not r["printed_pass"], brief(r, stage)


def P01_H():
    r = ref_run(2)
    out, recs = r["out"], {}
    want = {"S14": 285, "S15": 139, "S16": 60}
    for s, n in want.items():
        cands = sorted((out / "records").glob(f"{s}-*.json"))
        if not cands:
            return False, {"missing_record": s}
        d = json.loads(cands[0].read_text())
        recs[s] = {k: d.get(k) for k in ("producer_exit", "ran", "status")}
    ok = all(recs[s] == {"producer_exit": 0, "ran": n, "status": "PASS"} for s, n in want.items())
    return ok, recs


def _no_live(sc, *, candidate=None, block=("S03-COMPARISON", "S06-NATIVE-OBSERVE")):
    r = run_procedure(sc, candidate=candidate)
    ran_live = [s for s in r["o2_subcommands"] if s in ("run", "native-observe")]
    kept = (r["out"] / "stages.tsv").is_file() and (r["out"] / "logs").is_dir() and "archive" in r["stdout"]
    ok = not ran_live and r["result"] == "FAIL" and r["exit"] != 0 and not r["printed_pass"] and kept \
        and all(st(r, s) == "BLOCKED" for s in block)
    return ok, {**brief(r, *block), "live_invocations": ran_live, "evidence_kept": kept}


def P02_A():
    return _no_live(reference(2), candidate="0" * 40)


def P02_B():
    sc = reference(2); sc["exits"]["pip"] = 1
    return _no_live(sc)


def P02_C():
    sc = reference(2); sc["exits"]["installed_files"] = 1
    return _no_live(sc)


def P02_D():
    sc = reference(2); sc["exits"]["o2.kernels"] = 1
    ok, obs = _no_live(sc)
    r_ok = ok
    return r_ok, obs


def P02_E():
    sc = reference(2); sc["exits"]["o2.preflight"] = 1
    return _no_live(sc, block=("S03-COMPARISON",))


def P02_K():
    res = {}
    for case in ("commit", "digest", "missing"):
        k = Path(tempfile.mkdtemp(dir=TMP)) / "kernels"
        for n in KERNELS:
            if case == "missing" and n == "audit":
                continue
            d = k / n
            (d / "target" / "release").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(d)], check=True)
            (d / "target" / "release" / "rlt").write_text("stand-in rlt\n")
        rec = k.parent / "kernels.json"
        cp = subprocess.run([REAL_PY, "-I", str(TREE / O2REL / "o2.py"), "kernels", str(k), "--record", str(rec)],
                            capture_output=True, text=True)
        txt = cp.stdout + cp.stderr + (rec.read_text() if rec.is_file() else "")
        named = {"commit": "rlt", "digest": "rv", "missing": "audit"}[case]
        res[case] = {"exit": cp.returncode, "names_root": named in txt and rec.is_file(), "tail": txt.strip()[-200:]}
    return all(v["exit"] == 1 and v["names_root"] for v in res.values()), res


# ------------------------------------------------------------------ native companion (component)
def _o2():
    p = str(TREE / O2REL)
    if p not in sys.path:
        sys.path.insert(0, p)
    import o2study.native as native  # noqa
    import o2study.registration as R  # noqa
    return native, R


LEAN = """#!/bin/sh
if [ "$1" = "--version" ]; then echo '{version}'; exit 0; fi
if [ -f "{marker}" ]; then printf '\\n-- appended by stand-in\\n' >> "$1"; fi
echo "stand-in lean checked $1"; echo "stand-in stderr" >&2; exit 0
"""
GOOD_VERSION = "Lean (version 4.37.0-rc1, x86_64-unknown-linux-gnu, commit 0b77e12952ad39077d80d8bd6b66d601f225c321, Release)"


def native_env(*, version=GOOD_VERSION, archive=False):
    if RLT_ROOT is None:
        raise RuntimeError("--rlt-root (thinkthoughts/rlt at 06763c7) is required for native controls")
    native, R = _o2()
    w = Path(tempfile.mkdtemp(dir=TMP))
    (w / "bin").mkdir()
    lean = w / "bin" / "lean"
    lean.write_text(LEAN.format(version=version, marker=w / "APPEND"))
    lean.chmod(0o755)
    le = w / "bin" / "leanexport"
    le.write_text("#!/bin/sh\necho stand-in leanexport\n")
    le.chmod(0o755)
    root = w / "checkout"
    for s in R.NATIVE_SOURCES:
        if s["root"] == "checkout":
            (root / s["path"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(TREE / s["path"], root / s["path"])
    rlt = w / "rlt"
    shutil.copytree(RLT_ROOT, rlt, symlinks=True)
    arc = None
    if archive:
        arc = w / "lean-4.37.0-rc1-linux.tar.zst"
        arc.write_bytes(b"stand-in archive")
    return {"w": w, "lean": lean, "leanexport": le, "root": root, "rlt": rlt, "archive": arc, "native": native, "R": R}


def make_supplement(e, *, leanexport=True):
    n = e["native"]
    doc = n.supplement(e["w"] / "sup", lean=str(e["lean"]), leanexport=str(e["leanexport"]) if leanexport else None,
                       release_archive=str(e["archive"]) if e["archive"] else None, rlt_root=str(e["rlt"]), checkout=str(e["root"]))
    return doc, e["w"] / "sup" / "supplement.json"


def edit_supplement(path, fn):
    doc = json.loads(Path(path).read_text())
    fn(doc)
    Path(path).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return sha(path)


def try_observe(e, sp, digest):
    n = e["native"]
    out = e["w"] / f"obs-{len(list(e['w'].glob('obs-*')))}"
    try:
        d = n.observe(str(out), supplement=str(sp), expect_sha256=digest)
        return {"refused": False, "status": d.get("status"), "observations": len(d.get("observations", [])), "out": out}
    except n.NativeRefusal as exc:
        return {"refused": True, "reason": str(exc)[:300]}


def rejected(o) -> bool:
    return o["refused"] or o["status"] != "OBSERVED"


def _malformed(fn, **kw):
    e = native_env(**kw)
    doc, sp = make_supplement(e)
    digest = edit_supplement(sp, fn)
    o = try_observe(e, sp, digest)
    o.pop("out", None)
    return rejected(o), o


def P03_01():
    return _malformed(lambda d: (d.update(sources=[], commands=[])))


def P03_02():
    return _malformed(lambda d: (d["sources"].pop(1), d["commands"].pop(1)))


def P03_03():
    def fn(d):
        d["sources"][1] = dict(d["sources"][0]); d["commands"][1] = dict(d["commands"][0])
    return _malformed(fn)


def P03_04():
    return _malformed(lambda d: d["commands"].pop())


def P03_05():
    return _malformed(lambda d: d["commands"][0]["argv"].append("--json"))


def P03_06():
    return _malformed(lambda d: d["sources"][2].update(registered_sha256="0" * 64))


def P03_07():
    e = native_env(version="Lean (version 4.36.0, x86_64-unknown-linux-gnu, commit 0000000000000000000000000000000000000000, Release)")
    doc, sp = make_supplement(e)
    digest = edit_supplement(sp, lambda d: d.update(status="READY", problems=[]))
    o = try_observe(e, sp, digest)
    o.pop("out", None)
    return rejected(o), {"supplement_status_before_edit": doc["status"], **o}


def P03_08():
    e = native_env()
    doc, sp = make_supplement(e)
    e["leanexport"].write_text("#!/bin/sh\necho changed leanexport\n")
    o = try_observe(e, sp, doc["supplement_sha256"])
    o.pop("out", None)
    return o["refused"], o


def P03_09():
    e = native_env()
    doc, sp = make_supplement(e, leanexport=False)
    if doc["status"] != "READY":
        return True, {"supplement_status": doc["status"], "problems": doc.get("problems")}
    o = try_observe(e, sp, doc["supplement_sha256"])
    o.pop("out", None)
    return o["refused"], {"supplement_status": doc["status"], **o}


def P03_10():
    e = native_env(archive=True)
    doc, sp = make_supplement(e)  # the stand-in archive differs from the documented digest: edited to READY
    digest = edit_supplement(sp, lambda d: (d.update(status="READY", problems=[]),
                                           d["release_archive"].update(sha256=sha(e["archive"]), matches=True)))
    e["archive"].write_bytes(b"changed archive")
    o = try_observe(e, sp, digest)
    o.pop("out", None)
    return o["refused"], o


def P03_11():
    e = native_env()
    doc, sp = make_supplement(e)
    # independent of the operator's git configuration (signing, identity)
    subprocess.run(["git", "-C", str(e["rlt"]), "-c", "user.name=c", "-c", "user.email=c@c", "-c", "commit.gpgsign=false",
                    "commit", "-q", "--no-verify", "--allow-empty", "-m", "moved"], check=True)
    o = try_observe(e, sp, doc["supplement_sha256"])
    o.pop("out", None)
    return o["refused"], o


def P03_12():
    e = native_env()
    doc, sp = make_supplement(e)
    (e["w"] / "APPEND").write_text("1")
    o = try_observe(e, sp, doc["supplement_sha256"])
    rec = {}
    if not o["refused"]:
        nd = json.loads((o["out"] / "native.json").read_text())
        rec = {x["id"]: (x["source"].get("sha256_before") != x["source"].get("sha256_after")) for x in nd["observations"]}
    o.pop("out", None)
    return rejected(o) and (o["refused"] or any(rec.values())), {**o, "before_differs_after": rec}


_GOOD: dict = {}


def good_native():
    if "e" not in _GOOD:
        e = native_env()
        doc, sp = make_supplement(e)
        o = try_observe(e, sp, doc.get("supplement_sha256"))
        _GOOD.update(e=e, doc=doc, sp=sp, o=o)
    return _GOOD


def _validator():
    native, _R = _o2()
    return getattr(native, "validate_native", None)


def P03_13():
    g = good_native()
    o, e = g["o"], g["e"]
    if o["refused"]:
        return False, o
    nd = json.loads((o["out"] / "native.json").read_text())
    R = e["R"]
    ids = [x["id"] for x in nd["observations"]]
    obs_ok = ids == [s["id"] for s in R.NATIVE_SOURCES] and all(
        x["source"].get("sha256_before") == x["source"].get("sha256_after") == x["source"]["registered_sha256"]
        and x.get("exit_code") == 0 and not x.get("timed_out") and (o["out"] / x["id"] / "stdout.bin").is_file()
        and (o["out"] / x["id"] / "stderr.bin").is_file() for x in nd["observations"])
    v = _validator()
    vr = v(str(o["out"]), supplement_sha256=g["doc"]["supplement_sha256"]) if v else {"verdict": "ABSENT: no native validator"}
    return o["status"] == "OBSERVED" and obs_ok and vr.get("verdict") == "VERIFIED", {"status": o["status"], "ids": ids,
                                                                                       "observations_ok": obs_ok, "validator": vr}


def _tampered_copy(fn):
    g = good_native()
    if g["o"]["refused"]:
        return None, g
    d = Path(tempfile.mkdtemp(dir=TMP)) / "native"
    shutil.copytree(g["o"]["out"], d)
    fn(d)
    native, _R = _o2()
    from importlib import import_module
    util = import_module("o2study.util")
    util.seal(d)
    return d, g


def P03_14():
    d, g = _tampered_copy(lambda d: (d / "IndexedProj" / "stdout.bin").write_text("altered\n"))
    v = _validator()
    if d is None or v is None:
        return False, {"validator": "absent" if v is None else "no evidence"}
    vr = v(str(d), supplement_sha256=g["doc"]["supplement_sha256"])
    return vr.get("verdict") != "VERIFIED" and bool(vr.get("problems")), vr


def P03_15():
    g = good_native()
    v = _validator()
    if v is None or g["o"]["refused"]:
        return False, {"validator": "absent" if v is None else "no evidence"}
    vr = v(str(g["o"]["out"]), supplement_sha256="b" * 64)
    return vr.get("verdict") != "VERIFIED", vr


def P04_01():
    g = good_native()
    _native, R = _o2()
    sup = json.loads(Path(g["sp"]).read_text())
    cmds = [(c.get("timeout_s"), c.get("memory_bound", "absent")) for c in sup.get("commands", [])]
    nd = json.loads((g["o"]["out"] / "native.json").read_text()) if not g["o"]["refused"] else {}
    q = nd.get("resource_qualification")
    ok = cmds == [(900, None)] * 3 and bool(q) and R.LIMITS == {"timeout_s": 900, "memory_mib": 4096, "stack_bytes": 512 * 1024 * 1024}
    return ok, {"commands": cmds, "resource_qualification": q, "replay_limits": R.LIMITS}


# ------------------------------------------------------------------ aggregation and sealing
def P05_A():
    r = ref_run(2)
    out = r["out"]
    m = out / "SHA256SUMS"
    if not m.is_file():
        return False, {"manifest": "absent"}
    listed = {}
    for ln in m.read_text().splitlines():
        h, p = ln.split("  ", 1)
        listed[p] = h
    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.relative_to(out).as_posix() != "SHA256SUMS")
    nested = [p for p in ("comparison/SHA256SUMS", "native/SHA256SUMS") if p in listed]
    ok = sorted(listed) == files and all(sha(out / p) == h for p, h in listed.items()) and len(nested) == 2
    return ok, {"nested_listed": nested, "unlisted": sorted(set(files) - set(listed))[:5], "files": len(files)}


def P05_B():
    sc = reference(2); sc["symlink"] = True
    r = run_procedure(sc)
    return r["result"] != "PASS" and r["exit"] != 0 and not r["printed_pass"], brief(r)


def P05_C():
    r = run_procedure(reference(2), tar_fails=True)
    explicit = "archive" in (r["stdout"] + r["stderr"]).lower() and ("fail" in (r["stdout"] + r["stderr"]).lower())
    return not r["printed_pass"] and r["exit"] != 0 and explicit, brief(r)


def P05_D():
    sc = reference(2); sc["validate_verdict"] = "INCONSISTENT"
    r = run_procedure(sc)
    return r["result"] == "FAIL" and not r["printed_pass"], brief(r, "S04-VALIDATE")


def P05_E():
    sc = reference(2); sc["o2_controls_passed"] = 44
    r = run_procedure(sc)
    return r["result"] == "FAIL" and not r["printed_pass"], brief(r, "S07-O2-CONTROLS")


def P05_F():
    p = TREE / O2REL / "procedure.py"
    if not p.is_file():
        return False, {"procedure_checker": "absent"}
    ref = ref_run(2)["out"] / "stages.tsv"
    rows = ref.read_text().splitlines()
    res = {}
    cases = {"omitted": rows[:3] + rows[4:], "duplicated": rows + [rows[2]], "unknown": rows + ["S99-UNKNOWN\t0\t0\tPASS\tx"],
             "contradiction": [rows[0]] + ["\t".join([rows[1].split("\t")[0], "0", "1", "PASS", "x"])] + rows[2:]}
    for name, rr in cases.items():
        f = Path(tempfile.mkdtemp(dir=TMP)) / "stages.tsv"
        f.write_text("\n".join(rr) + "\n")
        cp = subprocess.run([REAL_PY, "-I", str(p), "stages", str(f), "--pass", "2"], capture_output=True, text=True)
        res[name] = {"exit": cp.returncode, "tail": (cp.stdout + cp.stderr).strip()[-160:]}
    return all(v["exit"] == 1 for v in res.values()), res


# ------------------------------------------------------------------ summary
_FAULTS: dict = {}
LONG = "stand-in rejection diagnostic " + "x" * 370 + " END-OF-DIAGNOSTIC"


def fault_evidence():
    if "out" in _FAULTS:
        return _FAULTS["out"]
    p = str(TREE / O2REL)
    if p not in sys.path:
        sys.path.insert(0, p)
    from o2study.corpus import load
    from o2study.runner import run
    from o2study import synthetic
    entries = load(TREE)[1]
    sd = synthetic.prepare(Path(tempfile.mkdtemp(dir=TMP)) / "s", entries, scenario="faults")
    plan = json.loads((sd / "plan.json").read_text())
    wrong = next(e for e in entries if e.path.endswith("simple_add.challenge-wrong.ndjson"))
    s, c = synthetic.oxilean_report(wrong.export, {"Nat.add": ("rejected", LONG)})
    plan["oxilean"][wrong.sha256] = {"stdout": s, "stderr": "", "exit": c}
    (sd / "plan.json").write_text(json.dumps(plan))
    out = Path(tempfile.mkdtemp(dir=TMP)) / "evidence"
    run(out, root=TREE, synthetic_dir=sd, timeout_s=2)
    _FAULTS["out"] = out
    return out


def report(native_dir=None, digest=None) -> tuple[int, str, str]:
    out = Path(tempfile.mkdtemp(dir=TMP)) / "summary.md"
    base = [REAL_PY, "-I", str(TREE / O2REL / "o2.py"), "report", str(fault_evidence()), "--synthetic", "--out", str(out)]
    argv = base + (["--native", str(native_dir), "--native-supplement-sha256", digest] if native_dir else [])
    cp = subprocess.run(argv, capture_output=True, text=True)
    if cp.returncode == 2 and "unrecognized arguments" in cp.stderr and native_dir:  # 1d8b0ce's interface: --native only
        cp = subprocess.run(base + ["--native", str(native_dir)], capture_output=True, text=True)
    return cp.returncode, out.read_text() if out.is_file() else "", (cp.stdout + cp.stderr)[-300:]


def P06_A():
    code, md, tail = report()
    return code == 0 and LONG in md, {"exit": code, "verbatim": LONG in md, "tail": tail}


def P06_B():
    d, g = _tampered_copy(lambda d: (d / "RLT001" / "stdout.bin").write_text("altered\n"))
    if d is None:
        return False, {"native": "no evidence"}
    code, md, tail = report(d, g["doc"]["supplement_sha256"])
    return code != 0 and not md, {"exit": code, "summary_written": bool(md), "tail": tail}


def P06_C():
    g = good_native()
    if g["o"]["refused"]:
        return False, g["o"]
    code, md, tail = report(g["o"]["out"], g["doc"]["supplement_sha256"])
    sec = md.split("## Native source companion")[-1] if "## Native source companion" in md else ""
    return code == 0 and bool(sec) and "validated" in sec.lower(), {"exit": code, "section": sec[:300], "tail": tail}


def P06_D():
    code, md, tail = report()
    s = json.loads((fault_evidence() / "summary.json").read_text())

    def line(k):
        return "Row classes: " + ", ".join(f"{a} {b}" for a, b in sorted(s[k]["classes"].items())) + "."
    ok = code == 0 and "## Primary matrix" in md and "## Sensitivity matrix" in md and \
        md.split("## Sensitivity matrix")[0].count(line("primary")) == 1 and line("sensitivity") in md.split("## Sensitivity matrix")[1]
    return ok, {"exit": code, "primary": line("primary"), "sensitivity": line("sensitivity")}


CONTROLS = {
    "C1-REF2": C1_REF2, "C1-REF1": C1_REF1,
    "P01-A": lambda: _suite_case("rltrv", "S14-RLTRV-SUITE", exits={"suite_rltrv": 1}),
    "P01-B": lambda: _suite_case("sdk", "S15-SDK-SUITE", logs={"sdk": suite_log(139, truncate=True)}),
    "P01-C": lambda: _suite_case("studio", "S16-STUDIO-SUITE", logs={"studio": ""}),
    "P01-D": lambda: _suite_case("rltrv", "S14-RLTRV-SUITE", logs={"rltrv": suite_log(285, [RV_SKIP], duplicate=True)}),
    "P01-E": lambda: _suite_case("rltrv", "S14-RLTRV-SUITE", logs={"rltrv": suite_log(285, [RV_SKIP], fail=True)}),
    "P01-F": lambda: _suite_case("rltrv", "S14-RLTRV-SUITE", logs={"rltrv": suite_log(285, [RV_SKIP], skipped_claim=2)}),
    "P01-G": lambda: _suite_case("rltrv", "S14-RLTRV-SUITE", logs={"rltrv": suite_log(285, [RV_SKIP, "RLT_SDK_OXILEAN_VERIFY not set (OxiLean is optional)"])}),
    "P01-H": P01_H,
    "P02-A": P02_A, "P02-B": P02_B, "P02-C": P02_C, "P02-D": P02_D, "P02-E": P02_E, "P02-K": P02_K,
    "P03-01": P03_01, "P03-02": P03_02, "P03-03": P03_03, "P03-04": P03_04, "P03-05": P03_05, "P03-06": P03_06,
    "P03-07": P03_07, "P03-08": P03_08, "P03-09": P03_09, "P03-10": P03_10, "P03-11": P03_11, "P03-12": P03_12,
    "P03-13": P03_13, "P03-14": P03_14, "P03-15": P03_15, "P04-01": P04_01,
    "P05-A": P05_A, "P05-B": P05_B, "P05-C": P05_C, "P05-D": P05_D, "P05-E": P05_E, "P05-F": P05_F,
    "P06-A": P06_A, "P06-B": P06_B, "P06-C": P06_C, "P06-D": P06_D,
}


def main(argv=None) -> int:
    global TREE, RLT_ROOT
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rlt-root")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    TREE, RLT_ROOT = Path(a.tree).resolve(), a.rlt_root
    head = subprocess.run(["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    ids = a.only or list(CONTROLS)
    passed = 0
    with open(a.out, "w") as f:
        for cid in ids:
            try:
                ok, obs = CONTROLS[cid]()
                res = "PASS" if ok else "FAIL"
            except Exception:
                res, obs = "ERROR", {"traceback": traceback.format_exc()[-1200:]}
            passed += res == "PASS"
            f.write(json.dumps({"id": cid, "result": res, "observed": obs}, sort_keys=True, default=str) + "\n")
            print(f"{cid:8s} {res}", flush=True)
        f.write(json.dumps({"summary": {"tree": head, "controls": len(ids), "passed": passed,
                                        "harness_sha256": sha(__file__), "stub_sha256": sha(HERE / "stub.py")}}) + "\n")
    print(f"{passed}/{len(ids)} controls passed on {head}")
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if passed == len(ids) else 1


if __name__ == "__main__":
    sys.exit(main())
