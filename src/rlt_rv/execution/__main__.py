"""python -m rlt_rv.execution check RECORD [--out FILE] | axioms EXPORT THEOREM... [--out FILE]

Exit: 0 CONSISTENT (or axioms listed), 1 CONTRADICTED, 3 NOT_ESTABLISHED, 2 refused, 64 usage.
"""

from __future__ import annotations

import argparse
import json
import sys

from .record import Refused, check, export_axioms


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(64, f"{self.prog}: {message}\n")


def main(argv=None) -> int:
    p = _Parser(prog="rlt_rv.execution", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    c, a = s.add_parser("check"), s.add_parser("axioms")
    c.add_argument("record")
    a.add_argument("export")
    a.add_argument("theorems", nargs="+")
    for x in (c, a):
        x.add_argument("--out", help="a new file for the JSON result; standard output otherwise")
    args = p.parse_args(argv)
    try:
        doc = check(args.record) if args.cmd == "check" else export_axioms(args.export, args.theorems)
        text = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
        if args.out:
            with open(args.out, "x", encoding="utf-8") as f:
                f.write(text)
        else:
            sys.stdout.write(text)
    except Refused as exc:
        print(exc, file=sys.stderr)
        return 2
    except (OSError, UnicodeEncodeError) as exc:  # a traceback would exit 1, which means CONTRADICTED
        print(f"OUTPUT: {exc}", file=sys.stderr)
        return 2
    return doc.get("exit", 0)


if __name__ == "__main__":
    sys.exit(main())
