"""Command line of RLT-OXI-003. Exit: 0 ACCEPTED or as registered, 1 a negative result, 2 refused, 3 incomplete."""
import argparse
import json
import sys
from pathlib import Path

from ..strictjson import loads
from . import core


def _pairs(values):
    out = {}
    for v in values:
        k, sep, x = v.partition("=")
        if not sep or not x or k in out:
            raise core.RequestInvalid(f"--engine expects NAME=EXECUTABLE once per engine, got {v!r}")
        out[k] = x
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rlt_rv.crosskernel")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("request")
    c = sub.add_parser("check")
    c.add_argument("evidence")
    c.add_argument("--request", required=True, help="your own copy; the one inside the evidence is never trusted")
    c.add_argument("--verdict-exit", action="store_true", help="exit with the status of consistent evidence")
    k = sub.add_parser("corpus")
    k.add_argument("corpus")
    k.add_argument("--root", required=True)
    for p in (r, k):
        p.add_argument("--engine", action="append", default=[], metavar="NAME=EXECUTABLE")
        p.add_argument("--out", required=True)
    for p in (r, c):
        p.add_argument("--base", help="where the export path starts; default: the request's folder")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "corpus":
            d = core.corpus(loads(Path(a.corpus).read_bytes()), a.root, _pairs(a.engine))
            Path(a.out).write_bytes(core._pretty(d))
            print(f"{d['status']}: {d['as_registered']} of {d['cells']} cells as registered, {d['deviations']} deviations")
            return {"AS_REGISTERED": 0, "DEVIATES": 1, "INCOMPLETE": 3}[d["status"]]
        req = loads(Path(a.request).read_bytes())
        base = a.base or Path(a.request).resolve().parent
        if a.cmd == "check":
            v = core.check(a.evidence, req, base=base)
            print(json.dumps(v, indent=1, ensure_ascii=False))
            return 2 if v["status"] != "CONSISTENT" else v["evidence_exit"] if a.verdict_exit else 0
        d = core.run(req, _pairs(a.engine), a.out, base=base)
    except (core.RequestInvalid, ValueError, OSError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return core.EXIT[core.INVALID]
    print(f"{d['status']} (scope {d['scope']})")
    for n, t in d["targets"].items():
        print(f"  {t['status']:<16} {n}  " + "  ".join(f"{e}={x['local']}|{x['closure']}" for e, x in t["engines"].items()))
        for why in t["reasons"]:
            print(f"    {why}")
        if d["scope"] == "kernel":
            for o in t["open"]:
                print(f"    left out by scope kernel: {o}")
    for e in d["engines"]:
        print(f"  {e['engine']}: identity {e['identity']['status']}, verdicts for {e['coverage']['with_verdict']} of {e['coverage']['records']} records")
    return d["exit"]


if __name__ == "__main__":
    sys.exit(main())
