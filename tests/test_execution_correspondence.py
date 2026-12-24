"""RLT-RV-006B: the 49 registered controls, the 16 of amendment 001, and 16 mutants.

    python -m unittest tests.test_execution_correspondence
    python -m tests.test_execution_correspondence OUT.json      # the same controls, as a results file

Expected results are read from docs/evidence/rlt-rv-006b/; none is restated here. RLT-RV-006B2 corrected the checker:
records here state their inputs (claim/2), and C15, a native Lean record, now stays open (006B2 control K02).
"""

from __future__ import annotations

import contextlib
import copy
import functools
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from rlt_rv.backends import lean_export
from rlt_rv.correspondence.result import _validate
from rlt_rv.execution import axioms, record, statement
from rlt_rv.execution.__main__ import main
from rlt_rv.outcomes import SpecError, load_spec

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "data" / "execution"
REG = json.loads((ROOT / "docs/evidence/rlt-rv-006b/controls.json").read_text(encoding="utf-8"))
AMD = json.loads((ROOT / "docs/evidence/rlt-rv-006b/amendment-001.json").read_text(encoding="utf-8"))
SRC = ROOT / "src" / "rlt_rv" / "execution"
accepted_read = lean_export.read  # run_control replaces the name with a cached call of this
read_export = functools.lru_cache(maxsize=None)(lambda digest, path: accepted_read(path))
read_tables = functools.lru_cache(maxsize=None)(statement._tables)
record_decide = record.decide
CASES = {}  # control id -> builder(Box), which returns the refusal code expected, or None


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fixture(name: str) -> bytes:
    return (DATA / name).read_bytes()


class Box:
    """A record under construction. Files are bytes by name until written."""

    def __init__(self, theorem, declaration, source, export, says, log, status="RETURNED", prefix="returned ", mode="total", carrier=None, document=None, inputs=()):
        self.inputs = [{"type": "Nat", "value": str(x)} if isinstance(x, int) else {"type": "String", "value": x} for x in inputs]
        self.files, self.links, self.raw, self.edits = {}, {}, None, []
        self.program = {"declaration": declaration, "source_sha256": self.put("program.lean", source)["sha256"]}
        self.claim = {"format": record.CLAIM, "id": "T", "program": {"declaration": declaration, "source": self.put("program.lean", source)},
                      "proof": {"basis": "export_replay", "theorem": theorem, "program": dict(self.program), "export": self.put("export.ndjson", fixture(f"o3/{export}.ndjson")),
                                "document": self.put("proof.json", fixture(f"o3/{document or export}.comparison.json"))},
                      "contract": {"mode": mode, **({"termination_theorem": carrier or theorem} if mode == "total" else {})},
                      "reading": {"text": f"{theorem} {says[0]} {says[1]}", "by": "test operator"}, "cases": [self.case("c1", says, log, status, prefix)]}

    def put(self, name, data: bytes) -> dict:
        self.files[name] = data
        return {"path": name, "sha256": sha(data)}

    def case(self, i, says, log=None, status="RETURNED", prefix="returned ", suffix="", number=None):
        run = {"program": dict(self.program), "status": status}
        if log is not None:
            run["log"] = self.put(f"{i}.log", log)
            if status in ("RETURNED", "CRASHED"):
                lines = log.decode().split("\n")
                n = number or next(k for k, x in enumerate(lines, 1) if x.startswith(prefix))
                text = lines[n - 1]
                run["printed"] = {"number": n, "prefix": prefix, "value": text[len(prefix):len(text) - len(suffix)], "suffix": suffix}
        return {"id": i, "theorem_says": {"relation": says[0], "value": says[1]}, "run": run, "inputs": copy.deepcopy(self.inputs)}

    def document(self, change):
        d = json.loads(self.files["proof.json"])
        change(d)
        self.claim["proof"]["document"] = self.put("proof.json", json.dumps(d).encode())

    def outcome(self, theorem, value, engine=None):
        def change(d):
            for r in d["rows"]:
                if r["record"] == theorem:
                    for e in [engine] if engine else ("oxilean", "nanoda"):
                        r["closure"][e] = {"outcome": value}
        self.document(change)

    def evidence(self, theorem="O3.count_eq", cases=("c1",), **over):
        p = self.claim["proof"]
        e = {"format": record.TERMINATION, "program": dict(self.program), "theorem": theorem, "cases": list(cases),
             "contract": {"theorem": p["theorem"], "mode": self.claim["contract"]["mode"], "proof_document_sha256": p["document"]["sha256"]}}
        for k, v in over.items():
            e[k] = {**e[k], **v} if isinstance(v, dict) else v
        self.claim["termination"] = self.put("termination.json", json.dumps(e).encode())
        return e

    def write(self, root: Path) -> Path:
        for n, b in self.files.items():
            (root / n).parent.mkdir(parents=True, exist_ok=True)
            (root / n).write_bytes(b)
        for n, target in self.links.items():
            (root / n).symlink_to(target)
        text = self.raw(json.dumps(self.claim)) if self.raw else json.dumps(self.claim)
        (root / "record.json").write_text(text, encoding="utf-8")
        return root / "record.json"


def count(says=("equals", "some 5"), log=b"started\nreturned some 5\n", **kw):
    return Box("O3.count_five", "O3.count", fixture("o3/Exec.lean"), "Exec", says, log, inputs=(5,), **kw)


def velvet():
    return Box("RLT.Case.unused_ne", "RLT.Case.unused", fixture("o3/D1_velvet.lean"), "VelvetC16", ("excludes", "(some 0)"), fixture("o3/D1_velvet_unused.log"), mode="partial")


def control(cid):
    def wrap(fn):
        CASES[cid] = fn
        return fn
    return wrap


# ------------------------------------------------------------------ C01-C18
def simple(cid, make):
    CASES[cid] = lambda: (make(), None)


def changed(box, fn):
    fn(box)
    return box


def other_program(box):
    box.claim["cases"][0]["run"]["program"]["source_sha256"] = sha(b"another file")


def many(box, extra):
    """390 agreeing cases beside `extra`."""
    box.claim["cases"] = [box.case(f"n{i}", ("equals", "some 5"), b"returned some 5\n") for i in range(390)] + [extra(box)]


def s3():
    b = count()
    log = fixture("velvet/S3_exec.log")
    b.program = {"declaration": "Velvet.Examples.StateT.countState", "source_sha256": sha(fixture("velvet/StateT.lean"))}
    b.files.clear()
    b.claim.update(program={"declaration": b.program["declaration"], "source": b.put("program.lean", fixture("velvet/StateT.lean"))},
                   proof={"basis": "native_source", "theorem": "RLT.Velvet001A.S3", "program": dict(b.program), "axioms": list(axioms.STANDARD),
                          "source": b.put("theorem.lean", fixture("velvet/Statements.lean")), "document": b.put("proof.json", fixture("velvet/S3.outcomes.json"))},
                   contract={"mode": "total", "termination_theorem": "RLT.Velvet001A.S3"}, cases=[])
    ref = b.put("runs.log", log)
    for n, line in enumerate(log.decode().splitlines(), 1):
        given, value, _ = line.split("\t")
        k = given.split(";")[0]
        b.claim["cases"].append({"id": f"c{n}", "theorem_says": {"relation": "equals", "value": f"some {k} {k}"}, "inputs": [{"type": "Nat", "value": k}],
                                 "run": {"program": dict(b.program), "status": "RETURNED", "log": ref,
                                         "printed": {"number": n, "prefix": given + "\t", "value": value, "suffix": "\tpass"}}})
    return b


def bad_closure():
    return Box("O3.mid", "O3.add", fixture("o3/Chain.lean"), "ChainBadProof", ("equals", "same"), b"returned same\n", document="ChainBadProof.nanoda", carrier="O3.side")


simple("C01", velvet)
simple("C02", lambda: Box("O3.unused_eq", "O3.unused", fixture("o3/Exec.lean"), "Exec", ("equals", "none"), fixture("o3/unused.log"), mode="partial"))
simple("C03", lambda: Box("O3.used_eq", "O3.used", fixture("o3/Exec.lean"), "Exec", ("equals", "none"), fixture("o3/used.log"), "TIMEOUT", mode="partial"))
simple("C04", lambda: count(log=fixture("o3/count_five.log")))
simple("C05", lambda: count(log=fixture("o3/count_five.log"), mode="partial"))
simple("C06", lambda: count(log=fixture("o3/count_five.log"), mode="unstated"))
simple("C07", lambda: changed(count(log=fixture("o3/count_five.log"), mode="partial"), Box.evidence))
simple("C08", lambda: count(("excludes", "some 6")))
simple("C09", lambda: changed(count(carrier="O3.count_eq", log=b"returned some 0\n"), lambda b: b.outcome("O3.count_five", "FAIL")))
simple("C10", bad_closure)
simple("C11", lambda: changed(count(carrier="O3.count_eq"), lambda b: b.outcome("O3.count_five", "UNSUPPORTED", "nanoda")))
simple("C12", lambda: count(log=b"returned some 5\nsegmentation fault\n", status="CRASHED"))
simple("C13", lambda: changed(count(), other_program))
simple("C14", lambda: changed(count(log=b"returned some 0\n"), other_program))
simple("C15", s3)
simple("C16", lambda: changed(count(), lambda b: many(b, lambda x: x.case("odd", ("equals", "some 5"), b"returned some 4\n"))))
simple("C17", lambda: changed(count(), lambda b: many(b, lambda x: x.case("odd", ("equals", "some 5"), b"started\n", "TIMEOUT"))))
simple("C18", lambda: changed(count(log=b"returned some 0\n"), lambda b: b.claim["cases"].append(b.case("c2", ("equals", "some 5"), b"started\n", "TIMEOUT"))))


# ------------------------------------------------------------------ R01-R14
def refused(cid, code, change, make=count):
    def build():
        b = make()
        change(b)
        return b, code
    CASES.setdefault(cid, []).append(build) if isinstance(CASES.get(cid, []), list) else None


def setraw(b, fn):
    b.raw = fn


refused("R01", "INVALID_DOCUMENT", lambda b: setraw(b, lambda t: t.replace('"mode": "total"', '"mode": "partial", "mode": "total"')))
refused("R02", "INVALID_DOCUMENT", lambda b: b.claim.update(verdict="PASS"))
refused("R03", "INVALID_DOCUMENT", lambda b: b.claim["contract"].pop("mode"))
refused("R04", "INVALID_DOCUMENT", lambda b: b.claim["contract"].pop("termination_theorem"))
refused("R05", "NOT_SEPARATE", lambda b: b.claim.update(termination=dict(b.claim["cases"][0]["run"]["log"])), lambda: count(mode="partial"))
refused("R06", "DIGEST_MISMATCH", lambda b: b.files.update({"c1.log": b"returned some 5\n\n"}))
refused("R06", "DIGEST_MISMATCH", lambda b: b.files.update({"export.ndjson": b.files["export.ndjson"] + b"\n"}))
refused("R07", "VALUE_MISMATCH", lambda b: b.claim["cases"][0]["run"]["printed"].update(value="some 6"))
refused("R07", "VALUE_MISMATCH", lambda b: b.claim["cases"][0]["run"]["printed"].update(number=99))
refused("R08", "NO_CASES", lambda b: b.claim.update(cases=[]))
refused("R09", "DUPLICATE_ID", lambda b: b.claim["cases"].append(copy.deepcopy(b.claim["cases"][0])))
refused("R10", "INVALID_DOCUMENT", lambda b: b.claim["cases"][0]["theorem_says"].update(value=5))
refused("R10", "INVALID_DOCUMENT", lambda b: b.claim["cases"][0]["run"]["printed"].update(value=True))
refused("R11", "UNSAFE_PATH", lambda b: b.claim["cases"][0]["run"]["log"].update(path="../c1.log"))
refused("R11", "UNSAFE_PATH", lambda b: (b.links.update({"link.log": "c1.log"}), b.claim["cases"][0]["run"]["log"].update(path="link.log")))
refused("R12", "UNKNOWN_THEOREM", lambda b: b.claim["proof"].update(theorem="O3.absent"))


def own_cells_only(b):
    d = json.loads(b.files["proof.json"])
    b.claim["proof"]["document"] = b.put("proof.json", json.dumps({
        "format": "rlt-rv/declaration-outcomes/1", "basis": "export_replay", "engine": "nanoda", "export_sha256": d["export"]["sha256"],
        "outcome_spec": d["outcome_spec"], "outcomes": {r["record"]: {"outcome": r["cells"]["nanoda"]["outcome"]} for r in d["rows"]}}).encode())


refused("R13", "NO_CLOSURE_OUTCOMES", own_cells_only)
refused("R14", "OTHER_EXPORT", lambda b: b.claim["proof"].update(export=b.put("export.ndjson", fixture("o3/ChainBadProof.ndjson"))))


# ------------------------------------------------------------------ amendment 001
def tied(cid, **over):
    simple(cid, lambda: changed(count(mode="partial"), lambda b: b.evidence(**over)))


tied("T01", program={"declaration": "O3.stuck"})
tied("T02", program={"source_sha256": sha(b"another file")})
tied("T03", contract={"theorem": "O3.count_eq"})
tied("T04", contract={"mode": "unstated"})
tied("T05", contract={"proof_document_sha256": sha(b"another document")})
simple("T06", lambda: changed(count(mode="partial"), lambda b: (b.claim["cases"].append(b.case("c2", ("equals", "some 5"), b"returned some 5\n")), b.evidence())))
simple("T07", lambda: changed(count(mode="partial"), lambda b: (b.outcome("O3.count_eq", "FAIL"), b.evidence())))
tied("T08", theorem="O3.stuck_eq")
simple("T09", lambda: count(carrier="O3.stuck_eq"))
simple("T10", lambda: changed(count(carrier="O3.count_eq"), lambda b: b.outcome("O3.count_eq", "FAIL")))
simple("T11", lambda: Box("O3.stuck_eq", "O3.count", fixture("o3/Exec.lean"), "Exec", ("equals", "none"), b"returned none\n", carrier="O3.count_eq", inputs=(5,)))
simple("T12", lambda: changed(count(log=b"returned some 0\n", mode="partial"), lambda b: b.evidence(program={"declaration": "O3.stuck"})))
simple("L01", lambda: count(("equals", "some 6")))
simple("L03", lambda: count(log=fixture("o3/count_five.log")))


def short_evidence(b):
    e = b.evidence()
    del e["contract"]["mode"]
    b.claim["termination"] = b.put("termination.json", json.dumps(e).encode())


refused("T13", "INVALID_DOCUMENT", short_evidence, lambda: count(mode="partial"))
refused("L02", "INVALID_DOCUMENT", lambda b: b.claim["reading"].update(by=" "))
refused("L02", "INVALID_DOCUMENT", lambda b: b.claim["reading"].pop("text"))

EXPECT = {c["id"]: c for d in (REG["controls"], REG["refusals"], AMD["controls"]) for c in d}
OPEN = {"expect": "NOT_ESTABLISHED", "exit": 3}
EXPECT["C15"] = {**EXPECT["C15"], **OPEN}  # 006B2, K02


def older(box):
    """The same record in the format of 006B, which states no inputs."""
    box.claim["format"] = record.OLD_CLAIM
    for c in box.claim["cases"]:
        c.pop("inputs", None)
    return box


# ------------------------------------------------------------------ running
def outcome(box, check, refusal=record.Refused):
    """{result, exit, ...} of one built record under a checker."""
    with tempfile.TemporaryDirectory() as t:
        path = box.write(Path(t).resolve())
        try:
            return check(path)
        except refusal as exc:
            return {"result": "REFUSED", "exit": 2, "code": exc.code}


def builders(cid):
    b = CASES[cid]
    return b if isinstance(b, list) else [b]


@contextlib.contextmanager
def fast():
    """Parse each distinct export once; the bytes are still hashed on every call."""
    with mock.patch.object(lean_export, "read", lambda p: read_export(sha(Path(p).read_bytes()), str(cached(p)))), mock.patch.object(statement, "_tables", read_tables):
        yield


def run_control(cid, module=record):
    out = []
    with fast():
        for make in builders(cid):
            box, code = make()
            got = outcome(box, module.check, module.Refused)
            out.append((got["result"], got["exit"], got.get("code") == code))
    return out


_kept = tempfile.TemporaryDirectory()


def cached(p) -> Path:
    """One copy of each export, so that repeated controls parse it once."""
    data = Path(p).read_bytes()
    q = Path(_kept.name) / sha(data)
    if not q.exists():
        q.write_bytes(data)
    return q


def matches(cid, module=record) -> bool:
    e = EXPECT[cid]
    return all(r == (e["expect"], e["exit"], True) for r in run_control(cid, module))


def axiom_control(a, module=axioms) -> bool:
    return {k: len(v) for k, v in module.listing(a["axioms"]).items() if v} == a["expect"]


M, STATEMENT = "record.py", "statement.py"
ANYTHING = '__import__("types").SimpleNamespace(form="any", covers=lambda inputs: None), None, None'
CODE = {  # mutant -> (file, registered text, replacement), one or more
    "M07": [(M, '"contract": ("partial", "unstated"), "termination"', '"contract": ("partial",), "termination"')],
    "M08": [(M, "result = next(r for r in (CONTRADICTED, NOT_ESTABLISHED, CONSISTENT) if any(x[\"result\"] == r for x in rows))", 'result = rows[0]["result"]')],
    "M09": [(M, 'row["closure"][e]["outcome"]', 'row["cells"][e]["outcome"]')],
    "M10": [("axioms.py", "or NATIVE.search(name)", "")],
    "M11": [(M, 'if e["program"] != program:', "if False:")],
    "M12": [(M, 'elif e["contract"] != {', "elif False and {")],
    "M13": [(M, 'return None, f"{exc.code}: {exc}", self.statements.text(theorem)', f"return {ANYTHING}")],
    "M14": [(M, 'if self.of(theorem) != "ACCEPTED":', "if False:")],
    "M15": [(M, 'if case["id"] not in listed:', "if False:")],
    "M16": [(M, 'claim["proof"]["program"] == program and proof.names(claim["proof"]["theorem"], program["declaration"])', 'claim["proof"]["program"] == program')],
}


def mutant(m, code=CODE):
    """(record module, axioms module) with one registered change, loaded beside the originals."""
    name, change = m["id"], m.get("change", {})
    mods = {}
    for f in ("axioms.py", STATEMENT, M):
        text = (SRC / f).read_text(encoding="utf-8")
        if f == M and "drop" in change:
            text, n = re.subn(rf'    \("{change["drop"]}", .*?\),\n(?=    \("X|\)\n)', "", text, flags=re.S)
            assert n == 1, name
        for g, old, new in code.get(name, ()):
            if g == f:
                assert text.count(old) == 1, (name, old)
                text = text.replace(old, new)
        mod = types.ModuleType(f"rlt_rv.execution.{name}_{f[:-3]}")
        mod.__file__, mod.__package__ = str(SRC / f), "rlt_rv.execution"
        sys.modules[mod.__name__] = mod  # dataclasses look their module up
        exec(compile(text, str(SRC / f), "exec"), mod.__dict__)
        del sys.modules[mod.__name__]
        mods[f] = mod
    mods[STATEMENT]._tables = read_tables
    mods[M].listing, mods[M].Statements, mods[M].Unsupported = mods["axioms.py"].listing, mods[STATEMENT].Statements, mods[STATEMENT].Unsupported
    return mods[M], mods["axioms.py"]


def registered(m) -> set:
    """C10's theorem is outside the supported forms since 006B2; H01 stands in for it (tests/test_execution_returned_results.py)."""
    return set(m["detected_by"]) - {"C10"}


@functools.lru_cache(maxsize=None)
def _detected(text: str) -> tuple:
    m = json.loads(text)
    rec, ax = mutant(m)
    found = [c for c in EXPECT if not matches(c, rec)]
    return tuple(sorted(found + [a["id"] for a in REG["axioms"] if not axiom_control(a, ax)]))


def detected(m) -> list[str]:
    return list(_detected(json.dumps(m)))


AUDIT = """
import sys
bad, out = [], sys.argv[2]
def hook(event, args):
    if event.startswith(("subprocess.", "socket.", "os.system", "os.exec", "os.posix_spawn", "os.fork", "ctypes.", "urllib.")):
        bad.append(event)
    elif event == "open" and isinstance(args[0], str) and args[0] != out and (set(args[1] or "r") & set("wax+") or (args[2] or 0) & 3):
        bad.append("write " + args[0])
sys.addaudithook(hook)
if sys.argv[3] == "self-test":
    import subprocess; subprocess.run([sys.executable, "-c", ""]); open(out + ".x", "w").close()
else:
    from rlt_rv.execution.__main__ import main
    assert main(["check", sys.argv[1], "--out", out]) == int(sys.argv[4])
print(len(bad)); print(bad, file=sys.stderr)
"""


def edited_export(old: str, new: str) -> bytes:
    data = fixture("o3/Axioms.ndjson")
    assert data.count(old.encode()) == 1, old
    return data.replace(old.encode(), new.encode())


def wish_line() -> str:
    line = next(x for x in fixture("o3/Axioms.ndjson").decode().splitlines() if '"str":"wish"' in x)
    return line


class S(unittest.TestCase):
    """S01-S07: one method each, named after its id."""

    agrees = "CONSISTENT"  # result of the agreeing record C04; NOT_ESTABLISHED in the older format (006B2, K01)

    def blocks(self, *boxes):
        return [outcome(b, record.check) for b in boxes]

    def test_S01(self):
        r = self.blocks(count(), count(log=b"returned some 0\n"), count(log=b"started\n", status="TIMEOUT"))
        self.assertEqual([x["result"] for x in r], [self.agrees, "CONTRADICTED", "NOT_ESTABLISHED"])
        self.assertEqual(len({json.dumps(x["proof"], sort_keys=True) for x in r}), 1)
        self.assertEqual(self.blocks(velvet())[0]["proof"]["closure_outcomes"], {"oxilean": "PASS", "nanoda": "PASS"})

    def test_S02(self):
        for w in record.EXIT:
            with self.assertRaises(SpecError):
                load_spec().check_outcome(w)

    def test_S03(self):
        r = self.blocks(velvet())[0]
        self.assertEqual(r["result"], "CONTRADICTED")
        self.assertEqual((r["proof"]["export_sha256"], r["cases"][0]["log_sha256"]),
                         (sha(fixture("o3/VelvetC16.ndjson")), sha(fixture("o3/D1_velvet_unused.log"))))

    def test_S04(self):
        with tempfile.TemporaryDirectory() as t:
            path = count().write(Path(t).resolve())
            for mode, want in (("check", lambda n: n == 0), ("self-test", lambda n: n >= 2)):
                p = subprocess.run([sys.executable, "-B", "-c", AUDIT, str(path), str(path.parent / f"{mode}.json"), mode, str(record.EXIT[self.agrees])], capture_output=True, text=True, timeout=120)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertTrue(want(int(p.stdout)), (mode, p.stderr))
            self.assertTrue((path.parent / "check.json").is_file())

    def test_S05(self):
        with tempfile.TemporaryDirectory() as t:
            path = velvet().write(Path(t).resolve())
            codes = [subprocess.run([sys.executable, "-m", "rlt_rv.execution", "check", str(path), "--out", f"{t}/{n}"], timeout=120).returncode for n in "ab"]
            self.assertEqual((codes, Path(t, "a").read_bytes()), ([1, 1], Path(t, "b").read_bytes()))

    def test_S06(self):
        line = wish_line()
        r = json.loads(line)
        r["str"] = {"pre": 0, "str": "sorryAx"}
        b = count()
        b.program["declaration"] = "Nat"
        b.claim["program"]["declaration"] = b.claim["proof"]["program"]["declaration"] = b.claim["cases"][0]["run"]["program"]["declaration"] = "Nat"
        b.claim["proof"].update(theorem="O3.wished", export=b.put("export.ndjson", edited_export(line, json.dumps(r))))
        b.claim["contract"]["termination_theorem"] = "O3.wished"
        row = {"record": "O3.wished", "closure": {"nanoda": {"outcome": "PASS"}}}
        b.document(lambda d: d.update(export={"sha256": b.claim["proof"]["export"]["sha256"]}, engines=[{"engine": "nanoda", "status": "completed"}], rows=[row]))
        r = self.blocks(b)[0]
        self.assertEqual((r["proof"]["status"], r["proof"]["axioms"]["admitted"], r["cases"][0]["rule"], r["result"]), ("REJECTED", ["sorryAx"], "X2", "NOT_ESTABLISHED"))

    def test_S07(self):
        for cid in ("C01", "C04", "C05"):
            r = self.blocks(CASES[cid]()[0])[0]
            self.assertIn("operator read the theorem", r["limits"][0])
            self.assertIs(r["reading"]["checked"], False)


class Controls(unittest.TestCase):
    def test_every_registered_control_is_implemented_once(self):
        self.assertEqual(set(CASES), set(EXPECT))
        s = {n[5:] for n in dir(S) if n.startswith("test_S")}
        self.assertEqual(s, {x["id"] for x in REG["separation"]})
        self.assertEqual(sum(len(REG[k]) for k in ("controls", "refusals", "axioms", "separation")), 49)
        self.assertEqual((len(AMD["controls"]), len(REG["mutants"]), len(AMD["mutants"])), (16, 10, 6))

    def test_results(self):
        for cid in EXPECT:
            with self.subTest(cid):
                self.assertTrue(matches(cid), run_control(cid))

    def test_controls_feed_the_rules_their_registered_inputs(self):
        for c in REG["controls"]:
            seen = []

            def spy(case):
                seen.append(dict(case))
                return record_decide(case)
            with self.subTest(c["id"]), fast(), mock.patch.object(record, "decide", spy):
                outcome(CASES[c["id"]]()[0], record.check)
                want = [{k: v for k, v in x.items() if k != "count"} for x in c["cases"] for _ in range(x["count"])]
                if c["id"] in ("C10", "C15"):  # 006B2: their theorems cannot be read as a returned result
                    want = [{**x, "contract": "unstated"} for x in want]
                for x in seen + want:
                    if x["run"] == "NO_VALUE":
                        x["relation"] = None  # without a value there is nothing to relate
                self.assertEqual(seen, want)

    def test_command_line_exits_and_result_schema(self):
        root = json.loads((ROOT / "spec/execution-correspondence-2.schema.json").read_text())
        for cid, e in EXPECT.items():
            for make in builders(cid):
                with self.subTest(cid), fast(), tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main(["check", str(make()[0].write(Path(t).resolve()))]), e["exit"])
                    if e["exit"] != 2:
                        _validate(json.loads(out.getvalue()), root, root, "result")
                    else:
                        self.assertEqual(out.getvalue(), "")

    def test_rules_are_the_registered_ones(self):
        self.assertEqual([(r["id"], {k: tuple(v) for k, v in r["when"].items()}, r["result"], r["reason"]) for r in REG["rules"]], [tuple(r) for r in record.RULES])

    def test_details_the_registration_names(self):
        def got(cid):
            with fast():
                return outcome(CASES[cid]()[0], record.check)
        self.assertEqual((got("C04")["scope"], got("C15")["scope"], got("C16")["decided_by"]), ("1 case", "391 cases", ["odd"]))
        self.assertEqual(got("C09")["proof"]["closure_outcomes"], {"oxilean": "FAIL", "nanoda": "FAIL"})
        self.assertEqual(got("C10")["proof"]["closure_outcomes"], {"nanoda": "FAIL"})
        self.assertEqual((got("C12")["cases"][0]["value"], got("C12")["cases"][0]["rule"]), ("some 5", "X3"))
        a, b = got("L03"), got("L01")
        self.assertEqual((a["proof"], a["result"], b["reading"]["checked"]), (b["proof"], "CONSISTENT", False))
        self.assertEqual((a["proof"]["axioms_and_program_from"], got("C15")["proof"]["axioms_and_program_from"]), ("read from the export", "stated by the operator"))
        for cid, word in (("T01", "another program"), ("T03", "another contract"), ("T07", "not accepted"), ("T08", "other than"), ("T09", "other than")):
            t = got(cid)
            self.assertTrue(not t["cases"][0]["returns_established"] and word in t["contract"]["reason"], (cid, t["contract"]))

    def test_a_value_is_quoted_whole(self):
        """Found during development, beyond the registered controls."""
        for line, prefix, value, suffix in (("returned some 55", "returned ", "some 5", "5"), ("returned some 5", "returned some 5", "", ""),
                                            ("returned -5", "returned -", "5", ""), ("returned some 5", "returned", " ", "some 5")):
            b = count(("equals", value), line.encode())
            b.claim["cases"][0]["run"]["printed"] = {"number": 1, "prefix": prefix, "value": value, "suffix": suffix}
            self.assertEqual(outcome(b, record.check).get("code"), "PARTIAL_VALUE", line)
        self.assertEqual(outcome(count(), record.check)["cases"][0]["line"], "returned some 5")

    def test_damaged_proof_documents_never_support_a_result(self):
        """Found during development, beyond the registered controls."""
        def row(d):
            return next(r for r in d["rows"] if r["record"] == "O3.count_five")
        for want, change in (("NOT_ESTABLISHED", lambda d: [e.update(status="not_run") for e in d["engines"]]), ("NOT_ESTABLISHED", lambda d: d.update(engines=[])),
                             ("REFUSED", lambda d: d["engines"].append({"engine": "ghost", "status": "completed"})), ("REFUSED", lambda d: d.update(rows=None)),
                             ("REFUSED", lambda d: d["rows"].append(copy.deepcopy(row(d)))), ("REFUSED", lambda d: row(d)["closure"]["nanoda"].update(outcome="VERIFIED")),
                             ("REFUSED", lambda d: row(d)["closure"]["nanoda"].update(outcome=[])), ("REFUSED", lambda d: d["outcome_spec"].update(sha256="0" * 64))):
            b = count()
            b.document(change)
            self.assertEqual(outcome(b, record.check)["result"], want)

    def test_axiom_classes(self):
        for a in REG["axioms"]:
            with self.subTest(a["id"]):
                self.assertTrue(axiom_control(a))
        with fast(), tempfile.TemporaryDirectory() as t:
            for tactic in ("native_decide", "bv_decide", "future_tactic"):
                p = Path(t) / f"{tactic}.ndjson"
                p.write_bytes(edited_export('"native_decide"', f'"{tactic}"'))
                got = record.export_axioms(p, ["O3.plain", "O3.wished", "O3.compiled"])["theorems"]
                self.assertEqual({k: {c: n for c, n in v.items() if n} for k, v in got.items()},
                                 {"O3.plain": {}, "O3.wished": {"other": ["O3.wish"]}, "O3.compiled": {"compiler": [f"O3.compiled._native.{tactic}.ax_1_1"]}})
            with self.assertRaises(record.Refused):
                record.export_axioms(p, ["O3.wish"])  # an axiom is no theorem

    def test_mutants_are_detected(self):
        for m in REG["mutants"] + AMD["mutants"]:
            with self.subTest(m["id"]):
                self.assertLessEqual(registered(m), set(detected(m)))

    def test_nothing_else_uses_the_checker_and_schemas_agree(self):
        users = [p for d in ("src", "sdk/src", "studio/src") for p in (ROOT / d).rglob("*.py") if SRC not in p.parents and "rlt_rv.execution" in p.read_text(encoding="utf-8")]
        self.assertEqual(users, [])
        for n in ("claim-1", "claim-2", "termination-1", "correspondence-1", "correspondence-2"):
            f = f"execution-{n}.schema.json"
            self.assertEqual((ROOT / "spec" / f).read_bytes(), (ROOT / "src/rlt_rv/data" / f).read_bytes())

    def test_fixtures_are_the_frozen_ones(self):
        listed = dict(reversed(x.split("  ")) for x in fixture("SHA256SUMS").decode().splitlines())
        here = {p.relative_to(DATA).as_posix() for p in DATA.rglob("*") if p.is_file() and p.name != "SHA256SUMS" and not p.parent.name.startswith("b2")}
        self.assertEqual({n: sha(fixture(n)) for n in here}, listed)


def results() -> dict:
    rows = {c: {"registered": EXPECT[c]["expect"], "observed": sorted({r[0] for r in run_control(c)}), "variants": len(builders(c)), "ok": matches(c)} for c in EXPECT}
    rows.update({a["id"]: {"registered": a["expect"], "ok": axiom_control(a)} for a in REG["axioms"]})
    for x in REG["separation"]:
        r = unittest.TestResult()
        S(f"test_{x['id']}").run(r)
        rows[x["id"]] = {"registered": x["title"], "ok": r.wasSuccessful() and r.testsRun == 1}
    muts = {}
    for m in REG["mutants"] + AMD["mutants"]:
        got = detected(m)
        muts[m["id"]] = {"registered": m["detected_by"], "detected_by": got, "ok": registered(m) <= set(got)}
    n = {"registered_controls": [c for c in rows if c[0] in "CRAS"], "amendment_controls": [c for c in rows if c[0] in "TL"]}
    return {"format": "rlt-rv-006b2/results-of-006b-controls/1", "controls": rows, "mutants": muts,
            "summary": {**{k: f"{sum(rows[c]['ok'] for c in v)}/{len(v)}" for k, v in n.items()}, "mutants": f"{sum(m['ok'] for m in muts.values())}/{len(muts)}"}}


if __name__ == "__main__":
    doc = results()
    Path(sys.argv[1]).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(doc["summary"]))
    sys.exit(not all(x["ok"] for x in [*doc["controls"].values(), *doc["mutants"].values()]))
