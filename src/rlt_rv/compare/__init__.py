"""RLT-RV-004 comparative software verification.

`rlt-rv compare validate|run|replay|verify` — register a baseline and a
candidate commit, run identical registered cases on both inside an isolated
sandbox, audit registered RLT mathematical claims, and write a deterministic
JSON and Markdown assessment. No AI model or network service is involved.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from ..util import atomic_write_text
from . import assess as _assess
from . import report as _report
from .registry import RegistryError, load, verify_inputs
from ..strictjson import loads as strict_loads_json
from .runner import NotAuthorized, run_experiment
from .sandbox import IsolationUnavailable

# RLT commit providing `rlt audit` (RLT-AGENT-001) used by the consolidated replay.
RLT_AUDIT_COMMIT = "5b89f97a32f0628e5a810e3e47eb049352535107"


def _write_audits(run: dict, out: Path) -> None:
    d = out / "rlt-audits"
    for key, a in sorted(run["rlt_audits"].items()):
        if a.get("document") is not None:
            name = key.replace(":", "__").replace("/", "_").removesuffix(".json")
            atomic_write_text(d / f"{name}.json", json.dumps(a["document"], indent=2, sort_keys=True,
                                                             ensure_ascii=False) + "\n")


def execute(exp: Path, out: Path | None, *, allow_exec: bool, rlt_root=None, rlt_bin=None, skip_rlt=False) -> dict:
    try:
        run = run_experiment(exp, allow_exec=allow_exec, rlt_root=rlt_root, rlt_bin=rlt_bin, skip_rlt=skip_rlt)
        a = _assess.assess(run)
    except (RegistryError, NotAuthorized, IsolationUnavailable) as exc:
        a = _assess.invalid(f"{type(exc).__name__}: {exc}", str(exp))
        run = None
    if out is not None:
        _report.write(a, out)
        if run is not None:
            _write_audits(run, out)
    return a


def cmd_compare(args) -> int:
    exp = Path(args.experiment)
    if args.action == "validate":
        try:
            doc, d = load(exp)
            ins = verify_inputs(doc, exp.resolve().parent)
        except RegistryError as exc:
            print(f"INVALID: {exc}", file=sys.stderr)
            return 2
        print(f"experiment {doc['id']} registration sha256 {d}; {len(ins)} pinned input(s) verified; "
              f"{len(doc['cases'])} case(s)")
        return 0
    if args.action == "verify":
        p = exp / "assessment.json" if exp.is_dir() else exp
        a = strict_loads_json(p.read_bytes())
        ok = _assess.assessment_digest(a) == a.get("assessment_sha256")
        print(("verified " if ok else "MISMATCH ") + str(a.get("assessment_sha256")))
        return 0 if ok else 1
    out = Path(args.out) if args.out else None
    a = execute(exp, out, allow_exec=args.allow_exec, rlt_root=args.rlt_root, rlt_bin=args.rlt_bin,
                skip_rlt=args.skip_rlt)
    o = a["overall"]
    if args.action == "run":
        print(f"overall: {o['status']} — {'; '.join(o['reasons'])}")
        if out is not None:
            print(f"wrote {out / 'assessment.json'}, {out / 'assessment.md'}")
        return o["exit"]
    # replay
    ref_path = Path(args.against) / "assessment.json"
    ref = strict_loads_json(ref_path.read_bytes())
    if _assess.assessment_digest(ref) != ref.get("assessment_sha256"):
        print(f"replay: {ref_path} has been modified (digest mismatch)", file=sys.stderr)
        return 1
    same = a.get("assessment_sha256") == ref["assessment_sha256"]
    print(f"replay: {o['status']}; assessment sha256 {a.get('assessment_sha256')} "
          + ("IDENTICAL to" if same else "DIFFERS from") + f" {ref['assessment_sha256']}")
    return 0 if same else 1


def add_parser(sub) -> None:
    s = sub.add_parser("compare", help="RLT-RV-004 comparative verification of a baseline and a candidate commit")
    s.add_argument("action", choices=["validate", "run", "replay", "verify"])
    s.add_argument("experiment", help="experiment registry (rlt-rv/experiment/v1); for verify, an output directory")
    s.add_argument("--out", help="directory for assessment.json, assessment.md and rlt-audits/")
    s.add_argument("--against", help="replay: directory holding the reference assessment.json")
    s.add_argument("--allow-exec", action="store_true",
                   help="authorize executing the subject repositories' code (always inside the isolation sandbox)")
    s.add_argument("--rlt-root", help="RLT checkout with a built `rlt` (default: $RLT_RV_AUDIT_ROOT)")
    s.add_argument("--rlt-bin", help="rlt binary (default: <rlt-root>/target/release/rlt)")
    s.add_argument("--skip-rlt", action="store_true", help="do not audit RLT claims (the result is at most INCONCLUSIVE)")
    s.set_defaults(func=cmd_compare)
