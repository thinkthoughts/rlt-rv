"""RLT-OXI-003 part A: every registered control, with stand-in engines, against the literal expectations of controls.json."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rlt_rv.backends import lean_export
from rlt_rv.backends.oxilean import sha256_file
from rlt_rv.crosskernel import EXIT, RequestInvalid, check, core, run
from tests.crosskernel_standin import build

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "sdk/src/rlt_sdk/demos/data/lean"
SOL, ADM, GUARD = LEAN / "simple_add.solution.ndjson", LEAN / "simple_add.admitted.ndjson", LEAN / "upstream.KGuardCollision.ndjson"
DOC = json.loads((ROOT / "docs/evidence/rlt-oxi-003/controls.json").read_text())
EXTRA = json.loads((ROOT / "docs/evidence/rlt-oxi-003/controls-amendment-003.json").read_text())
CONTROLS = {c["id"]: c["expect"] for c in DOC["controls"] + EXTRA["controls"]}
EVIDENCE = {c["id"]: c["expect"] for c in DOC["evidence_controls"]}
T = "simple_add"
EXP = lean_export.read(str(SOL))
DEP = "instAddNat"                      # in the closure of simple_add
OTHER = "Unrelated"                     # an axiom added by extra_export (G02)
MARK = "MARK"

O = lambda plan=None, **k: ("oxilean", plan or {}, k)
N = lambda plan=None, **k: ("nanoda", plan or {}, k)
says = lambda v, n=T: {"verdicts": {n: v}}
# id -> (engines, request changes). Engines are required unless "optional" is set.
CASES = {
    "P01": ([O(), N()], {}),
    "P02": ([O(), N()], {"scope": "full", "digest": True}),
    "P03": ([O(), N(role="optional", absent=True)], {}),
    "O01": ([O(says("rejected:bad")), N(says("rejected"))], {}),
    "O02": ([O(says("unsupported:no such feature")), N()], {}),
    "O03": ([O(says("unsupported:resource limit reached", DEP)), N()], {}),
    "O04": ([O(), N({"sleep": 30})], {"limits": {"timeout_s": 3}}),
    "O05": ([O({"exit": 134}), N()], {}),
    "O06": ([O(), N({"exit": 2})], {}),
    "O07": ([O(says("unsupported:no such feature")), N(says("rejected"))], {}),
    "M01": ([O(says("absent")), N()], {}),
    "M02": ([O(says("absent", DEP)), N()], {}),
    "M03": ([O(), N({"exit": 0})], {}),
    "M04": ([O({"exit": 0, "print": "{\"tool\": 1}"}), N()], {}),
    "M05": ([O(), N()], {"export": "empty"}),
    "T01": ([O(), N({"mark": MARK}, pin="0" * 64)], {}),
    "T02": ([O(), N({"mark": MARK}, keep_record=False)], {}),
    "T03": ([O({"mark": MARK}, record={"rust_toolchain": "1.96.0"}), N()], {}),
    "T04": ([O(), N({"mark": MARK}, record={"variant": "patched-candidate"})], {}),
    "T05": ([O(), N({"alter": "self"})], {}),
    "T06": ([O(), N(absent=True)], {}),
    "T07": ([O(), N({"alter": "export"})], {}),
    "Q01": ([O()], {"add": {"doppio": {"role": "required", "executable_sha256": "0" * 64}}}),
    "Q02": ([N()], {"add": {"nanoda-patched-candidate": {"role": "optional", "executable_sha256": "0" * 64}}}),
    "Q03": ([O()], {"add": {"lean": {"role": "required", "executable_sha256": "0" * 64}}}),
    "Q04": ([O()], {"add": {"nanoda": {"role": "required"}}}),
    "Q05": ([O()], {"permitted_axioms": ["sorryAx"]}),
    "Q06": ([O()], {"export_sha256": "0" * 64}),
    "Q07": ([O(role="optional")], {}),
    "W01": ([O(), ("whole", {"exit": 0}, {})], {"profile": {"whole": {"family": "whole", "protocol": "whole-file", "pins": {}}}}),
    "W02": ([O(), ("lines", {}, {})], {"profile": {"lines": {"family": "lines", "protocol": "declaration-lines", "pins": {}}}}),
    "G01": ([O(says("unsupported:no such feature")), N()], {"targets": [T, DEP]}),
    "G02": ([O({"verdicts": {T: "unsupported:no such feature", OTHER: "rejected:bad"}}), N(says("rejected", OTHER))], {"targets": [T, OTHER], "export": "extra"}),
    "G03": ([O(), N()], {"targets": ["no.such"]}),
    "G04": ([O(says("absent")), N()], {"targets": [DEP]}),
    "D01": ([O(), N(says("rejected"))], {}),
    "D02": ([O(), N(says("rejected"), role="optional")], {}),
    "A01": ([O(), N()], {"export": ADM}),
    "A02": ([O(), N()], {"export": GUARD, "targets": ["KGuardCollision.bad"], "permitted_axioms": []}),
    "A03": ([O(), N()], {"export": GUARD, "targets": ["KGuardCollision.bad"], "permitted_axioms": ["KGuardCollision.A"], "reported": []}),
    "A04": ([O(), N()], {"reported": ["propext"]}),
    "A05": ([O(), N()], {}),
    "A06": ([O(), N()], {"export": GUARD, "targets": ["KGuardCollision.A"], "permitted_axioms": ["KGuardCollision.A"]}),
    "A07": ([O(), N()], {"export": "unsafe"}),
    "S01": ([O(), N()], {"digest": "f" * 64}),
    "S02": ([O(), N()], {"scope": "full"}),
}


def extra_export(d: Path) -> Path:
    """simple_add.solution with one unrelated axiom, `Unrelated : Nat`, appended."""
    rows = [json.loads(x) for x in SOL.read_text().splitlines()]
    names, exprs = max(r["in"] for r in rows if "in" in r) + 1, max(r["ie"] for r in rows if "ie" in r) + 1
    nat = next(r["in"] for r in rows if r.get("str") == {"pre": 0, "str": "Nat"})
    rows += [{"in": names, "str": {"pre": 0, "str": OTHER}}, {"ie": exprs, "const": {"name": nat, "us": []}},
             {"axiom": {"name": names, "levelParams": [], "type": exprs, "isUnsafe": False}}]
    p = d / "extra.ndjson"
    p.write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows))
    return p


def prepare(d: Path, cid: str):
    """(request, executables, profiles, mark file) of one control."""
    who, ch = CASES[cid]
    mark, exes, spec = d / "mark", {}, {}
    for name, plan, k in who:
        k = dict(k)
        role, pin, absent = k.pop("role", "required"), k.pop("pin", None), k.pop("absent", False)
        exe = build(d / name, name, {a: str(mark) if b == MARK else b for a, b in plan.items()}, **k)
        spec[name] = {"role": role, "executable_sha256": pin or sha256_file(exe)}
        if not absent:
            exes[name] = exe
    spec.update(ch.get("add", {}))
    x = ch.get("export", SOL)
    if x == "extra":
        x = extra_export(d)
    elif x == "unsafe":
        x = d / "unsafe.ndjson"
        x.write_text(SOL.read_text().replace('"safety":"safe"', '"safety":"unsafe"', 1))
    elif x == "empty":
        x = d / "empty.ndjson"
        x.write_text(SOL.read_text().splitlines()[0] + "\n")
    targets = [{"name": t} for t in ch.get("targets", [T])]
    if "digest" in ch:
        targets[0]["statement_closure_sha256"] = EXP.statement_closure_sha256(T)[0] if ch["digest"] is True else ch["digest"]
    req = {"format": core.REQUEST_FORMAT, "id": cid, "export": {"path": str(x), "sha256": ch.get("export_sha256", sha256_file(x))},
           "targets": targets, "engines": spec, "scope": ch.get("scope", "kernel"),
           "permitted_axioms": ch.get("permitted_axioms", ["propext", "Classical.choice", "Quot.sound"])}
    if "limits" in ch:
        req["limits"] = ch["limits"]
    if "reported" in ch:
        req["reported_axioms"] = {targets[0]["name"]: ch["reported"]}
    prof = None
    if "profile" in ch:
        prof = core.load_profiles()[0]
        prof["engines"].update(ch["profile"])
    return req, exes, prof, mark


def judge(cid: str, want: dict, d: Path) -> list[str]:
    """Differences between one control's result and its registered expectation."""
    req, exes, prof, mark = prepare(d, cid)
    try:
        doc = run(req, exes, d / "out", profiles=prof)
    except RequestInvalid as exc:
        got = {"status": "INVALID", "exit": EXIT["INVALID"], "reasons": [str(exc)]}
        out = [f"{k}: {got[k]}" for k in ("status", "exit") if got[k] != want[k]]
        return out + [f"reason {w!r} absent from {exc}" for w in want.get("reasons", []) if w not in str(exc)]
    t = doc["targets"][req["targets"][0]["name"]]
    eng = {e["engine"]: e for e in doc["engines"]}
    text = json.dumps(t["reasons"])
    seen = {"status": doc["status"], "exit": doc["exit"]}
    for k in want:
        if k == "reasons":
            bad = [w for w in want[k] if w not in text]
            seen[k] = want[k] if not bad else text
        elif k in ("cell", "closure"):
            seen[k] = [want[k][0], t["engines"][want[k][0]]["local" if k == "cell" else "closure"]]
        elif k == "identity":
            seen[k] = [want[k][0], eng[want[k][0]]["identity"]["status"]]
        elif k == "never_run":
            seen[k] = not mark.exists()
        elif k == "uncovered":
            seen[k] = t["not_covered_by"]
        elif k == "counts":
            seen[k] = doc["target_counts"]
        elif k == "coverage":
            c = eng[want[k][0]]["coverage"]
            seen[k] = [want[k][0], c["with_verdict"], c["records"]]
        elif k == "dependencies":
            seen[k] = doc["dependencies"]["assessment"]
        elif k == "literals":
            seen[k] = doc["dependencies"]["literals_in_export"]
    v = check(d / "out", req, profiles=prof)
    return [f"{k}: {seen.get(k)!r}, registered {want[k]!r}" for k in want if seen.get(k) != want[k]] + \
        ([] if v["status"] == "CONSISTENT" else [f"own evidence refused: {v['problems']}"])


# ------------------------------------------------------------------ evidence controls
def reseal(d: Path, change=None, files=None):
    """Alter evidence and refresh every digest, as a careful forger would."""
    data = {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
    data.update(files or {})
    doc = json.loads(data["evidence.json"])
    for e in doc["engines"]:
        if e["raw"]:
            e["raw"] = {k: core._sha(data[f"raw/{e['engine']}.{k}"]) for k in e["raw"]}
        if f"raw/{e['engine']}.build-record.json" in data:
            e["identity"]["build_record_sha256"] = core._sha(data[f"raw/{e['engine']}.build-record.json"])
    if change:
        change(doc)
    data["evidence.json"] = core._pretty(doc)
    core.seal(d, data)


def evidence_case(eid: str, d: Path) -> str:
    bad = lambda: [O(says("rejected:bad")), N(says("rejected"))]
    CASES["_bad"], CASES["_good"] = (bad(), {}), ([O(), N()], {})
    CASES["_dep"] = ([O(says("rejected:bad", DEP)), N(says("rejected", DEP))], {})
    kind = {"E03": "_dep", "E05": "_good", "E15": "_good", "E01": "_good"}.get(eid, "_bad")
    if eid in ("E05", "E15"):  # genuine output of the same stand-ins on another export with the same declaration names
        other = d / "other.ndjson"
        other.write_text(SOL.read_text() + "\n")
        CASES["_other"] = ([O(), N()], {"export": other})
    req, exes, _, _ = prepare(d / "a", kind)
    out = d / "a" / "out"
    run(req, exes, out)

    def cells(doc, layer):
        for r in doc["records"].values():
            for c in r["engines"].values():
                if c[layer]["outcome"] == "FAIL":
                    c[layer] = {"outcome": "PASS", **({"native_verdict": "verified", "diagnostic": None} if layer == "local" else {})}

    ask = req
    if eid == "E02":
        reseal(out, lambda x: cells(x, "local"))
    elif eid == "E03":
        reseal(out, lambda x: cells(x, "closure"))
    elif eid == "E04":
        def forge(x):
            x.update(status="ACCEPTED", exit=0, target_counts={"ACCEPTED": 1})
            x["targets"][T].update(status="ACCEPTED", reasons=[])
        reseal(out, forge)
    elif eid in ("E05", "E15"):
        r2, _, _, _ = prepare(d / "b", "_other")
        run(r2, {n: exes[n] for n in exes}, d / "b" / "out")
        n = "oxilean" if eid == "E05" else "nanoda"
        reseal(out, files={f"raw/{n}.stdout": (d / "b/out/raw" / f"{n}.stdout").read_bytes()})
    elif eid == "E06":
        ask = {**req, "permitted_axioms": []}
    elif eid == "E07":
        moved = d / "moved.ndjson"
        shutil.copy(SOL, moved)
        ask = {**req, "export": {**req["export"], "path": str(moved)}}
        shutil.rmtree(out)
        run(ask, exes, out)
        moved.write_text(moved.read_text() + "\n")
    elif eid == "E08":
        (out / "raw" / "note.txt").write_text("x")
    elif eid == "E09":
        (out / "raw" / "nanoda.stdout").unlink()
    elif eid == "E10":
        reseal(out, lambda x: x["outcome_spec"].update(sha256="0" * 64))
    elif eid == "E11":
        raw = (out / "evidence.json").read_bytes().replace(b'{\n "classes"', b'{\n "status": "ACCEPTED",\n "classes"', 1)
        data = {p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
        assert raw != data["evidence.json"]
        core.seal(out, {**data, "evidence.json": raw})
    elif eid == "E12":
        rec = json.loads((out / "raw/oxilean.build-record.json").read_text())
        reseal(out, files={"raw/oxilean.build-record.json": json.dumps({**rec, "source_commit": "0" * 40}).encode()})
    elif eid == "E13":
        reseal(out, lambda x: x["engines"][0]["identity"].update(executable_sha256="0" * 64))
    elif eid == "E14":
        reseal(out, lambda x: x.update(tool_sha256="0" * 64))
    return check(out, ask)["status"]


class Controls(unittest.TestCase):
    def test_rosters_match(self):
        self.assertEqual({c for c in CASES if not c.startswith("_")}, set(CONTROLS))
        self.assertEqual((len(CONTROLS), len(EVIDENCE)), (46, 15))

    def test_registered_controls(self):
        only = os.environ.get("CK_ONLY", "").split(",") if os.environ.get("CK_ONLY") else None
        for cid, want in CONTROLS.items():
            if only and cid not in only:
                continue
            with self.subTest(control=cid), tempfile.TemporaryDirectory() as td:
                self.assertEqual(judge(cid, want, Path(td)), [])

    def test_registered_evidence_controls(self):
        only = os.environ.get("CK_ONLY", "").split(",") if os.environ.get("CK_ONLY") else None
        for eid, want in EVIDENCE.items():
            if only and eid not in only:
                continue
            with self.subTest(control=eid), tempfile.TemporaryDirectory() as td:
                self.assertEqual(evidence_case(eid, Path(td)), want)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            req, exes, _, _ = prepare(d, "D01")
            (d / "r.json").write_text(json.dumps(req))
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
            cli = lambda *a: subprocess.run([sys.executable, "-m", "rlt_rv.crosskernel", *map(str, a)], capture_output=True, text=True, env=env)
            r = cli("run", d / "r.json", "--out", d / "e", *(x for n, e in exes.items() for x in ("--engine", f"{n}={e}")))
            self.assertEqual((r.returncode, r.stdout.split()[0]), (1, "DISAGREEMENT"), r.stderr)
            self.assertEqual(cli("check", d / "e", "--request", d / "r.json").returncode, 0)
            self.assertEqual(cli("check", d / "e", "--request", d / "r.json", "--verdict-exit").returncode, 1)
            self.assertEqual(cli("run", d / "r.json", "--out", d / "f", "--engine", "doppio=/bin/true").returncode, 2)


if __name__ == "__main__":
    unittest.main()
