"""O1-F01 benchmark (illustrative, not an acceptance threshold): admission wall time on large inputs.

    python3 -I benchmark.py --src TREE/src --controls REGISTRATION_ROOT --out RESULTS.json

For each engine, three sizes of distinct names, each also with the planted duplicates of
tests/test_o1_f01_duplicates.py; median of 3 perf_counter observations of run_oxilean / run_nanoda
with the backend process replaced. Records list.count calls observed in one extra run.
"""
import argparse, hashlib, json, platform, statistics, sys, time
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--controls", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--sizes", nargs="*", type=int, default=[1000, 5000, 20000])
a = ap.parse_args()
sys.path[:0] = [str(Path(a.src).resolve()), str(Path(a.controls).resolve())]
from rlt_rv.backends import engines  # noqa: E402
from tests import test_o1_f01_duplicates as F  # noqa: E402
assert str(Path(engines.__file__).resolve()).startswith(str(Path(a.src).resolve()))
rows = []
for n in a.sizes:
    F.N_LARGE = n
    for kind in ("distinct", "planted"):
        names = [f"decl.{i:08d}" for i in range(n)] if kind == "distinct" else F.large_names()
        for engine in F.BUILD:
            out = F.BUILD[engine](names)
            ts = []
            for _ in range(3):
                t0 = time.perf_counter(); r = F.run(engine, out); ts.append(time.perf_counter() - t0)
            probe = F._ListCountProbe(); F.run(engine, out, probe=probe)
            rows.append({"engine": engine, "names": len(names), "input": kind, "median_s": round(statistics.median(ts), 6),
                         "list_count_calls": probe.calls, "status": r.status})
doc = {"engines_py_sha256": hashlib.sha256(Path(engines.__file__).read_bytes()).hexdigest(),
       "python": platform.python_version(), "rows": rows}
Path(a.out).write_text(json.dumps(doc, indent=1) + "\n")
for r in rows: print(r)
