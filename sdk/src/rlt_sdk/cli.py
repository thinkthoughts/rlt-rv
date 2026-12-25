"""`rlt-sdk` command line.

Exit status: the RLT / RLT-RV exit for the result (audit: 0 VERIFIED, 1 NOT_VERIFIED or
STATEMENT_MISMATCH, 2 INVALID_REQUEST or EXECUTION_ERROR, 3 IDENTITY_MISMATCH; compare: the
RLT-RV-004 overall exit), 5 when the process gave no trustworthy response (TIMEOUT, PROCESS_ERROR,
OUTPUT_ERROR, DIGEST_MISMATCH), 6 when RLT is missing or not the pinned identity, 64 usage errors.
`correspond`: 0 CORRESPONDS, 1 DIFFERS, 2 REFUSED, 3 NOT_ESTABLISHED (structure only, never a verification result).
`workspace`: 0 done, 1 contradicted or differing, 2 refused, 3 unresolved or incomplete (see rlt_sdk.workspace.cli).
"""

from __future__ import annotations

import argparse
import json
import sys

from . import _pins
from .discovery import IdentityError, MissingDependency
from .results import SDK_STATUSES

EXIT_PROCESS = 5
EXIT_ENVIRONMENT = 6


class _Parser(argparse.ArgumentParser):
    """Usage errors exit 64, as documented; argparse's default, 2, is the status of a refused request."""

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(64, f"{self.prog}: error: {message}\n")


def _client(a):
    from .client import RLT
    kw = {}
    for k in ("convention", "axiom_set", "mode"):
        if getattr(a, k, None):
            kw[k] = getattr(a, k)
    return RLT(a.rlt_root, a.rlt_bin, strict=not a.allow_unpinned, timeout=a.timeout, **kw)


def _emit(a, res) -> int:
    if a.json:
        print(json.dumps(res.to_dict(), indent=2, ensure_ascii=False, sort_keys=True))
    else:
        print(res.summary())
    if res.status in SDK_STATUSES:
        return EXIT_PROCESS
    return res.exit if isinstance(res.exit, int) else EXIT_PROCESS


def _context(p):
    p.add_argument("--convention", help="statement convention (default NAT-DEC)")
    p.add_argument("--axiom-set", dest="axiom_set", help="registered axiom set (default PEANO-ARITH)")
    p.add_argument("--assume", action="append", default=[], metavar="NAME=TEXT",
                   help="an assumption (makes the statement conditional); repeatable")
    p.add_argument("--definitions", help="registered definitions file inside the RLT checkout")
    p.add_argument("--id", help="claim id")


def _assumptions(a):
    out = []
    for s in a.assume:
        if "=" not in s:
            raise SystemExit(f"--assume expects NAME=TEXT, got {s!r}")
        n, t = s.split("=", 1)
        out.append({"name": n.strip(), "written": t.strip()})
    return out


def main(argv=None) -> int:
    ap = _Parser(prog="rlt-sdk", description="RLT SDK developer preview: prove, audit and compare "
                                 "locally with the pinned RLT executable (no AI model, no network).")
    ap.add_argument("--version", action="version", version=f"rlt-sdk {_pins.SDK_VERSION} (RLT {_pins.RLT_COMMIT})")
    ap.add_argument("--rlt-root", help="RLT checkout (default: discovered)")
    ap.add_argument("--rlt-bin", help="rlt executable (default: <root>/target/release/rlt)")
    ap.add_argument("--allow-unpinned", action="store_true", help="run an RLT that differs from the pin (reported)")
    ap.add_argument("--timeout", type=float, default=300.0, help="seconds per RLT process (default 300)")
    ap.add_argument("--json", action="store_true", help="structured output (rlt-sdk/result/1)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("doctor", help="diagnose the installation (offline)")
    d.add_argument("--verify-lib", action="store_true", help="also verify every RLT library entry (slow)")
    sub.add_parser("info", help="pins, located executable and identity")

    p = sub.add_parser("prove", help="bounded proof discovery for one statement; proofs are kernel-replayed")
    p.add_argument("statement")
    _context(p)
    for k in _pins.DISCOVERY_CEILINGS:
        p.add_argument(f"--{k}", type=int, help=f"discovery bound (max {_pins.DISCOVERY_CEILINGS[k]})")

    v = sub.add_parser("verify", help="check a supplied certificate for exactly this statement")
    v.add_argument("statement")
    v.add_argument("certificate")
    _context(v)

    au = sub.add_parser("audit", help="audit one rlt-claim/1 file ('-' for stdin)")
    au.add_argument("claim")
    au.add_argument("--out", help="write the full rlt-audit/1 response here")

    vr = sub.add_parser("verify-result", help="recompute an rlt-audit/1 result_sha256 (not a proof replay)")
    vr.add_argument("file")

    c = sub.add_parser("compare", help="RLT-RV-004 comparative verification of an experiment")
    c.add_argument("experiment")
    c.add_argument("--out")
    c.add_argument("--allow-exec", action="store_true", help="authorize running subject code inside the sandbox")
    c.add_argument("--skip-rlt", action="store_true")

    co = sub.add_parser("correspond", help="structural correspondence of two lean4export files (checks no proof)")
    co.add_argument("left")
    co.add_argument("right")
    co.add_argument("--profile", required=True, choices=("strict", "kernel"),
                    help="strict: every recorded field; kernel: the fields Lean's kernel uses (required, no default)")
    co.add_argument("--target", action="append", help="compare only this declaration (repeatable; default: every constant)")
    co.add_argument("--left-source", help="source files, compared byte for byte (both or neither)")
    co.add_argument("--right-source")
    co.add_argument("--left-outcomes", help="rlt-rv/declaration-outcomes/1 documents shown beside the structure (both or neither)")
    co.add_argument("--right-outcomes")
    co.add_argument("--out", help="write the rlt-rv/correspondence-result/1 document here")
    vc = sub.add_parser("verify-correspondence", help="validate a saved correspondence result: schema, digest, status "
                        "(re-reads no export, checks no proof)")
    vc.add_argument("file")

    dm = sub.add_parser("demo", help="run the local demonstrations (see rlt_sdk.demos)")
    dm.add_argument("which", nargs="?", default="all")
    dm.add_argument("--allow-exec", action="store_true", help="include the comparative demonstrations (5-7)")

    ln = sub.add_parser("lean", help="optional independent Lean-export verification (OxiLean backend, RLT-OXI-001)")
    lsub = ln.add_subparsers(dest="lean_cmd", required=True)
    lsub.add_parser("status", help="is the optional OxiLean backend (and the Nanoda comparison engine) available?")
    lv = lsub.add_parser("verify", help="verify targets of a lean4export file through the RLT-RV OxiLean adapter")
    lv.add_argument("export")
    lv.add_argument("--target", action="append", required=True, help="declaration to verify (repeatable)")
    lv.add_argument("--challenge", help="export stating the targets with sorry (statement correspondence)")
    lv.add_argument("--statement-digest", action="append", default=[], metavar="NAME=SHA256",
                    help="registered statement-closure digest of a target (alternative to --challenge)")
    lv.add_argument("--axiom", action="append", help="permitted axiom (repeatable; default propext, Classical.choice, Quot.sound)")
    lv.add_argument("--kind", action="append", help="permitted target kind (default thm)")
    lv.add_argument("--decl-fuel", help="per-declaration fuel, N or 2^K (default 2^24)")
    lv.add_argument("--decl-timeout", type=int, help="per-declaration deadline in seconds")
    lv.add_argument("--wall-timeout", type=int, help="whole-run deadline in seconds (default 600)")
    lv.add_argument("--oxilean", help="oxilean-verify executable")
    lv.add_argument("--provenance", help="its build provenance")
    lv.add_argument("--out", help="write the full rlt-rv/lean-backend-report/1 here")
    ld = lsub.add_parser("digest", help="RLT statement-closure digest of a declaration (to register a statement)")
    ld.add_argument("export")
    ld.add_argument("target")
    lc = lsub.add_parser("compare", help="declaration-level comparison of the available engines on one export")
    lc.add_argument("export")
    lc.add_argument("--out")
    lc.add_argument("--nanoda-variant", choices=("pinned", "patched-candidate"), default="pinned",
                    help="which Nanoda build may take part (default pinned; the patched candidate only when named)")
    lc.add_argument("--verdict-exit", action="store_true", help="exit 0 only when two identified engines accept every record and no "
                    "sorryAx is declared; 1 on a rejection or sorryAx; 3 otherwise (default: 0 whenever the comparison ran)")
    lr = lsub.add_parser("nanoda-regression", help="the registered indexed-projection fixture on one named Nanoda build")
    lr.add_argument("--variant", required=True, choices=("pinned", "patched-candidate"), help="the build this is (required)")
    lr.add_argument("--nanoda", help="its executable (default: RLT_SDK_NANODA_PERDECL or PATH)")
    lr.add_argument("--provenance", help="its nanoda-provenance.json (default: beside the executable)")
    lr.add_argument("--oxilean", help="oxilean-verify as reference checker (default: the available one)")
    lr.add_argument("--out")
    lsub.add_parser("demo", help="local demonstration: independent Lean engines, no AI model")

    from .workspace import cli as workspace_cli
    workspace_cli.add_parser(sub)

    a = ap.parse_args(argv)
    try:
        if a.cmd == "workspace":
            return workspace_cli.main(a)
        if a.cmd == "lean":
            from . import lean_cli
            return lean_cli.main(a)
        if a.cmd in ("correspond", "verify-correspondence"):
            from . import correspondence
            return correspondence.main(a)
        if a.cmd == "doctor":
            from . import doctor
            a.rlt_root, a.rlt_bin = a.rlt_root, a.rlt_bin
            return doctor.main(a)
        if a.cmd == "demo":
            from . import demos
            return demos.main(a)
        r = _client(a)
        if a.cmd == "info":
            info = {"sdk": _pins.SDK_VERSION, "pins": {"rlt_commit": _pins.RLT_COMMIT, "rlt_rv": _pins.RLT_RV_VERSION,
                    "formats": [_pins.CLAIM_FORMAT, _pins.AUDIT_FORMAT, _pins.EXPERIMENT_FORMAT, _pins.SDK_RESULT_FORMAT]},
                    "identity": r.identity.to_dict(), "context": r.context, "axiom_sets": r.axiom_sets(),
                    "conventions": r.conventions()}
            print(json.dumps(info, indent=2, ensure_ascii=False))
            return 0
        if a.cmd == "prove":
            bounds = {k: getattr(a, k) for k in _pins.DISCOVERY_CEILINGS if getattr(a, k) is not None}
            claim = r.claim(a.statement, id=a.id, assumptions=_assumptions(a), definitions=a.definitions,
                            discover=True, bounds=bounds or None)
            return _emit(a, r.audit(claim))
        if a.cmd == "verify":
            claim = r.claim(a.statement, id=a.id, assumptions=_assumptions(a), definitions=a.definitions,
                            certificate=a.certificate)
            return _emit(a, r.audit(claim))
        if a.cmd == "audit":
            res = r.audit(json.loads(sys.stdin.read()) if a.claim == "-" else a.claim)
            if a.out and res.document is not None:
                doc = dict(res.document)
                if res.environment is not None:
                    doc["environment"] = res.environment
                with open(a.out, "w", encoding="utf-8") as f:
                    json.dump(doc, f, indent=2, ensure_ascii=False, sort_keys=True)
                    f.write("\n")
            return _emit(a, res)
        if a.cmd == "verify-result":
            ok = r.verify_result(a.file)
            print(("digest verified: " if ok else "DIGEST MISMATCH: ") + a.file
                  + " (internal consistency only; not a proof replay, not origin authentication)")
            return 0 if ok else 1
        if a.cmd == "compare":
            return _emit(a, r.compare(a.experiment, a.out, allow_exec=a.allow_exec, skip_rlt=a.skip_rlt))
    except (MissingDependency, IdentityError) as exc:
        print(f"rlt-sdk: {exc}", file=sys.stderr)
        print("rlt-sdk: run `rlt-sdk doctor` for a full diagnosis", file=sys.stderr)
        return EXIT_ENVIRONMENT
    except (ValueError, OSError) as exc:
        print(f"rlt-sdk: {exc}", file=sys.stderr)
        return 64
    return 64


if __name__ == "__main__":
    sys.exit(main())
