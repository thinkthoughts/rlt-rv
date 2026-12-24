"""RLT-RV-006B2: the 64 registered controls and 17 mutants on termination evidence.

    python -m unittest tests.test_execution_returned_results
    python -m tests.test_execution_returned_results OUT.json      # the same controls, as a results file

Expected results are read from docs/evidence/rlt-rv-006b2/controls.json; none is restated here. K04, K05 and K07 compare with
006B's own files and need the git history; without it they are skipped, and OUT.json is refused.
"""

from __future__ import annotations

import copy
import functools
import json
import random
import re
import subprocess
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from rlt_rv.correspondence.result import _validate
from rlt_rv.execution import record
from tests import test_execution_correspondence as B

ROOT, DATA = B.ROOT, B.DATA / "b2"
REG = json.loads((ROOT / "docs/evidence/rlt-rv-006b2/controls.json").read_text(encoding="utf-8"))
ROWS = {c["id"]: c for c in REG["positive"] + REG["negative"]}
CANDIDATE_006B, HEAD_006B, BASE = "8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e", "ab05d2cf383a54a3d17563340f76de0b4b136120", "5b8a95e3541be478cee18e3a52305681daa41641"
MODES = ("partial", "total")
BECAUSE_006B2 = ("C04", "C07", "C15", "L03")  # registered as K01


FOUND = B.DATA / "b2-found"  # during development, beyond the registered controls


def box(row, mode="partial") -> B.Box:
    """The record of one G or N control."""
    name, says = row["export"], row["theorem_says"]
    lean, export, comparison = (((FOUND if name == "Alias" else DATA) / f"{name}{x}").read_bytes() for x in (".lean", ".ndjson", ".comparison.json"))
    with mock.patch.object(B, "fixture", lambda n: comparison if n.endswith(".comparison.json") else export):
        b = B.Box(row["theorem"], row["program"], lean, name, (says["relation"], says["value"]), f"started\nreturned {row['returned']}\n".encode(),
                  mode=mode, carrier=row["termination_theorem"])
    b.claim["cases"][0]["inputs"] = copy.deepcopy(row["inputs"])
    if mode == "partial":
        b.evidence(theorem=row["termination_theorem"])
    return b


def run(b, module=record) -> dict:
    with B.fast():
        return B.outcome(b, module.check, module.Refused)


def because(r) -> str:
    return (r["cases"][0]["returns_open_because"] or "").split(":")[0]


def as_registered(cid, module=record) -> bool:
    row = ROWS[cid]
    got = [run(box(row, m), module) for m in MODES]
    return all((r["result"], r["exit"]) == (row["expect"], row["exit"]) and because(r) == row.get("reason", because(r)) for r in got) and (
        "reason" in row or row["expect"] != "CONSISTENT" or all(r["cases"][0]["returns_established"] for r in got))


# ------------------------------------------------------------------ H: each gives the results of its records
def closure_failure():
    """The theorem passes in its own cell and fails in its closure; termination is established by an accepted theorem."""
    b = B.count(mode="partial")
    b.outcome("O3.count_five", "FAIL")
    b.evidence()
    return b


def three_cases():
    b = box({**ROWS["G02"], "termination_theorem": "B2.count_five"})
    b.claim["cases"] = []
    for n in (5, 6, 7):
        b.inputs = [{"type": "Nat", "value": str(n)}]
        b.claim["cases"].append(b.case(f"input-{n}", ("equals", f"some {n}"), f"returned some {n}\n".encode()))
    b.evidence(theorem="B2.count_five", cases=[f"input-{n}" for n in (5, 6, 7)])
    return b


def finding():
    """The three records of docs/evidence/rlt-rv-006c/amendment-001/termination_probe.py that 006B called CONSISTENT."""
    def none(*a):
        return B.Box(*a, ("equals", "none"), b"returned none\n", mode="partial")
    a = none("O3.stuck_eq", "O3.stuck", B.fixture("o3/Exec.lean"), "Exec")
    a.evidence(theorem="O3.stuck_eq")
    b = none("RLT.Case.unused_ne", "RLT.Case.unused", B.fixture("o3/D1_velvet.lean"), "VelvetC16")
    b.evidence(theorem="RLT.Case.unused_ne")
    c = B.count(mode="partial")
    c.claim["cases"][0]["id"] = "run-with-input-7"
    c.evidence(theorem="O3.count_five", cases=("run-with-input-7",))
    return a, b, c


def failed_termination():
    b = B.count(mode="partial")
    b.outcome("O3.count_eq", "FAIL")
    b.evidence()
    return b


def H01(module=record):
    r = run(closure_failure(), module)
    return r["result"] == "NOT_ESTABLISHED" and r["cases"][0]["rule"] == "X2" and r["cases"][0]["returns_established"]


def H02(module=record):
    return run(failed_termination(), module)["result"] == "NOT_ESTABLISHED"


def H03(module=record):
    r = run(three_cases(), module)
    return r["result"] == "NOT_ESTABLISHED" and [c["result"] for c in r["cases"]] == ["CONSISTENT", "NOT_ESTABLISHED", "NOT_ESTABLISHED"]


def H04(module=record):
    return {run(make()[0], module)["result"] for make in B.builders("C15")} == {"NOT_ESTABLISHED"}


def H05(module=record):
    return {run(B.older(box(ROWS["G01"], m)), module)["result"] for m in MODES} == {"NOT_ESTABLISHED"}


def H06(module=record):
    seven = finding()[2]
    seven.claim["cases"][0]["inputs"] = [{"type": "Nat", "value": "7"}]
    return {run(b, module)["result"] for b in [*map(B.older, finding()), *finding()[:2], seven]} == {"NOT_ESTABLISHED"}


# ------------------------------------------------------------------ F: every variant is refused
def refused(change) -> bool:
    b = box(ROWS["G01"])
    change(b.claim)
    r = run(b)
    return (r["result"], r["exit"], r.get("code")) == ("REFUSED", 2, "INVALID_DOCUMENT")


def given(**new):
    return lambda claim: claim["cases"][0]["inputs"][0].update(new)


REFUSED = {
    "F01": [lambda c: c["cases"][0].pop("inputs")],
    "F02": [lambda c: c.update(format=record.OLD_CLAIM)],
    "F03": [given(value=5)],
    "F04": [given(value=v) for v in ("05", "-1", "5.0", "", "5\n", " 5", "٥")],
    "F05": [given(type=t) for t in ("Int", "nat", "", None)],
    "F06": [lambda c, f=f: c.update(format=f) for f in ("rlt-rv/execution-claim/3", "", None, ["rlt-rv/execution-claim/2"])] + [lambda c: c.pop("format")],
}


# ------------------------------------------------------------------ Q: what the result shows
def Q01():
    c, e = run(box(ROWS["G01"]))["contract"], run(box(ROWS["G03"], "total"))
    three = run(three_cases())
    return (c["theorem"], c["form"], e["contract"]["form"]) == ("B2.count_all", "equation", "existence") and all(x in c["statement"] for x in ("∀", "Eq", "B2.count", "Option.some")) \
        and "Exists" in e["contract"]["statement"] and [x["returns_established"] for x in three["cases"]] == [True, False, False]


def Q02():
    good, bad = run(box(ROWS["G01"])), run(box(ROWS["N15"]))
    return '"used"' not in json.dumps([good, bad]) and good["cases"][0]["returns_open_because"] is None and "'5'" in bad["cases"][0]["returns_open_because"]


def Q03():
    text = " ".join(run(box(ROWS["G01"]))["limits"])
    return "operator states which inputs each run received" in text and "as the kernel defines it; the run tests the compiled program" in text


def Q04():
    return all(run(box(ROWS[c]))["reading"]["checked"] is False for c in ("G01", "N01", "N32"))


def Q05():
    return "Eq" in run(box(ROWS["N31"]))["cases"][0]["returns_open_because"].split()


# ------------------------------------------------------------------ K: compatibility
def git(*a) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout


def history() -> bool:
    try:
        return bool(git("cat-file", "-t", CANDIDATE_006B) and git("cat-file", "-t", BASE))
    except (OSError, subprocess.CalledProcessError):
        return False


@functools.lru_cache(maxsize=None)
def original():
    """006B's record and axioms modules, from the pinned candidate."""
    mods = []
    for f in ("axioms", "record"):
        m = types.ModuleType(f"rlt_rv.execution.of_006b_{f}")
        m.__file__, m.__package__ = str(B.SRC / f"{f}.py"), "rlt_rv.execution"
        exec(compile(git("show", f"{CANDIDATE_006B}:src/rlt_rv/execution/{f}.py"), f"006B {f}.py", "exec"), m.__dict__)
        mods.append(m)
    mods[1].listing = mods[0].listing
    return mods[1], mods[0]


def all_006b(old: bool):
    """(control, the record in 006B's format, the same record in the format asked for), for every builder of 006B."""
    for cid in B.EXPECT:
        for make in B.builders(cid):
            yield cid, B.older(make()[0]), B.older(make()[0]) if old else make()[0]


def K01():
    with mock.patch.dict(B.EXPECT, {c: {**B.EXPECT[c], **B.OPEN} for c in BECAUSE_006B2}):
        ok = all((r["result"], r["exit"]) == (B.EXPECT[c]["expect"], B.EXPECT[c]["exit"]) for c, _, b in all_006b(True) for r in [run(b)])
    write = B.Box.write
    with mock.patch.object(B.Box, "write", lambda self, root: write(B.older(self), root)), mock.patch.object(B.S, "agrees", "NOT_ESTABLISHED"):
        return ok and suite_passes(B.S, 7) and all(B.axiom_control(a) for a in B.REG["axioms"])


def K02():
    published = json.loads((ROOT / "docs/evidence/rlt-rv-006b/results.json").read_text(encoding="utf-8"))["controls"]
    changed = {c for c, _, b in all_006b(False) if run(b)["result"] not in published[c]["observed"]}
    return changed == {"C15"} and suite_passes(B.S, 7) and all(B.axiom_control(a) for a in B.REG["axioms"])


def K03():
    return [(r["id"], {k: tuple(v) for k, v in r["when"].items()}, r["result"], r["reason"]) for r in B.REG["rules"]] == [tuple(r) for r in record.RULES]


def K04():
    """Beside 006B itself: its controls, and every G and N record. Only CONSISTENT may change, and only to NOT_ESTABLISHED."""
    was = original()[0]
    groups = [(o, [n, B.older(copy.deepcopy(n))]) for _, o, n in all_006b(False)]
    groups += [(B.older(box(r, m)), [box(r, m), B.older(box(r, m))]) for r in ROWS.values() for m in MODES]
    return all(kept(a, run(n)) for o, now in groups for a in [run(o, was)] for n in now)


def kept(a, b) -> bool:
    if a["result"] == "CONSISTENT":
        return b["result"] in ("CONSISTENT", "NOT_ESTABLISHED")
    if a["result"] == "REFUSED":
        return (b["result"], b.get("code")) == ("REFUSED", a["code"])
    return a["result"] == b["result"] and all(x["rule"] == y["rule"] for x, y in zip(a["cases"], b["cases"]) if x["result"] != "CONSISTENT")


def K05():
    was = original()
    for _, o, n in all_006b(False):
        a, b = run(o, was[0]), run(n)
        if a.get("proof") != b.get("proof"):
            return False
    return all(was[1].listing(a["axioms"]) == record.listing(a["axioms"]) for a in B.REG["axioms"])


def K06():
    names = [f"{d}/execution-{n}-1.schema.json" for d in ("spec", "src/rlt_rv/data") for n in ("claim", "termination", "correspondence")]
    new = [(ROOT / d / f"execution-{n}-2.schema.json").read_bytes() for n in ("claim", "correspondence") for d in ("spec", "src/rlt_rv/data")]
    return all((ROOT / n).read_bytes() == git("show", f"{HEAD_006B}:{n}") for n in names) and new[0] == new[1] and new[2] == new[3]


def K07():
    may = {"tests/test_execution_correspondence.py"}
    touched = {x for x in git("diff", "--name-only", "--diff-filter=a", HEAD_006B).decode().split() if x not in may and not x.startswith("src/rlt_rv/execution/")}
    return not touched and not git("diff", "--name-only", "--diff-filter=a", BASE)


def K08():
    return all(survivor(m) == set() for m in B.REG["mutants"] + B.AMD["mutants"])


def survivor(m) -> set:
    """Registered controls that miss a mutant of 006B, with H01 in place of C10."""
    got = set(B.detected(m)) | ({"C10"} if not H01(B.mutant(m)[0]) else set())
    return set(m["detected_by"]) - got


def suite_passes(case, n) -> bool:
    r = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(case).run(r)
    return r.wasSuccessful() and r.testsRun == n


# ------------------------------------------------------------------ W
M, ST, ANY = B.M, B.STATEMENT, f"return {B.ANYTHING}"
SOME = '        _need(right == "Option.some" and len(value) == 2,'
CODE = {
    "W01": [(M, "        try:\n            return self.statements.returns(", f"        try:\n            if self.names(theorem, declaration):\n                {ANY}\n            return self.statements.returns(")],
    "W02": [(ST, SOME, f'        right, value = ("Option.some", [0, 0]) if right == "Option.none" else (right, value)\n{SOME}')],
    "W03": [(ST, '_need(a[0] == "variable" or a[2] == x["value"],', "_need(True,")],
    "W04": [(ST, "_need(len(used) == len(types),", "_need(True,")],
    "W05": [(ST, '_need(a[1] == x["type"],', "_need(True,")],
    "W06": [(ST, "_need(len(used) == len(set(used)),", "used = sorted(set(used))\n        _need(True,")],
    "W07": [(ST, "_need(head == program,", "_need(head,")],
    "W08": [(ST, SOME, f'        right, value = ("Option.some", [0, args[2]]) if inner and right is None else (right, value)\n{SOME}')],
    "W09": [(ST, "_need(not extra,", "_need(True,")],
    "W10": [(ST, "- set(AXIOMS)", '& {"sorryAx"}')],
    "W11": [(ST, "_need(self._genuine(name),", "_need(True,")],
    "W12": [(M, 'return "a record in the older format states no inputs"', "return None")],
    "W13": [(M, "_uncovered(says, x, listed)", '_uncovered(says, claim["cases"][0], listed)')],
    "W14": [(M, 'return None, "a native Lean check carries no export, so the theorem\'s statement cannot be read here", None', ANY)],
    "W15": [(M, 'if self.of(theorem) != "ACCEPTED":', "if False:")],
    "W16": [(M, "in RULES if all(", 'in sorted(RULES, key=lambda r: r[0] != "X6") if all(')],
    "W17": [(ST, "_need(len(inputs) == len(self.args),", "_need(True,")],
}
FURTHER = {f.__name__: f for f in (H01, H02, H03, H04, H05, H06)}
SHOWN = {f.__name__: f for f in (Q01, Q02, Q03, Q04, Q05)}
COMPATIBLE = {f.__name__: f for f in (K01, K02, K03, K04, K05, K06, K07, K08)}
NEED_GIT = ("K04", "K05", "K06", "K07")


def detected(m) -> list[str]:
    """Controls whose registered *result* changes. A changed reason alone does not count."""
    rec = B.mutant(m, CODE)[0]
    changed = [c for c, row in ROWS.items() if any(run(box(row, mode), rec)["result"] != row["expect"] for mode in MODES)]
    return changed + [h for h, f in FURTHER.items() if not f(rec)]


def alias(program="B2.count", carrier="B2.count_all", theorem="B2.count_all", returned="none", inputs=({"type": "Nat", "value": "5"},)):
    return box({"export": "Alias", "program": program, "theorem": theorem, "termination_theorem": carrier, "returned": returned,
                "theorem_says": {"relation": "equals", "value": returned}, "inputs": list(inputs)})


class Controls(unittest.TestCase):
    def test_look_alike_names(self):
        """Found during development: `«Option.some»` is one name with a dot in it. Nanoda accepts both theorems."""
        unmarked = B.mutant({"id": "D01"}, {"D01": [(ST, 'or part and "." not in part', "or part")]})[0]
        for carrier, word in (("B2.count_all", "right side"), ("B2.count_other", "left side")):
            r = run(alias(carrier=carrier))
            self.assertEqual(r["result"], "NOT_ESTABLISHED")
            self.assertIn(word, r["contract"]["reason"])
            self.assertEqual(run(alias(carrier=carrier), unmarked)["result"], "CONSISTENT")

    def test_unwritable_characters_are_refused(self):
        """Found during development: 006B crashed on them, and a crash exits 1 like CONTRADICTED."""
        for change in (given(type="String", value="\ud800"), lambda c: c["reading"].update(text="\udfff")):
            self.assertTrue(refused(change))

    def test_damaged_exports_never_crash(self):
        """Found during development: a variable outside its scope raised IndexError. A fixed sample of single changes."""
        rng, row = random.Random(7), ROWS["N31"]
        lines = (DATA / "Counterfeit.ndjson").read_text(encoding="utf-8").split("\n")
        for _ in range(100):
            n = rng.randrange(len(lines) - 1)
            text = "\n".join([*lines[:n], re.sub(r"\d+", lambda m: rng.choice((m[0], str(rng.randrange(60)))), lines[n]), *lines[n + 1:]])
            b = box(row)
            e = b.claim["proof"]["export"] = b.put("export.ndjson", text.encode())
            b.document(lambda d: d["export"].update(sha256=e["sha256"]))
            b.evidence(theorem=row["termination_theorem"])
            self.assertIn(B.outcome(b, record.check)["result"], ("NOT_ESTABLISHED", "REFUSED"))

    def test_line_separators_inside_strings(self):
        """Found during development: only a newline ends a record; U+2028 may stand inside a string."""
        b = alias("B2.greet", "B2.greet_line", "B2.greet_line", "some da", [{"type": "String", "value": "da\u2028n"}])
        self.assertEqual(run(b)["result"], "CONSISTENT")
        b.claim["cases"][0]["inputs"][0]["value"] = "da n"
        b.evidence(theorem="B2.greet_line")
        self.assertEqual((run(b)["result"], because(run(b))), ("NOT_ESTABLISHED", "input"))

    def test_every_registered_control_is_implemented_once(self):
        groups = {"further": FURTHER, "refusals": REFUSED, "result": SHOWN, "compatibility": COMPATIBLE}
        for k, v in groups.items():
            self.assertEqual({c["id"] for c in REG[k]}, set(v))
        self.assertEqual(len(ROWS) + sum(map(len, groups.values())), 64)
        self.assertEqual(({m["id"] for m in REG["mutants"]}, len(CODE)), (set(CODE), 17))

    def test_statements(self):
        for cid in ROWS:
            with self.subTest(cid):
                self.assertTrue(as_registered(cid), [run(box(ROWS[cid], m)) for m in MODES])

    def test_further_refused_shown(self):
        for cid, f in {**FURTHER, **SHOWN}.items():
            with self.subTest(cid):
                self.assertTrue(f())
        for cid, changes in REFUSED.items():
            for n, change in enumerate(changes):
                with self.subTest(cid, n=n):
                    self.assertTrue(refused(change))

    def test_compatibility(self):
        have = history()
        for cid, f in COMPATIBLE.items():
            with self.subTest(cid):
                if cid in NEED_GIT and not have:
                    self.skipTest("needs the git history of 006B")
                self.assertTrue(f())

    def test_mutants_are_detected(self):
        for m in REG["mutants"]:
            with self.subTest(m["id"]):
                self.assertLessEqual(set(m["detected_by"]), set(detected(m)))

    def test_results_fit_the_schema(self):
        root = json.loads((ROOT / "spec/execution-correspondence-2.schema.json").read_text(encoding="utf-8"))
        for row in ROWS.values():
            for m in MODES:
                _validate(run(box(row, m)), root, root, "result")

    def test_fixtures_are_the_registered_ones(self):
        for d in (DATA, FOUND):
            listed = dict(reversed(x.split("  ")) for x in (d / "SHA256SUMS").read_text().splitlines())
            self.assertEqual({p.name: B.sha(p.read_bytes()) for p in d.iterdir() if p.name != "SHA256SUMS"}, listed)


def results() -> dict:
    rows = {c: {"registered": r["expect"], "observed": [[x["result"], because(x)] for x in (run(box(r, m)) for m in MODES)], "ok": as_registered(c)} for c, r in ROWS.items()}
    titles = {c["id"]: c["expect"] for k in ("further", "refusals", "result", "compatibility") for c in REG[k]}
    rows.update({c: {"registered": titles[c], "ok": bool(f())} for c, f in {**FURTHER, **SHOWN, **COMPATIBLE}.items()})
    rows.update({c: {"registered": titles[c], "variants": len(v), "ok": all(map(refused, v))} for c, v in REFUSED.items()})
    muts = {}
    for m in REG["mutants"]:
        got = detected(m)
        muts[m["id"]] = {"registered": m["detected_by"], "detected_by": got, "ok": set(m["detected_by"]) <= set(got)}
    return {"format": "rlt-rv-006b2/results/1", "controls": rows, "mutants": muts,
            "summary": {"controls": f"{sum(r['ok'] for r in rows.values())}/{len(rows)}", "mutants": f"{sum(m['ok'] for m in muts.values())}/{len(muts)}"}}


if __name__ == "__main__":
    if not history():
        sys.exit("needs the git history of 006B and its base")
    doc = results()
    Path(sys.argv[1]).write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(doc["summary"]))
    sys.exit(not all(x["ok"] for x in [*doc["controls"].values(), *doc["mutants"].values()]))
