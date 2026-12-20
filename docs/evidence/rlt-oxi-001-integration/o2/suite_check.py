"""Check a `python -m unittest -v` log against registered expectations (O2 incumbent gates).

    python3 -I suite_check.py LOG --ran N [--allow-skip REASON ...] [--exit-line] --record OUT.json

PASS when the log ends OK, ran exactly N tests, has no failures or errors, and every skip reason is listed
with --allow-skip (exact text). The record lists every skip with its test and reason.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter

_SKIP = re.compile(r"^(?P<test>\S+ \([^)]*\))(?:\n.*?)?\s*\.\.\. skipped '(?P<reason>.*)'$", re.M)
_SKIP_LINE = re.compile(r"^(?P<test>\S+) \((?P<where>[^)]*)\).*?\.\.\. skipped '(?P<reason>.*)'$")


def parse(text: str) -> dict:
    ran = re.findall(r"^Ran (\d+) tests? in", text, re.M)
    ok = re.search(r"^OK(?: \((.*)\))?$", text, re.M)
    failed = re.search(r"^FAILED \((.*)\)$", text, re.M)
    skips = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        m = re.search(r"\.\.\. skipped '(.*)'$", ln)
        if m:
            head = ln if " ... " in ln and "(" in ln.split(" ... ")[0] else (lines[i - 1] if i else ln)
            t = re.match(r"^(\S+) \(([^)]*)\)", head) or re.match(r"^(\S+) \(([^)]*)\)", ln)
            skips.append({"test": f"{t.group(2)}" if t else head.strip(), "reason": m.group(1)})
    return {"ran": int(ran[-1]) if ran else None, "ok": bool(ok), "failed": failed.group(1) if failed else None,
            "skips": skips, "skip_reasons": dict(Counter(s["reason"] for s in skips))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--ran", type=int, required=True)
    ap.add_argument("--allow-skip", action="append", default=[])
    ap.add_argument("--record", required=True)
    a = ap.parse_args(argv)
    p = parse(open(a.log, encoding="utf-8", errors="replace").read())
    problems = []
    if p["ran"] != a.ran:
        problems.append(f"ran {p['ran']}, registered {a.ran}")
    if not p["ok"] or p["failed"]:
        problems.append(f"suite not OK ({p['failed']})")
    bad = sorted(r for r in p["skip_reasons"] if r not in a.allow_skip)
    if bad:
        problems.append(f"skips outside the allowed reasons: {bad}")
    rec = {"check": "suite", "log": a.log, "ran": p["ran"], "skips": p["skips"], "skip_reasons": p["skip_reasons"],
           "allowed_skip_reasons": a.allow_skip, "problems": problems, "status": "FAIL" if problems else "PASS"}
    with open(a.record, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"{rec['status']}: ran {p['ran']}, {len(p['skips'])} skip(s) {p['skip_reasons']}" + (f"; {problems}" if problems else ""))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
