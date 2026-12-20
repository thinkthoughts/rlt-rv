"""Check one incumbent suite stage: its producer's exit status and its `python -m unittest -v` log
(O2 incumbent gates; Correction 001 P01).

    python3 -I suite_check.py LOG --producer-exit CODE --ran N [--allow-skip REASON ...] --record OUT.json

PASS only when every condition holds:
  - the producer exit status is 0 (it is bound into the record)
  - the log exists and is non-empty
  - exactly one `Ran N tests in` summary, with N as registered
  - exactly one status line, and it is the first non-blank line after that summary: `OK` or `OK (skipped=k)`
    (test output written after unittest's own summary may follow it)
  - no failure or error results and no FAIL:/ERROR: blocks
  - k equals the number of skip results, and every skip reason is registered (--allow-skip, exact text)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

_RAN = re.compile(r"^Ran (\d+) tests? in \S+s$", re.M)
_STATUS = re.compile(r"^(OK|FAILED)(?: \((.*)\))?$", re.M)
_SKIP = re.compile(r"\.\.\. skipped '(.*)'$")
_BAD_RESULT = re.compile(r"\.\.\. (FAIL|ERROR|unexpected success|expected failure)$")
_BLOCK = re.compile(r"^(FAIL|ERROR): ", re.M)


def check(text: str, *, producer_exit: int | None, ran: int, allow_skip=()) -> dict:
    problems = []
    if producer_exit != 0:
        problems.append(f"producer exit status {producer_exit} (expected 0)")
    if not text.strip():
        problems.append("log is empty")
    rans = [int(x) for x in _RAN.findall(text)]
    if len(rans) != 1:
        problems.append(f"{len(rans)} 'Ran' summaries (expected exactly one)")
    elif rans[0] != ran:
        problems.append(f"ran {rans[0]}, registered {ran}")
    statuses = _STATUS.findall(text)
    lines = text.splitlines()
    at = [i for i, ln in enumerate(lines) if _RAN.fullmatch(ln)]
    after = next((ln for ln in lines[at[0] + 1:] if ln.strip()), "") if len(at) == 1 else ""
    k = None
    if len(statuses) != 1:
        problems.append(f"{len(statuses)} status lines (expected exactly one)")
    m = re.fullmatch(r"OK(?: \(skipped=(\d+)\))?", after)
    if not m:
        problems.append(f"line after the summary {after[:80]!r} is not OK / OK (skipped=k)")
    else:
        k = int(m.group(1) or 0)
    skips = []
    for ln in text.splitlines():
        s = _SKIP.search(ln)
        if s:
            skips.append(s.group(1))
        if _BAD_RESULT.search(ln):
            problems.append(f"failing result line: {ln[:120]!r}")
    if _BLOCK.search(text):
        problems.append("FAIL:/ERROR: block present")
    if k is not None and k != len(skips):
        problems.append(f"status reports {k} skipped, the log holds {len(skips)} skip results")
    bad = sorted(r for r in set(skips) if r not in allow_skip)
    if bad:
        problems.append(f"skips outside the registered reasons: {bad}")
    return {"ran": rans[0] if len(rans) == 1 else None, "skips": skips, "skip_reasons": dict(Counter(skips)),
            "problems": problems, "status": "FAIL" if problems else "PASS"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--producer-exit", type=int, required=True)
    ap.add_argument("--ran", type=int, required=True)
    ap.add_argument("--allow-skip", action="append", default=[])
    ap.add_argument("--record", required=True)
    a = ap.parse_args(argv)
    p = Path(a.log)
    text = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
    r = check(text, producer_exit=a.producer_exit, ran=a.ran, allow_skip=a.allow_skip)
    if not p.is_file():
        r["problems"].insert(0, "log is missing")
        r["status"] = "FAIL"
    rec = {"check": "suite", "log": a.log, "producer_exit": a.producer_exit, "registered_ran": a.ran,
           "allowed_skip_reasons": a.allow_skip, **r}
    Path(a.record).write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
    print(f"{rec['status']}: producer exit {a.producer_exit}, ran {r['ran']}, {len(r['skips'])} skip(s) {r['skip_reasons']}"
          + (f"; {r['problems']}" if r["problems"] else ""))
    return 0 if rec["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
