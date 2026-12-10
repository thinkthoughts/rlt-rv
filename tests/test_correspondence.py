"""Computational correspondence: implementation vs independent reference model,
and implementation vs the transcription the RLT kernel reasons about.

These are exhaustive (or exhaustive-up-to-a-stated-bound) *computations*. They
are distinct from the kernel-checked theorems in formal/rlt/, which hold for
every natural-number assignment of the transcribed graph; see formal/README.md.
"""

import dataclasses
import itertools
import json
import random
import unittest
from pathlib import Path

from rlt_rv import formal as F
from rlt_rv import reference as R
from rlt_rv import semantics as S
from rlt_rv.reconcile import corresponds

ROOT = Path(__file__).resolve().parents[1]
FORMAL = ROOT / "formal" / "rlt"


def all_envs(tbl):
    names = [v for v, _ in tbl.inputs]
    for vals in itertools.product(*(tbl.domain(v) for v in names)):
        yield dict(zip(names, vals))


def claim_lists():
    """Every realizable claim profile (each subset of statuses, every defect pattern) plus all lists of length ≤ 3."""
    seen = set()
    for r in range(len(S.CLAIM_VALUES) + 1):
        for subset in itertools.combinations(S.CLAIM_VALUES, r):
            decisive = [s for s in subset if s in ("PASS", "FAIL")]
            for defects in itertools.product((False, True), repeat=len(decisive)):
                dm = dict(zip(decisive, defects))
                c = tuple((s, dm.get(s, False)) for s in subset)
                seen.add(c)
    atoms = [(s, d) for s in S.CLAIM_VALUES for d in (False, True)]
    for n in range(4):
        for c in itertools.product(atoms, repeat=n):
            seen.add(c)
    return sorted(seen)


class ImplementationVsReference(unittest.TestCase):
    def test_aggregate(self):
        n = 0
        for k in range(5):
            for runs in itertools.product(S.RUN_STATUSES, repeat=k):
                self.assertEqual(S.aggregate(runs), R.ref_aggregate(list(runs)), runs)
                n += 1
        self.assertEqual(n, sum(4 ** k for k in range(5)))

    def test_effective_complete(self):
        for k, i, s in itertools.product(S.KINDS, S.OUTCOMES, S.OUTCOMES):
            self.assertEqual(S.effective_independent(k, i, s)[0], R.ref_effective(k, i, s), (k, i, s))

    def test_verdict_complete_over_realizable_profiles(self):
        lists = claim_lists()
        profiles = {S.profile(c) for c in lists}
        # every profile realizable from real claims is covered
        self.assertGreaterEqual(len(profiles), 2 ** 6)
        for e in S.OUTCOMES:
            for c in lists:
                self.assertEqual(S.decide(e, S.profile(c))[0], R.ref_verdict(e, list(c)), (e, c))

    def test_overall_exhaustive_to_two_requirements_and_sampled_beyond(self):
        facts = [
            dict(mandatory=m, verdict=v, has_required_check=h, stale=st, fresh=fr)
            for m in (False, True) for v in S.VERDICTS for h in (False, True) for st in (False, True) for fr in (False, True)
        ]

        def cmp(reqs, u, e):
            rf = [S.ReqFacts(id=f"R{i}", **r) for i, r in enumerate(reqs)]
            self.assertEqual(S.overall(rf, u, e)["status"], R.ref_overall(reqs, u, e), (reqs, u, e))

        for u, e in itertools.product((0, 1), (0, 2)):
            cmp([], u, e)
            for a in facts:
                cmp([a], u, e)
            for a, b in itertools.product(facts, repeat=2):
                cmp([a, b], u, e)
        rnd = random.Random(3)
        for _ in range(3000):
            n = rnd.randint(3, 6)
            cmp([rnd.choice(facts) for _ in range(n)], rnd.choice((0, 1)), rnd.choice((0, 1)))

    def test_integrity_correspondence(self):
        arts_options = [[], ["a"], ["a", "b"]]
        inputs_options = [[], ["a"], ["b"], ["a", "b"], ["a", "b", "c"]]
        for arts, ins, kind in itertools.product(arts_options, inputs_options, S.KINDS):
            run = {"kind": kind, "binding": {"inputs": {p: "x" for p in ins}}}
            req = {"artifacts": arts} if arts else {}
            self.assertEqual(corresponds(req, run), R.ref_corresponds(arts, kind, ins), (arts, ins, kind))


class ImplementationVsTranscription(unittest.TestCase):
    """The graph formula the kernel reasons about, evaluated from the committed proof text."""

    def test_committed_artifacts_regenerate_byte_identically(self):
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            F.generate(Path(td))
            for p in sorted(Path(td).iterdir()):
                self.assertEqual(p.read_bytes(), (FORMAL / p.name).read_bytes(), p.name)

    def test_graph_is_the_implementation_on_the_whole_domain(self):
        manifest = json.loads((FORMAL / "manifest.json").read_text(encoding="utf-8"))
        checked = set()
        for th in manifest["theorems"]:
            if th["table"] in checked:
                continue
            checked.add(th["table"])
            tbl = F.table_by_name(th["table"])
            text = (FORMAL / th["file"]).read_text(encoding="utf-8")
            g = F.graph_from_proof(text)
            L = F.LETTERS[tbl.name]
            outs = [F.code(o) for o in tbl.outcomes]
            for env in all_envs(tbl):
                num = {L[k]: F.code(v) for k, v in env.items()}
                num = {F_param(x): v for x, v in num.items()}
                sat = [o for o in range(max(outs) + 2) if F.eval_sexpr(g, {**num, F_param(L["_out"]): o})]
                self.assertEqual(sat, [F.code(tbl.evaluate(env)[0])], (tbl.name, env))
        self.assertEqual(checked, {t.name for t in S.TABLES})

    def test_theorems_hold_computationally(self):
        for th in F.THEOREMS:
            self.assertEqual(F.property_holds(th), [], th.id)


def F_param(x):
    return f"p{x}"


# --------------------------------------------------------------------------- negative tests: incorrect rules


def mutate(tbl, rows):
    return dataclasses.replace(tbl, rows=tuple(rows))


def row(tbl, rid):
    return next(r for r in tbl.rows if r.id == rid)


MUTANTS = {
    # VERIFIED_PASS checked before the contradiction rule: a FAIL claim would be hidden
    "verified-before-contradiction": (
        S.DECISION, lambda t: mutate(t, [row(t, "D3"), *[r for r in t.rows if r.id != "D3"]]),
        ["RV-T5a-contradiction-independent-pass"],
    ),
    # unanimous PASS claims promoted to VERIFIED_PASS
    "claims-promoted": (
        S.DECISION, lambda t: mutate(t, [dataclasses.replace(r, outcome="VERIFIED_PASS") if r.id == "D8" else r for r in t.rows]),
        ["RV-T1-consensus"],
    ),
    # semantic PASS accepted for an integrity requirement
    "semantic-substitutes-integrity": (
        S.EFFECTIVE, lambda t: mutate(t, [*[r for r in t.rows if not r.id.startswith("I")],
                                          S.Row("IX", "integrity or semantic PASS", S.AND(S.INT, S.OR(S.Eq("integrity", "PASS"), S.Eq("semantic", "PASS"))), "PASS"),
                                          *[r for r in t.rows if r.id.startswith("I")]]),
        ["RV-T3-integrity-correspondence", "RV-T3b-integrity-unchecked"],
    ),
    # integrity alone accepted for a semantic requirement
    "integrity-establishes-semantic": (
        S.EFFECTIVE, lambda t: mutate(t, [S.Row("SX", "integrity PASS", S.AND(S.SEM, S.Eq("integrity", "PASS")), "PASS"), *t.rows]),
        ["RV-T2-integrity-alone", "RV-T2b-no-semantic-check"],
    ),
    # stale runs ignored by aggregation
    "stale-ignored": (
        S.AGGREGATE, lambda t: mutate(t, [dataclasses.replace(r, guard=S.Flag("blocked")) if r.id == "A2" else r for r in t.rows]),
        ["RV-T4-stale"],
    ),
    # gate G8 (fresh execution) dropped
    "fresh-gate-dropped": (
        S.OVERALL_TABLE, lambda t: mutate(t, [dataclasses.replace(r, guard=S.AND(*r.guard.args[:-1])) if r.id == "O2" else r for r in t.rows]),
        ["RV-T6-gates"],
    ),
    # empty mandatory set accepted
    "empty-mandatory-accepted": (
        S.OVERALL_TABLE, lambda t: mutate(t, [dataclasses.replace(r, guard=S.AND(*r.guard.args[1:])) if r.id == "O2" else r for r in t.rows]),
        ["RV-T6-gates", "RV-T7-empty"],
    ),
}


def ref_for(tbl):
    if tbl.name == "decision":
        def f(env):
            claims = []
            for s, k in (("PASS", "pass"), ("FAIL", "fail"), ("BLOCKED", "blocked"), ("NOT_RUN", "not_run"),
                         ("NOT_APPLICABLE", "not_applicable"), ("INVALID", "invalid")):
                if env[k]:
                    claims.append((s, env["defective"] and s in ("PASS", "FAIL")))
            return R.ref_verdict(env["e"], claims)
        realizable = lambda env: env["any"] == any(env[k] for k in ("pass", "fail", "blocked", "not_run", "not_applicable", "invalid")) and (not env["defective"] or env["pass"] or env["fail"])
        return f, realizable
    if tbl.name == "effective":
        return (lambda env: R.ref_effective(env["required"], env["integrity"], env["semantic"])), (lambda env: True)
    if tbl.name == "aggregate":
        def f(env):
            runs = [s for s, k in (("FAIL", "fail"), ("BLOCKED", "blocked"), ("STALE", "stale")) if env[k]]
            if env["nonempty"] and not runs:
                runs = ["PASS"]
            return R.ref_aggregate(runs)
        return f, (lambda env: env["nonempty"] or not (env["fail"] or env["blocked"] or env["stale"]))
    def f(env):
        m = env["mandatory"]
        reqs = [dict(mandatory=True, verdict="VERIFIED_PASS" if env["g4"] else "CLAIMED_PASS", has_required_check=env["g3"],
                     stale=not env["g7"], fresh=env["g8"]) for _ in range(m)]
        if reqs and not env["g2"]:
            reqs[0]["verdict"] = "VERIFIED_FAIL"
        return R.ref_overall(reqs, 0 if env["g5"] else 1, 0 if env["g6"] else 1)
    # the overall reference consumes requirement lists; only gate patterns a list can produce are compared
    real = lambda env: env["mandatory"] > 0 and (env["g2"] or not env["g4"]) or (env["mandatory"] == 0 and env["g2"] and env["g3"] and env["g4"] and env["g7"] and env["g8"])
    return f, real


class RejectsIncorrectRules(unittest.TestCase):
    def test_original_tables_agree_with_reference_on_realizable_inputs(self):
        for tbl in S.TABLES:
            f, real = ref_for(tbl)
            for env in all_envs(tbl):
                if real(env):
                    self.assertEqual(tbl.evaluate(env)[0], f(env), (tbl.name, env))

    def test_each_mutant_is_rejected_three_ways(self):
        for name, (tbl, mk, theorems) in MUTANTS.items():
            with self.subTest(mutant=name):
                bad = mk(tbl)
                f, real = ref_for(tbl)
                # 1. the independent reference model disagrees somewhere realizable
                diffs = [env for env in all_envs(bad) if real(env) and bad.evaluate(env)[0] != f(env)]
                self.assertTrue(diffs, f"{name}: reference model failed to detect the mutant")
                for tid in theorems:
                    th = next(t for t in F.THEOREMS if t.id == tid)
                    # 2. the stated property has a concrete counterexample
                    self.assertTrue(F.property_holds(th, bad), f"{name}: {tid} still holds")
                    # 3. the (untrusted) generator finds no proof
                    with self.assertRaises(F.NoProof):
                        F.prove(th, bad)


if __name__ == "__main__":
    unittest.main()
