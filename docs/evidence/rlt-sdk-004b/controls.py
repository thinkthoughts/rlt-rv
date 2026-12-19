"""RLT-SDK-004B controls B1-01 … B5-15, run against one target (the baseline or the candidate).

    PYTHON -I controls.py --target {baseline,candidate} --roster controls-roster.json --out RESULTS.json \
        [--rlt-root BUILT_RLT_AT_SDK_PIN] [--repo CHECKOUT] [--peer-bin BASELINE_VENV_BIN]

Run it with the target's own interpreter: rlt-rv, rlt-sdk and the CLIs are imported and executed from that
installation. Every fixture is synthetic and domain-neutral and lives in a fresh temporary directory.

Each control reduces its observations to one outcome token; the control PASSES only when the token equals the
registered expectation for this target. Controls registered N/A for the target are recorded NOT_APPLICABLE.
A prerequisite that is missing (no kernel, no peer installation) records UNAVAILABLE: never a pass.
Exit status: 0 every applicable control passed; 1 a control failed or errored; 3 a control was unavailable;
2 usage error. The roster's control IDs must equal the harness's exactly (a roster mismatch is a failure).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

CONTROLS: dict = {}


def control(cid):
    def wrap(fn):
        assert cid not in CONTROLS, cid
        CONTROLS[cid] = fn
        return fn
    return wrap


BIN = Path(sys.executable).parent
CTX: dict = {}


class Unavailable(Exception):
    pass


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def rv(*args, cwd=None, bin_dir=None, env=None):
    exe = str((bin_dir or BIN) / "rlt-rv")
    cp = subprocess.run([exe, *map(str, args)], cwd=cwd, capture_output=True, text=True, timeout=600, env=env)
    return {"argv": ["rlt-rv", *map(str, args)], "exit": cp.returncode, "stdout": cp.stdout[-2500:], "stderr": cp.stderr[-2500:]}


PY_PASS = ["{python}", "-c", "print('RESULT PASS')"]
PY_FAIL = ["{python}", "-c", "raise SystemExit(1)"]


def claims(*cs) -> str:
    return json.dumps({"schema": "rlt-rv/compliance/v1", "claims": list(cs)})


def claim(rid="R-1", status="PASS"):
    return {"requirement": rid, "status": status, "evidence": "evidence/e.txt"}


def submission(tmp: Path, name: str, compliance_text: str) -> Path:
    sub = tmp / f"sub-{name}"
    (sub / "evidence").mkdir(parents=True)
    (sub / "evidence" / "e.txt").write_text("synthetic evidence\n")
    (sub / "compliance.json").write_text(compliance_text)
    (sub / "SHA256SUMS").write_text("".join(f"{sha(p.read_bytes())}  {p.relative_to(sub).as_posix()}\n"
                                            for p in sorted(sub.rglob("*")) if p.is_file()))
    return sub


def workspace(tmp: Path, reqs=None, checks=None, subs=None, *, reqs_text=None, checks_text=None, bin_dir=None):
    """Build a workspace through the CLI; returns (path, log). Raw texts allow hostile registries."""
    ws, log = tmp / "ws", []
    log.append(rv("init", ws, "--title", "control", bin_dir=bin_dir))
    if reqs is not None or reqs_text is not None:
        (tmp / "reqs.json").write_text(reqs_text if reqs_text is not None else
                                       json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": reqs}))
        log.append(rv("-w", ws, "import", "requirements", tmp / "reqs.json", bin_dir=bin_dir))
    if checks is not None or checks_text is not None:
        d = tmp / "checks"
        d.mkdir(exist_ok=True)
        (d / "checks.json").write_text(checks_text if checks_text is not None else
                                       json.dumps({"schema": "rlt-rv/checks/v1", "checks": checks, "assets": []}))
        log.append(rv("-w", ws, "import", "checks", d / "checks.json", bin_dir=bin_dir))
    for name, text in (subs or {}).items():
        log.append(rv("-w", ws, "import", "submission", submission(tmp, name, text), "--reviewer", name, bin_dir=bin_dir))
    return ws, log


def recon(ws: Path) -> dict:
    return json.loads((ws / "reports" / "reconciliation.json").read_text())


def refused(r: dict, code: str) -> bool:
    return r["exit"] == 2 and code in (r["stderr"] + r["stdout"])


def ONE_REQ(mandatory=True):
    return [{"id": "R-1", "mandatory": mandatory}]


# =================================================================== B1 strict JSON

def _dup_mandatory(tmp, first, second):
    ws = tmp / "ws"
    rv("init", ws)
    (tmp / "reqs.json").write_text('{"schema":"rlt-rv/requirements/v1","requirements":[{"id":"R-1","mandatory":%s,"mandatory":%s}]}'
                                   % (json.dumps(first), json.dumps(second)))
    r = rv("-w", ws, "import", "requirements", tmp / "reqs.json")
    if refused(r, "JSON_DUPLICATE_KEY"):
        return "REFUSED_EXIT2:JSON_DUPLICATE_KEY", r
    if r["exit"] == 0:
        got = json.loads((ws / "requirements" / "requirements.json").read_text())["requirements"][0]["mandatory"]
        return ("ACCEPTED_LAST_WINS" if got == second else f"ACCEPTED_OTHER:{got}"), r
    return f"OTHER_EXIT{r['exit']}", r


@control("B1-01")
def b1_01(tmp):
    return _dup_mandatory(tmp, True, False)


@control("B1-02")
def b1_02(tmp):
    return _dup_mandatory(tmp, False, True)


def _dup_checks(tmp, first, second, nested=False):
    if nested:
        text = ('{"schema":"rlt-rv/checks/v1","assets":[],"checks":{"R-1":[{"engine":"command","argv":%s,"argv":%s}]}}'
                % (json.dumps(first), json.dumps(second)))
    else:
        text = ('{"schema":"rlt-rv/checks/v1","assets":[],"checks":{"R-1":[{"engine":"command","argv":%s}],"R-1":[{"engine":"command","argv":%s}]}}'
                % (json.dumps(first), json.dumps(second)))
    ws, log = workspace(tmp, ONE_REQ(), checks_text=text, subs={"rev-a": claims(claim())})
    r = log[2]
    if refused(r, "JSON_DUPLICATE_KEY"):
        return "REFUSED_EXIT2:JSON_DUPLICATE_KEY", r
    if r["exit"] == 0:
        kept = json.loads((ws / "requirements" / "checks.json").read_text())["checks"]["R-1"]
        rr = rv("-w", ws, "reconcile", "--allow-exec")
        obs = {"import": r, "kept": kept, "overall": recon(ws)["overall"]["status"], "reconcile_exit": rr["exit"]}
        return ("ACCEPTED_LAST_WINS" if len(kept) == 1 and kept[0]["argv"] == second else "ACCEPTED_OTHER"), obs
    return f"OTHER_EXIT{r['exit']}", r


@control("B1-03")
def b1_03(tmp):
    return _dup_checks(tmp, PY_FAIL, PY_PASS)


@control("B1-04")
def b1_04(tmp):
    return _dup_checks(tmp, PY_PASS, PY_FAIL)


@control("B1-05")
def b1_05(tmp):
    return _dup_checks(tmp, PY_FAIL, PY_PASS, nested=True)


def _dup_compliance(tmp, text, last_status):
    ws, log = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": text})
    sub = json.loads((ws / "submissions" / "rev-a" / "submission.json").read_text())
    codes = sorted({f["code"] for f in sub["parse_findings"]})
    rr = rv("-w", ws, "reconcile", "--allow-exec")
    overall = recon(ws)["overall"]["status"]
    obs = {"import": log[-1], "claims": [c["status"] for c in sub["claims"]], "parse_codes": codes, "overall": overall}
    if not sub["claims"] and "COMPLIANCE_DUPLICATE_KEY" in codes:
        return ("CLAIMS_REFUSED:COMPLIANCE_DUPLICATE_KEY" if overall != "VERIFIED" else "CLAIMS_REFUSED_BUT_VERIFIED"), obs
    if [c["status"] for c in sub["claims"]] == [last_status] or (last_status == "*" and sub["claims"]):
        return "ACCEPTED_LAST_WINS", obs
    return "OTHER", obs


@control("B1-06")
def b1_06(tmp):
    t = '{"schema":"rlt-rv/compliance/v1","claims":[{"requirement":"R-1","status":"FAIL","status":"PASS","evidence":"evidence/e.txt"}]}'
    return _dup_compliance(tmp, t, "PASS")


@control("B1-07")
def b1_07(tmp):
    t = '{"schema":"rlt-rv/compliance/v1","claims":[{"requirement":"R-1","status":"PASS","status":"FAIL","evidence":"evidence/e.txt"}]}'
    return _dup_compliance(tmp, t, "FAIL")


@control("B1-08")
def b1_08(tmp):
    t = ('{"schema":"rlt-rv/compliance/v1","claims":[{"requirement":"R-1","status":"FAIL","evidence":"evidence/e.txt"}],'
         '"claims":[{"requirement":"R-1","status":"PASS","evidence":"evidence/e.txt"}]}')
    return _dup_compliance(tmp, t, "PASS")


@control("B1-09")
def b1_09(tmp):
    ws, _ = workspace(tmp, ONE_REQ())
    (tmp / "adapter.json").write_text('{"name":"first","name":"generic","format":"json","compliance_globs":["compliance.json"]}')
    r = rv("-w", ws, "import", "submission", submission(tmp, "a", claims(claim())), "--reviewer", "rev-a", "--adapter", tmp / "adapter.json")
    if refused(r, "JSON_DUPLICATE_KEY"):
        return "REFUSED_EXIT2:JSON_DUPLICATE_KEY", r
    if r["exit"] == 0:
        name = json.loads((ws / "submissions" / "rev-a" / "submission.json").read_text())["adapter"]["name"]
        return ("ACCEPTED_LAST_WINS" if name == "generic" else "ACCEPTED_OTHER"), r
    return f"OTHER_EXIT{r['exit']}", r


def _inject_dup(path: Path, key: str):
    text = path.read_text()
    old = f'"{key}": '
    assert old in text, (path, key)
    path.write_text(text.replace(old, f'"{key}": "shadowed", {old}', 1))


@control("B1-10")
def b1_10(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim())})
    rv("-w", ws, "reconcile", "--allow-exec")
    _inject_dup(ws / "independent" / "results.json", "schema")
    r = rv("-w", ws, "reconcile", "--cached")
    if refused(r, "JSON_DUPLICATE_KEY"):
        return "REFUSED_EXIT2:JSON_DUPLICATE_KEY", r
    return ("ACCEPTED_LAST_WINS" if r["exit"] == 0 else f"OTHER_EXIT{r['exit']}"), r


@control("B1-11")
def b1_11(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim())})
    _inject_dup(ws / "requirements" / "requirements.json", "schema")
    r = rv("-w", ws, "reconcile", "--allow-exec")
    if refused(r, "JSON_DUPLICATE_KEY"):
        return "REFUSED_EXIT2:JSON_DUPLICATE_KEY", r
    return ("ACCEPTED_LAST_WINS" if r["exit"] == 0 else f"OTHER_EXIT{r['exit']}"), r


@control("B1-12")
def b1_12(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim())})
    rv("-w", ws, "reconcile", "--allow-exec")
    _inject_dup(ws / "reports" / "reconciliation.json", "schema")
    r = rv("-w", ws, "report")
    if refused(r, "JSON_DUPLICATE_KEY"):
        return "REFUSED_EXIT2:JSON_DUPLICATE_KEY", r
    return ("ACCEPTED_LAST_WINS" if r["exit"] == 0 else f"OTHER_EXIT{r['exit']}"), r


@control("B1-13")
def b1_13(tmp):
    out, tokens = {}, set()
    for i, value in enumerate(("NaN", "Infinity", "-Infinity", "1e999")):
        ws = tmp / f"ws{i}"
        rv("init", ws)
        (tmp / f"r{i}.json").write_text('{"schema":"rlt-rv/requirements/v1","requirements":[{"id":"R-1","mandatory":%s}]}' % value)
        r = rv("-w", ws, "import", "requirements", tmp / f"r{i}.json")
        out[value] = r
        tokens.add("REFUSED_EXIT2:JSON_NONFINITE" if refused(r, "JSON_NONFINITE") else "ACCEPTED_NONFINITE" if r["exit"] == 0 else f"OTHER_EXIT{r['exit']}")
    return (tokens.pop() if len(tokens) == 1 else "MIXED:" + ",".join(sorted(tokens))), out


@control("B1-14")
def b1_14(tmp):
    ws = tmp / "ws"
    rv("init", ws)
    (tmp / "r.json").write_text('{"schema":"rlt-rv/requirements/v1","requirements":[')
    r = rv("-w", ws, "import", "requirements", tmp / "r.json")
    return ("REFUSED_EXIT2:INVALID_JSON" if r["exit"] == 2 and "invalid JSON" in r["stderr"] else f"OTHER_EXIT{r['exit']}"), r


@control("B1-15")
def b1_15(tmp):
    ws, log = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS, "timeout": 30.0}]})
    r = log[2]
    return ("ACCEPTED" if r["exit"] == 0 else f"OTHER_EXIT{r['exit']}"), r


@control("B1-16")
def b1_16(tmp):
    from rlt_rv.strictjson import loads
    repo = CTX.get("repo")
    if not repo:
        raise Unavailable("--repo not given")
    roots = ["examples", "tests/data", "spec", "formal", "src/rlt_rv/data", "sdk/src/rlt_sdk", "studio/src/rlt_studio"]
    bad, n = [], 0
    for r in roots:
        for p in sorted((Path(repo) / r).rglob("*")):
            if p.suffix not in (".json", ".ndjson") or not p.is_file():
                continue
            data = p.read_bytes()
            try:
                if p.suffix == ".ndjson":
                    for line in data.splitlines():
                        if line.strip():
                            loads(line)
                else:
                    loads(data)
                n += 1
            except ValueError as exc:
                bad.append(f"{p.relative_to(repo)}: {exc}"[:200])
    return ("ALL_PARSE" if n and not bad else "REFUSED_SOME"), {"files": n, "refused": bad}


@control("B1-17")
def b1_17(tmp):
    import re
    import rlt_rv
    root = Path(rlt_rv.__file__).parent
    exceptions = {  # documented: not ingress, or already strict, or digest-pinned before parsing
        "outcomes.py": "published specification: SHA-256 checked against the pinned digest before parsing",
        "strictjson.py": "the strict reader itself",
        "formal/__init__.py": "generated manifest, compared byte-for-byte with the committed formal artifacts",
        "compare/registry.py": "already strict (own duplicate-key hook, integers only)",
        "compare/sandbox.py": "keep.json generated by the runner inside the sandbox",
        "compare/nsinit.py": "configuration argument passed by the runner itself",
        "correspondence/lean4export.py": "already strict (own duplicate-key and constant hooks)",
        "correspondence/result.py": "already strict for documents; schema read from package data",
        "correspondence/compare.py": "name arrays on the command line (objects refused by the caller's type check)",
        "correspondence/controls.py": "bundled control fixtures read to derive mutants",
    }
    found = {}
    for p in sorted(root.rglob("*.py")):
        rel = p.relative_to(root).as_posix()
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if re.search(r"\bjson\.loads?\(", line):
                found.setdefault(rel, []).append(i)
    unexplained = sorted(set(found) - set(exceptions))
    stale = sorted(set(exceptions) - set(found))
    obs = {"non_strict_sites": found, "unexplained": unexplained, "stale_exceptions": stale, "exceptions": exceptions}
    return ("INVENTORY_MATCHES" if not unexplained and not stale else "INVENTORY_DIFFERS"), obs


@control("B1-18")
def b1_18(tmp):
    repo = CTX.get("repo")
    if not repo:
        raise Unavailable("--repo not given")
    export = Path(repo) / "tests" / "data" / "correspondence" / "RLT001.ndjson"
    (tmp / "left.json").write_text('{"Eq": "FAIL", "Eq": "PASS"}')
    (tmp / "right.json").write_text('{"Eq": "PASS"}')
    cp = subprocess.run([sys.executable, "-I", "-m", "rlt_rv.correspondence", str(export), str(export), "--left-outcomes", str(tmp / "left.json"),
                         "--right-outcomes", str(tmp / "right.json"), "--out", str(tmp / "out.json")], capture_output=True, text=True, timeout=300, cwd=tmp)
    obs = {"exit": cp.returncode, "stdout": cp.stdout[-800:], "stderr": cp.stderr[-800:]}
    if cp.returncode == 2 and "JSON_DUPLICATE_KEY" in cp.stdout + cp.stderr:
        return "REFUSED_EXIT2:JSON_DUPLICATE_KEY", obs
    return ("ACCEPTED_LAST_WINS" if cp.returncode != 2 else "OTHER_EXIT2"), obs


# =================================================================== B2 roster binding

def _two_reqs(tmp, bin_dir=None):
    reqs = [{"id": "R-1", "mandatory": True}, {"id": "R-2", "mandatory": True}]
    return workspace(tmp, reqs, {"R-1": [{"engine": "command", "argv": PY_PASS}], "R-2": [{"engine": "command", "argv": PY_PASS}]},
                     {"rev-a": claims(claim("R-1"), claim("R-2"))}, bin_dir=bin_dir)


def _pins(ws):
    return sha((ws / "requirements" / "requirements.json").read_bytes()), sha((ws / "requirements" / "checks.json").read_bytes())


def _usage(r):
    return r["exit"] == 2 and "unrecognized arguments" in r["stderr"]


def _refused_before(ws, r, before_results, code):
    after = (ws / "independent" / "results.json").read_bytes() if (ws / "independent" / "results.json").exists() else None
    logs = list((ws / "independent" / "logs").glob("*")) if (ws / "independent" / "logs").exists() else []
    if _usage(r):
        return "USAGE_ERROR"
    if r["exit"] == 2 and code in r["stderr"] and after == before_results and not logs and not (ws / "reports" / "reconciliation.json").exists():
        return "REFUSED_EXIT2_BEFORE_EXECUTION"
    return f"OTHER_EXIT{r['exit']}"


@control("B2-01")
def b2_01(tmp):
    reqs = [{"id": "R-1", "mandatory": True}, {"id": "R-2", "mandatory": True}]
    ws, _ = workspace(tmp, reqs, {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim("R-1"))})
    pin_r, pin_c = _pins(ws)
    (tmp / "narrow.json").write_text(json.dumps({"requirements": [reqs[0]]}))
    rv("-w", ws, "import", "requirements", tmp / "narrow.json", "--replace")
    r = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    return _refused_before(ws, r, None, "ROSTER_MISMATCH"), r


@control("B2-02")
def b2_02(tmp):
    ws, _ = _two_reqs(tmp)
    pin_r, pin_c = _pins(ws)
    r = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    if _usage(r):
        return "USAGE_ERROR", r
    b = recon(ws).get("roster_binding") or {}
    ok = (r["exit"] == 0 and b.get("status") == "BOUND" and b["requirements"]["expected"] == b["requirements"]["observed"] == pin_r
          and b["checks"]["expected"] == b["checks"]["observed"] == pin_c and "roster binding: BOUND" in r["stdout"])
    return ("BOUND" if ok else "OTHER"), {"cli": r, "binding": b}


@control("B2-03")
def b2_03(tmp):
    ws, _ = _two_reqs(tmp)
    pin_r, _ = _pins(ws)
    out, toks = {}, set()
    for bad in (pin_r[:63], "z" * 64, pin_r.upper(), pin_r + "0"):
        r = rv("-w", ws, "reconcile", "--expect-requirements", bad)
        out[bad] = r
        toks.add("USAGE_ERROR" if _usage(r) else "REFUSED_EXIT2" if refused(r, "ROSTER_PIN_MALFORMED") else f"OTHER_EXIT{r['exit']}")
    return (toks.pop() if len(toks) == 1 else "MIXED"), out


@control("B2-04")
def b2_04(tmp):
    ws, _ = _two_reqs(tmp)
    pin_r, pin_c = _pins(ws)
    p = ws / "requirements" / "requirements.json"
    d = json.loads(p.read_text()); d["requirements"] = d["requirements"][:1]; p.write_text(json.dumps(d, indent=2))
    r = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    return _refused_before(ws, r, None, "ROSTER_MISMATCH"), r


@control("B2-05")
def b2_05(tmp):
    ws, _ = _two_reqs(tmp)
    pin_r, pin_c = _pins(ws)
    p = ws / "requirements" / "requirements.json"
    d = json.loads(p.read_text()); d["requirements"].append(dict(d["requirements"][0], id="R-3")); p.write_text(json.dumps(d, indent=2))
    r = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    return _refused_before(ws, r, None, "ROSTER_MISMATCH"), r


@control("B2-06")
def b2_06(tmp):
    ws, _ = _two_reqs(tmp)
    p = ws / "requirements" / "requirements.json"
    d = json.loads(p.read_text()); d["requirements"].append(dict(d["requirements"][0])); p.write_text(json.dumps(d, indent=2))
    pin_r, pin_c = _pins(ws)  # the pin matches the duplicated roster's bytes
    r = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    return _refused_before(ws, r, None, "ROSTER_INVALID"), r


@control("B2-07")
def b2_07(tmp):
    ws, _ = _two_reqs(tmp)
    pin_r, pin_c = _pins(ws)
    p = ws / "requirements" / "checks.json"
    d = json.loads(p.read_text()); d["checks"]["R-2"] = [{"engine": "command", "argv": PY_FAIL}]; p.write_text(json.dumps(d, indent=2))
    r = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    return _refused_before(ws, r, None, "ROSTER_MISMATCH"), r


@control("B2-08")
def b2_08(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), None, {"rev-a": claims(claim())})
    pin_r = sha((ws / "requirements" / "requirements.json").read_bytes())
    r = rv("-w", ws, "reconcile", "--expect-requirements", pin_r, "--expect-checks", "0" * 64)
    return ("USAGE_ERROR" if _usage(r) else "REFUSED_EXIT2" if refused(r, "ROSTER_ABSENT") else f"OTHER_EXIT{r['exit']}"), r


@control("B2-09")
def b2_09(tmp):
    ws, _ = _two_reqs(tmp)
    pin_r, _ = _pins(ws)
    r = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r)
    if _usage(r):
        return "USAGE_ERROR", r
    b = recon(ws).get("roster_binding") or {}
    ok = r["exit"] == 0 and b.get("status") == "PARTIAL" and not b["checks"]["pinned"] and "not independently roster-bound" in r["stdout"]
    return ("PARTIAL" if ok else "OTHER"), {"cli": r, "binding": b}


def _legacy_outputs(tmp, bin_dir):
    """Deterministic legacy (unpinned) reconciliation and report outputs of one synthetic workspace."""
    ws, _ = _two_reqs(tmp, bin_dir=bin_dir)
    a = rv("-w", ws, "reconcile", "--allow-exec", bin_dir=bin_dir)
    b = rv("-w", ws, "report", bin_dir=bin_dir)
    files = {n: (ws / "reports" / n).read_bytes() for n in ("reconciliation.json", "matrix.tsv", "matrix.md", "assessment.json", "assessment.md")}
    return ws, {"reconcile": (a["exit"], a["stdout"]), "report": (b["exit"], b["stdout"])}, files


@control("B2-10")
def b2_10(tmp):
    peer = CTX.get("peer_bin")
    if not peer:
        raise Unavailable("--peer-bin (baseline installation) not given")
    (tmp / "c").mkdir(); (tmp / "b").mkdir()
    wc, oc, fc = _legacy_outputs(tmp / "c", None)
    wb, ob, fb = _legacy_outputs(tmp / "b", Path(peer))

    def norm(d, ws):  # the workspace path differs between the two runs; nothing else may
        return {k: v.replace(str(ws).encode(), b"<WS>") if isinstance(v, bytes) else v for k, v in d.items()}
    fcn, fbn = norm(fc, wc), norm(fb, wb)
    differ = sorted(k for k in fcn if fcn[k] != fbn[k])
    so = {k: (v[0], v[1].replace(str(wc), "<WS>")) for k, v in oc.items()}
    sb = {k: (v[0], v[1].replace(str(wb), "<WS>")) for k, v in ob.items()}
    ok = not differ and so == sb and b"roster_binding" not in fc["reconciliation.json"]
    return ("BYTES_IDENTICAL_TO_BASELINE" if ok else "DIFFERS"), {"files_differ": differ, "stdout_equal": so == sb,
                                                                   "digests": {k: sha(v) for k, v in fcn.items()}}


@control("B2-11")
def b2_11(tmp):
    ws, _ = _two_reqs(tmp)
    pin_r, pin_c = _pins(ws)
    rv("-w", ws, "reconcile", "--allow-exec")
    before = (ws / "independent" / "results.json").read_bytes()
    rec_before = (ws / "reports" / "reconciliation.json").read_bytes()
    logs_before = sorted(p.name for p in (ws / "independent" / "logs").glob("*"))
    (tmp / "narrow.json").write_text(json.dumps({"requirements": [{"id": "R-1", "mandatory": True}]}))
    rv("-w", ws, "import", "requirements", tmp / "narrow.json", "--replace")
    r = rv("-w", ws, "reconcile", "--cached", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    if _usage(r):
        return "USAGE_ERROR", r
    same = ((ws / "independent" / "results.json").read_bytes() == before and (ws / "reports" / "reconciliation.json").read_bytes() == rec_before
            and sorted(p.name for p in (ws / "independent" / "logs").glob("*")) == logs_before)
    return ("REFUSED_EXIT2_BEFORE_EXECUTION" if refused(r, "ROSTER_MISMATCH") and same else f"OTHER_EXIT{r['exit']}"), r


@control("B2-12")
def b2_12(tmp):
    from rlt_rv import reconcile as R
    from rlt_rv.workspace import Workspace
    if not hasattr(R, "bind_roster"):
        return "NO_BINDING_API", {}
    ws_path, _ = _two_reqs(tmp)
    pin_r, pin_c = _pins(ws_path)
    ws = Workspace.open(ws_path) if hasattr(Workspace, "open") else None
    if ws is None:
        from rlt_rv.cli import _ws  # the CLI's own way of opening a workspace
        ws = _ws(argparse.Namespace(workspace=str(ws_path)))
    binding = R.bind_roster(ws, pin_r, pin_c)
    # after the pin check, rewrite both registries on disk: the reconciliation must use the pinned bytes
    (ws_path / "requirements" / "requirements.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1",
                                                                             "requirements": [{"id": "R-9", "title": "", "mandatory": False}]}))
    (ws_path / "requirements" / "checks.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": {}, "assets": {}}))
    doc = R.reconcile(ws, allow_exec=True, roster_binding=binding)
    ids = [r["id"] for r in doc["requirements"]]
    ok = (ids == ["R-1", "R-2"] and doc["inputs"]["requirements_sha256"] == pin_r and doc["inputs"]["checks_sha256"] == pin_c
          and doc["overall"]["status"] == "VERIFIED")
    return ("SNAPSHOT_USED" if ok else "FILE_REREAD"), {"ids": ids, "inputs": {k: doc["inputs"][k] for k in ("requirements_sha256", "checks_sha256")},
                                                          "overall": doc["overall"]["status"]}


@control("B2-13")
def b2_13(tmp):
    (tmp / "p").mkdir(); (tmp / "u").mkdir()
    ws, _ = _two_reqs(tmp / "p")
    pin_r, pin_c = _pins(ws)
    rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    rp = rv("-w", ws, "report")
    a = json.loads((ws / "reports" / "assessment.json").read_text())
    md = (ws / "reports" / "assessment.md").read_text()
    wu, _ = _two_reqs(tmp / "u")
    rv("-w", wu, "reconcile", "--allow-exec")
    rv("-w", wu, "report")
    au = json.loads((wu / "reports" / "assessment.json").read_text())
    mdu = (wu / "reports" / "assessment.md").read_text()
    ok = (rp["exit"] == 0 and a.get("roster_binding", {}).get("status") == "BOUND" and "Roster binding: **BOUND**" in md
          and "roster_binding" not in au and "Roster binding" not in mdu)
    return ("BINDING_REPORTED" if ok else "OTHER"), {"pinned": a.get("roster_binding"), "unpinned_has_binding": "roster_binding" in au}


# =================================================================== B3 interrupted checks

def _cmd(tmp, specs_by_req, claim_status="FAIL"):
    reqs = [{"id": rid, "mandatory": True} for rid in specs_by_req]
    ws, _ = workspace(tmp, reqs, specs_by_req, {"rev-a": claims(*(claim(rid, claim_status) for rid in specs_by_req))})
    rv("-w", ws, "reconcile", "--allow-exec")
    d = recon(ws)
    return ws, d


def _kill(sig):
    return ["{python}", "-c", f"import os, signal; print('RESULT PASS', flush=True); os.kill(os.getpid(), signal.{sig})"]


def _b3_single(tmp, argv, timeout=None, claim_status="FAIL"):
    spec = {"engine": "command", "argv": argv}
    if timeout:
        spec["timeout"] = timeout
    ws, d = _cmd(tmp, {"R-1": [spec]}, claim_status)
    row = d["requirements"][0]
    return f"{row['independent']['status']};overall={d['overall']['status']}", {"runs": row["independent"]["runs"], "overall": d["overall"]["status"]}


@control("B3-01")
def b3_01(tmp):
    return _b3_single(tmp, _kill("SIGKILL"))


@control("B3-02")
def b3_02(tmp):
    return _b3_single(tmp, _kill("SIGTERM"))


@control("B3-03")
def b3_03(tmp):
    return _b3_single(tmp, _kill("SIGSEGV"))


@control("B3-04")
def b3_04(tmp):
    return _b3_single(tmp, PY_FAIL)


@control("B3-05")
def b3_05(tmp):
    return _b3_single(tmp, ["{python}", "-c", "import time; print('RESULT PASS', flush=True); time.sleep(30)"], timeout=2)


@control("B3-06")
def b3_06(tmp):
    return _b3_single(tmp, ["/nonexistent/rlt-sdk-004b-control-tool"])


@control("B3-07")
def b3_07(tmp):
    ws, d = _cmd(tmp, {"R-1": [{"engine": "command", "argv": PY_FAIL}, {"engine": "command", "argv": _kill("SIGKILL")}]})
    row = d["requirements"][0]
    return f"{row['independent']['status']};overall={d['overall']['status']}", {"runs": [(x["status"], x["detail"]) for x in row["independent"]["runs"]]}


@control("B3-08")
def b3_08(tmp):
    ws, d = _cmd(tmp, {"R-1": [{"engine": "command", "argv": PY_PASS}], "R-2": [{"engine": "command", "argv": _kill("SIGKILL")}]}, "PASS")
    r2 = next(r for r in d["requirements"] if r["id"] == "R-2")
    g4 = next(g for g in d["overall"]["gates"] if g["id"] == "G4")
    return f"{r2['independent']['status']};overall={d['overall']['status']}", {"R-2": r2["consolidated"], "G4_failing": g4["failing"]}


def _lake(tmp, body):
    lake = tmp / "lake-standin"
    lake.write_text("#!/bin/sh\n" + body)
    lake.chmod(0o755)
    return str(lake)


def _b3_lean(tmp, body):
    ws, _ = workspace(tmp, ONE_REQ(), None, {"rev-a": claims(claim("R-1", "FAIL"))})
    (ws / "proj").mkdir()
    (ws / "proj" / "Main.lean").write_text("-- synthetic\n")
    d = tmp / "checks"
    d.mkdir(exist_ok=True)
    (d / "checks.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "assets": [],
                                               "checks": {"R-1": [{"engine": "lean", "project": "proj", "file": "Main.lean", "lake": _lake(tmp, body)}]}}))
    rv("-w", ws, "import", "checks", d / "checks.json")
    rv("-w", ws, "reconcile", "--allow-exec")
    run = recon(ws)["requirements"][0]["independent"]["runs"][0]
    return run["status"], {"detail": run["detail"]}


@control("B3-09")
def b3_09(tmp):
    return _b3_lean(tmp, "echo 'no errors'\nkill -9 $$\n")


@control("B3-10")
def b3_10(tmp):
    return _b3_lean(tmp, "echo 'error: synthetic'\nexit 1\n")


@control("B3-11")
def b3_11(tmp):
    ws, d = _cmd(tmp, {"R-1": [{"engine": "command", "argv": _kill("SIGKILL")}]})
    run = d["requirements"][0]["independent"]["runs"][0]
    res = json.loads((ws / "independent" / "results.json").read_text())["results"]["R-1"]["runs"][0]
    log = (ws / res["log"]).read_text() if res.get("log") else ""
    ok = (res.get("evidence", {}).get("process") == {"exit": -9, "signal": "SIGKILL"} and "--- exit -9" in log
          and "SIGKILL" in run["detail"] and "RESULT PASS" in log)
    return ("RAW_KEPT" if ok else "NOT_KEPT"), {"evidence": res.get("evidence"), "detail": run["detail"], "log_tail": log[-200:]}


# =================================================================== B4 exit mapping

def _three(tmp):
    out = {}
    for name, argv, st in (("verified", PY_PASS, "PASS"), ("fail", PY_FAIL, "FAIL"), ("incomplete", ["/nonexistent/tool"], "PASS")):
        (tmp / name).mkdir()
        ws, _ = workspace(tmp / name, ONE_REQ(), {"R-1": [{"engine": "command", "argv": argv}]}, {"rev-a": claims(claim("R-1", st))})
        out[name] = ws
    return out


def _codes(ws_map, cmd, *opts):
    codes, overall = [], []
    for name in ("verified", "fail", "incomplete"):
        ws = ws_map[name]
        if cmd == "report" and not (ws / "reports" / "reconciliation.json").exists():
            rv("-w", ws, "reconcile", "--allow-exec")
        r = rv("-w", ws, cmd, *(["--allow-exec"] if cmd == "reconcile" else []), *opts)
        if _usage(r):
            return "USAGE_ERROR", None
        codes.append(r["exit"])
        overall.append(recon(ws)["overall"]["status"])
    if overall != ["VERIFIED", "FAIL", "INCOMPLETE"]:
        return "FIXTURE_UNEXPECTED:" + ",".join(overall), codes
    return "/".join(map(str, codes)), codes


@control("B4-01")
def b4_01(tmp):
    tok, codes = _codes(_three(tmp), "reconcile", "--verdict-exit")
    return tok, {"codes": codes}


@control("B4-02")
def b4_02(tmp):
    tok, codes = _codes(_three(tmp), "report", "--verdict-exit")
    return tok, {"codes": codes}


@control("B4-03")
def b4_03(tmp):
    m = _three(tmp)
    t1, c1 = _codes(m, "reconcile")
    t2, c2 = _codes(m, "report")
    return (t1 if t1 == t2 else f"{t1}|{t2}"), {"reconcile": c1, "report": c2}


def _validation_error_ws(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]},
                      {"rev-a": claims(claim("R-1"), claim("R-UNKNOWN"))})  # a claim for an unregistered requirement: validation error
    return ws


@control("B4-04")
def b4_04(tmp):
    ws = _validation_error_ws(tmp)
    r = rv("-w", ws, "reconcile", "--allow-exec", "--strict", "--verdict-exit")
    if _usage(r):
        return "USAGE_ERROR", r
    d = recon(ws)
    want = {"FAIL": 1, "INCOMPLETE": 3}.get(d["overall"]["status"])
    return ("NONZERO_VERDICT_CODE" if want is not None and r["exit"] == want else f"OTHER_EXIT{r['exit']}"), {"exit": r["exit"], "overall": d["overall"]["status"]}


@control("B4-05")
def b4_05(tmp):
    ws = _validation_error_ws(tmp)
    r = rv("-w", ws, "reconcile", "--allow-exec", "--strict")
    return str(r["exit"]), r


def _report_after_edit(tmp, edit):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_FAIL}]}, {"rev-a": claims(claim("R-1", "FAIL"))})
    rv("-w", ws, "reconcile", "--allow-exec")
    p = ws / "reports" / "reconciliation.json"
    d = json.loads(p.read_text())
    edit(d)
    p.write_text(json.dumps(d, indent=2, sort_keys=True))
    before = (ws / "reports" / "assessment.json").exists()
    r = rv("-w", ws, "report", "--verdict-exit")
    if _usage(r):
        return "USAGE_ERROR", r
    return ("REFUSED_EXIT2" if r["exit"] == 2 and not before and not (ws / "reports" / "assessment.json").exists() else f"OTHER_EXIT{r['exit']}"), r


@control("B4-06")
def b4_06(tmp):
    return _report_after_edit(tmp, lambda d: d["overall"].__setitem__("status", "PASSED"))


@control("B4-07")
def b4_07(tmp):
    def forge(d):  # claim VERIFIED while the rows say VERIFIED_FAIL
        d["overall"]["status"], d["overall"]["rule"] = "VERIFIED", "O2"
    return _report_after_edit(tmp, forge)


@control("B4-08")
def b4_08(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim())})
    a = rv("-w", ws, "report", "--verdict-exit")
    rv("-w", ws, "reconcile", "--allow-exec")
    (ws / "reports" / "reconciliation.json").write_text('{"overall": {"status": "VERIFIED"')
    b = rv("-w", ws, "report", "--verdict-exit")
    if _usage(a) or _usage(b):
        return "USAGE_ERROR", {}
    return ("REFUSED_EXIT2" if a["exit"] == 2 and b["exit"] == 2 else f"OTHER_EXIT{a['exit']},{b['exit']}"), {"missing": a, "malformed": b}


@control("B4-09")
def b4_09(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim())})
    rv("-w", ws, "reconcile", "--allow-exec")
    c = rv("-w", ws, "reconcile", "--cached", "--verdict-exit")
    if _usage(c):
        return "USAGE_ERROR", c
    oc = recon(ws)["overall"]
    (tmp / "w2").mkdir()
    ws2, _ = workspace(tmp / "w2", ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim())})
    n = rv("-w", ws2, "reconcile", "--no-checks", "--verdict-exit")
    on = recon(ws2)["overall"]
    return f"{c['exit']}/{n['exit']}", {"cached": (oc["status"], [g["id"] for g in oc["gates"] if not g["holds"]]),
                                        "none": (on["status"], [g["id"] for g in on["gates"] if not g["holds"]])}


@control("B4-10")
def b4_10(tmp):
    m = _three(tmp)
    a = [rv("-w", m[n], "reconcile", "--allow-exec", "--verdict-exit")["exit"] for n in ("verified", "fail", "incomplete")]
    b = [rv("-w", m[n], "report", "--verdict-exit")["exit"] for n in ("verified", "fail", "incomplete")]
    if 2 in a and 2 in b and len(set(a)) == 1:
        return "USAGE_ERROR", {"reconcile": a, "report": b}
    return ("AGREE" if a == b == [0, 1, 3] else "DISAGREE"), {"reconcile": a, "report": b}


@control("B4-11")
def b4_11(tmp):
    ws, _ = workspace(tmp, ONE_REQ(), {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": claims(claim())})
    r = rv("-w", ws, "reconcile", "--verdict-exit", "--expect-requirements", "not-a-digest")
    return ("USAGE_ERROR" if _usage(r) else "REFUSED_EXIT2" if refused(r, "ROSTER_PIN_MALFORMED") else f"OTHER_EXIT{r['exit']}"), r


# =================================================================== B5 RLT.check

def _rlt_root():
    root = CTX.get("rlt_root")
    if not root:
        raise Unavailable("--rlt-root (built RLT at the SDK pin) not given")
    return root


def _cert(name):
    from rlt_sdk.workspace.examples import material
    return material("arithmetic", f"proofs/{name}.rlt")


def _real(tmp, data: bytes | None, name="p.rlt"):
    from rlt_sdk import RLT
    p = tmp / name
    if data is not None:
        p.write_bytes(data)
    r = RLT(_rlt_root()).check(p)[0]
    return r.verdict, {"exit": r.exit, "report_head": r.report[:300], "detail": getattr(r, "detail", None)}


@control("B5-01")
def b5_01(tmp):
    return _real(tmp, _cert("thirty"))


@control("B5-02")
def b5_02(tmp):
    return _real(tmp, _cert("thirty-altered"))


@control("B5-03")
def b5_03(tmp):
    return _real(tmp, None, "absent.rlt")


def _standin(tmp, body: str, timeout=None):
    """Run RLT.check through a stand-in executable, with the genuine pinned checkout as root."""
    from rlt_sdk import RLT
    exe = tmp / "rlt-standin"
    exe.write_text("#!/bin/sh\n# args: --root ROOT check FILE\nFILE=$4\n" + body)
    exe.chmod(0o755)
    p = tmp / "p.rlt"
    p.write_bytes(b"synthetic\n")
    kw = {"timeout": timeout} if timeout else {}
    r = RLT(_rlt_root(), str(exe), **kw).check(p)[0]
    return r.verdict, {"exit": r.exit, "report": r.report[-400:], "stderr": r.stderr[-200:], "detail": getattr(r, "detail", None)}


def _report(verdict="ACCEPT — unconditional theorem relative to registered axiom set PEANO-ARITH", file='"$FILE"'):
    return ("printf 'RLT check       %s\\n' " + file + "\nprintf 'proof id        X\\nchecked goal    1 = 1\\n'\n"
            f"printf 'verdict         {verdict}\\n'\n")


@control("B5-04")
def b5_04(tmp):
    return _standin(tmp, "exit 0\n")


@control("B5-05")
def b5_05(tmp):
    return _standin(tmp, "printf 'RLT check       %s\\nproof id        X\\n' \"$FILE\"\nexit 0\n")


@control("B5-06")
def b5_06(tmp):
    return _standin(tmp, _report() + _report() + "exit 0\n")


@control("B5-07")
def b5_07(tmp):
    return _standin(tmp, _report() + "printf 'verdict         ACCEPT — again\\n'\nexit 0\n")


@control("B5-08")
def b5_08(tmp):
    return _standin(tmp, _report() + "exit 1\n")


@control("B5-09")
def b5_09(tmp):
    return _standin(tmp, _report("REJECT at step s1 — synthetic") + "exit 0\n")


@control("B5-10")
def b5_10(tmp):
    return _standin(tmp, _report(file="/elsewhere/other.rlt") + "exit 0\n")


@control("B5-11")
def b5_11(tmp):
    return _standin(tmp, _report("PROBABLY — synthetic") + "exit 0\n")


@control("B5-12")
def b5_12(tmp):
    return _standin(tmp, _report() + "kill -9 $$\n")


@control("B5-13")
def b5_13(tmp):
    return _standin(tmp, _report() + "sleep 30\nexit 0\n", timeout=2)


@control("B5-14")
def b5_14(tmp):
    return _standin(tmp, _report("EXPLORATORY — synthetic definitions") + "exit 4\n")


@control("B5-15")
def b5_15(tmp):
    out = {}
    for name, body in (("accept", _report() + "echo diag >&2\nexit 0\n"), ("output_error", "echo partial\necho diag >&2\nexit 0\n"),
                       ("killed", _report() + "echo diag >&2\nkill -9 $$\n")):
        (tmp / name).mkdir()
        v, obs = _standin(tmp / name, body)
        out[name] = {"verdict": v, "report_kept": bool(obs["report"].strip()), "stderr_kept": "diag" in obs["stderr"], "detail": obs["detail"]}
    ok = all(x["report_kept"] and x["stderr_kept"] for x in out.values()) and out["output_error"]["verdict"] == "OUTPUT_ERROR" \
        and bool(out["output_error"]["detail"]) and out["accept"]["verdict"] == "ACCEPT"
    return ("KEPT" if ok else "NOT_KEPT"), out


# =================================================================== runner

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=("baseline", "candidate"), required=True)
    ap.add_argument("--roster", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rlt-root")
    ap.add_argument("--repo")
    ap.add_argument("--peer-bin")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    CTX.update(rlt_root=a.rlt_root, repo=a.repo, peer_bin=a.peer_bin)
    roster = json.loads(Path(a.roster).read_text())
    reg = {c["id"]: c for c in roster["controls"] if c["gate"] in ("B1", "B2", "B3", "B4", "B5")}
    results, status = [], 0
    mismatch = sorted(set(reg) ^ set(CONTROLS))
    if mismatch:
        print(f"roster mismatch: registered and implemented control IDs differ: {mismatch}")
        status = 1
    import rlt_rv
    import rlt_sdk
    for cid in sorted(reg):
        if a.only and cid not in a.only:
            continue
        want = reg[cid]["expected"][a.target]
        rec = {"id": cid, "gate": reg[cid]["gate"], "description": reg[cid]["description"], "expected": want}
        if want == "N/A":
            rec.update(result="NOT_APPLICABLE", observed=None)
        elif cid not in CONTROLS:
            rec.update(result="ERROR", observed="not implemented")
        else:
            with tempfile.TemporaryDirectory(prefix=f"rlt-004b-{cid}-") as td:
                try:
                    token, obs = CONTROLS[cid](Path(td))
                    rec.update(token=token, observed=obs, result="PASS" if token == want else "FAIL")
                except Unavailable as exc:
                    rec.update(result="UNAVAILABLE", observed=str(exc))
                except Exception:
                    rec.update(result="ERROR", observed=traceback.format_exc()[-3000:])
        results.append(rec)
        print(f"{cid}  {rec['result']:14} expected {want}" + (f"  observed {rec.get('token')}" if rec.get("token") not in (None, want) else ""), flush=True)
    summary = {k: sum(r["result"] == k for r in results) for k in ("PASS", "FAIL", "ERROR", "UNAVAILABLE", "NOT_APPLICABLE")}
    if summary["FAIL"] or summary["ERROR"]:
        status = 1
    elif summary["UNAVAILABLE"] and status == 0:
        status = 3
    doc = {"format": "rlt-sdk-004b/control-results/1", "target": a.target, "roster_sha256": sha(Path(a.roster).read_bytes()),
           "environment": {"python": platform.python_version(), "executable": sys.executable, "rlt_rv": rlt_rv.__version__,
                           "rlt_sdk": rlt_sdk.__version__, "rlt_root": a.rlt_root, "peer_bin": a.peer_bin},
           "roster_mismatch": mismatch, "summary": summary, "exit": status, "controls": results}
    Path(a.out).write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n")
    print(f"controls ({a.target}): {summary}; exit {status}")
    return status


if __name__ == "__main__":
    sys.exit(main())
