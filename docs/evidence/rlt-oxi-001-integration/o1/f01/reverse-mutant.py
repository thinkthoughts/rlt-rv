"""O1-F01 mutation control M11: restore the quadratic expression in both admission paths of the corrected candidate.

    python3 -I reverse-mutant.py --src CANDIDATE/src --controls REGISTRATION_ROOT --out RESULTS.json

The registered replacement call (``dup = _duplicates(names)``, two occurrences) is swapped back for the
94bd064 expression in a copy of the tree. DETECTED when tests.test_o1_f01_duplicates fails on the copy
and passes on the unmutated candidate. Exit 0 when detected.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--controls", required=True)
ap.add_argument("--out", required=True); a = ap.parse_args()
ENG = "rlt_rv/backends/engines.py"
NEW, OLD = "    dup = _duplicates(names)\n", "    dup = sorted({n for n in names if names.count(n) > 1})\n"
src, ctl = Path(a.src).resolve(), Path(a.controls).resolve()


def suite(tree):
    env = {**os.environ, "PYTHONPATH": f"{tree}{os.pathsep}{ctl}"}
    cp = subprocess.run([sys.executable, "-m", "unittest", "tests.test_o1_f01_duplicates"], cwd=ctl, env=env,
                        capture_output=True, text=True, timeout=900)
    return {"exit": cp.returncode, "tail": cp.stderr.strip().splitlines()[-1:]}


text = (src / ENG).read_text()
doc = {"mutant": "M11", "matches": text.count(NEW), "reference": suite(src)}
if doc["matches"] == 2:
    with tempfile.TemporaryDirectory() as td:
        copy = Path(td) / "src"
        shutil.copytree(src, copy, ignore=shutil.ignore_patterns("__pycache__"))
        (copy / ENG).write_text(text.replace(NEW, OLD))
        doc["mutated"] = suite(copy)
doc["status"] = ("DETECTED" if doc["matches"] == 2 and doc["reference"]["exit"] == 0 and doc["mutated"]["exit"] != 0
                 else "NOT_APPLIED" if doc["matches"] != 2 else "SURVIVED")
Path(a.out).write_text(json.dumps(doc, indent=1) + "\n"); print(json.dumps(doc))
sys.exit(0 if doc["status"] == "DETECTED" else 1)
