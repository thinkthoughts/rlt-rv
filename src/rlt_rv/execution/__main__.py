"""python -m rlt_rv.execution check RECORD [--out FILE] | axioms EXPORT THEOREM... [--out FILE] | report RECORD --invocation ID --to FILE

No exit status establishes a mathematical verdict. Programs use rlt_rv.execution.caller, which runs `report`.

report: 0 a complete report is in place, with a verdict or a refusal; 64 usage; 70 the checker failed.
check:  0 CONSISTENT (or axioms listed), 1 CONTRADICTED, 3 NOT_ESTABLISHED, 2 refused, 64 usage, 70 unexpected failure.
        Reading these statuses alone is DEPRECATED and unsuitable for acceptance-grade verification: a crash can exit 1 too.
"""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import re
import secrets
import sys
import traceback
from pathlib import Path

from .record import Refused, check, export_axioms

FAILED = 70


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(64, f"{self.prog}: {message}\n")


def _put(path: str, text: str) -> None:
    """Write a new file completely, or leave nothing under its name. An existing file stays untouched."""
    data, part = text.encode("utf-8"), f"{path}.{secrets.token_hex(4)}.partial"
    try:
        with open(part, "xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(part, path)  # fails if the name is taken, unlike rename
        except OSError as exc:
            if exc.errno not in (errno.EPERM, errno.ENOTSUP, errno.ENOSYS):
                raise
            open(path, "xb").close()  # a file system without hard links: reserve the name, then replace
            os.replace(part, path)
    finally:
        if os.path.lexists(part):
            os.unlink(part)


def _out(path: str, text: str) -> None:
    """For --out: writes this one file and no other (006B, control S04). An error removes it; a killed process can leave a part."""
    data = text.encode("utf-8")
    with open(path, "xb") as f:
        try:
            f.write(data)
            f.flush()
        except BaseException:
            os.unlink(path)
            raise


def _report(record: str, invocation: str, place: str) -> int:
    from .caller import REFUSED, REPORT, VERDICT, digest, identity

    def sha():
        return hashlib.sha256(Path(record).read_bytes()).hexdigest()
    before, result, refusal = sha(), None, None
    try:
        result = check(record)
    except Refused as exc:
        refusal = {"code": exc.code, "message": str(exc).encode("utf-8", "backslashreplace").decode("utf-8")}
    if before != sha() or result and result["record_sha256"] != before:
        raise RuntimeError("the record changed while it was checked")
    doc = {"format": REPORT, "invocation": invocation, "record_sha256": before, "checker": identity(), "outcome": VERDICT if result else REFUSED,
           "result": result, "refusal": refusal}
    _put(place, json.dumps({**doc, "report_sha256": digest(doc)}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return 0


def main(argv=None) -> int:
    p = _Parser(prog="rlt_rv.execution", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("check", description="Check one record and print the result document. Reading the exit status alone is DEPRECATED and unsuitable for "
                     "acceptance-grade verification; programs use rlt_rv.execution.caller.")
    a, r = s.add_parser("axioms"), s.add_parser("report", description="For rlt_rv.execution.caller: write one report bound to an invocation.")
    c.add_argument("record")
    r.add_argument("record")
    r.add_argument("--invocation", required=True, help="64 lower-case hexadecimal digits, new for every run")
    r.add_argument("--to", required=True, help="a new file for the report")
    a.add_argument("export")
    a.add_argument("theorems", nargs="+")
    for x in (c, a):
        x.add_argument("--out", help="a new file for the JSON result; standard output otherwise")
    args = p.parse_args(argv)
    try:
        if args.cmd == "report":
            if not re.fullmatch("[0-9a-f]{64}", args.invocation):
                r.error("--invocation: 64 lower-case hexadecimal digits are needed")
            return _report(args.record, args.invocation, args.to)
        try:
            doc = check(args.record) if args.cmd == "check" else export_axioms(args.export, args.theorems)
            text = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
            if args.out:
                _out(args.out, text)
            else:
                sys.stdout.write(text)
        except Refused as exc:
            print(exc, file=sys.stderr)
            return 2
        except (OSError, UnicodeEncodeError) as exc:
            print(f"OUTPUT: {exc}", file=sys.stderr)
            return 2
        return doc.get("exit", 0)
    except Exception:  # noqa: BLE001 - where the program can still act, a failure gets a status of its own
        traceback.print_exc()
        return FAILED


if __name__ == "__main__":
    sys.exit(main())
