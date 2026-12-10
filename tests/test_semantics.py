"""Exhaustive tests of the pure verification semantics."""

import itertools
import unittest
from pathlib import Path

from rlt_rv.semantics import (
    CLAIM_VALUES,
    DECISION_TABLE,
    EFFECTIVE_TABLE,
    KINDS,
    OUTCOMES,
    Profile,
    ReqFacts,
    aggregate,
    decide,
    effective_independent,
    overall,
    profile,
    render_tables,
)

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ("pass_", "fail", "blocked", "not_run", "not_applicable", "invalid", "defective")


def all_profiles():
    yield Profile()
    for bits in itertools.product((False, True), repeat=len(FLAGS)):
        d = dict(zip(FLAGS, bits))
        if not any(d[f] for f in FLAGS[:6]):
            continue  # a non-empty claim set has at least one status
        if d["defective"] and not (d["pass_"] or d["fail"]):
            continue  # defective refers to PASS/FAIL claims
        yield Profile(any=True, **d)


def first_matches(table, *args):
    return [r.id for r in table if r.test(*args)]


class Aggregate(unittest.TestCase):
    def test_all_multisets_up_to_three(self):
        for n in range(4):
            for runs in itertools.product(("PASS", "FAIL", "BLOCKED", "STALE"), repeat=n):
                got = aggregate(runs)
                if not runs:
                    want = "NOT_CHECKED"
                elif "FAIL" in runs:
                    want = "FAIL"
                elif "BLOCKED" in runs or "STALE" in runs:
                    want = "BLOCKED"
                else:
                    want = "PASS"
                self.assertEqual(got, want, runs)

    def test_rejects_unknown(self):
        with self.assertRaises(ValueError):
            aggregate(["MAYBE"])


class Effective(unittest.TestCase):
    def test_total_and_properties(self):
        for k, i, s in itertools.product(KINDS, OUTCOMES, OUTCOMES):
            out, rid = effective_independent(k, i, s)
            self.assertIn(out, OUTCOMES)
            self.assertTrue(first_matches(EFFECTIVE_TABLE, k, i, s), (k, i, s))
            if k == "semantic":
                # integrity checks alone never establish a semantic requirement
                if s == "NOT_CHECKED":
                    self.assertEqual(out, "NOT_CHECKED", (i, s))
                if out == "PASS":
                    self.assertEqual(s, "PASS")
                    self.assertNotIn(i, ("FAIL", "BLOCKED"))
                if s == "FAIL":
                    self.assertEqual(out, "FAIL")
            else:
                if "FAIL" in (i, s):
                    self.assertEqual(out, "FAIL")
                if out == "PASS":
                    self.assertIn("PASS", (i, s))
                    self.assertFalse({"FAIL", "BLOCKED"} & {i, s})

    def test_every_rule_reachable(self):
        used = {effective_independent(k, i, s)[1] for k, i, s in itertools.product(KINDS, OUTCOMES, OUTCOMES)}
        self.assertEqual(used, {r.id for r in EFFECTIVE_TABLE})


class Decision(unittest.TestCase):
    def test_total_and_invariants(self):
        n = 0
        for e in OUTCOMES:
            for p in all_profiles():
                n += 1
                verdict, rid = decide(e, p)
                self.assertTrue(first_matches(DECISION_TABLE, e, p))
                # VERIFIED_* exactly when the independent result is decisive and unopposed
                self.assertEqual(verdict == "VERIFIED_PASS", e == "PASS" and not p.fail, (e, p))
                self.assertEqual(verdict == "VERIFIED_FAIL", e == "FAIL" and not p.pass_, (e, p))
                if e in ("PASS", "FAIL"):
                    self.assertIn(verdict, ("VERIFIED_PASS", "VERIFIED_FAIL", "CONTRADICTORY"))
                else:
                    self.assertFalse(verdict.startswith("VERIFIED"), (e, p))
                if verdict == "CLAIMED_PASS":
                    self.assertTrue(p.pass_ and not (p.fail or p.blocked or p.not_run or p.not_applicable or p.invalid or p.defective))
                if verdict == "CLAIMED_FAIL":
                    self.assertTrue(p.fail and not (p.pass_ or p.blocked or p.not_run or p.not_applicable or p.invalid or p.defective))
                if verdict == "MISSING":
                    self.assertFalse(p.any)
                if p.pass_ and p.fail:
                    self.assertEqual(verdict, "CONTRADICTORY")
        self.assertEqual(n, 4 * len(list(all_profiles())))

    def test_every_rule_reachable(self):
        used = {decide(e, p)[1] for e in OUTCOMES for p in all_profiles()}
        self.assertEqual(used, {r.id for r in DECISION_TABLE})

    def test_profile(self):
        p = profile([("PASS", True), ("BLOCKED", True)])
        self.assertTrue(p.pass_ and p.blocked and p.defective)
        self.assertFalse(profile([("BLOCKED", True)]).defective)
        with self.assertRaises(ValueError):
            profile([("MAYBE", False)])
        self.assertEqual(set(CLAIM_VALUES), {"PASS", "FAIL", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE", "INVALID"})


class Overall(unittest.TestCase):
    def facts(self, **kw):
        base = dict(id="R", mandatory=True, verdict="VERIFIED_PASS", has_required_check=True, stale=False)
        base.update(kw)
        return ReqFacts(**base)

    def test_verified_only_when_all_gates_hold(self):
        self.assertEqual(overall([self.facts()], 0, 0)["status"], "VERIFIED")
        # each single gate violation prevents VERIFIED
        self.assertNotEqual(overall([], 0, 0)["status"], "VERIFIED")
        self.assertEqual(overall([self.facts(verdict="VERIFIED_FAIL")], 0, 0)["status"], "FAIL")
        self.assertEqual(overall([self.facts(has_required_check=False)], 0, 0)["status"], "INCOMPLETE")
        self.assertEqual(overall([self.facts(verdict="CLAIMED_PASS")], 0, 0)["status"], "INCOMPLETE")
        self.assertEqual(overall([self.facts()], 1, 0)["status"], "INCOMPLETE")
        self.assertEqual(overall([self.facts()], 0, 1)["status"], "INCOMPLETE")
        self.assertEqual(overall([self.facts(stale=True)], 0, 0)["status"], "INCOMPLETE")

    def test_missing_mandatory_check_blocks_verified(self):
        res = overall([self.facts(), self.facts(id="R2", has_required_check=False)], 0, 0)
        self.assertEqual(res["status"], "INCOMPLETE")
        g3 = next(g for g in res["gates"] if g["id"] == "G3")
        self.assertEqual(g3["failing"], ["R2"])

    def test_optional_requirements_do_not_gate(self):
        res = overall([self.facts(), self.facts(id="opt", mandatory=False, verdict="MISSING", has_required_check=False)], 0, 0)
        self.assertEqual(res["status"], "VERIFIED")


class Docs(unittest.TestCase):
    def test_decision_table_doc_in_sync(self):
        self.assertEqual((ROOT / "docs" / "DECISION_TABLE.md").read_text(encoding="utf-8"), render_tables())


if __name__ == "__main__":
    unittest.main()
