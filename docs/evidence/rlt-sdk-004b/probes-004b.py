"""RLT-SDK-004B versioned candidate probes, mapped to the 004A audit probes they extend.

    PYTHON -I probes-004b.py --out RESULTS.json

The original probes (docs/evidence/rlt-sdk-004a/probes/probes.py) stay untouched and keep testing the legacy
defaults, which B2 and B4 leave unchanged: P-006 and P-017 therefore stay DEFECT_REPRODUCED on the candidate.
These versioned probes repeat the same scenarios with the new opt-in options. On the baseline the options do
not exist, so the probes record UNSUPPORTED_OPTION.

    P-003/004B-1  -> P-003  checks registry naming one requirement twice (failing, then passing) [amendment 002]:
                            the original probe reads the registry unconditionally and cannot observe a refused import
    P-006/004B-1  -> P-006  roster replaced after INCOMPLETE; reconcile under an independently supplied roster pin
    P-017/004B-1  -> P-017  VERIFIED / FAIL / INCOMPLETE workspaces under reconcile and report --verdict-exit

Expected: P-003/004B-1 DEFECT_REPRODUCED on the baseline, HANDLED on the candidate; the other two UNSUPPORTED_OPTION
on the baseline, HANDLED on the candidate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RV = str(Path(sys.executable).parent / "rlt-rv")
PASS = ["{python}", "-c", "print('RESULT PASS')"]


def rv(*a):
    cp = subprocess.run([RV, *map(str, a)], capture_output=True, text=True, timeout=300)
    return {"argv": ["rlt-rv", *map(str, a)], "exit": cp.returncode, "stdout": cp.stdout[-1500:], "stderr": cp.stderr[-1500:]}


def ws_with(tmp, reqs, checks, statuses):
    ws = tmp / "ws"
    rv("init", ws)
    (tmp / "r.json").write_text(json.dumps({"requirements": reqs}))
    rv("-w", ws, "import", "requirements", tmp / "r.json")
    (tmp / "c.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": checks, "assets": []}))
    rv("-w", ws, "import", "checks", tmp / "c.json")
    sub = tmp / "sub"
    (sub / "evidence").mkdir(parents=True)
    (sub / "evidence" / "e.txt").write_text("x\n")
    (sub / "compliance.json").write_text(json.dumps({"claims": [{"requirement": r, "status": s, "evidence": "evidence/e.txt"} for r, s in statuses]}))
    rv("-w", ws, "import", "submission", sub, "--reviewer", "rev-a")
    return ws


def unsupported(r):
    return r["exit"] == 2 and "unrecognized arguments" in r["stderr"]


def p003(tmp):
    ws = tmp / "ws"
    rv("init", ws)
    (tmp / "r.json").write_text(json.dumps({"requirements": [{"id": "R-1", "mandatory": True}]}))
    rv("-w", ws, "import", "requirements", tmp / "r.json")
    (tmp / "c.json").write_text('{"schema":"rlt-rv/checks/v1","assets":[],"checks":{"R-1":[{"engine":"command","argv":["{python}","-c","raise SystemExit(1)"]}],'
                                '"R-1":[{"engine":"command","argv":["{python}","-c","print(1)"]}]}}')
    imp = rv("-w", ws, "import", "checks", tmp / "c.json")
    registry = ws / "requirements" / "checks.json"
    if imp["exit"] == 2 and "JSON_DUPLICATE_KEY" in imp["stderr"] and not registry.exists():
        return "HANDLED", {"import": imp, "registry_written": False}
    sub = tmp / "sub"
    (sub / "evidence").mkdir(parents=True)
    (sub / "evidence" / "e.txt").write_text("x\n")
    (sub / "compliance.json").write_text(json.dumps({"claims": [{"requirement": "R-1", "status": "PASS", "evidence": "evidence/e.txt"}]}))
    rv("-w", ws, "import", "submission", sub, "--reviewer", "rev-a")
    rv("-w", ws, "reconcile", "--allow-exec")
    overall = json.loads((ws / "reports" / "reconciliation.json").read_text())["overall"]["status"]
    kept = len(json.loads(registry.read_text())["checks"]["R-1"]) if registry.exists() else None
    return ("DEFECT_REPRODUCED" if imp["exit"] == 0 and overall == "VERIFIED" else "OTHER"), {"import": imp, "checks_kept": kept, "overall": overall}


def p006(tmp):
    reqs = [{"id": "R-1", "mandatory": True}, {"id": "R-2", "mandatory": True}]
    ws = ws_with(tmp, reqs, {"R-1": [{"engine": "command", "argv": PASS}]}, [("R-1", "PASS")])
    pin_r = hashlib.sha256((ws / "requirements" / "requirements.json").read_bytes()).hexdigest()
    pin_c = hashlib.sha256((ws / "requirements" / "checks.json").read_bytes()).hexdigest()
    first = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    if unsupported(first):
        return "UNSUPPORTED_OPTION", first
    before = json.loads((ws / "reports" / "reconciliation.json").read_text())["overall"]["status"]
    (tmp / "narrow.json").write_text(json.dumps({"requirements": [reqs[0]]}))
    rv("-w", ws, "import", "requirements", tmp / "narrow.json", "--replace")
    again = rv("-w", ws, "reconcile", "--allow-exec", "--expect-requirements", pin_r, "--expect-checks", pin_c)
    after = json.loads((ws / "reports" / "reconciliation.json").read_text())["overall"]["status"]
    ok = before == "INCOMPLETE" and again["exit"] == 2 and "ROSTER_MISMATCH" in again["stderr"] and after == "INCOMPLETE"
    return ("HANDLED" if ok else "DEFECT_REPRODUCED"), {"before": before, "pinned_reconcile_after_replacement": again, "recorded_after": after}


def p017(tmp):
    out = {}
    for name, argv, claim in (("verified", PASS, "PASS"), ("fail", ["{python}", "-c", "raise SystemExit(1)"], "FAIL"), ("incomplete", ["/nonexistent/tool"], "PASS")):
        (tmp / name).mkdir()
        ws = ws_with(tmp / name, [{"id": "R-1", "mandatory": True}], {"R-1": [{"engine": "command", "argv": argv}]}, [("R-1", claim)])
        r = rv("-w", ws, "reconcile", "--allow-exec", "--verdict-exit")
        if unsupported(r):
            return "UNSUPPORTED_OPTION", r
        p = rv("-w", ws, "report", "--verdict-exit")
        out[name] = {"overall": json.loads((ws / "reports" / "reconciliation.json").read_text())["overall"]["status"], "reconcile": r["exit"], "report": p["exit"]}
    ok = [(v["overall"], v["reconcile"], v["report"]) for v in out.values()] == [("VERIFIED", 0, 0), ("FAIL", 1, 1), ("INCOMPLETE", 3, 3)]
    return ("HANDLED" if ok else "DEFECT_REPRODUCED"), out


PROBES = [("P-003/004B-1", "P-003", "RV-DEV-001", p003), ("P-006/004B-1", "P-006", "RV-DEV-002", p006), ("P-017/004B-1", "P-017", "RV-DEV-010", p017)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = []
    for pid, maps, req, fn in PROBES:
        with tempfile.TemporaryDirectory() as td:
            try:
                outcome, obs = fn(Path(td))
            except Exception as exc:
                outcome, obs = "PROBE_ERROR", repr(exc)
        res.append({"id": pid, "maps_to": maps, "requirement": req, "outcome": outcome, "observed": obs})
        print(f"{pid} -> {maps}  {outcome}")
    Path(a.out).write_text(json.dumps({"format": "rlt-sdk-004b/versioned-probes/1", "probes": res}, indent=1, sort_keys=True) + "\n")
    return 1 if any(r["outcome"] == "PROBE_ERROR" for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
