"""Stand-in interpreter for procedure-level controls (registration 003 §1). Synthetic; never live evidence.

Installed as `python3` (and as the venv's python) on PATH for one run of a checkout's vps-acceptance.sh.
It logs every invocation to $STUB_LOG and plays the scenario in $STUB_SCENARIO. The O2 procedure checkers
(suite_check.py, procedure.py) and plain interpreter checks go to the real interpreter $STUB_REAL_PY.
"""

import json
import os
import re
import shutil
import sys
from pathlib import Path

REAL = os.environ["STUB_REAL_PY"]
SC = json.load(open(os.environ["STUB_SCENARIO"]))
args = sys.argv[1:]
with open(os.environ["STUB_LOG"], "a") as f:
    f.write(json.dumps(args) + "\n")


def real():
    os.execv(REAL, [REAL, *args])


def ex(key, default=0):
    sys.exit(SC.get("exits", {}).get(key, default))


def opt(name):
    return args[args.index(name) + 1] if name in args else None


def write(p, text):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(text)


def nested_seal(d):
    import hashlib
    d = Path(d)
    lines = []
    for p in sorted(x for x in d.rglob("*") if x.is_file() and not x.is_symlink() and x.name != "SHA256SUMS"):
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(d).as_posix()}\n")
    (d / "SHA256SUMS").write_text("".join(lines))


a = [x for x in args if x != "-I"]
if a[:2] == ["-m", "venv"]:
    b = Path(a[2]) / "bin"
    b.mkdir(parents=True, exist_ok=True)
    shutil.copy(__file__, b / "python")
    os.chmod(b / "python", 0o755)
    sys.exit(0)
if a[:2] == ["-m", "pip"]:
    ex("pip")
if a and a[0] == "-c":
    code = a[1]
    if "installed_files" in code:
        ex("installed_files")
    if "run_regression" in code:  # the 1d8b0ce form of S13: write its records as registered
        m = re.search(r"'([^']*S13-nanoda-)'", code)
        if m:
            for v in ("pinned", "patched-candidate"):
                write(m.group(1) + v + ".json", json.dumps({"status": SC.get("nanoda", "AS_REGISTERED"), "variant": v}))
        ex("nanoda")
    real()
if a[:2] == ["-m", "unittest"]:
    joined = " ".join(a)
    suite = ("f01" if "test_o1_f01_duplicates" in joined else "o2tests" if "/o2/tests" in joined else
             "studio" if "test_server" in joined else "sdk" if "sdk/tests" in joined else "rltrv")
    sys.stdout.write(SC["logs"].get(suite, "Ran 1 test in 0.1s\n\nOK\n"))
    sys.stdout.flush()
    ex("suite_" + suite)
script = Path(a[0]).name if a else ""
if script in ("suite_check.py", "procedure.py"):
    real()
if script == "o2.py":
    sub = a[1]
    if sub == "run":
        d = Path(opt("--out"))
        d.mkdir(parents=True, exist_ok=True)
        write(d / "summary.json", json.dumps({"status": "COMPLETE"}))
        write(d / "run.json", json.dumps({"status": "COMPLETE", "synthetic_stand_in": True}))
        nested_seal(d)
        if SC.get("symlink"):
            os.symlink("summary.json", d / "linked.json")
    elif sub == "validate":
        if opt("--report"):
            write(opt("--report"), json.dumps({"verdict": SC.get("validate_verdict", "VERIFIED"), "exit": 0,
                                               "recorded_status": "COMPLETE", "recomputed_status": "COMPLETE", "problems": []}))
    elif sub == "native-supplement":
        write(Path(opt("--out")) / "supplement.json", json.dumps({"status": "READY", "synthetic_stand_in": True}))
    elif sub == "native-observe":
        d = Path(opt("--out"))
        write(d / "native.json", json.dumps({"status": "OBSERVED", "observations": [{}, {}, {}], "synthetic_stand_in": True}))
        nested_seal(d)
    elif sub == "native-validate":
        if opt("--report"):
            write(opt("--report"), json.dumps({"verdict": SC.get("native_verdict", "VERIFIED"), "status": "OBSERVED",
                                               "observations": 3, "problems": []}))
    elif sub == "report":
        write(opt("--out"), "# stand-in summary\n")
    elif sub == "kernels":
        if opt("--record"):
            roots = {"rlt": ("06763c72114953a9b1f2251b8e7d993aae9674a6", "cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87"),
                     "rv": ("58f1d40b3e07fb0e2681e5208da319a1f388a7ce", "1513390b2c03e9f06f1e70d9480da2a256e7cb6e2e5e362824445e6129c0ebc8"),
                     "audit": ("5b89f97a32f0628e5a810e3e47eb049352535107", "cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87")}
            good = SC.get("exits", {}).get("o2.kernels", 0) == 0
            write(opt("--record"), json.dumps({"status": "PASS" if good else "FAIL", "synthetic_stand_in": True,
                                               "roots": {n: {"commit": c if good else "0" * 40, "executable_sha256": h} for n, (c, h) in roots.items()}}))
    elif sub == "nanoda-cases":
        d = Path(opt("--out"))
        for v in ("pinned", "patched-candidate"):
            write(d / f"S13-nanoda-{v}.json", json.dumps({"status": SC.get("nanoda", "AS_REGISTERED"), "variant": v}))
    ex("o2." + sub)
if script == "controls.py" and "/o2/" in a[0]:
    n = SC.get("o2_controls_passed", 45)
    out = opt("--out")
    write(out, "".join(json.dumps({"id": f"O2-X{i:02d}", "result": "PASS" if i < n else "FAIL"}) + "\n" for i in range(45))
          + json.dumps({"summary": {"controls": 45, "passed": n}}) + "\n")
    ex("o2controls")
if script == "procedure_controls.py":
    write(opt("--out"), json.dumps({"summary": {"controls": 42, "passed": SC.get("procedure_controls", 42)}}) + "\n")
    ex("procedure_controls")
if script == "controls.py":
    write(opt("--out"), json.dumps({"controls": 46, "pass": 46, "not_pass": [], "summary": True}) + "\n")
    ex("o1controls")
if script == "mutants.py":
    write(opt("--out"), json.dumps({"format": "rlt-rv/oxi-001-o1-mutants/1", "reference": {"passed": True}, "all_detected": True,
                                    "mutants": {f"M{i:02d}": {"status": "DETECTED"} for i in range(1, 11)}}))  # o1/mutants.py record shape
    ex("mutants")
if script == "reverse-mutant.py":
    write(opt("--out"), json.dumps({"mutant": "M11", "status": "DETECTED"}))
    ex("m11")
real()
