"""RLT-OXI-001 O2: registered same-export comparison (docs/RLT-OXI-001-O2-REGISTRATION.md, -CONTROLS.md).

    python3 -I o2.py preflight [--root CHECKOUT]                     identities and corpus only; executes nothing
                                                                     (exit 3 when a backend is not configured)
    python3 -I o2.py run --out DIR [--root CHECKOUT]                 the live comparison (backends from
                                                                     RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE,
                                                                     RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED)
    python3 -I o2.py validate DIR [--root CHECKOUT] [--synthetic]    independent evidence check
    python3 -I o2.py native-supplement --out DIR --lean LEAN [--leanexport EXE] [--release-archive FILE] --rlt-root ROOT
    python3 -I o2.py native-observe --out DIR --supplement FILE --supplement-sha256 HEX
    python3 -I o2.py synthetic-run --out DIR --scenario clean|faults|deviation|mutate_input [--omit ENGINE]
    python3 -I o2.py report DIR --out SUMMARY.md [--native NATIVE_DIR --native-supplement-sha256 HEX] [--synthetic]
                                                                     one-page summary of verified evidence
    python3 -I o2.py native-validate NATIVE_DIR --supplement-sha256 HEX [--report FILE]   independent native check
    python3 -I o2.py kernels KERNELS_DIR [--record FILE]             the inherited RLT roots rlt/ rv/ audit/ (O1)
    python3 -I o2.py nanoda-cases --out DIR                          registered Nanoda regression, both variants

Exit status: 0 COMPLETE (validate: verified and COMPLETE); 1 INVALID or (validate) inconsistent evidence;
2 usage or refusal; 3 INCOMPLETE or UNEXPECTED (validate: verified, not COMPLETE).
The installed rlt-rv (and rlt-sdk) must be the accepted code; run with the venv's python.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CHECKOUT = HERE.parents[3]

from o2study import registration as R  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="o2.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("preflight"); p.add_argument("--root", default=str(CHECKOUT))
    p = sub.add_parser("run"); p.add_argument("--out", required=True); p.add_argument("--root", default=str(CHECKOUT))
    p = sub.add_parser("validate"); p.add_argument("dir"); p.add_argument("--root", default=str(CHECKOUT))
    p.add_argument("--synthetic", action="store_true", help="accept labelled synthetic evidence (controls only)")
    p.add_argument("--report", help="write the validation report (JSON) here")
    p = sub.add_parser("worker"); p.add_argument("job")
    p = sub.add_parser("native-supplement"); p.add_argument("--out", required=True); p.add_argument("--lean")
    p.add_argument("--leanexport"); p.add_argument("--release-archive"); p.add_argument("--rlt-root")
    p.add_argument("--root", default=str(CHECKOUT))
    p = sub.add_parser("native-observe"); p.add_argument("--out", required=True); p.add_argument("--supplement", required=True)
    p.add_argument("--supplement-sha256", required=True)
    p = sub.add_parser("synthetic-run"); p.add_argument("--out", required=True); p.add_argument("--root", default=str(CHECKOUT))
    p.add_argument("--scenario", default="clean"); p.add_argument("--omit", action="append", default=[])
    p.add_argument("--timeout", type=int, default=2)
    p = sub.add_parser("report"); p.add_argument("dir"); p.add_argument("--out", required=True); p.add_argument("--native")
    p.add_argument("--native-supplement-sha256")
    p.add_argument("--root", default=str(CHECKOUT)); p.add_argument("--synthetic", action="store_true")
    p = sub.add_parser("native-validate"); p.add_argument("dir"); p.add_argument("--supplement-sha256", required=True)
    p.add_argument("--report")
    p = sub.add_parser("kernels"); p.add_argument("dir"); p.add_argument("--record")
    p = sub.add_parser("nanoda-cases"); p.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    if a.cmd == "worker":
        from o2study.capture import run_worker
        from o2study.util import read_json
        return run_worker(read_json(a.job))
    if a.cmd == "preflight":
        import os
        from o2study.corpus import CorpusError, load
        from o2study.identity import installed_files, preflight
        problems = installed_files()[1]
        try:
            load(a.root)
        except CorpusError as exc:
            problems += exc.problems
        b, bp = preflight(dict(os.environ))
        problems += bp
        print(json.dumps({"problems": problems, "backends": {k: {"available": v["available"], "executable_sha256": v["executable_sha256"],
                                                                  "reason": v.get("reason")} for k, v in b.items()}}, indent=1))
        return 1 if problems else (3 if any(not v["available"] for v in b.values()) else 0)
    if a.cmd == "run":
        from o2study.runner import UsageError, run
        try:
            doc = run(a.out, root=a.root)
        except UsageError as exc:
            print(f"o2: {exc}", file=sys.stderr)
            return 2
        print(json.dumps({"status": doc["status"], "manifest_sha256": doc["manifest_sha256"],
                          "preflight": doc["preflight"]}, indent=1))
        return R.EXIT[doc["status"]]
    if a.cmd == "synthetic-run":
        import tempfile
        from o2study.corpus import load
        from o2study.runner import run
        from o2study.synthetic import prepare
        _doc, entries = load(a.root)
        sd = prepare(tempfile.mkdtemp(prefix="o2-synth-"), entries, scenario=a.scenario,
                     engines=[e for e in R.ENGINES if e not in a.omit])
        doc = run(a.out, root=a.root, synthetic_dir=sd, timeout_s=a.timeout)
        print(json.dumps({"status": doc["status"], "manifest_sha256": doc["manifest_sha256"]}, indent=1))
        return R.EXIT[doc["status"]]
    if a.cmd == "validate":
        from o2study.validate import validate
        rep = validate(a.dir, root=a.root, synthetic=a.synthetic)
        if a.report:
            Path(a.report).write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
        for p in rep["problems"]:
            print(f"FAIL {p}")
        print(f"{rep['verdict']}: recorded status {rep.get('recorded_status')}, recomputed {rep.get('recomputed_status')}, "
              f"{len(rep['problems'])} problem(s)")
        return rep["exit"]
    if a.cmd == "report":
        from o2study.report import render
        from o2study.util import read_json
        from o2study.validate import validate
        rep = validate(a.dir, root=a.root, synthetic=a.synthetic)
        if rep["problems"]:
            print(f"o2 report: evidence does not verify ({len(rep['problems'])} problems); no summary written", file=sys.stderr)
            return 1
        if not (Path(a.dir) / "summary.json").is_file():
            print(f"o2 report: no comparison was executed (status {rep['recomputed_status']}); no summary written", file=sys.stderr)
            return 3
        native = nv = None
        if a.native:
            from o2study.native import validate_native
            if not a.native_supplement_sha256:
                print("o2 report: --native needs --native-supplement-sha256 (the approved supplement digest)", file=sys.stderr)
                return 2
            nv = validate_native(a.native, supplement_sha256=a.native_supplement_sha256)
            if nv["verdict"] != "VERIFIED":
                for p in nv["problems"]:
                    print(f"FAIL native: {p}", file=sys.stderr)
                print("o2 report: native records do not verify; no summary written", file=sys.stderr)
                return 1
            native = read_json(Path(a.native) / "native.json")
        Path(a.out).write_text(render(a.dir, validation=rep, native=native, native_validation=nv), encoding="utf-8")
        print(f"wrote {a.out} ({rep['recomputed_status']})")
        return 0
    if a.cmd == "native-validate":
        from o2study.native import validate_native
        nv = validate_native(a.dir, supplement_sha256=a.supplement_sha256)
        if a.report:
            Path(a.report).write_text(json.dumps(nv, indent=1, sort_keys=True) + "\n")
        for p in nv["problems"]:
            print(f"FAIL {p}")
        print(f"{nv['verdict']}: {nv['status']}, {nv['observations']} observation(s)")
        return 0 if nv["verdict"] == "VERIFIED" and nv["status"] == "OBSERVED" else 1
    if a.cmd == "kernels":
        from o2study.kernels import check
        doc = check(a.dir)
        if a.record:
            Path(a.record).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        for p in doc["problems"]:
            print(f"FAIL {p}")
        print(f"kernels: {doc['status']}")
        return 0 if doc["status"] == "PASS" else 1
    if a.cmd == "nanoda-cases":
        import os
        from rlt_rv.backends import nanoda
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        bad = 0
        for variant, var in (("pinned", R.ENV[R.NANODA]), ("patched-candidate", R.ENV[R.NANODA_PATCHED])):
            if not os.environ.get(var) or not os.environ.get(R.ENV[R.OXILEAN]):
                print(f"{variant}: {var} or {R.ENV[R.OXILEAN]} not set")
                bad = 1
                continue
            d = nanoda.run_regression(os.environ[var], variant=variant, oxilean=os.environ[R.ENV[R.OXILEAN]])
            (out / f"S13-nanoda-{variant}.json").write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
            print(variant, d["status"], d["reason"], d["result_sha256"])
            bad |= d["status"] != "AS_REGISTERED"
        return 1 if bad else 0
    if a.cmd == "native-supplement":
        from o2study.native import supplement
        doc = supplement(a.out, lean=a.lean, leanexport=a.leanexport, release_archive=a.release_archive,
                         rlt_root=a.rlt_root, checkout=a.root)
        print(json.dumps({"status": doc["status"], "supplement_sha256": doc.get("supplement_sha256")}, indent=1))
        return 0 if doc["status"] == "READY" else 3
    if a.cmd == "native-observe":
        from o2study.native import NativeRefusal, observe
        try:
            doc = observe(a.out, supplement=a.supplement, expect_sha256=a.supplement_sha256)
        except NativeRefusal as exc:
            print(f"o2 native: refused: {exc}", file=sys.stderr)
            return 2
        print(json.dumps({"status": doc["status"], "observations": {o["id"]: o.get("module_verdict") for o in doc["observations"]}}, indent=1))
        return 0 if doc["status"] == "OBSERVED" else 3
    return 2


if __name__ == "__main__":
    sys.exit(main())
