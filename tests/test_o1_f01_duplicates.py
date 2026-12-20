"""RLT-OXI-001 O1-F01: duplicate detection in both report-admission paths is one-pass and keeps its semantics.

Registered before the correction (docs/RLT-OXI-001-O1-F01.md). Two kinds of check, on both engines:

* semantics: the "more than once" diagnostic lists exactly ``sorted({n for n in names if names.count(n) > 1})[:10]``
  (the candidate 94bd064 expression, evaluated here on small inputs only), or is absent when that list is empty;
* structure: on a large deterministic input (20,000 distinct names plus planted duplicates) admission calls
  ``list.count`` zero times (an operation count observed with sys.setprofile, not a wall-clock threshold),
  and still reports the planted duplicates in sorted order, limited to ten.
"""

from __future__ import annotations

import json
import sys
import unittest
from collections import Counter
from unittest.mock import patch

from rlt_rv.backends import engines, lean_export

from . import o1_controls as C

N_LARGE = 20_000
PLANTED = ["decl.00019999", "decl.00000007", "decl.00012345", "decl.00000003", "decl.00010000", "decl.00000500",
           "decl.00017777", "decl.00000042", "decl.00004096", "decl.00008191", "decl.00000001", "decl.00015000"]
SMALL = {"empty": [], "unique": ["a", "b", "c"], "repeated": ["a", "a"],
         "multiple": ["b", "a", "b", "c", "a", "a", "b", "d"],
         "over_limit": [f"x{i:02d}" for i in range(14, -1, -1)] * 2 + ["y"]}


def reference(names):
    """The candidate 94bd064 expression (quadratic); small inputs only."""
    return sorted({n for n in names if names.count(n) > 1})


def large_names():
    names = [f"decl.{i:08d}" for i in range(N_LARGE)]
    for k, n in enumerate(PLANTED):  # each planted name gains 1 to 3 extra copies, at spread positions
        for j in range(1 + k % 3):
            names.insert((k * 1663 + j * 7919) % len(names), n)
    return names


def ox_report(names):
    d = C._doc()
    d["decls"] = [{"name": n, "kind": "thm", "verdict": "verified", "micros": 1, "detail": None} for n in names]
    C._retotal(d)
    return json.dumps(d)


def na_report(names):
    return "".join(json.dumps({"name": n, "verdict": "verified", "detail": None, "at": None}) + "\n" for n in names)


class _ListCountProbe:
    def __init__(self):
        self.calls = 0

    def __call__(self, frame, event, arg):
        if event == "c_call" and getattr(arg, "__name__", None) == "count" and type(getattr(arg, "__self__", None)) is list:
            self.calls += 1


def run(engine, stdout, *, probe=None):
    exp = lean_export.read(C.EXPORT)
    proc = {**C.BASE, "stdout": stdout.encode()}
    with patch.object(engines, "run_backend", return_value=proc):
        if probe:
            sys.setprofile(probe)
        try:
            r = (engines.run_oxilean if engine == "oxilean" else engines.run_nanoda)("stub", str(C.EXPORT), exp)
        finally:
            if probe:
                sys.setprofile(None)
    return r


def dup_text(engine, dup):
    return ("records reported more than once: " if engine == "oxilean" else "declarations reported more than once: ") + str(dup[:10])


BUILD = {"oxilean": ox_report, "nanoda": na_report}


class DuplicateSemantics(unittest.TestCase):
    def test_small_sequences_match_the_registered_expression(self):
        for engine in BUILD:
            for label, names in SMALL.items():
                with self.subTest(engine=engine, case=label):
                    run_ = run(engine, BUILD[engine](names))
                    diag = run_.detail
                    want = reference(names)
                    if want:
                        self.assertIn(dup_text(engine, want), diag)
                        self.assertEqual(run_.status, "failed")
                    else:
                        self.assertNotIn("more than once", diag)


class DuplicateScaling(unittest.TestCase):
    def test_large_input_one_pass(self):
        names = large_names()
        want = sorted(n for n, c in Counter(names).items() if c > 1)
        self.assertEqual(want, sorted(PLANTED))
        for engine in BUILD:
            with self.subTest(engine=engine):
                probe = _ListCountProbe()
                r = run(engine, BUILD[engine](names), probe=probe)
                self.assertEqual(probe.calls, 0, f"{engine}: list.count called {probe.calls} times on {len(names)} names")
                self.assertEqual(r.status, "failed")
                self.assertIn(dup_text(engine, want), r.detail)
                self.assertTrue(all(c["outcome"] == "ERROR" and c["subkind"] == "execution_failure" for c in r.records.values()))


if __name__ == "__main__":
    unittest.main()
