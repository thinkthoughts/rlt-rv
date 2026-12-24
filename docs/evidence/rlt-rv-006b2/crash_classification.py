"""Exit status of a checkout's checker on records and exports that once made it crash, or might.

    python -B crash_classification.py CHECKOUT      # CHECKOUT at 8ca8ed8 (006B) or 3ba94cb (006B2)

Each case runs the command line in its own process. A Python traceback exits 1, the status that means CONTRADICTED.
Case `control` is an untouched agreeing record. The last case is the same record with an error injected into the checker:
it stands for any failure nobody foresaw. Developer reproduction; the runs are synthetic.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "src")]
from tests import test_execution_correspondence as T  # noqa: E402


def field(change):
    def make():
        b = T.count()
        change(b.claim)
        return b
    return make


def export(change):
    """O3.count_five with a changed export, and a proof document that names the changed digest."""
    def make():
        b = T.count()
        e = b.claim["proof"]["export"] = b.put("export.ndjson", change(T.fixture("o3/Exec.ndjson").decode()).encode())
        b.document(lambda d: d["export"].update(sha256=e["sha256"]))
        return b
    return make


def document(change):
    def make():
        b = T.count()
        b.document(change)
        return b
    return make


def surrogate_axiom(text):
    line = next(x for x in text.splitlines() if '"str":"propext"' in x)
    return text.replace(line, line.replace("propext", "\\ud800"))


def deep_array():
    b = T.count()
    b.raw = lambda s: "[" * 200000
    return b


CASES = {
    "control": T.count,
    "surrogate in the theorem's value": field(lambda c: c["cases"][0]["theorem_says"].update(value="\ud800")),
    "surrogate in the reading": field(lambda c: c["reading"].update(text="\ud800")),
    "surrogate in a file path": field(lambda c: c["program"]["source"].update(path="\ud800")),
    "NUL in a file path": field(lambda c: c["program"]["source"].update(path="a\0b")),
    "very long file path": field(lambda c: c["program"]["source"].update(path="a" * 5000)),
    "surrogate in an axiom name of the export": export(surrogate_axiom),
    "export cut in the middle": export(lambda t: t[:len(t) // 2]),
    "empty export": export(lambda t: ""),
    "record nested 200000 deep": deep_array,
    "proof document with a number for a row": document(lambda d: d["rows"].append(5)),
    "surrogate in an engine name": document(lambda d: d["engines"].append({"engine": "\ud800", "status": "completed"})),
}
INJECT = "from rlt_rv.execution import record, __main__ as m\ndef fail(case): raise RuntimeError('injected')\nrecord.decide = fail\nimport sys\nsys.exit(m.main(['check', sys.argv[1]]))"


def show(name, make, command=("-m", "rlt_rv.execution", "check")):
    with tempfile.TemporaryDirectory() as t:
        path = make().write(Path(t).resolve())
        p = subprocess.run([sys.executable, "-B", *command, str(path)], capture_output=True, text=True,
                           cwd=t, env={"PATH": os.environ["PATH"], "PYTHONPATH": str(root / "src")}, timeout=300)
    last = (p.stderr.strip().splitlines() or [""])[-1].encode("ascii", "backslashreplace").decode()
    print(json.dumps({"case": name, "exit": p.returncode, "result": json.loads(p.stdout)["result"] if p.stdout else None,
                      "traceback": "Traceback" in p.stderr, "says": last.split(":")[0]}))


for name, make in CASES.items():
    show(name, make)
show("injected error", T.count, ("-c", INJECT))
