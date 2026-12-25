"""RV-DEV-018 control harness. Runs the registered controls against any source tree and changes nothing in it.

    python literal_controls.py TREE OUT.json      TREE is a checkout of rlt-rv; its src/ is the code under test
    python literal_controls.py --digests TREE     statement digests of every tracked export (LC19), to standard output

A stand-in backend accepts every record, apart from the one that LC14 and LC15 name, so that the dependency rule alone
decides. Fixtures are made from probe/Lit.ndjson and probe/LitSorry.ndjson, which are registered by digest, and from the
accepted simple_add export. Exit 0 only if every control is as registered.
"""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oracle  # noqa: E402

PROBE, T = HERE.parent / "probe", "Fx.target"
EXPECTED = json.loads((HERE / "expected.json").read_text())
STANDARD = ["propext", "Classical.choice", "Quot.sound"]
SOURCE = {"repository": "https://github.com/thinkthoughts/oxilean", "commit": "906967a92fe89636fbf6c03b4baba748c0d30345",
          "cargo_lock_sha256": "7a4e22b0d38ae539912aac04c33d82465f021f342ac673616ee5bc5e365c6a13", "rust_toolchain": "1.97.0"}
L4E = "0b77e12952ad39077d80d8bd6b66d601f225c321"
STAND_IN = '''#!{python} -I
import hashlib, json, sys
sys.path.insert(0, {here!r}); sys.dont_write_bytecode = True
import oracle
if sys.argv[1:2] == ["--version"]:
    sys.stdout.write(open({version!r}).read()); sys.exit(0)
p = sys.argv[-1]; raw = open(p, "rb").read(); x = oracle.Export(p); meta = json.loads(raw.splitlines()[0])["meta"]
odd = json.load(open({odd!r}))
rows = [dict(name=n, kind=k, verdict=odd.get(n, ["verified", None])[0], micros=0, detail=odd.get(n, ["", None])[1]) for n, k in x.records]
of = lambda v: [r for r in rows if r["verdict"] == v]
fmt, lean = meta["format"]["version"], meta["lean"]
json.dump({{"tool": {{"name": "oxilean-verify", "version": "0.1.7"}},
  "pins": {{"lean4export_commit": {l4e!r}, "lean_toolchain": "v4.37.0-rc1", "reader_format_version": "3.1.0", "file_format_version": fmt,
           "file_lean_version": lean["version"], "file_lean_githash": lean["githash"]}},
  "input": {{"path": p, "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw), "format_version": fmt}},
  "totals": {{"verified": len(of("verified")), "unsupported": len(of("unsupported")), "rejected": len(of("rejected")), "wall_ms": 0}},
  "unsupported_features": [{{"feature": r["detail"], "count": 1, "decls_capped": False, "decls": [r["name"]]}} for r in of("unsupported")],
  "rejected": [{{"name": r["name"], "reason": r["detail"]}} for r in of("rejected")], "decls": rows}}, sys.stdout)
sys.exit(1 if of("rejected") else 0)
'''


class Edit:
    """An altered copy of an export."""

    def __init__(self, path):
        self.lines = [json.loads(s) for s in Path(path).read_text(encoding="utf-8").splitlines()]
        self.top = {k: max(r.get(k, 0) for r in self.lines) for k in ("in", "ie")}
        self.x = oracle.Export(path)
        self.index = {self.x.name(i): i for i in self.x.names if i}

    def find(self, name):
        for r in self.lines:
            for k, d in r.items():
                if k in ("def", "thm", "opaque", "axiom") and d["name"] == self.index[name] or k == "inductive" and d["types"][0]["name"] == self.index[name]:
                    return r, k, d
        raise AssertionError(f"{name} is not declared")

    def _before(self, name, rec):
        """New records stand before the declaration that uses them."""
        self.lines.insert(self.lines.index(self.find(name)[0]), rec)

    def expr(self, use, **e):
        self.top["ie"] += 1
        self._before(use, {"ie": self.top["ie"], **e})
        return self.top["ie"]

    def const(self, use, name):
        return self.expr(use, const={"name": self.index[name], "us": []})

    def named(self, use, name):
        pre = 0
        for i, part in enumerate(name.split(".")):
            full = ".".join(name.split(".")[:i + 1])
            if full not in self.index:
                self.top["in"] += 1
                self._before(use, {"in": self.top["in"], "str": {"pre": pre, "str": part}})
                self.index[full] = self.top["in"]
            pre = self.index[full]
        return pre

    def axiom_for(self, name, axiom):
        """`name` is defined by a new axiom of its own type."""
        d = self.find(name)[2]
        assert axiom not in self.x.decls
        i = self.named(name, axiom)
        self._before(name, {"axiom": {"name": i, "levelParams": [], "type": d["type"], "isUnsafe": False}})
        d["value"] = self.const(name, axiom)
        return self

    def define(self, name, type_, value):
        i = self.named(T, name)
        self._before(T, {"def": {"all": [i], "hints": "abbrev", "levelParams": [], "name": i, "safety": "safe", "type": type_, "value": value}})

    def drop(self, name):
        self.lines.remove(self.find(name)[0])
        return self

    def save(self, path):
        path.write_text("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in self.lines), encoding="utf-8")
        return path


def fixtures(tree, tmp):
    """case -> (export, target, verdicts other than verified)"""
    lit, bad = Edit(PROBE / "Lit.ndjson"), Edit(PROBE / "LitSorry.ndjson")
    out, new = {}, lambda e: copy.deepcopy(e)

    def put(case, e, target=T, odd=None):
        out[case] = (e.save(tmp / f"{case}.ndjson"), target, odd or {})

    def body(e, type_=None, value=None):
        d = e.find(T)[2]
        d.update({k: v for k, v in (("type", type_), ("value", value)) if v is not None})
        return e

    put("string", new(lit))
    put("numeral", new(lit), "Nat.lt_add_one")
    put("literal-free", new(lit), "congrArg")
    put("ofList-sorry", new(bad))
    put("ofNat-axiom", new(lit).axiom_for("Char.ofNat", "Fx.assumed"))
    put("ofList-false-propext", new(lit).axiom_for("String.ofList", "propext"))
    e = new(bad); put("statement-only", body(e, value=e.const(T, "True.intro")))
    e = new(bad); put("proof-only", body(e, type_=e.const(T, "True")))
    e = new(bad); s = e.const(T, "String")
    e.define("Fx.b", s, e.expr(T, strVal="ab")); e.define("Fx.a", s, e.const(T, "Fx.b"))
    put("two-steps-below", body(e, e.const(T, "True"), e.const(T, "Fx.a")))
    e = new(bad); e.find("True")[2]["recs"][0]["rules"][0]["rhs"] = e.expr("True", strVal="ab")
    put("recursor-rule", body(e, e.const(T, "True"), e.const(T, "True.intro")))
    put("no-ofList", new(lit).drop("String.ofList"))
    put("no-ofNat", new(lit).drop("Char.ofNat"))
    e = new(lit); put("no-Nat", body(e, e.const(T, "True"), e.expr(T, natVal="7")).drop("Nat"))
    put("ofList-rejected", new(lit), odd={"String.ofList": ["rejected", "type mismatch"]})
    put("ofList-unsupported", new(lit), odd={"String.ofList": ["unsupported", "a feature outside the backend"]})
    for safety in ("unsafe", "partial"):
        e = new(lit); e.find("String.ofList")[2]["safety"] = safety; put(f"ofList-{safety}", e)

    def version(e, v):
        e.lines[0]["meta"]["lean"]["version"] = v
        return e
    put("version-4.36.0-string", version(new(lit), "4.36.0"))
    put("version-4.36.0-literal-free", version(new(lit), "4.36.0"), "congrArg")
    put("version-4.36.0-ofList-sorry", version(new(bad), "4.36.0"))
    for v in ("4.32.0", "4.32.0-rc2", "v4.37.1", "4.37.10"):
        put(f"version-{v}", version(new(lit), v))
    out["simple_add-4.32.0-rc1"] = (tree / "sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson", "simple_add", {})
    return out


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def code_under_test(tree):
    sys.path.insert(0, str(tree / "src"))
    from rlt_rv.backends import lean_export, oxilean
    from rlt_rv.correspondence import lean4export, result
    assert Path(oxilean.__file__).is_relative_to(tree), "another rlt_rv is in the way"
    return lean_export, oxilean, lean4export, result


def digests(tree, L):
    out = {}
    files = subprocess.run(["git", "-C", str(tree), "ls-files", "*.ndjson"], capture_output=True, text=True, check=True).stdout.split("\n")
    for f in sorted(filter(None, files)):
        x = L.read(tree / f)
        rows = "".join(f"{n} {x.statement_closure_sha256(n)[0]}\n" for n in sorted(x.declarations))
        out[f] = {"export_sha256": x.sha256, "declarations": len(x.declarations), "statement_digests_sha256": hashlib.sha256(rows.encode()).hexdigest()}
    return out


def main(argv):
    if argv[0] == "--digests":
        tree = Path(argv[1]).resolve()
        print(json.dumps(digests(tree, code_under_test(tree)[0]), indent=1))
        return 0
    tree, out = Path(argv[0]).resolve(), Path(argv[1])
    L, ox, R, result = code_under_test(tree)
    head = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(tree), "status", "--porcelain", "--", "src"], capture_output=True, text=True, check=True).stdout
    doc = {"format": "rv-dev-018/results/1", "code_under_test": {"commit": head, "src_unchanged": not dirty, "engine_version": ox.OxileanEngine.version},
           "expected_sha256": sha(HERE / "expected.json"), "controls": {}}
    want_all = EXPECTED["runs"]
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        exe, prov, odd_file = tmp / "oxilean-verify", tmp / "provenance.json", tmp / "odd.json"
        exe.write_text(STAND_IN.format(python=sys.executable, here=str(HERE), version=str(tree / "tests/data/oxilean/version.txt"), odd=str(odd_file), l4e=L4E))
        exe.chmod(0o755)
        prov.write_text(json.dumps({"executable_sha256": sha(exe), "version": "0.1.7", "lean4export_commit": L4E, "source_commit": SOURCE["commit"],
                                    "source_repository": SOURCE["repository"], "cargo_lock_sha256": SOURCE["cargo_lock_sha256"], "rust_toolchain": "1.97.0"}))
        backend = {"executable": str(exe), "sha256": sha(exe), "version": "0.1.7", "lean4export_commit": L4E, "provenance": str(prov), "source": SOURCE}
        (tmp / "x").mkdir()
        cases = fixtures(tree, tmp / "x")
        exports = {c: oracle.Export(p) for c, (p, _, _) in cases.items()}
        reports, closures = {}, {}
        for control, runs in want_all.items():
            rows = []
            for want in runs:
                path, target, odd = cases[want["case"]]
                odd_file.write_text(json.dumps(odd))
                export = L.read(path)
                rep = ox.verify({"format": ox.REQUEST_FORMAT, "backend": backend, "export": {"path": str(path), "sha256": sha(path)},
                                 "targets": [{"name": target, "statement_closure_sha256": export.statement_closure_sha256(target)[0]}],
                                 "permitted_axioms": STANDARD})
                t = rep["targets"].get(target, {})
                deps = t.get("dependency_closure", {}).get("dependencies") or {}
                seen = {"case": want["case"], "assessment": rep["assessment"], "dependencies": deps.get("status"), "missing": deps.get("missing"),
                        "dependency_closure": t.get("dependency_closure", {}).get("status"), "axiom_policy": t.get("axiom_policy", {}).get("status"),
                        "axioms": t.get("axiom_policy", {}).get("axioms")}
                o = oracle.dependencies(exports[want["case"]], target)
                reports[want["case"]] = rep
                x = R.read_export(path)
                strict = next(n for n in x.constants if oracle.dotted(n) == target)
                closures[want["case"]] = (o["closure"], export.closure({target})[0], {oracle.dotted(n) for n in R.closure(x, strict)[0]})
                rows.append({"as_registered": seen == want, "assessment_as_registered": seen["assessment"] == want["assessment"],
                             "unregistered_pass": None if not seen["assessment"] == "VERIFIED_PASS" != want["assessment"] else
                             "only the Lean version is unassessed" if (o["status"], o["axioms"]) == ("NOT_ASSESSED", []) else "hidden defect",
                             "oracle_agrees": [o["status"], o["missing"], o["axioms"]] == [want["dependencies"], want["missing"], want["axioms"]],
                             "observed": seen, **({"requirements": rep["requirements"]} if rep["assessment"] == "INVALID" else {})})
            doc["controls"][control] = {"as_registered": all(r["as_registered"] for r in rows), "runs": rows}

        differ = sorted(c for c, (o, a, b) in closures.items() if not o == a == b)
        doc["controls"]["LC18"] = {"as_registered": not differ, "cases_that_differ_from_the_oracle": differ,
                                   "readers_agree_with_each_other": all(a == b for _, a, b in closures.values())}
        accepted = json.loads((HERE / "statement-digests.json").read_text())
        now = digests(tree, L)
        doc["controls"]["LC19"] = {"as_registered": all(now.get(f) == v for f, v in accepted["exports"].items()), "exports": len(accepted["exports"])}
        status = getattr(ox, "dependency_status", None)
        doc["controls"]["LC20"] = doc["controls"]["LC21"] = {"as_registered": False, "observed": "dependency_status is absent"}
        if status:
            old, claim = copy.deepcopy(reports["string"]), copy.deepcopy(reports["string"])
            old["targets"][T]["dependency_closure"].pop("dependencies", None)
            claim["targets"][T]["dependency_closure"]["dependencies"] = {"status": "COMPLETE", "missing": []}
            a, b = status(old, T)["status"], status(claim, T, export=cases["no-ofList"][0])["status"]
            doc["controls"]["LC20"] = {"as_registered": a == "NOT_ASSESSED", "observed": a}
            doc["controls"]["LC21"] = {"as_registered": b == "INCOMPLETE", "observed": b}
        doc["controls"]["LC22"] = {"as_registered": int(ox.OxileanEngine.version) > 2, "observed": ox.OxileanEngine.version, "note": "the accepted suites are run separately"}

        doc["oracle_mutants"] = {}
        for m in json.loads((HERE.parent / "controls.json").read_text())["mutants"]:
            if m["id"] in EXPECTED["oracle_mutants"]:
                wrong = [c for c in m["detected_by"] if any(
                    [o["status"], o["missing"], o["axioms"]] != [w["dependencies"], w["missing"], w["axioms"]]
                    for w in want_all[c] for o in [oracle.dependencies(exports[w["case"]], cases[w["case"]][1], m["id"])])]
                doc["oracle_mutants"][m["id"]] = {"registered": m["detected_by"], "noticed": wrong}
        c = result.correspond(cases["string"][0], cases["ofList-sorry"][0], profile="kernel", targets=[T])
        doc["observations"] = {"correspondence of the theorem, genuine against ofList-sorry": {"status": c["status"], "levels": c["declarations"][0]["levels"]}}
    rows = [r for c in doc["controls"].values() for r in c.get("runs", ())]
    count = lambda k: f"{sum(r[k] for r in rows)} of {len(rows)}"
    doc["summary"] = {"controls_as_registered": f"{sum(c['as_registered'] for c in doc['controls'].values())} of {len(doc['controls'])}",
                      "assessments_as_registered": count("assessment_as_registered"), "passes_that_hide_a_defect": sum(r["unregistered_pass"] == "hidden defect" for r in rows),
                      "passes_under_an_unassessed_version": sum(str(r["unregistered_pass"]).startswith("only") for r in rows),
                      "oracle_agrees_with_expected": count("oracle_agrees"),
                      "oracle_mutants_noticed": f"{sum(m['registered'] == m['noticed'] for m in doc['oracle_mutants'].values())} of {len(doc['oracle_mutants'])}"}
    out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    print(json.dumps(doc["summary"], indent=1))
    return 0 if all(c["as_registered"] for c in doc["controls"].values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
