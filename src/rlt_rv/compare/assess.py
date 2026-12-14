"""RLT-RV-004 deterministic comparative assessment.

A pure function of the run record. Vocabulary, in increasing strength:

* per observation — PASS (harness completed, output equals the oracle),
  FAIL (harness completed, output differs), EXECUTION_ERROR (timeout, crash,
  non-zero harness exit, malformed or oversized output). An execution error is
  never a reproduced defect and never a passing correction.
* defect — REPRODUCED only when every registered counterexample FAILs on the
  baseline; any baseline execution error there makes it INCONCLUSIVE.
* correction — DEMONSTRATED_ON_REGISTERED_CASES when, in addition, every
  counterexample PASSes on the candidate and every regression case PASSes on
  both. This is evidence about the registered inputs only.
* universal correctness — always NOT_ESTABLISHED: an RLT certificate verifies a
  mathematical statement, not that the program implements it on every input.

Overall: SUPPORTED (exit 0) only when every observation matches its
registered expectation, every control behaves, and every registered RLT claim
is VERIFIED. A definite contradiction is NOT_SUPPORTED (1); an unexpected
execution error or a missing/failed RLT audit is INCONCLUSIVE (3).
"""

from __future__ import annotations

from ..util import sha256_bytes
from .registry import canonical

FORMAT = "rlt-rv/comparative-assessment/v1"
EXIT = {"SUPPORTED": 0, "NOT_SUPPORTED": 1, "INVALID": 2, "INCONCLUSIVE": 3}
UNIVERSAL = ("Correction is demonstrated on the registered test inputs only. No result here establishes that the "
             "candidate is correct on every input; RLT certificates establish the stated mathematical "
             "relationships, not the correspondence between the program and them.")


def _case_rows(run: dict) -> list[dict]:
    reg = {c["id"]: c for c in run["experiment"]["cases"]}
    rows = []
    for c in run["cases"]:
        r = reg[c["id"]]
        obs = c["observations"]
        sides = {}
        for side in ("baseline", "candidate"):
            o = obs[side]
            sides[side] = {"expected": r["expect"][side], "observed": o["outcome"],
                           "matched": o["outcome"] == r["expect"][side], "reason": o.get("reason"),
                           "observed_sha256": o.get("observed_sha256"), "observed_value": o.get("observed"),
                           "exit": o.get("exit"), "timed_out": o.get("timed_out"),
                           "stdout_sha256": o.get("stdout_sha256"), "stderr_sha256": o.get("stderr_sha256")}
        rows.append({"id": c["id"], "kind": r["kind"], "requirement": r["requirement"],
                     "input_sha256": c["input_sha256"], "oracle_sha256": sha256_bytes(canonical(r["oracle"]).encode()),
                     "baseline": sides["baseline"], "candidate": sides["candidate"],
                     "matched": sides["baseline"]["matched"] and sides["candidate"]["matched"]})
    return rows


def _defect(rows: list[dict]) -> str:
    ce = [r for r in rows if r["kind"] == "counterexample"]
    if not ce:
        return "NOT_REGISTERED"
    obs = [r["baseline"]["observed"] for r in ce]
    if "EXECUTION_ERROR" in obs:
        return "INCONCLUSIVE_EXECUTION_ERROR"
    return "REPRODUCED" if all(o == "FAIL" for o in obs) else "NOT_REPRODUCED"


def _correction(rows: list[dict], defect: str) -> str:
    ce = [r for r in rows if r["kind"] == "counterexample"]
    rg = [r for r in rows if r["kind"] == "regression"]
    if not ce:
        return "NOT_APPLICABLE (no counterexample registered)"
    cand = [r["candidate"]["observed"] for r in ce] + [r["candidate"]["observed"] for r in rg]
    base = [r["baseline"]["observed"] for r in rg]
    if defect == "INCONCLUSIVE_EXECUTION_ERROR" or "EXECUTION_ERROR" in cand + base:
        return "INCONCLUSIVE_EXECUTION_ERROR"
    if defect != "REPRODUCED":
        return "NOT_DEMONSTRATED (defect not reproduced)"
    if all(o == "PASS" for o in cand) and all(o == "PASS" for o in base):
        return "DEMONSTRATED_ON_REGISTERED_CASES"
    return "NOT_DEMONSTRATED"


def _math(req: dict, audits: dict) -> dict:
    claims = req.get("rlt_claims", [])
    if not claims:
        return {"status": "NOT_REGISTERED", "claims": []}
    out = []
    for c in claims:
        a = audits.get(f"{req['id']}:{c['path']}", {"status": "NOT_RUN"})
        d = a.get("document") or {}
        k = d.get("kernel") or {}
        out.append({
            "claim": c["path"], "claim_sha256": c["sha256"], "status": a.get("status"),
            "detail": a.get("detail"), "result_sha256": a.get("result_sha256"),
            "statement_sha256": (d.get("claim") or {}).get("statement_sha256"),
            "written": k.get("written_goal"), "checked_goal": k.get("checked_goal"),
            "axiom_set": (k.get("axiom_set") or {}).get("id"),
            "mathematical": ((d.get("evidence") or {}).get("mathematical") or {}).get("status"),
            "certificate_origin": (k.get("certificate") or {}).get("origin"),
            "replay": (d.get("replay") or {}).get("status"),
        })
    st = [x["status"] for x in out]
    if all(s == "VERIFIED" for s in st):
        status = "VERIFIED"
    elif any(s in ("NOT_VERIFIED", "STATEMENT_MISMATCH", "IDENTITY_MISMATCH", "INVALID_REQUEST") for s in st):
        status = "NOT_VERIFIED"
    else:
        status = "NOT_RUN"
    return {"status": status, "claims": out}


def assess(run: dict) -> dict:
    exp = run["experiment"]
    rows = _case_rows(run)
    reqs = []
    for r in exp["requirements"]:
        mine = [x for x in rows if x["requirement"] == r["id"]]
        defect = _defect(mine)
        rg = [x for x in mine if x["kind"] == "regression"]
        regression = ("NOT_REGISTERED" if not rg else "PRESERVED" if all(x["matched"] for x in rg)
                      else "REGRESSION_DETECTED")
        reqs.append({"id": r["id"], "statement": r["statement"], "cases": [x["id"] for x in mine],
                     "defect": defect, "correction": _correction(mine, defect), "regression": regression,
                     "universal_correctness": "NOT_ESTABLISHED",
                     "mathematical": _math(r, run["rlt_audits"])})

    def kind_ok(kind):
        ks = [x for x in rows if x["kind"] == kind]
        return all(x["matched"] for x in ks) if ks else None

    controls = {
        "regression": {"status": {True: "PRESERVED", False: "REGRESSION_DETECTED", None: "NOT_REGISTERED"}[kind_ok("regression")]},
        "negative": {"status": {True: "DISCRIMINATING", False: "CONTROL_FAILURE", None: "NOT_REGISTERED"}[kind_ok("negative-control")]},
        "execution": {"status": {True: "ERRORS_DETECTED", False: "CONTROL_FAILURE", None: "NOT_REGISTERED"}[kind_ok("execution-control")]},
    }
    unexpected = [x for x in rows if not x["matched"]]
    contradiction = [x for x in unexpected
                     if any(not x[s]["matched"] and x[s]["observed"] != "EXECUTION_ERROR" for s in ("baseline", "candidate"))]
    exec_unexpected = [x for x in unexpected if x not in contradiction]
    math_bad = [r["id"] for r in reqs if r["mathematical"]["status"] == "NOT_VERIFIED"]
    math_missing = [r["id"] for r in reqs if r["mathematical"]["status"] == "NOT_RUN"]
    reasons = []
    if contradiction:
        reasons.append("unexpected PASS/FAIL in " + ", ".join(x["id"] for x in contradiction))
    if math_bad:
        reasons.append("RLT claim not verified for " + ", ".join(math_bad))
    if exec_unexpected:
        reasons.append("unexpected execution error in " + ", ".join(x["id"] for x in exec_unexpected))
    if math_missing:
        reasons.append("RLT claim not audited for " + ", ".join(math_missing))
    if contradiction or math_bad:
        status = "NOT_SUPPORTED"
    elif exec_unexpected or math_missing:
        status = "INCONCLUSIVE"
    else:
        status = "SUPPORTED"
        n_ce = sum(1 for x in rows if x["kind"] == "counterexample")
        reasons.append(f"defect reproduced on the baseline and corrected on the candidate for {n_ce} registered "
                       f"counterexample(s); regression, negative and execution controls behaved as registered")
    body = {
        "format": FORMAT,
        "experiment": {"id": exp["id"], "title": exp["title"], "sha256": run["experiment_sha256"]},
        "subject": {side: {**run["versions"][side], "label": exp["subject"][side].get("label")}
                    for side in ("baseline", "candidate")},
        "inputs": run["inputs"],
        "execution_limits": exp["execution"],
        "cases": rows,
        "requirements": reqs,
        "controls": controls,
        "overall": {"status": status, "exit": EXIT[status], "reasons": reasons, "scope": UNIVERSAL},
    }
    body["assessment_sha256"] = sha256_bytes(canonical(body).encode())
    body["environment"] = run["environment"]
    body["timing"] = {c["id"]: {s: c["observations"][s].get("seconds") for s in ("baseline", "candidate")}
                      for c in run["cases"]}
    return body


def assessment_digest(doc: dict) -> str:
    body = {k: v for k, v in doc.items() if k not in ("assessment_sha256", "environment", "timing")}
    return sha256_bytes(canonical(body).encode())


def invalid(reason: str, experiment: str | None = None) -> dict:
    body = {"format": FORMAT, "experiment": {"path": experiment},
            "overall": {"status": "INVALID", "exit": EXIT["INVALID"], "reasons": [reason], "scope": UNIVERSAL}}
    body["assessment_sha256"] = sha256_bytes(canonical(body).encode())
    return body
