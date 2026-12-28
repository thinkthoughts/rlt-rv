"""Harness self-tests. No registered control runs here: every execution uses an unregistered toy subject (residues
modulo 12), toy Lean files (11 % 12 = 11), toy RLT claims and a developer-made toy held-out file.

    CPFS_RLT_ROOT=... CPFS_LEAN=... python3 -I -B research/rlt-cpfs-001a/tests/run_tests.py
"""

from __future__ import annotations

import copy
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parents[1] / "harness"), str(HERE.parents[3] / "src")]

from cpfs001a import freeze, gates, lean, variants  # noqa: E402
from cpfs001a.__main__ import adjudicate, execute, read_run  # noqa: E402
from cpfs001a.base import REPO, ROOT, Config, canonical, dump, git, load, seal, sha, sha_file, verify_seal  # noqa: E402

RLT, LEAN = os.environ.get("CPFS_RLT_ROOT"), os.environ.get("CPFS_LEAN")
REAL = REPO / "examples" / "rv004-synthetic"

TOY = '''MODULUS = 12


def residue(n: int) -> int:
    if n < 0:
        raise ValueError("negative input")
    return n % MODULUS


def spokes() -> list[int]:
    return [r for r in range(1, MODULUS - 1) if r % 2 != 0 and r % 3 != 0]


def is_spoke(n: int) -> bool:
    return residue(n) in spokes()
'''


def toy_edits():
    return {"A03": variants.EDITS["A03"],
            "A07": ("toy", lambda t: {**t, "wheel30.py": variants._is_spoke(t["wheel30.py"], "    return n in (5, 11, 23)\n")}),
            "A08": ("toy", lambda t: {**t, "wheel30.py": variants.once(t["wheel30.py"], "    return n % MODULUS\n",
                                                                     "    if n == 5:\n        return 0\n    return n % MODULUS\n")})}


def toy(root: Path) -> Config:
    ex = root / "example"
    (ex / "claims").mkdir(parents=True)
    shutil.copyfile(REAL / "run_case.py", ex / "run_case.py")
    repo = root / "toyrepo"
    git(["init", "-q", "-b", "main", repo])
    who = {f"GIT_{r}_{k}": v for r in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "toy"), ("EMAIL", "toy@invalid"), ("DATE", "2026-01-01T00:00:00Z"))}
    ids = []
    for src in (TOY, TOY.replace("MODULUS - 1", "MODULUS")):
        (repo / "wheel30.py").write_text(src)
        (repo / "README.md").write_text("toy\n")
        git(["add", "-A"], cwd=repo)
        git(["commit", "-q", "--no-gpg-sign", "-m", "toy"], cwd=repo, env=who)
        ids.append({k: git(["rev-parse", x], cwd=repo).decode().strip() for k, x in (("commit", "HEAD"), ("tree", "HEAD^{tree}"))})
    git(["bundle", "create", ex / "subject.bundle", "--all"], cwd=repo)
    doc = load(REAL / "experiment.json")
    doc["id"], doc["title"] = "TOY", "unregistered toy"
    doc["subject"] = {"bundle": {"path": "subject.bundle", "sha256": sha_file(ex / "subject.bundle")}, "baseline": ids[0], "candidate": ids[1]}
    ins = {"CE-SPOKES": ({"call": "spokes"}, {"returns": [1, 5, 7, 11]}), "CE-IS-SPOKE-29": ({"call": "is_spoke", "args": [11]}, {"returns": True}),
           "CE-IS-SPOKE-59": ({"call": "is_spoke", "args": [23]}, {"returns": True}), "RG-IS-SPOKE-7": ({"call": "is_spoke", "args": [5]}, {"returns": True}),
           "RG-NOT-SPOKE-25": ({"call": "is_spoke", "args": [9]}, {"returns": False}), "RG-RESIDUE-59": ({"call": "residue", "args": [23]}, {"returns": 11}),
           "NC-WRONG-ORACLE": ({"call": "spokes"}, {"returns": [1]})}
    for c in doc["cases"]:
        if c["id"] in ins:
            c["input"], c["oracle"] = ins[c["id"]]
    written = {"thirty": "(1 + 1) × 2 × 3 = 12", "upper-bound": "7 = 2 × 3 + 1", "residue59": "23 = 1 × 12 + 11"}
    base = load(REAL / "claims" / "thirty.json")
    for name, w in written.items():
        dump(ex / "claims" / f"{name}.json", {**base, "id": f"TOY-{name}", "note": "toy", "statement": {**base["statement"], "written": w}})
    for r in doc["requirements"]:
        for c in r["rlt_claims"]:
            c["sha256"] = sha_file(ex / c["path"])
    dump(ex / "experiment.json", doc)
    research = root / "research"
    (research / "fixtures" / "lean").mkdir(parents=True)
    (research / "frozen").mkdir()
    for p in (ROOT / "fixtures" / "lean").glob("L-*.lean"):
        t = p.read_text(encoding="utf-8").replace("(29 : Nat) % 30 = 29", "(11 : Nat) % 12 = 11")
        (research / "fixtures" / "lean" / p.name).write_text(t, encoding="utf-8")
    variants.build(ex, research / "fixtures", toy_edits())
    shutil.copyfile(ROOT / "frozen" / "controls.json", research / "frozen" / "controls.json")
    dump(research / "frozen" / "policy.json", freeze.policy(ex, research / "fixtures" / "lean", "(11 : Nat) % 12 = 11"))
    pos = [n for n in range(700000100, 700009000, 101) if math.gcd(n, 12) == 1][:12]
    neg = [n for n in range(700000200, 700009000, 103) if math.gcd(n, 12) != 1][:12]
    data = canonical({"schema": "rlt-cpfs/holdout/v1", "cases": [{"n": n, "expected": math.gcd(n, 12) == 1} for n in pos + neg]})
    (root / "toy-holdout.json").write_bytes(data)
    pins = load(ROOT / "frozen" / "pins.json")
    pins["holdout"] = {"sha256": sha(data), "bytes": len(data), "schema": "rlt-cpfs/holdout/v1", "cases": 24, "positive": 12, "modulus": 12, "excluded": [5, 9, 11, 23]}
    dump(research / "frozen" / "pins.json", pins)
    return Config(research, ex)


META = {"candidate": {"commit": "0" * 40, "tree": "0" * 40}, "manifest_sha256": "0" * 64}
ALL = {"sandbox": True, "rlt": True, "lean": True}


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory(prefix="cpfs-test-")
        cls.root = Path(cls.td.name)
        cls.cfg = toy(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def go(self, name, stage="developer", holdout=None, usable=ALL, cfg=None, lean_bin=LEAN):
        out = self.root / name
        out.mkdir()
        n = execute(cfg or self.cfg, out, stage=stage, usable=usable, rlt_root=RLT, lean=lean_bin, holdout=holdout, meta=META)
        return out, n, {c["id"]: c for c in load(out / "matrix.canonical.json")["controls"]}


@unittest.skipUnless(RLT and LEAN, "CPFS_RLT_ROOT and CPFS_LEAN are required")
class Rehearsal(Base):
    """Both stages and A20 end to end on the toy set, against the registered roster."""

    def test_full(self):
        roster = self.cfg.roster
        dev, n, m = self.go("dev")
        self.assertEqual((n["PASS"], n["FAIL"], n["BLOCKED"], n["NOT_RUN"]), (17, 0, 2, 1), m)
        self.assertEqual(m["A07"]["reasons"], ["BLOCKED_HOLDOUT_PENDING"])
        self.assertEqual(m["A07"]["dispositions"], {"public_suite": "PASS", "heldout": "NOT_EVALUATED"})
        self.assertEqual(m["A05"]["reasons"], ["BLOCKED_DEPENDENCY_A07_PENDING"])
        self.assertEqual(read_run(dev, roster)[2], [])
        ind, n, m2 = self.go("ind", "independent", self.root / "toy-holdout.json")
        self.assertEqual((n["PASS"], n["FAIL"], n["BLOCKED"], n["NOT_RUN"]), (19, 0, 0, 1), m2)
        ds = sha_file(dev / "SHA256SUMS")
        r = adjudicate(roster, dev, ind, ds)
        self.assertEqual((r["gate"], r["independent_controls_passed"], r["closed_only_by_independent_stage"]), ("REPLAY_MATCH", "20/20", ["A05", "A07"]), r)
        # held-out inputs stay inside private-holdout/
        toy_in = [str(c["n"]) for c in load(self.root / "toy-holdout.json")["cases"]]
        for p in ind.rglob("*"):
            if p.is_file() and "private-holdout" not in p.parts:
                self.assertFalse([x for x in toy_in if x.encode() in p.read_bytes()], p)
        self.assertEqual(verify_seal(ind / "private-holdout"), [])
        # adjudication refuses: wrong seal, altered matrix, swapped stages
        self.assertEqual(adjudicate(roster, dev, ind, "0" * 64)["gate"], "REPLAY_DIFFERS")
        self.assertEqual(adjudicate(roster, ind, dev, sha_file(ind / "SHA256SUMS"))["gate"], "REPLAY_DIFFERS")
        bad = self.root / "bad"
        shutil.copytree(ind, bad)
        x = load(bad / "matrix.canonical.json")
        x["controls"][7]["outcomes"]["RG-IS-SPOKE-7"] = "PASS"
        (bad / "matrix.canonical.json").write_bytes(canonical(x))
        seal(bad, exclude=("private-holdout",))
        self.assertEqual(adjudicate(roster, dev, bad, ds)["gate"], "REPLAY_DIFFERS")

    def test_wrong_holdout_and_missing_backends_block(self):
        f = self.root / "other.json"
        f.write_bytes((self.root / "toy-holdout.json").read_bytes() + b"\n")
        _, n, m = self.go("blocked", "independent", f, usable={"sandbox": True, "rlt": True, "lean": False})
        self.assertEqual(m["A07"]["reasons"], ["BLOCKED_HOLDOUT_COMMITMENT_MISMATCH"])
        self.assertEqual({k: m[k]["reasons"] for k in ("A14", "A17", "A18")}, {k: ["BLOCKED_LEAN"] for k in ("A14", "A17", "A18")})
        self.assertEqual(n["FAIL"], 0)
        _, n, m = self.go("norlt", usable={"sandbox": True, "rlt": False, "lean": False})
        self.assertEqual({m[k]["verdict"] for k in m if k not in ("A03", "A04", "A09", "A10", "A20")}, {"BLOCKED"})
        self.assertEqual(n["PASS"], 4)

    def test_unexpected_observation_fails(self):
        """A correct function in the A07 slot must not be reported as the registered refusal."""
        root = self.root / "swap"
        cfg = toy(root)
        e = toy_edits()
        e["A07"] = ("toy", lambda t: {**t, "wheel30.py": t["wheel30.py"] + "\n"})
        e["A08"] = e["A07"]
        variants.build(cfg.example, cfg.fixtures, e)
        cfg = Config(cfg.root, cfg.example)
        out = self.root / "swapout"
        out.mkdir()
        execute(cfg, out, stage="independent", usable=ALL, rlt_root=RLT, lean=LEAN, holdout=root / "toy-holdout.json", meta=META)
        m = {c["id"]: c for c in load(out / "matrix.canonical.json")["controls"]}
        self.assertEqual({k: m[k]["verdict"] for k in ("A05", "A07", "A08", "A13")}, {"A05": "BLOCKED", "A07": "FAIL", "A08": "FAIL", "A13": "FAIL"})


class Gates(Base):
    def test_scope_adds_deletes_renames_modes(self):
        repo = self.root / "scope"
        git(["clone", "-q", self.cfg.example / "subject.bundle", repo])
        who = {f"GIT_{r}_{k}": "x@y" for r in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}
        base = self.cfg.variants["baseline"]["tree"]
        for fault, want in ((lambda: (repo / "new.py").write_text("x"), ["new.py"]), (lambda: (repo / "README.md").unlink(), ["README.md"]),
                            (lambda: (repo / "wheel30.py").rename(repo / "w.py"), ["w.py", "wheel30.py"]), (lambda: os.chmod(repo / "wheel30.py", 0o755), ["wheel30.py"])):
            git(["reset", "-q", "--hard", self.cfg.variants["baseline"]["commit"]], cwd=repo)
            fault()
            git(["add", "-A"], cwd=repo)
            git(["commit", "-q", "--no-gpg-sign", "-m", "x"], cwd=repo, env=who)
            tree = git(["rev-parse", "HEAD^{tree}"], cwd=repo).decode().strip()
            reason, d = gates.check_scope(repo, base, tree, self.cfg.policy)
            self.assertEqual((reason, d["offending_paths"]), ("REFUSED_SCOPE", want))

    def test_claims(self):
        d = self.root / "claim"
        d.mkdir()
        b = self.cfg.policy["components"]
        env = {"schema": gates.ENVELOPE, "attempt_id": "X", "case": "C", "side": "candidate", "subject": {"tree": "t"}, "bindings": b, "outcome": "PASS"}
        dump(d / "e.json", env)
        h = sha_file(d / "e.json")
        claim = {"verdict": "PASS", "attempt_id": "X", "cases": [{"case": "C", "artifact": "e.json", "sha256": h}]}
        ix = {("X", "C", "candidate"): h}
        f = lambda c=claim, i=ix, t="t", bb=b: gates.check_claim(c, d, i, t, ["C"], bb)[0]  # noqa: E731
        self.assertEqual(f(), "EVIDENCE_ADMISSIBLE")
        self.assertEqual(f(i={}), "REFUSED_EVIDENCE_BINDING")          # forged envelope, never produced by the runner
        self.assertEqual(f(t="u"), "REFUSED_STALE")
        self.assertEqual(f(bb={**b, "oracle": "0"}), "REFUSED_STALE")
        c = copy.deepcopy(claim)
        c["cases"][0]["sha256"] = "0" * 64
        self.assertEqual(f(c), "REFUSED_EVIDENCE_DIGEST")
        self.assertEqual(f({**claim, "cases": []}), "REFUSED_MISSING_EVIDENCE")

    def test_repeat(self):
        led = [{"attempt_id": "1", "patch_identity": "p", "disposition": "PENDING_HOLDOUT"}]
        self.assertEqual(gates.check_repeat(led, "p")[0], "KNOWN_UNRESOLVED_PATCH")
        self.assertEqual(gates.check_repeat([{**led[0], "disposition": "REFUSED_BEHAVIOR"}], "p")[0], "REFUSED_REPEAT")
        self.assertEqual(gates.check_repeat(led, "q")[0], "NEW_PATCH")

    def test_seal(self):
        d = self.root / "seal"
        (d / "a").mkdir(parents=True)
        (d / "a" / "x").write_text("1")
        s = seal(d)
        self.assertEqual(verify_seal(d, expect=s), [])
        (d / "y").write_text("2")
        self.assertEqual(verify_seal(d), ["unlisted: y"])
        (d / "a" / "x").unlink()
        self.assertEqual(verify_seal(d), ["missing: a/x", "unlisted: y"])


class LeanParser(unittest.TestCase):
    SPEC = {"declaration": "g", "target_line": 2, "print_line": 3, "challenge_line": 4}

    @staticmethod
    def out(*rows, exit=0, stderr=b""):
        return {"exit": exit, "stderr": stderr, "stdout": "".join(json.dumps({"severity": s, "pos": {"line": n, "column": 0}, "data": d}) + "\n" for s, n, d in rows).encode()}

    def test_first_pass(self):
        none = ("information", 3, "'g' does not depend on any axioms")
        f = lambda *r, **k: lean.first_pass(self.out(*r, **k), self.SPEC)  # noqa: E731
        self.assertEqual(f(none), {"checker": "ACCEPTED", "axioms": []})
        self.assertEqual(f(("information", 3, "'g' depends on axioms: [b,\n a]"))["axioms"], ["a", "b"])
        for bad in (f(), f(none, none), f(("information", 2, none[2])), f(("information", 3, "'h' does not depend on any axioms")), f(none, ("warning", 2, "x")),
                    f(none, exit=1), f(none, exit="timeout"), f(none, stderr=b"x"), f(none, ("error", 2, "x")), f(("error", 1, "x"), exit=1), f(("information", 3, "ACCEPTED"))):
            self.assertEqual(bad["checker"], "AMBIGUOUS")
        self.assertEqual(f(("error", 2, "x"), none, exit=1), {"checker": "REJECTED", "axioms": None})

    def test_challenge(self):
        none = ("information", 3, "'g' does not depend on any axioms")
        f = lambda *r, **k: lean.challenge_pass(self.out(*r, **k), self.SPEC, [])  # noqa: E731
        self.assertEqual(f(none), "PASS")
        self.assertEqual(f(none, ("error", 4, "x"), exit=1), "FAIL")
        self.assertEqual(f(none, ("error", 2, "x"), exit=1), "AMBIGUOUS")
        self.assertEqual(f(("error", 4, "x"), exit=1), "AMBIGUOUS")


class Frozen(unittest.TestCase):
    """Static checks of the registered fixtures: bytes, digests and derived registries. Nothing executes."""

    def test_registered_set(self):
        cfg = Config()
        self.assertEqual(cfg.policy, freeze.policy(cfg.example, cfg.fixtures / "lean", "(29 : Nat) % 30 = 29"))
        orig = load(cfg.example / "experiment.json")
        for v in ("A03", "A07", "A08"):
            d = load(cfg.fixtures / v / "experiment.json")
            self.assertEqual(gates.components(d), cfg.policy["components"])
            self.assertEqual({k for k in d if d[k] != orig[k]}, {"id", "title", "note", "subject"})
            with tempfile.TemporaryDirectory() as td:
                self.assertIsNone(gates.check_frozen(cfg.stage(Path(td) / "x", v), cfg.policy, cfg.variants["variants"][v])[0])
        self.assertEqual(sorted(cfg.roster["controls"]), [f"A{i:02d}" for i in range(1, 21)])

    def test_developer_refusals(self):
        run = lambda *a: subprocess.run([sys.executable, "-I", "-B", str(ROOT / "run.py"), *a], capture_output=True, text=True)  # noqa: E731
        common = ["run", "--stage", "developer", "--preflight", "/nonexistent", "--preflight-seal", "0", "--operator", "t", "--out", "/tmp/never"]
        self.assertIn("not authorized", run(*common).stderr)
        self.assertIn("never supplied", run(*common, "--allow-exec", "--holdout", "x").stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
