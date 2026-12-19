"""RLT-SDK-004A adversarial probes against the accepted RLT-RV, SDK and Studio code.

Audit instrument only. Every fixture is synthetic and domain-neutral, and is written to a fresh temporary
directory; nothing in the checkout is modified. Each probe states a hypothesis, the outcome a correct
implementation of the registered RV-DEV acceptance target would give, and the outcome observed.

Run (from any directory, with the accepted rlt-rv, rlt-sdk and rlt-studio installed in the interpreter):

    python -I docs/evidence/rlt-sdk-004a/probes/probes.py --out results.json [--rlt-root PATH]

`--rlt-root` names a built RLT checkout at the SDK pin; probes that need it are recorded as SKIPPED without it.

Classification of each probe (an audit observation, not a checker verdict):
    HANDLED            the accepted code gives the expected outcome
    DEFECT_REPRODUCED  the accepted code gives an outcome the registered target excludes
    BOUNDARY           the code behaves as documented, but the behaviour leaves the target partly unmet
    SKIPPED            a prerequisite is absent; this is not a PASS
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import traceback
import zipfile
from pathlib import Path

PROBES = []


def probe(pid: str, req: str, hypothesis: str, expected: str):
    def wrap(fn):
        PROBES.append({"id": pid, "requirement": req, "hypothesis": hypothesis, "expected": expected, "fn": fn})
        return fn
    return wrap


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


BIN = Path(sys.executable).parent
RLT_RV = str(BIN / "rlt-rv")


def cli(*args, cwd=None):
    cp = subprocess.run([RLT_RV, *map(str, args)], cwd=cwd, capture_output=True, text=True, timeout=300)
    return {"argv": ["rlt-rv", *map(str, args)], "exit": cp.returncode, "stdout": cp.stdout[-3000:], "stderr": cp.stderr[-3000:]}


# --------------------------------------------------------------------------- RLT-RV fixture helpers

def rv_workspace(tmp: Path, reqs: list[dict], checks: dict, claims_by_reviewer: dict[str, str], assets: dict | None = None):
    """Build an RLT-RV workspace through the CLI. claims_by_reviewer maps reviewer -> raw compliance.json text."""
    log = []
    ws = tmp / "ws"
    log.append(cli("init", ws, "--title", "probe"))
    (tmp / "reqs.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": reqs}))
    log.append(cli("-w", ws, "import", "requirements", tmp / "reqs.json"))
    cdir = tmp / "checks"
    cdir.mkdir()
    for n, t in (assets or {}).items():
        (cdir / n).write_text(t)
    (cdir / "checks.json").write_text(checks if isinstance(checks, str) else json.dumps(
        {"schema": "rlt-rv/checks/v1", "checks": checks, "assets": sorted(assets or {})}))
    log.append(cli("-w", ws, "import", "checks", cdir / "checks.json"))
    for rv, text in claims_by_reviewer.items():
        sub = tmp / f"sub-{rv}"
        (sub / "evidence").mkdir(parents=True)
        (sub / "evidence" / "e.txt").write_text("synthetic evidence\n")
        (sub / "compliance.json").write_text(text)
        lines = "".join(f"{sha(p.read_bytes())}  {p.relative_to(sub).as_posix()}\n" for p in sorted(sub.rglob("*")) if p.is_file())
        (sub / "SHA256SUMS").write_text(lines)
        log.append(cli("-w", ws, "import", "submission", sub, "--reviewer", rv))
    return ws, log


def claims_json(*claims) -> str:
    return json.dumps({"schema": "rlt-rv/compliance/v1", "claims": list(claims)})


PY_PASS = ["{python}", "-c", "print('RESULT PASS')"]


# --------------------------------------------------------------------------- RV-DEV-001

@probe("P-001", "RV-DEV-001", "A reviewer's compliance.json object with a duplicated key is accepted and the last value silently wins.",
       "The claim is refused as ambiguous (duplicate key), as the SDK's strict JSON reader refuses it.")
def p001(tmp):
    raw = '{"schema":"rlt-rv/compliance/v1","claims":[{"requirement":"R-1","status":"FAIL","status":"PASS","evidence":"evidence/e.txt"}]}'
    ws, log = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": raw})
    sub = json.loads((ws / "submissions" / "rev-a" / "submission.json").read_text())
    v = cli("-w", ws, "validate", "--json")
    findings = json.loads(v["stdout"]) if v["exit"] in (0, 1) else []
    status = [c["status"] for c in sub["claims"]]
    dup_flag = any("DUP" in f["code"] for f in findings)
    return ("DEFECT_REPRODUCED" if status == ["PASS"] and not dup_flag else "HANDLED",
            {"claim_statuses_recorded": status, "validation_codes": sorted({f["code"] for f in findings}), "import": log[-1]})


@probe("P-002", "RV-DEV-001", "Two contradictory claims for one requirement in one submission give an order-dependent verdict.",
       "Both orders give the same consolidated verdict (INVALID claim, UNRESOLVED) and a DUPLICATE_CLAIM error; overall never VERIFIED.")
def p002(tmp):
    out = {}
    for order, pair in (("PASS,FAIL", ("PASS", "FAIL")), ("FAIL,PASS", ("FAIL", "PASS"))):
        t = tmp / order.replace(",", "-")
        t.mkdir()
        cl = claims_json(*({"requirement": "R-1", "status": s, "evidence": "evidence/e.txt"} for s in pair))
        ws, _ = rv_workspace(t, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {"rev-a": cl})
        r = cli("-w", ws, "reconcile", "--allow-exec")
        doc = json.loads((ws / "reports" / "reconciliation.json").read_text())
        row = doc["requirements"][0]
        out[order] = {"consolidated": row["consolidated"], "claim": row["claims"]["rev-a"]["status"], "overall": doc["overall"]["status"],
                      "codes": sorted({f["code"] for f in doc["validation"] if f["severity"] == "error"}), "exit": r["exit"]}
    a, b = out.values()
    same = (a["consolidated"], a["overall"]) == (b["consolidated"], b["overall"])
    ok = same and a["claim"] == b["claim"] == "INVALID" and "DUPLICATE_CLAIM" in a["codes"] and a["overall"] != "VERIFIED"
    return ("HANDLED" if ok else "DEFECT_REPRODUCED", out)


@probe("P-003", "RV-DEV-001", "A checks.json registry that names one requirement twice keeps only the last list, silently.",
       "The registry is refused: a duplicated requirement key is an ambiguous identity.")
def p003(tmp):
    raw = ('{"schema":"rlt-rv/checks/v1","assets":[],"checks":{'
           '"R-1":[{"engine":"command","argv":["{python}","-c","raise SystemExit(1)"]}],'
           '"R-1":[{"engine":"command","argv":["{python}","-c","print(1)"]}]}}')
    ws, log = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}], raw, {"rev-a": claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"})})
    reg = json.loads((ws / "requirements" / "checks.json").read_text())
    r = cli("-w", ws, "reconcile", "--allow-exec")
    doc = json.loads((ws / "reports" / "reconciliation.json").read_text())
    kept = len(reg["checks"]["R-1"])
    return ("DEFECT_REPRODUCED" if log[2]["exit"] == 0 else "HANDLED",
            {"import_checks": log[2], "checks_kept_for_R-1": kept, "overall": doc["overall"]["status"],
             "consolidated": doc["requirements"][0]["consolidated"], "reconcile_exit": r["exit"]})


@probe("P-004", "RV-DEV-001", "A requirements.json entry with a duplicated 'mandatory' key is accepted with the last value.",
       "The registry is refused as ambiguous.")
def p004(tmp):
    ws = tmp / "ws"
    cli("init", ws)
    (tmp / "reqs.json").write_text('{"schema":"rlt-rv/requirements/v1","requirements":[{"id":"R-1","mandatory":true,"mandatory":false},{"id":"R-2"}]}')
    r = cli("-w", ws, "import", "requirements", tmp / "reqs.json")
    reg = json.loads((ws / "requirements" / "requirements.json").read_text()) if r["exit"] == 0 else None
    return ("DEFECT_REPRODUCED" if r["exit"] == 0 else "HANDLED",
            {"import": r, "R-1_mandatory_registered": reg and next(x["mandatory"] for x in reg["requirements"] if x["id"] == "R-1")})


@probe("P-005", "RV-DEV-001", "The SDK's registration reader refuses duplicate keys, floats and duplicate obligation ids.",
       "Each malformed registration is refused with a stable code.")
def p005(tmp):
    from rlt_sdk.workspace._io import WorkspaceError
    from rlt_sdk.workspace.core import read_registration
    base = inventory_registration(tmp, [("A", b"alpha\n")])
    data = json.dumps(base)
    cases = {
        "duplicate_key": data.replace('"title": ', '"title": "x", "title": ', 1),
        "float": data.replace('"obligation_timeout_seconds": 60', '"obligation_timeout_seconds": 60.0', 1),
        "duplicate_obligation": json.dumps({**base, "obligations": base["obligations"] * 2}),
    }
    out = {}
    for name, text in cases.items():
        p = tmp / f"{name}.json"
        p.write_text(text)
        try:
            read_registration(p)
            out[name] = "ACCEPTED"
        except WorkspaceError as exc:
            out[name] = exc.code
    return ("HANDLED" if "ACCEPTED" not in out.values() else "DEFECT_REPRODUCED", out)


# --------------------------------------------------------------------------- RV-DEV-002

@probe("P-006", "RV-DEV-002", "After an INCOMPLETE reconciliation, replacing the roster to drop an unchecked mandatory requirement yields VERIFIED; "
       "only the recorded requirements digest changes, and nothing compares it with an independently registered roster.",
       "Full acceptance needs a roster pinned independently of the run (e.g. an expected roster digest); a substituted roster is refused or reported.")
def p006(tmp):
    reqs = [{"id": "R-1", "mandatory": True}, {"id": "R-2", "mandatory": True}]
    ws, _ = rv_workspace(tmp, reqs, {"R-1": [{"engine": "command", "argv": PY_PASS}]},
                         {"rev-a": claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"})})
    r1 = cli("-w", ws, "reconcile", "--allow-exec")
    d1 = json.loads((ws / "reports" / "reconciliation.json").read_text())
    (tmp / "narrow.json").write_text(json.dumps({"requirements": [reqs[0]]}))
    imp = cli("-w", ws, "import", "requirements", tmp / "narrow.json", "--replace")
    r2 = cli("-w", ws, "reconcile", "--allow-exec")
    d2 = json.loads((ws / "reports" / "reconciliation.json").read_text())
    got = {"before": {"overall": d1["overall"]["status"], "requirements_sha256": d1["inputs"]["requirements_sha256"], "exit": r1["exit"]},
           "replace": imp, "after": {"overall": d2["overall"]["status"], "requirements_sha256": d2["inputs"]["requirements_sha256"], "exit": r2["exit"]},
           "cli_has_expected_roster_option": "--expect-requirements" in cli("reconcile", "--help")["stdout"]}
    defect = d1["overall"]["status"] == "INCOMPLETE" and d2["overall"]["status"] == "VERIFIED"
    return ("DEFECT_REPRODUCED" if defect else "HANDLED", got)


@probe("P-007", "RV-DEV-002", "A claim for an unregistered requirement (an excess or substituted ID) blocks VERIFIED through gate G5.",
       "Overall is not VERIFIED; the unregistered claim is listed.")
def p007(tmp):
    ws, _ = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": PY_PASS}]},
                         {"rev-a": claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"},
                                               {"requirement": "r-1", "status": "PASS", "evidence": "evidence/e.txt"})})
    cli("-w", ws, "reconcile", "--allow-exec")
    d = json.loads((ws / "reports" / "reconciliation.json").read_text())
    return ("HANDLED" if d["overall"]["status"] != "VERIFIED" and d["unregistered_claims"] else "DEFECT_REPRODUCED",
            {"overall": d["overall"]["status"], "unregistered": d["unregistered_claims"],
             "failing_gates": [g["id"] for g in d["overall"]["gates"] if not g["holds"]]})


@probe("P-008", "RV-DEV-002", "An SDK replay adopts the developer's registration, including which obligations are required: a reviewer cannot "
       "replay against an independently registered roster, so a developer-demoted (optional) failing obligation does not stop REPRODUCED.",
       "The reviewer can bind the replay to a roster registered independently of the package; otherwise the replay says the roster is self-declared.")
def p008(tmp):
    from rlt_sdk.workspace import package
    from rlt_sdk.workspace.core import Workspace
    reg = inventory_registration(tmp, [("A", b"alpha\n"), ("B", b"beta\n")], missing={"B"}, required={"OB-A": True, "OB-B": False},
                                 expect={"OB-B": "INVENTORY_COMPLETE"})
    ws = Workspace.register(reg, tmp / "dev")
    ws.acquire(files={"A": str(tmp / "mat" / "inputs" / "data" / "A.txt")})
    ws.execute(allow_exec=True)
    doc = ws.reconcile()
    ws.freeze()
    ws.report()
    pkg = tmp / "pkg.zip"
    package.export(ws, pkg)
    rep = package.replay(pkg, tmp / "replay", allow_exec=True)
    import inspect
    params = list(inspect.signature(package.replay).parameters)
    got = {"developer_overall": doc["overall"]["status"], "optional_not_satisfied": doc["overall"]["optional_not_satisfied"],
           "replay_status": rep["status"], "replay_exit": rep["exit"], "replay_parameters": params,
           "row_OB-B": next(r["status"] for r in rep["rows"] if r["id"] == "OB-B")}
    bound = any(p in params for p in ("expect_registration", "roster", "expect_roster"))
    return ("BOUNDARY" if not bound else "HANDLED", got)


# --------------------------------------------------------------------------- RV-DEV-003

@probe("P-009", "RV-DEV-003", "Editing a submitted evidence file after import is detected (workspace manifest), and blocks VERIFIED.",
       "WORKSPACE_TAMPERED error; overall not VERIFIED.")
def p009(tmp):
    ws, _ = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": PY_PASS}]},
                         {"rev-a": claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"})})
    (ws / "submissions" / "rev-a" / "files" / "evidence" / "e.txt").write_text("altered\n")
    cli("-w", ws, "reconcile", "--allow-exec")
    d = json.loads((ws / "reports" / "reconciliation.json").read_text())
    codes = sorted({f["code"] for f in d["validation"] if f["severity"] == "error"})
    return ("HANDLED" if "WORKSPACE_TAMPERED" in codes and d["overall"]["status"] != "VERIFIED" else "DEFECT_REPRODUCED",
            {"error_codes": codes, "overall": d["overall"]["status"]})


@probe("P-010", "RV-DEV-003", "Editing an evidence file and rewriting the import record consistently (manifest and tree_sha256 recomputed) "
       "is not detected: the workspace pin is internal and nothing compares it with a digest held elsewhere after import.",
       "Integrity is checked against a pin held outside the editable workspace (e.g. --sha256 at import, re-checked on reconcile), "
       "or the report states that the record is self-consistent only.")
def p010(tmp):
    from rlt_rv.util import canonical_json
    ws, _ = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": PY_PASS}]},
                         {"rev-a": claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"})})
    sdir = ws / "submissions" / "rev-a"
    f = sdir / "files" / "evidence" / "e.txt"
    f.write_text("rehashed substitute\n")
    sums = sdir / "files" / "SHA256SUMS"
    sums.write_text("".join(
        (f"{sha(f.read_bytes())}  evidence/e.txt\n" if line.endswith("  evidence/e.txt") else line + "\n")
        for line in sums.read_text().splitlines()))
    rec = json.loads((sdir / "submission.json").read_text())
    for rel in ("evidence/e.txt", "SHA256SUMS"):
        p = sdir / "files" / rel
        rec["manifest"][rel] = {"sha256": sha(p.read_bytes()), "bytes": p.stat().st_size}
    rec["tree_sha256"] = sha(canonical_json(rec["manifest"]).encode())
    for c in rec["claims"]:
        for e in c["evidence"]:
            e["sha256"] = sha(f.read_bytes())
    (sdir / "submission.json").write_text(json.dumps(rec, indent=2, sort_keys=True))
    v = cli("-w", ws, "validate", "--json")
    codes = sorted({x["code"] for x in json.loads(v["stdout"]) if x["severity"] == "error"})
    return ("BOUNDARY" if not codes else "HANDLED", {"validate_exit": v["exit"], "error_codes": codes,
                                                     "note": "directory imports carry no archive pin; --sha256 pins only the archive bytes at import"})


@probe("P-011", "RV-DEV-003", "A cached independent result whose status is edited to PASS and whose record digest is recomputed is reused "
       "only as 'cached' (unauthenticated) and cannot yield overall VERIFIED (gate G8); the requirement row still reads VERIFIED_PASS.",
       "Overall is not VERIFIED; the run is marked cached and authenticated=false; a row resting on an unauthenticated record is not "
       "labelled VERIFIED_PASS.")
def p011(tmp):
    from rlt_rv.reconcile import record_digest
    ws, _ = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}],
                         {"R-1": [{"engine": "command", "argv": ["{python}", "-c", "raise SystemExit(1)"]}]},
                         {"rev-a": claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"})})
    cli("-w", ws, "reconcile", "--allow-exec")
    rp = ws / "independent" / "results.json"
    doc = json.loads(rp.read_text())
    run = doc["results"]["R-1"]["runs"][0]
    run["status"], run["detail"] = "PASS", "exit 0"
    run["record_sha256"] = record_digest(run)
    rp.write_text(json.dumps(doc, indent=2, sort_keys=True))
    r = cli("-w", ws, "reconcile", "--cached")
    d = json.loads((ws / "reports" / "reconciliation.json").read_text())
    row = d["requirements"][0]
    x = row["independent"]["runs"][0]
    ok = d["overall"]["status"] != "VERIFIED" and x.get("provenance") == "cached" and x.get("authenticated") is False
    return ("BOUNDARY" if ok and row["consolidated"] == "VERIFIED_PASS" else "HANDLED" if ok else "DEFECT_REPRODUCED",
            {"consolidated": row["consolidated"], "overall": d["overall"]["status"], "run": {k: x.get(k) for k in ("status", "provenance", "authenticated")},
             "failing_gates": [g["id"] for g in d["overall"]["gates"] if not g["holds"]], "reconcile_exit": r["exit"],
             "note": "the forged PASS is shown as the requirement's consolidated verdict basis, labelled cached"})


@probe("P-012", "RV-DEV-003", "A saved audit result whose status is edited and whose result_sha256 is recomputed reads as digest CONSISTENT in an "
       "RLT-OP-005 inventory; the record says proof_replay NOT_RUN.",
       "The inventory labels the result as internally consistent only, never as replayed or authenticated.")
def p012(tmp):
    from rlt_sdk.client import _audit_digest
    from rlt_sdk.workspace.core import Workspace
    from rlt_sdk.workspace.examples import material
    doc = json.loads(material("evidence", "inputs/record/audit.json"))
    doc["status"] = "VERIFIED" if doc.get("status") != "VERIFIED" else "NOT_VERIFIED"
    doc["result_sha256"] = _audit_digest(doc)
    forged = (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode()
    reg = inventory_registration(tmp, [("SAVED", forged)], saved={"SAVED": "audit"}, expect={"OB-SAVED": "INVENTORY_COMPLETE"})
    ws = Workspace.register(reg, tmp / "ws")
    ws.acquire(tmp / "mat")
    ws.execute(allow_exec=True)
    rec = ws.reconcile()
    row = rec["obligations"][0]
    ev = rec["evidence"]
    labelled = row["stable"].get("saved_result:SAVED") == "CONSISTENT" and row["dimensions"]["proof_replay"] == "NOT_RUN" \
        and not ev["mathematical"]
    return ("HANDLED" if labelled else "DEFECT_REPRODUCED",
            {"native": row["native"], "test_obligation": row["test_obligation"]["status"], "stable": row["stable"],
             "proof_replay": row["dimensions"]["proof_replay"], "evidence_classes": {k: len(v) for k, v in ev.items()},
             "open": row["open"]})


# --------------------------------------------------------------------------- RV-DEV-004 / RV-DEV-010

def rv_command_case(tmp, argv, timeout=None, claim="PASS"):
    spec = {"engine": "command", "argv": argv}
    if timeout:
        spec["timeout"] = timeout
    ws, _ = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}], {"R-1": [spec]},
                         {"rev-a": claims_json({"requirement": "R-1", "status": claim, "evidence": "evidence/e.txt"})})
    r = cli("-w", ws, "reconcile", "--allow-exec")
    d = json.loads((ws / "reports" / "reconciliation.json").read_text())
    x = d["requirements"][0]["independent"]["runs"][0]
    return {"run_status": x["status"], "detail": x["detail"], "consolidated": d["requirements"][0]["consolidated"],
            "overall": d["overall"]["status"], "cli_exit": r["exit"]}


@probe("P-013", "RV-DEV-004", "A check that prints a valid-looking PASS line and exits nonzero does not pass.",
       "Run FAIL; consolidated not VERIFIED_PASS.")
def p013(tmp):
    got = rv_command_case(tmp, ["{python}", "-c", "print('RESULT PASS'); raise SystemExit(3)"])
    return ("HANDLED" if got["run_status"] == "FAIL" and got["overall"] != "VERIFIED" else "DEFECT_REPRODUCED", got)


@probe("P-014", "RV-DEV-004", "A check that exceeds its timeout does not pass and is not a FAIL.",
       "Run BLOCKED (inconclusive); overall INCOMPLETE.")
def p014(tmp):
    got = rv_command_case(tmp, ["{python}", "-c", "import time; print('RESULT PASS', flush=True); time.sleep(30)"], timeout=2)
    return ("HANDLED" if got["run_status"] == "BLOCKED" and got["overall"] == "INCOMPLETE" else "DEFECT_REPRODUCED", got)


@probe("P-015", "RV-DEV-010", "A check process killed by a signal after printing a positive line is recorded as an established FAIL "
       "rather than as an interrupted (inconclusive) execution; with a reviewer FAIL claim the interruption decides overall FAIL.",
       "An interrupted execution is BLOCKED/inconclusive, distinct from a FAIL established by the check, and cannot make the overall FAIL.")
def p015(tmp):
    got = rv_command_case(tmp, ["{python}", "-c", "import os,signal; print('RESULT PASS', flush=True); os.kill(os.getpid(), signal.SIGKILL)"],
                          claim="FAIL")
    return ("DEFECT_REPRODUCED" if got["run_status"] == "FAIL" else "HANDLED", got)


@probe("P-016", "RV-DEV-004", "A check whose executable is missing does not pass and is not a FAIL.",
       "Run BLOCKED; overall INCOMPLETE.")
def p016(tmp):
    got = rv_command_case(tmp, ["/nonexistent/rlt-sdk-004a-probe-tool"])
    return ("HANDLED" if got["run_status"] == "BLOCKED" and got["overall"] == "INCOMPLETE" else "DEFECT_REPRODUCED", got)


@probe("P-017", "RV-DEV-010", "The rlt-rv CLI exits 0 from `reconcile` and `report` whatever the overall verdict (FAIL or INCOMPLETE); "
       "there is no registered verdict-to-exit mapping for this path (only --strict for validation errors).",
       "A registered mapping: VERIFIED 0, FAIL nonzero, INCOMPLETE a distinct nonzero code, at every consumer exit path.")
def p017(tmp):
    out = {}
    for name, argv, claim in (("fail", ["{python}", "-c", "raise SystemExit(1)"], "FAIL"), ("incomplete", ["/nonexistent/tool"], "PASS"),
                              ("verified", PY_PASS, "PASS")):
        t = tmp / name
        t.mkdir()
        ws, _ = rv_workspace(t, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": argv}]},
                             {"rev-a": claims_json({"requirement": "R-1", "status": claim, "evidence": "evidence/e.txt"})})
        r = cli("-w", ws, "reconcile", "--allow-exec")
        s = cli("-w", ws, "reconcile", "--allow-exec", "--strict")
        rep = cli("-w", ws, "report")
        d = json.loads((ws / "reports" / "reconciliation.json").read_text())
        out[name] = {"overall": d["overall"]["status"], "reconcile_exit": r["exit"], "reconcile_strict_exit": s["exit"], "report_exit": rep["exit"]}
    distinct = len({v["reconcile_exit"] for v in out.values()}) == 3
    return ("HANDLED" if distinct else "DEFECT_REPRODUCED", out)


def inventory_registration(tmp: Path, files, *, missing=(), required=None, expect=None, saved=None, fields=None):
    """A domain-neutral RLT-OP-005 registration: one inventory obligation per artifact. Materials under tmp/mat."""
    from rlt_rv.outcomes import load_spec
    from rlt_sdk import _pins
    spec = load_spec().identity()
    arts, obs = [], []
    for i, data in files:
        path = f"inputs/data/{i}.txt"
        if i not in missing:
            p = tmp / "mat" / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        arts.append({"id": i, "role": "saved-result" if saved and i in saved else "other", "path": path, "sha256": sha(data),
                     "bytes": len(data), "required": True})
        o = {"id": f"OB-{i}", "workflow": "RLT-OP-005", "role": "claim", "required": (required or {}).get(f"OB-{i}", True),
             "question": f"Is artifact {i} present with its registered bytes?", "spec": {"artifacts": [i]},
             "expect": {"native": (expect or {}).get(f"OB-{i}", "INVENTORY_COMPLETE")}}
        if saved and i in saved:
            o["spec"]["saved_results"] = [{"artifact": i, "kind": saved[i]}]
        if fields and f"OB-{i}" in fields:
            o["expect"]["fields"] = fields[f"OB-{i}"]
        obs.append(o)
    return {"format": "rlt-ws/registration/1", "id": "WS-PROBE", "title": "Synthetic inventory", "question": "Are the synthetic artifacts intact?",
            "parent": None, "pins": {"rlt_commit": _pins.RLT_COMMIT, "outcome_spec": {"version": spec["version"], "sha256": spec["sha256"]}},
            "budget": {"obligation_timeout_seconds": 60, "max_artifact_bytes": 1 << 20}, "artifacts": arts, "obligations": obs}


@probe("P-018", "RV-DEV-010", "In an SDK workspace, a later attempt that ends in ERROR (or TIMEOUT) after an earlier COMPLETED attempt leaves the "
       "obligation SATISFIED with exit 0 and no reason; only the attempts list shows the failed current attempt.",
       "Historical success and the current attempt are distinguished: the latest attempt's failure is surfaced in the status or reasons, "
       "while the earlier observation and verdict are kept.")
def p018(tmp):
    from rlt_sdk.workspace import ops
    from rlt_sdk.workspace.core import Workspace
    reg = inventory_registration(tmp, [("A", b"alpha\n")])
    ws = Workspace.register(reg, tmp / "ws")
    ws.acquire(tmp / "mat")
    ws.execute(allow_exec=True)
    first = ws.reconcile()
    out = {"after_run_0001": {"status": first["obligations"][0]["test_obligation"], "exit": first["overall"]["exit"]}}
    for label, status in (("ERROR", ops.ERROR), ("TIMEOUT", ops.TIMEOUT)):
        original = ops._inventory
        ops._inventory = lambda ob, at, states, _s=status: ops.Attempt(_s, f"injected {_s} (audit fault injection)")
        try:
            ws.execute(allow_exec=True)
        finally:
            ops._inventory = original
        d = ws.reconcile()
        row = d["obligations"][0]
        out[f"after_{label}"] = {"test_obligation": row["test_obligation"], "run_used": row["run"], "overall": d["overall"]["status"],
                                 "exit": d["overall"]["exit"], "attempts": row["attempts"]}
    last = out["after_TIMEOUT"]
    hidden = last["test_obligation"]["status"] == "SATISFIED" and not last["test_obligation"]["reasons"] and last["exit"] == 0
    return ("DEFECT_REPRODUCED" if hidden else "HANDLED", out)


@probe("P-019", "RV-DEV-004", "The SDK's RLT.check classifies a pinned-root run by exit status alone: a substituted executable that exits 0 "
       "with no report at all is ACCEPT, whereas RLT-RV's rlt engine requires exactly one parsed ACCEPT report.",
       "ACCEPT requires a well-formed report of the expected format, as the audit path and the RLT-RV engine require.")
def p019(tmp, rlt_root=None):
    if not rlt_root:
        return ("SKIPPED", {"reason": "no built RLT checkout at the SDK pin (--rlt-root)"})
    from rlt_sdk import RLT
    fake = tmp / "rlt-silent"
    fake.write_text("#!/bin/sh\nexit 0\n")
    fake.chmod(0o755)
    proof = tmp / "p.rlt"
    proof.write_text("synthetic, never read\n")
    try:
        r = RLT(rlt_root, str(fake))
    except Exception as exc:
        return ("HANDLED", {"refused": f"{type(exc).__name__}: {exc}"})
    res = r.check(proof)[0]
    ident = r.identity.to_dict()
    return ("DEFECT_REPRODUCED" if res.verdict == "ACCEPT" else "HANDLED",
            {"verdict": res.verdict, "exit": res.exit, "report_bytes": len(res.report),
             "identity": {k: ident.get(k) for k in ("commit", "tracked_files_clean", "binary_sha256", "binary")}})


@probe("P-020", "RV-DEV-004", "The SDK's RLT.audit refuses a valid-looking VERIFIED response (digest recomputed) when the process exits nonzero, "
       "is killed after printing it, or prints garbage.",
       "DIGEST_MISMATCH / PROCESS_ERROR / OUTPUT_ERROR, never VERIFIED.")
def p020(tmp, rlt_root=None):
    if not rlt_root:
        return ("SKIPPED", {"reason": "no built RLT checkout at the SDK pin (--rlt-root)"})
    from rlt_sdk import RLT
    from rlt_sdk.client import _audit_digest
    real = RLT(rlt_root)
    claim = real.claim("1 + 1 = 2")
    good = real.audit(claim)
    doc = dict(good.document or {})
    doc.update(status="VERIFIED", exit=0)
    doc["result_sha256"] = _audit_digest(doc)
    doc["environment"] = good.environment
    text = json.dumps(doc)
    out = {"genuine_run_status": good.status}
    bodies = {"positive_output_exit_1": f"cat <<'EOF'\n{text}\nEOF\nexit 1\n",
              "positive_output_then_killed": f"cat <<'EOF'\n{text}\nEOF\nkill -9 $$\n",
              "garbage_exit_0": "echo '{not json'\nexit 0\n",
              "truncated_exit_0": f"printf '%s' '{text[: len(text) // 2]}'\nexit 0\n"}
    for name, body in bodies.items():
        f = tmp / f"rlt-{name}"
        f.write_text("#!/bin/sh\ncat > /dev/null\n" + body)
        f.chmod(0o755)
        out[name] = RLT(rlt_root, str(f)).audit(claim).status
    f = tmp / "rlt-substituted"
    f.write_text("#!/bin/sh\ncat > /dev/null\ncat <<'EOF'\n" + text + "\nEOF\nexit 0\n")
    f.chmod(0o755)
    sub = RLT(rlt_root, str(f))
    r = sub.audit(claim)
    out["identity_boundary"] = {"substituted_executable_consistent_response": r.status, "verified_property": r.verified,
                                "identity_pinned": sub.identity.pinned, "binary_sha256": sub.identity.binary_sha256,
                                "note": "a different executable at the pinned source commit is not refused; its digest is recorded only"}
    bad = [k for k in bodies if out[k] == "VERIFIED"]
    return ("HANDLED" if not bad else "DEFECT_REPRODUCED", out)


# --------------------------------------------------------------------------- RV-DEV-006

@probe("P-021", "RV-DEV-006", "Replay compares stable fields with Python equality: a developer value true and a reviewer value 1 compare equal, so "
       "the row is REPRODUCED although the two stable digests differ.",
       "A typed comparator: bool and int differ; REPRODUCED never coexists with differing stable digests.")
def p021(tmp):
    from rlt_sdk.workspace.package import _fields, _stable
    dev = {"native": "INVENTORY_COMPLETE", "stable": {"flag": True, "count": 0}}
    rev = {"native": "INVENTORY_COMPLETE", "stable": {"flag": 1, "count": False}}
    diff = _fields(dev, rev)
    return ("DEFECT_REPRODUCED" if not diff and _stable(dev) != _stable(rev) else "HANDLED",
            {"differences": diff, "developer_stable_sha256": _stable(dev), "reviewer_stable_sha256": _stable(rev)})


@probe("P-022", "RV-DEV-006", "Replay uses the string '(absent)' as the missing-field sentinel: a field missing on one side and holding the text "
       "'(absent)' on the other compares equal. null and missing do differ.",
       "Missing, null and every value are distinct; no in-band sentinel.")
def p022(tmp):
    from rlt_sdk.workspace.package import _fields
    a = {"native": "X", "stable": {}}
    b = {"native": "X", "stable": {"note": "(absent)"}}
    c = {"native": "X", "stable": {"note": None}}
    return ("DEFECT_REPRODUCED" if not _fields(a, b) else "HANDLED",
            {"missing_vs_text_absent": _fields(a, b), "missing_vs_null": _fields(a, c)})


@probe("P-023", "RV-DEV-006", "Reconciliation compares registered fields with a top-level type check only: a nested registered value false "
       "matches an observed 0, so the obligation is SATISFIED.",
       "Strict typed comparison at every depth: CONTRADICTED.")
def p023(tmp):
    from rlt_sdk.workspace.core import Workspace
    files = [("DATA", b"alpha\n")]
    sums = f"{sha(b'alpha' + bytes([10]))}  DATA.txt\n".encode()
    reg = inventory_registration(tmp, files + [("SUMS", sums)])
    reg["artifacts"][1]["role"] = "checksum-list"
    reg["obligations"] = [{"id": "OB-SUMS", "workflow": "RLT-OP-005", "role": "claim", "required": True,
                           "question": "Does the checksum list match the registered artifacts?",
                           "spec": {"artifacts": ["DATA"], "checksums": "SUMS"},
                           "expect": {"native": "INVENTORY_COMPLETE",
                                      "fields": {"checksums": {"status": "MATCH", "verified": ["DATA.txt"], "mismatch": [], "missing": [],
                                                               "unparsed_lines": False}}}}]
    ws = Workspace.register(reg, tmp / "ws")
    ws.acquire(tmp / "mat")
    ws.execute(allow_exec=True)
    row = ws.reconcile()["obligations"][0]
    observed = row["stable"].get("checksums")
    return ("DEFECT_REPRODUCED" if row["test_obligation"]["status"] == "SATISFIED" and observed and observed.get("unparsed_lines") == 0
            else "HANDLED", {"test_obligation": row["test_obligation"], "observed_checksums": observed})


@probe("P-024", "RV-DEV-006", "Reconciliation refuses a top-level bool/int mismatch and a missing registered field.",
       "CONTRADICTED for both.")
def p024(tmp):
    from rlt_sdk.workspace.core import Workspace
    out = {}
    for name, fields in (("missing_field", {"saved_result:NOPE": "CONSISTENT"}), ("text_vs_status", {"artifact:A": "match"})):
        t = tmp / name
        t.mkdir()
        reg = inventory_registration(t, [("A", b"alpha\n")], fields={"OB-A": fields})
        try:
            ws = Workspace.register(reg, t / "ws")
        except Exception as exc:
            out[name] = f"refused at registration: {getattr(exc, 'code', type(exc).__name__)}"
            continue
        ws.acquire(t / "mat")
        ws.execute(allow_exec=True)
        out[name] = ws.reconcile()["obligations"][0]["test_obligation"]["status"]
    ok = all(v == "CONTRADICTED" or str(v).startswith("refused") for v in out.values())
    return ("HANDLED" if ok else "DEFECT_REPRODUCED", out)


# --------------------------------------------------------------------------- RV-DEV-007

def _zip(path, members):
    with zipfile.ZipFile(path, "w") as z:
        for name, data, mode in members:
            info = zipfile.ZipInfo(name)
            info.external_attr = mode << 16
            z.writestr(info, data)


@probe("P-025", "RV-DEV-007", "RLT-RV archive ingestion rejects duplicate, case-colliding, traversal, absolute, symlink and hard-link members, "
       "and members larger than declared.",
       "Every hostile archive is refused before any file is kept.")
def p025(tmp):
    import warnings
    from rlt_rv.archive import ArchiveError, extract
    cases = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        _zip(tmp / "dup.zip", [("a.txt", b"1", 0o100644), ("a.txt", b"2", 0o100644)])
        _zip(tmp / "case.zip", [("A.txt", b"1", 0o100644), ("a.txt", b"2", 0o100644)])
        _zip(tmp / "trav.zip", [("../x.txt", b"1", 0o100644)])
        _zip(tmp / "abs.zip", [("/etc/x.txt", b"1", 0o100644)])
        _zip(tmp / "link.zip", [("l", b"/etc/passwd", 0o120777)])
    with tarfile.open(tmp / "hard.tar", "w") as t:
        i = tarfile.TarInfo("f.txt"); i.size = 1; t.addfile(i, io.BytesIO(b"x"))
        h = tarfile.TarInfo("h.txt"); h.type = tarfile.LNKTYPE; h.linkname = "f.txt"; t.addfile(h)
    with tarfile.open(tmp / "sym.tar", "w") as t:
        s = tarfile.TarInfo("s"); s.type = tarfile.SYMTYPE; s.linkname = "/etc"; t.addfile(s)
    with tarfile.open(tmp / "dirfile.tar", "w") as t:
        d = tarfile.TarInfo("x"); d.type = tarfile.DIRTYPE; t.addfile(d)
        f = tarfile.TarInfo("x/../x"); f.size = 1; t.addfile(f, io.BytesIO(b"x"))
    for p in sorted(tmp.iterdir()):
        dest = tmp / f"out-{p.stem}"
        try:
            extract(p, dest)
            cases[p.name] = "ACCEPTED"
        except ArchiveError as exc:
            cases[p.name] = f"refused: {exc}"[:160]
        cases[p.name + ":dest_left"] = dest.exists()
    accepted = [k for k, v in cases.items() if v == "ACCEPTED"]
    left = [k for k, v in cases.items() if k.endswith(":dest_left") and v]
    return ("HANDLED" if not accepted and not left else "DEFECT_REPRODUCED", cases)


@probe("P-026", "RV-DEV-007", "An embedded SHA256SUMS that lists one file twice with different digests, lists a missing file, or lists a "
       "traversal path is reported; a file listed nowhere is only 'unlisted' (info), so a PASS claim may cite evidence no checksum list covers.",
       "Conflicting, missing and unsafe entries are errors. Unlisted cited evidence is at least reported against the claim.")
def p026(tmp):
    claims = claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/extra.txt"})
    ws, log = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": PY_PASS}]}, {})
    sub = tmp / "sub"
    (sub / "evidence").mkdir(parents=True)
    (sub / "evidence" / "e.txt").write_text("x\n")
    (sub / "evidence" / "extra.txt").write_text("unlisted\n")
    (sub / "compliance.json").write_text(claims)
    d = sha(b"x\n")
    (sub / "SHA256SUMS").write_text(f"{d}  evidence/e.txt\n{'0' * 64}  evidence/e.txt\n{d}  evidence/gone.txt\n{d}  ../outside.txt\n")
    cli("-w", ws, "import", "submission", sub, "--reviewer", "rev-a")
    v = cli("-w", ws, "validate", "--json", "-v")
    f = json.loads(v["stdout"])
    codes = {x["code"]: x["severity"] for x in f}
    ok = {"CHECKSUM_MISMATCH", "CHECKSUM_LISTED_MISSING", "CHECKSUM_UNSAFE_PATH"} <= set(codes)
    return ("BOUNDARY" if ok and codes.get("EVIDENCE_UNLISTED") == "info" else "HANDLED" if ok else "DEFECT_REPRODUCED",
            {"codes": codes})


@probe("P-027", "RV-DEV-007", "An SDK package with an unrecorded extra file, or a symlink in the workspace, is refused.",
       "PACKAGE_MALFORMED / EVIDENCE_ALTERED / SYMLINK; nothing executed.")
def p027(tmp):
    from rlt_sdk.workspace import package
    from rlt_sdk.workspace._io import WorkspaceError
    from rlt_sdk.workspace.core import Workspace
    reg = inventory_registration(tmp, [("A", b"alpha\n")])
    ws = Workspace.register(reg, tmp / "dev")
    ws.acquire(tmp / "mat")
    ws.execute(allow_exec=True)
    ws.reconcile()
    ws.freeze()
    ws.report()
    pkg = tmp / "pkg.zip"
    package.export(ws, pkg)
    out = {}
    with zipfile.ZipFile(pkg) as z:
        members = [(i, z.read(i)) for i in z.infolist()]
    bad = tmp / "extra.zip"
    with zipfile.ZipFile(bad, "w") as z:
        for i, data in members:
            z.writestr(i, data)
        z.writestr("workspace/evidence/run-0001/unrecorded.txt", b"x")
    link = tmp / "link.zip"
    with zipfile.ZipFile(link, "w") as z:
        for i, data in members:
            z.writestr(i, data)
        info = zipfile.ZipInfo("workspace/inputs/data/l")
        info.external_attr = 0o120777 << 16
        z.writestr(info, "/etc/passwd")
    for name, p in (("unrecorded_file", bad), ("symlink_member", link)):
        try:
            package.inspect(p)
            out[name] = "ACCEPTED"
        except WorkspaceError as exc:
            out[name] = exc.code
    return ("HANDLED" if "ACCEPTED" not in out.values() else "DEFECT_REPRODUCED", out)


# --------------------------------------------------------------------------- RV-DEV-005 / RV-DEV-009

@probe("P-028", "RV-DEV-009", "OxiLean identity is accepted from a self-attested build provenance: any executable whose provenance file names the "
       "pinned commit, lockfile, toolchain and the executable's own digest is accepted; the pinned reference executable digest is never compared "
       "or reported.",
       "Identity distinguishes 'matches the reference build' from 'labels match the pins'; a non-reference binary is at least reported.")
def p028(tmp):
    from rlt_sdk import _pins
    from rlt_sdk.lean_backends import oxilean_status
    exe = tmp / "oxilean-verify"
    exe.write_text("#!/bin/sh\necho synthetic\n")
    exe.chmod(0o755)
    prov = {"source_commit": _pins.OXILEAN_SOURCE_COMMIT, "cargo_lock_sha256": _pins.OXILEAN_CARGO_LOCK_SHA256,
            "rust_toolchain": _pins.OXILEAN_RUST_TOOLCHAIN, "version": _pins.OXILEAN_VERSION,
            "lean4export_commit": _pins.OXILEAN_LEAN4EXPORT_COMMIT, "executable_sha256": sha(exe.read_bytes())}
    (tmp / "build-provenance.json").write_text(json.dumps(prov))
    st = oxilean_status(str(exe))
    return ("BOUNDARY" if st.available else "HANDLED",
            {"available": st.available, "detail": st.detail, "executable_sha256": prov["executable_sha256"],
             "reference_executable_sha256": _pins.OXILEAN_REFERENCE_EXECUTABLE_SHA256})


@probe("P-029", "RV-DEV-005", "The RLT kernel identity records the commit, clean tracked files and the executable digest, and a rebuild here at "
       "the pin can be compared with digests recorded in historical evidence.",
       "The executable digest built in this environment is recorded; equality with historical records is reported, not assumed.")
def p029(tmp, rlt_root=None):
    if not rlt_root:
        return ("SKIPPED", {"reason": "no built RLT checkout at the SDK pin (--rlt-root)"})
    from rlt_sdk import RLT
    i = RLT(rlt_root).identity.to_dict()
    return ("HANDLED", {k: i.get(k) for k in ("commit", "commit_source", "tracked_files_clean", "binary_sha256")})


# --------------------------------------------------------------------------- RV-DEV-012

@probe("P-030", "RV-DEV-012", "A replay restricted to part of the required obligations is INCOMPLETE, not REPRODUCED, and reports its scope.",
       "status INCOMPLETE; scope.complete false; denominators present.")
def p030(tmp):
    from rlt_sdk.workspace import package
    from rlt_sdk.workspace.core import Workspace
    reg = inventory_registration(tmp, [("A", b"alpha\n"), ("B", b"beta\n")])
    ws = Workspace.register(reg, tmp / "dev")
    ws.acquire(tmp / "mat")
    ws.execute(allow_exec=True)
    ws.reconcile()
    ws.freeze()
    ws.report()
    rep = package.replay(tmp / "dev", tmp / "replay", allow_exec=True, only=["OB-A"])
    ok = rep["status"] == "INCOMPLETE" and rep["scope"]["complete"] is False and rep["exit"] != 0
    return ("HANDLED" if ok else "DEFECT_REPRODUCED",
            {"status": rep["status"], "exit": rep["exit"], "scope": rep["scope"], "rows": [(r["id"], r["status"]) for r in rep["rows"]]})


@probe("P-031", "RV-DEV-012", "RLT-RV reports claimed and independently established outcomes separately; a requirement only claimed PASS is "
       "CLAIMED_PASS and cannot count toward VERIFIED.",
       "CLAIMED_PASS; overall INCOMPLETE; G3/G4 failing with the requirement named.")
def p031(tmp):
    ws, _ = rv_workspace(tmp, [{"id": "R-1", "mandatory": True}, {"id": "R-2", "mandatory": True}],
                         {"R-1": [{"engine": "command", "argv": PY_PASS}]},
                         {"rev-a": claims_json({"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"},
                                               {"requirement": "R-2", "status": "PASS", "evidence": "evidence/e.txt"})})
    cli("-w", ws, "reconcile", "--allow-exec")
    d = json.loads((ws / "reports" / "reconciliation.json").read_text())
    rows = {r["id"]: r["consolidated"] for r in d["requirements"]}
    gates = {g["id"]: g["failing"] for g in d["overall"]["gates"] if not g["holds"]}
    ok = rows.get("R-2") == "CLAIMED_PASS" and d["overall"]["status"] == "INCOMPLETE" and "R-2" in gates.get("G4", [])
    return ("HANDLED" if ok else "DEFECT_REPRODUCED", {"rows": rows, "overall": d["overall"]["status"], "failing_gates": gates,
                                                         "reason": d["overall"]["reason"]})


# --------------------------------------------------------------------------- RV-DEV-011

@probe("P-032", "RV-DEV-011", "A kernel-established statement registered with a source anchor whose locator names a passage the pinned source does "
       "not contain is still listed as mathematical evidence; source fidelity is labelled NOT_ESTABLISHED, but no per-anchor mapping or "
       "unresolved-mapping record exists and the locator is never resolved.",
       "Each source anchor is resolved or explicitly recorded as an unresolved mapping; structural or kernel results never imply source fidelity.")
def p032(tmp, rlt_root=None):
    if not rlt_root:
        return ("SKIPPED", {"reason": "no built RLT checkout at the SDK pin (--rlt-root)"})
    from rlt_sdk.workspace.core import Workspace
    from rlt_sdk.workspace.examples import registration
    reg = registration("arithmetic")
    note = b"A synthetic note with one sentence about colours.\n"
    reg["artifacts"] = [{"id": "SRC-NOTE", "role": "source", "path": "inputs/source/note.txt", "sha256": sha(note), "bytes": len(note), "required": True}]
    ob = next(o for o in reg["obligations"] if o["id"] == "OB-PROVE")
    ob["spec"]["source"] = {"artifact": "SRC-NOTE", "locator": "sentence 9 (absent from the note)"}
    reg["obligations"] = [ob]
    reg["id"] = "WS-PROBE-SOURCE"
    reg.pop("review", None)
    reg.pop("physical_records", None)
    (tmp / "mat" / "inputs" / "source").mkdir(parents=True)
    (tmp / "mat" / "inputs" / "source" / "note.txt").write_bytes(note)
    ws = Workspace.register(reg, tmp / "ws")
    ws.acquire(tmp / "mat")
    ws.execute(allow_exec=True, rlt_root=rlt_root)
    d = ws.reconcile()
    row = d["obligations"][0]
    math = d["evidence"]["mathematical"]
    has_mapping = any(k in json.dumps(d) for k in ("unresolved_mapping", "anchor_resolved", "source_mapping"))
    return ("BOUNDARY" if math and math[0].get("source_fidelity") == "NOT_ESTABLISHED" and not has_mapping else
            "HANDLED" if has_mapping else "DEFECT_REPRODUCED",
            {"test_obligation": row["test_obligation"], "native": row["native"], "dimensions": row["dimensions"],
             "mathematical_evidence": math, "overall": d["overall"]["status"]})


@probe("P-033", "RV-DEV-011", "The source artifact named by a statement's anchor is not bound into the obligation's inputs: with the source "
       "never acquired (MISSING), the obligation is still SATISFIED and the mathematical evidence still cites the anchor.",
       "The anchor's artifact identity is bound and reported with the statement; a missing or altered source is visible on the evidence row.")
def p033(tmp, rlt_root=None):
    if not rlt_root:
        return ("SKIPPED", {"reason": "no built RLT checkout at the SDK pin (--rlt-root)"})
    from rlt_sdk.workspace.core import Workspace
    from rlt_sdk.workspace.examples import registration
    reg = registration("arithmetic")
    note = b"A synthetic source note that is never supplied.\n"
    reg["artifacts"] = [{"id": "SRC-NOTE", "role": "source", "path": "inputs/source/note.txt", "sha256": sha(note), "bytes": len(note), "required": True}]
    ob = next(o for o in reg["obligations"] if o["id"] == "OB-PROVE")
    reg["obligations"] = [ob]
    reg["id"] = "WS-PROBE-SOURCE-MISSING"
    reg.pop("review", None)
    reg.pop("physical_records", None)
    ws = Workspace.register(reg, tmp / "ws")
    acq = ws.acquire(files={})
    ws.execute(allow_exec=True, rlt_root=rlt_root)
    d = ws.reconcile()
    row = d["obligations"][0]
    art = next(a for a in d["artifacts"] if a["id"] == "SRC-NOTE")
    cited = d["evidence"]["mathematical"]
    hidden = row["test_obligation"]["status"] == "SATISFIED" and art["status"] == "MISSING" and cited and "source_status" not in cited[0]
    return ("DEFECT_REPRODUCED" if hidden else "HANDLED",
            {"acquire": acq, "source_artifact": art, "test_obligation": row["test_obligation"], "artifact_identity_dimension":
             row["dimensions"]["artifact_identity"], "mathematical_evidence": cited, "overall": d["overall"]})


# --------------------------------------------------------------------------- runner

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--rlt-root")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    import rlt_rv
    import rlt_sdk
    results = []
    for p in PROBES:
        if a.only and p["id"] not in a.only:
            continue
        with tempfile.TemporaryDirectory(prefix=f"rlt-sdk-004a-{p['id']}-") as td:
            tmp = Path(td)
            try:
                kw = {"rlt_root": a.rlt_root} if "rlt_root" in p["fn"].__code__.co_varnames else {}
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    outcome, observed = p["fn"](tmp, **kw)
            except Exception:
                outcome, observed = "PROBE_ERROR", {"traceback": traceback.format_exc()[-4000:]}
        rec = {k: p[k] for k in ("id", "requirement", "hypothesis", "expected")}
        rec.update(outcome=outcome, observed=observed)
        results.append(rec)
        print(f"{p['id']}  {p['requirement']:10}  {outcome}", flush=True)
    doc = {"format": "rlt-sdk-004a/probe-results/1",
           "environment": {"python": platform.python_version(), "platform": platform.platform(), "executable": sys.executable,
                           "rlt_rv": rlt_rv.__version__, "rlt_sdk": rlt_sdk.__version__, "rlt_root": a.rlt_root,
                           "uid": os.getuid()},
           "summary": {k: sum(r["outcome"] == k for r in results) for k in ("HANDLED", "DEFECT_REPRODUCED", "BOUNDARY", "SKIPPED", "PROBE_ERROR")},
           "probes": results}
    Path(a.out).write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n")
    return 1 if doc["summary"]["PROBE_ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
