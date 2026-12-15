#!/usr/bin/env python3
"""Record which optional Lean backends the SDK discovers here, and hold a phase to what it claims.

    backend_discovery.py discover RECORD.json --phase NAME [--expect absent | --expect present --oxilean EXE --nanoda EXE]
    backend_discovery.py evidence WORKSPACE --expect absent | --expect present --oxilean EXE --nanoda EXE

`discover` asks the SDK's own functions, in the environment it is started in, and always writes the record.
`evidence` reads what a workspace of the `lean` example actually executed: absence means that no optional obligation
ran, presence that each ran on exactly the named executables. Exit 0 as expected (or no expectation); 1 otherwise.
"""

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

NAMES = {"oxilean": "oxilean-verify", "nanoda": "rlt-oxi-nanoda-perdecl"}
VARIABLES = ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL", "RLT_SDK_NANODA_PINNED",
             "RLT_SDK_NANODA_PATCHED")
OPTIONAL = ("OX-PASS", "OX-WRONG", "OX-REDEFINED", "OX-INVALID", "OX-SORRY", "EN-COMPARE")


def sha(path) -> "str | None":
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if path and Path(path).is_file() else None


def discover(a) -> "tuple[dict, list]":
    from rlt_sdk.lean_backends import nanoda_status, oxilean_status
    env = {v: os.environ[v] for v in VARIABLES if os.environ.get(v)}
    found, bad = {}, []
    for n, status in (("oxilean", oxilean_status()), ("nanoda", nanoda_status())):
        found[n] = {"on_path": shutil.which(NAMES[n]), "available": status.available, "executable": status.executable,
                    "executable_sha256": sha(status.executable), "detail": status.detail}
        f = found[n]
        if a.expect == "absent" and (f["on_path"] or f["executable"] or f["available"]):
            bad.append(f"{n} is discoverable: {f['executable'] or f['on_path']}")
        if a.expect == "present":
            want = os.path.realpath(getattr(a, n))
            if not f["available"] or f["executable"] != want:
                bad.append(f"{n}: discovered {f['executable']} ({f['detail']}), expected {want}")
            if f["on_path"]:
                bad.append(f"{n} is also on PATH: {f['on_path']}")
    if a.expect == "absent" and env:
        bad.append("set: " + ", ".join(env))
    doc = {"format": "rlt-sdk-002/backend-discovery/1", "phase": a.phase, "expected": a.expect, "as_expected": None if a.expect is None else not bad,
           "problems": bad, "path": os.environ.get("PATH", "").split(os.pathsep), "variables": env, "backends": found}
    Path(a.target).write_text(json.dumps(doc, indent=1) + "\n")
    return doc, bad


def evidence(a) -> "tuple[dict, list]":
    ws, bad, rows = Path(a.target), [], {}
    runs = sorted((ws / "evidence").glob("run-*"))
    if not runs:
        bad.append("no evidence run")
    for run in runs:
        tools = json.loads((run / "run.json").read_text())["tools"]
        for n in NAMES:
            if a.expect == "absent" and tools.get(n, {}).get("status") != "UNAVAILABLE":
                bad.append(f"{run.name}: {n} was {tools.get(n, {}).get('status')}")
        for o in OPTIONAL:
            x = json.loads((run / o / "execution.json").read_text())
            rows[f"{run.name}/{o}"] = r = {"execution": x["execution"]["status"], "native": x["native"]}
            if a.expect == "absent":
                if (r["execution"], r["native"]) != ("UNAVAILABLE", None) or x["files"]:
                    bad.append(f"{run.name}/{o} was executed: {r['execution']}, native {r['native']}, {len(x['files'])} file(s)")
                continue
            if r["execution"] != "COMPLETED":
                bad.append(f"{run.name}/{o}: {r['execution']}")
                continue
            doc = json.loads((run / o / "native.json").read_text())["document"]
            if o == "EN-COMPARE":
                ran = {e["engine"]: e for e in doc["engines"] if e["status"] == "completed"}
                r["engines"] = sorted(ran)
                r["nanoda_sha256"] = ran.get("nanoda", {}).get("identity", {}).get("executable_sha256")
                if r["engines"] != ["nanoda", "oxilean"] or r["nanoda_sha256"] != sha(a.nanoda):
                    bad.append(f"{run.name}/{o}: not run by exactly the named engines")
            else:
                r["oxilean_sha256"] = doc["requirements"]["backend_identity"].get("executable_sha256")
                if r["oxilean_sha256"] != sha(a.oxilean):
                    bad.append(f"{run.name}/{o}: run by another executable")
    return {"workspace": ws.name, "expected": a.expect, "executions": rows, "problems": bad}, bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("discover", "evidence"))
    ap.add_argument("target")
    ap.add_argument("--phase", default="")
    ap.add_argument("--expect", choices=("absent", "present"))
    ap.add_argument("--oxilean")
    ap.add_argument("--nanoda")
    a = ap.parse_args(argv)
    if a.expect == "present" and not (a.oxilean and a.nanoda) or a.what == "evidence" and not a.expect:
        ap.error("--expect present needs --oxilean and --nanoda; evidence needs --expect")
    doc, bad = (discover if a.what == "discover" else evidence)(a)
    print(json.dumps(doc, indent=1))
    for b in bad:
        print(f"not {a.expect}: {b}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
