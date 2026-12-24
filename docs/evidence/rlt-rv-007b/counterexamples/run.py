"""Show each case to the accepted RLT-RV 0.4.0. Nothing in the checkout changes.

    python3 -I run.py ACCEPTED_VENV_BIN RLT_CHECKOUT > results.json

For every case the requirement's title is the stronger claim, and its registered check establishes the weaker statement only. For the
12 false claims a second workspace registers a check of the stronger claim itself, to show that the engine can say FAIL.
"""
import json, subprocess, sys, tempfile
from pathlib import Path

BIN, RLT, HERE = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), Path(__file__).resolve().parent
D = json.loads((HERE / "cases.json").read_text())


def reconcile(case, mode, title):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); ws = t / "ws"
        check = {"engine": "command", "argv": ["{python}", "-I", str(HERE / "evidence.py"), mode, case, str(RLT)]}
        (t / "r.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": [{"id": case, "title": title}]}))
        (t / "c.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": {case: [check]}, "assets": []}))
        for a in (["init", ws, "--title", case], ["-w", ws, "import", "requirements", t / "r.json"], ["-w", ws, "import", "checks", t / "c.json"], ["-w", ws, "reconcile", "--allow-exec"]):
            p = subprocess.run([str(BIN / "rlt-rv"), *map(str, a)], capture_output=True, text=True, timeout=300)
            if p.returncode not in (0, 1, 3):
                raise SystemExit(f"{case}: {a[0]}: exit {p.returncode}: {p.stderr[-500:]}")
        r = json.loads((ws / "reports/reconciliation.json").read_text())
        return r["overall"]["status"], r["requirements"][0]["consolidated"]


out, bad = [], 0
for kind in ("false_claims", "open_claims"):
    for c in D[kind]:
        got = reconcile(c["id"], "weaker", c["stronger"])
        row = {"id": c["id"], "claim": c["stronger"], "claim_is": "FALSE" if kind == "false_claims" else "OPEN", "accepted_code": got}
        if kind == "false_claims":
            row["same_code_with_a_check_of_the_claim"] = reconcile(c["id"], "stronger", c["stronger"])
            bad += row["same_code_with_a_check_of_the_claim"] != ("FAIL", "VERIFIED_FAIL")
        bad += got != ("VERIFIED", "VERIFIED_PASS")
        out.append(row)
print(json.dumps({"accepted_code": D["accepted_code"], "cases": out, "unexpected": bad}, indent=1, ensure_ascii=False))
sys.exit(bool(bad))
