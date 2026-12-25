"""RV-DEV-017: axioms are permitted by what they state. Runs the registered controls and mutants.

    python -m unittest tests.test_axiom_identity          the controls with a stand-in backend, and every mutant
    python -m tests.test_axiom_identity OUT.json          the same as a record
    python -m tests.test_axiom_identity --oxilean OUT     the rule controls through pinned OxiLean (RLT_SDK_OXILEAN_VERIFY
                                                          and RLT_SDK_OXILEAN_PROVENANCE), apart from `stand_in_only`

The stand-in backend accepts every record, so that the rule alone decides.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import types
import unittest
from pathlib import Path
from unittest import mock

from rlt_rv.backends import axiom_identity as ai
from rlt_rv.backends import lean_export
from rlt_rv.backends import oxilean as ox
from rlt_rv.correspondence import controls as edit

REPO = Path(__file__).resolve().parents[1]
FIX = REPO / "tests" / "data" / "axiom_identity"
DEMO = REPO / "sdk" / "src" / "rlt_sdk" / "demos" / "data" / "lean"
REGISTERED = json.loads((REPO / "docs/evidence/rv-dev-017/controls.json").read_text(encoding="utf-8"))
BASE, T, STD = REGISTERED["accepted_base"], "Fx.target", list(ai.CANONICAL)
WISH, NATIVE = "Fx.wish", "Fx.target._native.native_decide.ax_1_1"
SOURCE = {"repository": "https://github.com/thinkthoughts/oxilean", "commit": "906967a92fe89636fbf6c03b4baba748c0d30345",
          "cargo_lock_sha256": "7a4e22b0d38ae539912aac04c33d82465f021f342ac673616ee5bc5e365c6a13", "rust_toolchain": "1.97.0"}
L4E = "0b77e12952ad39077d80d8bd6b66d601f225c321"

STAND_IN = textwrap.dedent('''\
    #!{python}
    """Accepts every record of an export, and compares with a challenge the way oxilean-verify 0.1.7 reports it."""
    import json, sys
    a = sys.argv[1:]
    if a[:1] == ["--version"]:
        sys.stdout.write(open({version!r}).read()); sys.exit(0)
    sys.path.insert(0, {src!r})
    from rlt_rv.backends import lean_export as L
    e = L.read(a[-1]); g = lambda k: a[a.index(k) + 1]
    doc = {{"tool": {{"name": "oxilean-verify", "version": "0.1.7"}},
           "pins": {{"lean4export_commit": {l4e!r}, "lean_toolchain": "v4.37.0-rc1", "reader_format_version": "3.1.0",
                    "file_format_version": e.format_version, "file_lean_version": e.lean_version, "file_lean_githash": e.lean_githash}},
           "input": {{"path": a[-1], "sha256": e.sha256, "size_bytes": e.size_bytes, "format_version": e.format_version}},
           "totals": {{"verified": len(e.records), "unsupported": 0, "rejected": 0, "wall_ms": 0}}, "unsupported_features": [], "rejected": [],
           "decls": [{{"name": n, "kind": k, "verdict": "verified", "micros": 0, "detail": None}} for n, k in e.records]}}
    code = 0
    if "--compare" in a:
        c, ts = L.read(g("--compare")), g("--theorems").split(",")
        allowed = [x for x in g("--axioms").split(",") if x]
        rest = [n for n in c.declarations if n not in ts and n != "sorryAx"]
        missing = [n for n in rest if n not in e.declarations]
        differ = [n for n in rest if n not in missing and e.declarations[n].record_sha256 != c.declarations[n].record_sha256]
        used, gone = e.closure([t for t in ts if t in e.declarations]); ax = sorted(e.axioms_in(used))
        tg = [{{"name": t, "verified": True, **({{"statement": "identical"}} if e.declarations[t].statement_sha256 == c.declarations[t].statement_sha256
               else {{"statement": "differs", "reason": "type"}})}} for t in ts]
        bad = [x for x in ax if x not in allowed]
        ok = not (differ or missing or bad or gone) and all(t["statement"] == "identical" for t in tg)
        none = {{"count": 0, "names": []}}
        doc["compare"] = {{"challenge_path": g("--compare"), "challenge_sha256": c.sha256, "challenge_declarations": len(c.declarations),
            "challenge_identical": len(rest) - len(missing) - len(differ), "established": ok, "targets": tg, "differ_count": len(differ),
            "differ": [{{"name": n, "reason": "record"}} for n in differ], "missing": {{"count": len(missing), "names": missing}}, "duplicates": [],
            "closure_size": len(used), "axioms_used": ax, "forbidden_axioms": bad, "allowed_axioms": allowed,
            "axioms_in_file": sorted(e.axioms_in(e.declarations)), "not_verified": none, "unsafe_in_closure": none,
            "undeclared_count": len(gone), "undeclared": sorted(gone)}}
        code = 0 if ok else 3
    json.dump(doc, sys.stdout); sys.exit(code)
''')


def contiguous(lines) -> list[dict]:
    """Indices renumbered in order of appearance, as OxiLean's reader requires; the records keep their order."""
    order = {k: {i: n for n, i in enumerate([r[k] for r in lines if k in r], k != "ie")} for k in ("in", "il", "ie")}
    N, V, X = ((lambda i, m=order[k]: m.get(i, 0)) for k in ("in", "il", "ie"))
    fields = {"pre": N, "name": N, "typeName": N, "param": N, "induct": N, "ctor": N, "levelParams": N, "all": N, "ctors": N, "us": V, "succ": V,
              "max": V, "imax": V, "sort": V, **dict.fromkeys(("fn", "arg", "type", "body", "value", "struct", "expr", "rhs"), X)}

    def walk(v, f=None):
        if isinstance(v, dict):
            return {k: walk(x, fields.get(k)) if k not in ("in", "il", "ie") else order[k][x] for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x, f) for x in v]
        return f(v) if f and isinstance(v, int) and not isinstance(v, bool) else v
    return [r if "meta" in r else walk(r) for r in lines]


class Bench:
    """A backend, and altered copies of the fixtures."""

    def __init__(self, live=None):
        self.tmp = Path(tempfile.mkdtemp())
        self.live = live is not None
        if live:
            self.exe, self.prov = map(Path, live)
        else:
            (self.tmp / "bin").mkdir()
            self.exe, self.prov = self.tmp / "bin/oxilean-verify", self.tmp / "bin/build-provenance.json"
            self.exe.write_text(STAND_IN.format(python=sys.executable, src=str(Path(ox.__file__).parents[2]), l4e=L4E,
                                                version=str(REPO / "tests/data/oxilean/version.txt")))
            self.exe.chmod(0o755)
            self.prov.write_text(json.dumps({
                "executable_sha256": ox.sha256_file(self.exe), "version": "0.1.7", "lean4export_commit": L4E, "source_commit": SOURCE["commit"],
                "source_repository": SOURCE["repository"], "cargo_lock_sha256": SOURCE["cargo_lock_sha256"], "rust_toolchain": "1.97.0"}))
        self.backend = {"executable": str(self.exe), "sha256": ox.sha256_file(self.exe), "version": "0.1.7", "lean4export_commit": L4E,
                        "provenance": str(self.prov), "source": dict(SOURCE)}

    def close(self):
        shutil.rmtree(self.tmp)

    def save(self, lines, name) -> Path:
        p = self.tmp / f"{name}.ndjson"
        edit.dump(lines, p)
        return p

    def named(self, fixture, new: str, *, flat=False, old="wish") -> Path:
        """The fixture with its axiom Fx.wish given another name: every record that uses it follows."""
        lines, parts = edit.load(FIX / f"{fixture}.ndjson"), [new] if flat else new.split(".")
        for i, r in enumerate(lines):
            if r.get("str", {}).get("str") == old and "in" in r:
                top, extra, pre = max(x.get("in", 0) for x in lines), [], 0
                for k, part in enumerate(parts[:-1], 1):
                    have = next((x["in"] for x in lines[:i] if x.get("str") == {"pre": pre, "str": part}), None)
                    if have is None:
                        have = top + k
                        extra.append({"in": have, "str": {"pre": pre, "str": part}})
                    pre = have
                r["str"] = {"pre": pre, "str": parts[-1]}
                return self.save(contiguous(lines[:i] + extra + lines[i:]), f"{fixture}-{new}-{flat}")
        raise AssertionError("no such axiom")

    def request(self, export, *, challenge=None, permitted=STD, identities=None, target=T) -> dict:
        export = Path(export)
        t = {"name": target}
        if challenge is None:
            t["statement_closure_sha256"] = lean_export.read(export).statement_closure_sha256(target)[0]
        return {"format": ox.REQUEST_FORMAT, "backend": self.backend, "export": {"path": str(export), "sha256": ox.sha256_file(export)},
                "targets": [t], "permitted_axioms": list(permitted),
                **({"challenge": {"path": str(challenge), "sha256": ox.sha256_file(challenge)}} if challenge else {}),
                **({"axiom_identities": identities} if identities is not None else {})}

    def see(self, *a, **k) -> dict:
        rep = ox.verify(self.request(*a, **k))
        if rep["assessment"] == "INVALID":
            return {"assessment": "INVALID", "axiom_policy": None, "basis": None}
        (target,) = rep["targets"].values()
        pol = target["axiom_policy"]
        return {"assessment": rep["assessment"], "axiom_policy": pol["status"], "basis": {n: r["basis"] for n, r in pol.get("identities", {}).items()}}


def fixture(name) -> Path:
    return FIX / f"{name}.ndjson"


def rule_cases(b: Bench) -> dict:
    """control -> the runs it registers; every run of a control has the same registered result."""
    wish = lambda name, **k: b.named("Wish", name, **k)
    ident = lambda f, n=WISH: ai.identities(fixture(f))[n][0]
    std, more = fixture("Std"), [*STD, WISH]

    def altered(fix, find, change):
        lines = edit.load(fixture(fix))
        i, kind, rec = edit.find_decl(lines, find, ("def", "opaque", "axiom", "quot", "thm"))
        change(rec, lines)
        return b.save(lines, f"{fix}-altered-{find}")

    def other_type(rec, lines):  # another well-formed type: the type of a different record
        rec["type"] = next(r["axiom"]["type"] for r in lines if "axiom" in r and r["axiom"]["type"] != rec["type"])

    def other_value(rec, lines):
        rec["value"] = rec["type"]

    def without(fix, name):  # an inductive record
        lines = edit.load(fixture(fix))
        index = next(r["in"] for r in lines if r.get("str") == {"pre": 0, "str": name})
        keep = [r for r in lines if "inductive" not in r or r["inductive"]["types"][0]["name"] != index]
        assert len(keep) == len(lines) - 1
        return b.save(keep, f"{fix}-without-{name}")
    bad = "0" * 63 + "x"
    return {
        "CA01": lambda: [b.see(std)],
        "CA02": lambda: [b.see(std, challenge=fixture("StdChallenge"))],
        "CA03": lambda: [b.see(fixture("Std-4.35.0")), b.see(fixture("Std-4.37.0"))],
        "CA04": lambda: [b.see(fixture("StdRenamed")), b.see(b.save(contiguous(edit.rename_binder(edit.load(std))), "Std-binder")),
                         *([] if b.live else [b.see(b.save(edit.renumber(edit.load(std), 7), "Std-renumbered"))])],  # OxiLean refuses shuffled records
        "CA05": lambda: [b.see(b.named("Unused", "propext"))],
        "CA06": lambda: [b.see(DEMO / "simple_add.solution.ndjson", challenge=DEMO / "simple_add.challenge.ndjson", target="simple_add")],
        "NE01": lambda: [b.see(wish("propext"))],
        "NE02": lambda: [b.see(wish("propext"), challenge=fixture("WishChallenge"))],
        "NE03": lambda: [b.see(wish("Classical.choice")), b.see(wish("Classical.choice"), challenge=fixture("WishChallenge"))],
        "NE04": lambda: [b.see(wish("Quot.sound")), b.see(wish("Quot.sound"), challenge=fixture("WishChallenge"))],
        "NE05": lambda: [b.see(fixture("Dropped"))],
        "NE06": lambda: [b.see(fixture("OtherIff"))],
        "NE07": lambda: [b.see(fixture("OtherEq"))],
        "NE08": lambda: [b.see(b.named("Mixed", "Quot.sound"))],
        "NE09": lambda: [b.see(altered("Std", "Quot.mk", other_type))],
        "NE10": lambda: [b.see(without("Std", "Iff"))],
        "NE11": lambda: [b.see(wish("Classical.choice", flat=True))],
        "NE12": lambda: [b.see(wish("Fx.propext"))],
        "NE13": lambda: [b.see(altered("Text", "Char.ofNat", other_value), permitted=more, identities={WISH: ident("Text")})],
        "RG01": lambda: [b.see(fixture("Wish"), permitted=more)],
        "RG02": lambda: [b.see(fixture("Wish"), permitted=more, identities={WISH: ident("Wish")})],
        "RG03": lambda: [b.see(fixture("Wish"), permitted=more, identities={WISH: ident("WishOther")})],
        "RG04": lambda: [b.see(fixture("SameWordsChanged"), permitted=more, identities={WISH: ident("SameWords")})],
        "RG05": lambda: [b.see(fixture("Wish"), permitted=more, challenge=fixture("WishDeclared"))],
        "RG06": lambda: [b.see(fixture("Wish"), permitted=more, challenge=fixture("WishOther"))],
        "RG07": lambda: [b.see(fixture("Compiled"), permitted=[*STD, NATIVE])],
        "RG08": lambda: [b.see(fixture("Compiled"), permitted=[*STD, NATIVE], identities={NATIVE: ident("Compiled", NATIVE)})],
        "RG09": lambda: [b.see(fixture("Wish"), identities={WISH: ident("Wish")})],
        "RG10": lambda: [b.see(wish("propext"), identities={"propext": ident("Wish")})],
        "RG11": lambda: [b.see(fixture("Admitted"), identities={"sorryAx": "0" * 64})],
        "RG12": lambda: [b.see(fixture("Wish"), permitted=more, identities={WISH: x}) for x in (bad, "ab", 7, None)],
        "RG13": lambda: [b.see(fixture("Admitted"))],
    }


# ---- behaviour controls: each returns True exactly when the registered expectation holds ---------------------------
def cli(*args, module="rlt_rv", env=None):
    return subprocess.run([sys.executable, "-m", module, *map(str, args)], capture_output=True, text=True, timeout=300,
                          env={**os.environ, "PYTHONPATH": os.pathsep.join(p for p in sys.path if p), **(env or {})})


def rv_workspace(b, reject_as, name):
    ws, d = b.tmp / name, b.tmp / f"{name}-in"
    d.mkdir()
    check = {"engine": "oxilean", "request": b.request(b.named("Wish", "propext")), "reject_as": reject_as}
    (d / "r.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": [{"id": "R"}]}))
    (d / "c.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "assets": [], "checks": {"R": [check]}}))
    for a in (("init", ws), ("-w", ws, "import", "requirements", d / "r.json"), ("-w", ws, "import", "checks", d / "c.json")):
        assert cli(*a).returncode == 0
    return ws


def rv_read(ws):
    run = json.loads((ws / "independent/results.json").read_text())["results"]["R"]["runs"][0]
    doc = json.loads((ws / "reports/reconciliation.json").read_text())
    return run, doc["requirements"][0]["consolidated"], doc["overall"]["status"]


def pr01(b):
    out = []
    for how in ("BLOCKED", "FAIL"):
        ws = rv_workspace(b, how, f"ws-{how}")
        cli("-w", ws, "reconcile", "--allow-exec")
        run, one, overall = rv_read(ws)
        out.append(run["status"] == "BLOCKED" and one != "VERIFIED_PASS" and overall != "VERIFIED")
    return all(out)


def pr02(b):
    from rlt_rv import binding, reconcile
    ws = rv_workspace(b, "BLOCKED", "ws-old")
    cli("-w", ws, "reconcile", "--allow-exec")
    path = ws / "independent/results.json"
    doc = json.loads(path.read_text())
    (run,) = doc["results"]["R"]["runs"]
    old = {**{k: v for k, v in run["binding"].items() if k != "digest"}, "engine_version": "1"}  # as the accepted engine stored it
    run.update(status="PASS", detail="oxilean VERIFIED_PASS", binding={**old, "digest": binding.digest(old)})
    run["record_sha256"] = reconcile.record_digest(run)
    path.write_text(json.dumps(doc))
    cli("-w", ws, "reconcile", "--allow-exec", "--cached")
    run, one, _ = rv_read(ws)
    return run["status"] == "BLOCKED" and run["provenance"] == "executed" and one != "VERIFIED_PASS"


def pr03(b):
    from rlt_sdk.lean_backends import OxiLean, statement_digest
    o, e = OxiLean(b.exe, b.prov), b.named("Wish", "propext")
    r = [o.verify(e, [T], statement_digests={T: statement_digest(e, T)}), o.verify(e, [T], challenge=fixture("WishChallenge"))]
    return all(x.assessment == "NOT_ESTABLISHED" and x.passed is False for x in r)


def pr04(b):
    p = cli("lean", "verify", b.named("Wish", "propext"), "--target", T, "--challenge", fixture("WishChallenge"), "--oxilean", b.exe,
            "--provenance", b.prov, module="rlt_sdk")
    return p.returncode == 1 and "NOT_ESTABLISHED" in p.stdout


def pr05(b):
    from rlt_sdk.workspace import Workspace, example
    example("lean", b.tmp / "ex")
    reg = json.loads((b.tmp / "ex/registration.json").read_text())
    ob = next(o for o in reg["obligations"] if o["id"] == "OX-PASS")
    files = {"SOLUTION": b.named("Wish", "propext"), "CHALLENGE": fixture("WishChallenge")}
    ob["spec"]["targets"], ob["expect"], ob["required"] = [T], {"native": "VERIFIED_PASS"}, True
    reg.update(id="WS-RV-DEV-017", obligations=[ob], artifacts=[a for a in reg["artifacts"] if a["id"] in files])
    for a in reg["artifacts"]:
        data = files[a["id"]].read_bytes()
        a.update(sha256=ox.hashlib.sha256(data).hexdigest(), bytes=len(data))
        (b.tmp / "m" / a["path"]).parent.mkdir(parents=True, exist_ok=True)
        (b.tmp / "m" / a["path"]).write_bytes(data)
    (b.tmp / "reg.json").write_text(json.dumps(reg))
    with mock.patch.dict(os.environ, RLT_SDK_OXILEAN_VERIFY=str(b.exe), RLT_SDK_OXILEAN_PROVENANCE=str(b.prov)):
        ws = Workspace.register(b.tmp / "reg.json", b.tmp / "w")
        ws.acquire(b.tmp / "m")
        ws.execute(allow_exec=True)
        rec = ws.reconcile()
    text = json.dumps(rec)
    return '"axiom_policy": "FAILED"' in text and '"NOT_ESTABLISHED"' in text and "OBLIGATIONS_SATISFIED" not in text


def pr06(b):
    rep = ox.verify(b.request(b.named("Mixed", "Quot.sound")))
    pol = rep["targets"][T]["axiom_policy"]
    digest = lambda r: ox.hashlib.sha256(ox.canonical({k: v for k, v in r.items() if k not in ("resources", "report_sha256")})).hexdigest()
    changed = json.loads(json.dumps(rep))
    changed["targets"][T]["axiom_policy"]["identities"]["Quot.sound"]["basis"] = "CANONICAL"
    return (pol["axiom_rule"] == REGISTERED["rule"] and set(pol["identities"]) == set(pol["axioms"]) == set(STD)
            and all(r["identity"] and r["basis"] for r in pol["identities"].values())
            and digest(rep) == rep["report_sha256"] != digest(changed))


def pr07(b):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        good, bad = ai.main([str(b.named("Mixed", "Quot.sound"))]), ai.main([str(FIX / "README.md")])
    rows = {r.split()[2]: r.split()[1] for r in out.getvalue().splitlines()}
    return (good, bad) == (0, 2) and rows == {"propext": "CANONICAL", "Classical.choice": "CANONICAL", "Quot.sound": "COUNTERFEIT"}


def accepted_adapter():
    """The adapter as accepted, from Git, beside the current reader."""
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE}:src/rlt_rv/backends/oxilean.py"], capture_output=True, text=True, check=True).stdout
    mod = types.ModuleType("rlt_rv.backends.accepted_oxilean")
    mod.__package__ = "rlt_rv.backends"
    exec(compile(src, "accepted oxilean.py", "exec"), mod.__dict__)
    return mod


def ko01(b):
    old = accepted_adapter()
    reps = [old.verify(b.request(fixture("Std"))), old.verify(b.request(b.named("Wish", "propext")))]
    return all(ox.assess(r) == r["assessment"] == "VERIFIED_PASS" and "identities" not in r["targets"][T]["axiom_policy"] for r in reps)


def ko02(b):
    old, req = accepted_adapter(), b.request(fixture("Std"))
    return old.canonical(req) == ox.canonical(req) and old.verify(req)["request_sha256"] == ox.verify(req)["request_sha256"] and not ox.validate_request(req)


def ko03(b):
    req = b.request(fixture("Wish"), permitted=[*STD, WISH], identities={WISH: "0" * 64})
    return accepted_adapter().verify(req)["assessment"] == "INVALID"


def ko04(b):
    from rlt_rv import outcomes
    s = outcomes.load_spec()
    return (s.version, s.sha256) == ("1.0.0", "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c")


def ko05(b):
    def refuse(*a, **k):
        raise ai.reader.ExportError("refused for this control")
    with mock.patch.object(ai.reader, "read_export", refuse):
        r = b.see(fixture("Std"))
    return r["assessment"] == "UNRESOLVED" and set(r["basis"].values()) == {"NOT_ESTABLISHED"}


def ko06(b):
    names = subprocess.run(["git", "-C", str(REPO), "diff", "--name-only", "--no-renames", BASE], capture_output=True, text=True, check=True).stdout.split()
    new = ("src/rlt_rv/backends/axiom_identity.py", "src/rlt_rv/backends/oxilean.py", "tests/test_axiom_identity.py")
    return not [n for n in names if n not in new and not n.startswith(("docs/RV-DEV-017-", "docs/evidence/rv-dev-017/", "tests/data/axiom_identity/"))]


BEHAVIOUR = dict(PR01=pr01, PR02=pr02, PR03=pr03, PR04=pr04, PR05=pr05, PR06=pr06, PR07=pr07, KO01=ko01, KO02=ko02, KO03=ko03, KO04=ko04,
                 KO05=ko05, KO06=ko06)

# ---- mutants: one textual change each, in a copy of the source ------------------------------------------------------
OX, AI = "rlt_rv/backends/oxilean.py", "rlt_rv/backends/axiom_identity.py"
_NAMES = '            tr["axiom_policy"] = _axioms(axioms, known, req.get("axiom_identities", {}), missing, ax)\n'
MUTANTS = {
    "AM01": (OX, _NAMES, '            tr["axiom_policy"] = _req(SATISFIED, "by name", **ax)\n'),
    "AM02": (AI, "[row(n) + [digest.body(x.constants[n])] for n in sorted(rests, key=lambda n: json.dumps(list(n)))]", "[]"),
    "AM03": (AI, 'reader.Digester(x, "kernel")', 'reader.Digester(x, "strict")'),
    "AM04": (AI, '"NAME_ONLY": _UNRESOLVED', '"NAME_ONLY": _SATISFIED'),
    "AM05": (AI, '"NAME_ONLY": _UNRESOLVED', '"NAME_ONLY": _FAILED'),
    "AM06": (OX, 'version = "2"', 'version = "1"'),
    "AM07": (AI, '        elif identity != want:\n            basis = "DIFFERS"\n',
             '        elif identity != want and name not in registered:\n            basis = "DIFFERS"\n'),
    "AM08": (OX, "if n in axiom_identity.CANONICAL or n == SORRY:", "if n == SORRY:"),
    "AM09": (AI, "    for name in axioms:\n", "    for name in sorted(axioms)[:1]:\n"),
    "AM10": (OX, _NAMES, _NAMES.replace("_axioms(", '_req(SATISFIED, "challenge", **ax) if ch_path else _axioms(')),
    "AM11": (AI, "    if missing:\n        return None, sorted(map(dotted, missing))\n", ""),
    "AM12": (OX, "        return {}, {}, str(exc)\n", "        return {n: (axiom_identity.CANONICAL.get(n), []) for n in permitted}, {}, None\n"),
    "AM13": (AI, "            out.update(LITERALS.get(x.exprs[i][0], ()))\n", ""),
    "AM14": (OX, "        axioms = sorted(exp.axioms_in(closure))\n", "        axioms = sorted(exp.axioms_in(exp.declarations))\n"),
    "AM15": (AI, "challenge.get(name, (None,))[0]", "(identity if name in challenge else None)"),
}


REPINNED = {"AM02", "AM03"}


def rule_results(b, only=None) -> dict:
    want = {c["id"]: c for c in REGISTERED["rule_controls"]}
    out = {}
    for i, runs in rule_cases(b).items():
        if (only is None or i in only) and not (b.live and want[i].get("stand_in_only")):
            seen = runs()
            reg = {k: want[i][k] for k in ("assessment", "axiom_policy", "basis")}
            out[i] = {"as_registered": all(s == reg for s in seen), "observed": seen[0] if all(s == seen[0] for s in seen) else seen, "runs": len(seen)}
    return out


def behaviour_results(b, only=None) -> dict:
    return {i: f(b) is True for i, f in BEHAVIOUR.items() if only is None or i in only}


def mutant_result(m: dict) -> list[str]:
    """The registered detectors that notice the mutant."""
    path, old, new = MUTANTS[m["id"]]
    src = Path(ox.__file__).parents[2]
    with tempfile.TemporaryDirectory() as td:
        shutil.copytree(src / "rlt_rv", Path(td) / "rlt_rv", ignore=shutil.ignore_patterns("__pycache__"))
        f = Path(td) / path
        text = f.read_text(encoding="utf-8")
        assert text.count(old) == 1, m["id"]
        f.write_text(text.replace(old, new), encoding="utf-8")
        if m["id"] in REPINNED:  # a consistent wrong rule: its own identities of the genuine axioms are its pins
            code = f"import json; from rlt_rv.backends import axiom_identity as a; print(json.dumps({{n: i[0] for n, i in a.identities({str(fixture('Std'))!r}).items()}}))"
            pins = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                                             env={**os.environ, "PYTHONPATH": td, "PYTHONDONTWRITEBYTECODE": "1"}).stdout)
            text = f.read_text(encoding="utf-8")
            for n, pin in REGISTERED["pinned"].items():
                assert text.count(pin) == 1
                text = text.replace(pin, pins[n])
            f.write_text(text, encoding="utf-8")
        p = subprocess.run([sys.executable, "-m", "tests.test_axiom_identity", "--detect", ",".join(m["detected_by"])], cwd=REPO, capture_output=True,
                           text=True, timeout=600, env={**os.environ, "PYTHONPATH": td, "PYTHONDONTWRITEBYTECODE": "1"})
    assert p.returncode == 0, p.stderr[-2000:]
    doc = json.loads(p.stdout)
    assert doc["source"].startswith(td), "the mutant was not the code under test"
    return doc["noticed"]


def detect(ids) -> dict:
    b = Bench()
    try:
        r, h = rule_results(b, ids), behaviour_results(b, ids)
    finally:
        b.close()
    return {"source": ox.__file__, "noticed": [i for i in ids if not (r[i]["as_registered"] if i in r else h[i])]}

NEEDS_HISTORY = ("KO01", "KO02", "KO03", "KO06")  # they compare with the accepted base


class AxiomIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bench = Bench()

    @classmethod
    def tearDownClass(cls):
        cls.bench.close()

    def test_rule_controls(self):
        got = rule_results(self.bench)
        self.assertEqual(set(got), {c["id"] for c in REGISTERED["rule_controls"]})
        for i, r in got.items():
            with self.subTest(i):
                self.assertTrue(r["as_registered"], r["observed"])

    def test_behaviour_controls(self):
        self.assertEqual(set(BEHAVIOUR), {c["id"] for c in REGISTERED["behaviour_controls"]})
        history = subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", BASE], capture_output=True).returncode == 0
        for i, f in BEHAVIOUR.items():
            with self.subTest(i):
                if i in NEEDS_HISTORY and not history:  # scripts/replay.sh and source archives; main() never skips
                    self.skipTest(f"needs Git history with {BASE[:12]}")
                try:
                    self.assertIs(f(self.bench), True)
                except ModuleNotFoundError as exc:
                    self.skipTest(f"needs {exc.name}")

    def test_pins(self):
        self.assertEqual(ai.CANONICAL, REGISTERED["pinned"])
        self.assertEqual(ai.RULE, REGISTERED["rule"])

    def test_identities_come_from_the_registered_bytes(self):  # added after registration
        with self.assertRaises(ai.reader.ExportError):
            ai.identities(fixture("Std"), sha256="0" * 64)
        self.assertEqual(ai.identities(fixture("Std"), sha256=ox.sha256_file(fixture("Std"))), ai.identities(fixture("Std")))

    def test_mutants(self):
        self.assertEqual(set(MUTANTS), {m["id"] for m in REGISTERED["mutants"]})
        for m in REGISTERED["mutants"]:
            with self.subTest(m["id"]):
                self.assertEqual(mutant_result(m), m["detected_by"])


def main(argv) -> int:
    if argv[:1] == ["--detect"]:
        print(json.dumps(detect(argv[1].split(","))))
        return 0
    if argv[:1] == ["--oxilean"]:  # the rule controls alone, through the configured OxiLean
        bench = Bench((os.environ["RLT_SDK_OXILEAN_VERIFY"], os.environ["RLT_SDK_OXILEAN_PROVENANCE"]))
        doc = {"format": "rv-dev-017/results-oxilean/1", "rule": rule_results(bench)}
        good = [r["as_registered"] for r in doc["rule"].values()]
        doc["summary"] = {"rule_controls": f"{sum(good)} of {len(good)}"}
    else:
        bench = Bench()
        doc = {"format": "rv-dev-017/results/1", "rule": rule_results(bench), "behaviour": behaviour_results(bench),
               "mutants": {m["id"]: {"registered": m["detected_by"], "noticed": mutant_result(m)} for m in REGISTERED["mutants"]}}
        parts = {"rule_controls": [r["as_registered"] for r in doc["rule"].values()], "behaviour_controls": list(doc["behaviour"].values()),
                 "mutants": [m["registered"] == m["noticed"] for m in doc["mutants"].values()]}
        good = sum(parts.values(), [])
        doc["summary"] = {k: f"{sum(v)} of {len(v)}" for k, v in parts.items()}
    bench.close()
    Path(argv[-1]).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(doc["summary"], indent=1))
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
