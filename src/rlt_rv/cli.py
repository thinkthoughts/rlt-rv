"""Command-line interface: init, import, validate, reconcile, report."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from . import __version__
from .adapters import BUILTIN, detect_adapter, find_compliance, load_adapter
from .archive import detect_kind, extract
from .engines import available
from .ingest import import_submission
from .reconcile import bind_roster, reconcile
from .report import load_reconciliation, verdict_exit, write_reports
from .requirements import (
    REQ_SCHEMA,
    load_checks_source,
    load_requirements_source,
    merge_requirements,
)
from .util import RvError, dump_json
from .validate import validate_workspace
from .workspace import Workspace


def _ws(args) -> Workspace:
    return Workspace.open(Path(getattr(args, "workspace", ".")))


def cmd_init(args) -> int:
    ws = Workspace.init(Path(args.directory), args.title or Path(args.directory).resolve().name)
    print(f"initialised workspace {ws.root}")
    if args.requirements:
        _import_requirements(ws, Path(args.requirements), args.adapter, replace=True)
    return 0


def _import_requirements(ws: Workspace, src: Path, adapter_spec: str | None, replace: bool) -> None:
    is_table = src.is_file() and src.suffix.lower() in (".json", ".tsv", ".csv")
    if not is_table and detect_kind(src) in ("zip", "tar", "directory"):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "x"
            _, files = extract(src, dest)
            adapter = detect_adapter(files) if adapter_spec in (None, "auto") else load_adapter(adapter_spec)
            hits = find_compliance(adapter, files)
            if len(hits) != 1:
                raise RvError(f"{src.name}: expected one compliance template, found {hits}")
            reqs = load_requirements_source(dest / hits[0], adapter, f"{src.name}:{hits[0]}")
    else:
        adapter = None if adapter_spec in (None, "auto") else load_adapter(adapter_spec)
        reqs = load_requirements_source(src, adapter, src.name)
    merged = merge_requirements(ws.requirements(), reqs, replace)
    dump_json({"schema": REQ_SCHEMA, "requirements": merged}, ws.requirements_file)
    print(f"registered {len(reqs)} requirement(s); registry holds {len(merged)}")


def cmd_import(args) -> int:
    ws = _ws(args)
    src = Path(args.source)
    if args.kind == "submission":
        if not args.reviewer:
            raise RvError("import submission requires --reviewer ID")
        rec = import_submission(ws, src, args.reviewer, args.adapter or "auto", args.sha256, args.replace)
        n_err = sum(1 for f in rec["parse_findings"] if f["severity"] == "error")
        print(
            f"imported {args.reviewer}: adapter {rec['adapter']['name']}, {len(rec['claims'])} claim(s), "
            f"{len(rec['manifest'])} file(s), archive sha256 {rec['source']['sha256'] or '(directory)'}"
            + (f", {n_err} parse error(s)" if n_err else "")
        )
    elif args.kind == "requirements":
        _import_requirements(ws, src, args.adapter, args.replace)
    elif args.kind == "checks":
        if ws.checks_file.exists() and not args.replace:
            raise RvError("checks already registered (use --replace)")
        staging = ws.assets_dir.with_name(".assets-staging")
        if staging.exists():
            shutil.rmtree(staging)
        try:
            doc = load_checks_source(src, staging, src.name)
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
        if ws.assets_dir.exists():
            shutil.rmtree(ws.assets_dir)
        if staging.exists():
            staging.rename(ws.assets_dir)
        dump_json(doc, ws.checks_file)
        n = sum(len(v) for v in doc["checks"].values())
        print(f"registered {n} independent check(s) for {len(doc['checks'])} requirement(s); {len(doc['assets'])} asset(s)")
    return 0


def cmd_validate(args) -> int:
    ws = _ws(args)
    findings = validate_workspace(ws)
    if args.json:
        print(json.dumps(findings, indent=2, sort_keys=True))
    else:
        for f in findings:
            if f["severity"] == "info" and not args.verbose:
                continue
            print(f"{f['severity'].upper():7} {f['code']:26} {f['scope']:24} {f['message']}")
        errs = sum(f["severity"] == "error" for f in findings)
        warns = sum(f["severity"] == "warning" for f in findings)
        print(f"validation: {errs} error(s), {warns} warning(s)")
    return 1 if any(f["severity"] == "error" for f in findings) else 0


def cmd_reconcile(args) -> int:
    ws = _ws(args)
    mode = "none" if args.no_checks else "cached" if args.cached else "run"
    binding = None
    if args.expect_requirements is not None or args.expect_checks is not None:
        binding = bind_roster(ws, args.expect_requirements, args.expect_checks)  # refuses before anything runs
    doc = reconcile(ws, allow_exec=args.allow_exec, mode=mode, roster_binding=binding)
    width = max([len(r["id"]) for r in doc["requirements"]] + [11])
    for r in doc["requirements"]:
        print(f"{r['id']:{width}}  {r['independent']['status']:11}  {r['consolidated']}")
    counts = ", ".join(f"{k} {v}" for k, v in doc["counts"].items() if v)
    print(f"reconciled {len(doc['requirements'])} requirement(s) across {len(doc['reviewers'])} reviewer(s): {counts}")
    print(f"overall: {doc['overall']['status']} — {doc['overall']['reason']}")
    if binding is not None:
        print(f"roster binding: {binding['status']} — {binding['meaning']} (requirements sha256 {binding['requirements']['observed']}, "
              f"checks sha256 {binding['checks']['observed']}{'' if binding['checks']['pinned'] else ', unpinned'})")
    print(f"wrote {ws.rel(ws.reports_dir / 'reconciliation.json')}, matrix.tsv, matrix.md")
    if args.verdict_exit:
        return verdict_exit(doc)
    errs = sum(f["severity"] == "error" for f in doc["validation"])
    return 1 if args.strict and errs else 0


def cmd_report(args) -> int:
    ws = _ws(args)
    code = verdict_exit(load_reconciliation(ws)) if args.verdict_exit else 0  # refuses before writing anything
    a = write_reports(ws)
    if args.print:
        print((ws.reports_dir / "assessment.md").read_text(encoding="utf-8"))
    print(f"overall: {a['overall']['status']} — {a['overall']['reason']}")
    print(f"wrote {ws.rel(ws.reports_dir / 'assessment.md')}, assessment.json")
    return code


VERDICT_HELP = ("exit with the overall verdict: VERIFIED 0, FAIL 1, INCOMPLETE 3, refusal 2 "
                "(an unknown or inconsistent recorded verdict is a refusal); without it the exit status is the legacy one")


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-w", "--workspace", default=argparse.SUPPRESS, help="workspace directory (default: .)")

    p = argparse.ArgumentParser(prog="rlt-rv", description="RLT-RV independent reciprocal verification")
    p.add_argument("--version", action="version", version=f"rlt-rv {__version__}")
    p.add_argument("-w", "--workspace", default=".", help="workspace directory (default: .)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("init", help="create a verification workspace")
    s.add_argument("directory")
    s.add_argument("--title")
    s.add_argument("--requirements", help="register requirements at creation (JSON, TSV, or template archive)")
    s.add_argument("--adapter", default="auto", help="adapter for a template archive")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("import", parents=[common], help="import a submission, requirements, or independent checks")
    s.add_argument("kind", choices=["submission", "requirements", "checks"])
    s.add_argument("source", help="archive (zip/tar), directory, or registry file")
    s.add_argument("--reviewer", help="reviewer id (submissions)")
    s.add_argument("--adapter", default="auto", help=f"layout adapter: auto, {', '.join(sorted(BUILTIN))}, or adapter.json")
    s.add_argument("--sha256", help="expected sha256 of the archive (pins the import)")
    s.add_argument("--replace", action="store_true", help="replace an existing entry")
    s.set_defaults(func=cmd_import)

    s = sub.add_parser("validate", parents=[common], help="check structure, evidence references and sha256 integrity")
    s.add_argument("--json", action="store_true")
    s.add_argument("-v", "--verbose", action="store_true", help="include informational findings")
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("reconcile", parents=[common], help="run independent checks and reconcile claims per requirement")
    s.add_argument("--allow-exec", action="store_true", help=f"permit engines that run programs ({', '.join(available())})")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--no-checks", action="store_true", help="execute nothing; reuse results whose binding is unchanged, mark the rest STALE")
    g.add_argument("--cached", action="store_true", help="reuse cached PASS/FAIL results whose binding is unchanged; execute the rest")
    s.add_argument("--strict", action="store_true", help="exit 1 when validation reports errors")
    s.add_argument("--expect-requirements", metavar="SHA256",
                   help="independently supplied SHA-256 of requirements/requirements.json; a mismatch refuses (exit 2) before anything runs")
    s.add_argument("--expect-checks", metavar="SHA256",
                   help="independently supplied SHA-256 of requirements/checks.json; a mismatch refuses (exit 2) before anything runs")
    s.add_argument("--verdict-exit", action="store_true", help=VERDICT_HELP)
    s.set_defaults(func=cmd_reconcile)

    s = sub.add_parser("report", parents=[common], help="write the consolidated Markdown and JSON assessment")
    s.add_argument("--print", action="store_true", help="also print the Markdown assessment")
    s.add_argument("--verdict-exit", action="store_true", help=VERDICT_HELP)
    s.set_defaults(func=cmd_report)

    from .compare import add_parser as _compare_parser
    _compare_parser(sub)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except RvError as exc:
        print(f"rlt-rv: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
