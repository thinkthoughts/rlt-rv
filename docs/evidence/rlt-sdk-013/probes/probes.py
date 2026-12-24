"""RLT-SDK-013 probes: what the accepted SDK and the frozen 006B3 candidate do today. An audit instrument; it changes nothing it reads.

    python -I probes.py --part sdk     --fixtures B3/tests/data/execution --out FILE     # in an environment with the accepted SDK (5b8a95e)
    python -I probes.py --part checker --fixtures B3/tests/data/execution --out FILE     # in an environment with the candidate ddc92bc

HANDLED: the property already holds. GAP: the registered target excludes what was observed. FACT: a property that the design must allow for.
Fixtures are synthetic, or public fixtures of O3 and 006B2. No proof is replayed. S11 alone runs a Lean program, and only with --lean.
"""
import argparse, contextlib, dataclasses, hashlib, importlib.metadata, inspect, io, json, os, shutil, subprocess, sys, tempfile, traceback
from pathlib import Path
from unittest import mock

HERE, PROBES, A = Path(__file__).resolve().parent, [], None


def probe(pid, part, target):
    return lambda fn: PROBES.append((pid, part, target, fn)) or fn


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fx(name):
    return (Path(A.fixtures) / name).read_bytes()


# ------------------------------------------------------------------------------------------------ SDK
def inv(ids, oid="OB-INV", **kw):
    return {"id": oid, "workflow": "RLT-OP-005", "role": "claim", "required": True, "question": "Are the files present?",
            "spec": {"artifacts": ids}, "expect": {"native": "INVENTORY_COMPLETE"}, **kw}


def same(left, right, target, oid, native="CORRESPONDS", **kw):
    return {"id": oid, "workflow": "RLT-OP-003", "role": "claim", "required": True, "question": "Same theorem?",
            "spec": {"action": "correspond", "left": left, "right": right, "profile": "strict", "targets": [target]}, "expect": {"native": native}, **kw}


def registration(files, obligations, fmt=2):
    from rlt_sdk.workspace import example, semantic
    with tempfile.TemporaryDirectory() as t:
        example("evidence", Path(t) / "ex")
        reg = json.loads((Path(t) / "ex/registration.json").read_text())
    for k in ("review", "limitations"):
        reg.pop(k, None)
    reg.update(id="WS-013", title="probe", question="probe", obligations=obligations, physical_records=[],
               artifacts=[dict(id=i, role=r, path=p, sha256=sha(b), bytes=len(b), required=True) for i, (r, p, b) in files.items()])
    if fmt == 2:
        kinds = {o["workflow"] + ("-" + o["spec"]["action"] if "action" in o["spec"] else "") for o in obligations}
        reg["format"], reg["policies"] = "rlt-ws/registration/2", []
        for k in sorted(kinds):
            name = "rlt-sdk.stable." + k.removeprefix("RLT-").lower()
            reg["policies"].append({"id": name, "version": "1.0.0", "sha256": semantic.BUILTIN[name + "@1.0.0"]})
    return reg


def workspace(tmp, files, obligations, fmt=2):
    from rlt_sdk.workspace import Workspace
    for r, p, b in files.values():
        (tmp / "m" / p).parent.mkdir(parents=True, exist_ok=True)
        (tmp / "m" / p).write_bytes(b)
    (tmp / "reg.json").write_text(json.dumps(registration(files, obligations, fmt)))
    ws = Workspace.register(tmp / "reg.json", tmp / "w")
    ws.acquire(tmp / "m")
    ws.execute(allow_exec=True)
    return ws


def cli(*args):
    from rlt_sdk.cli import main
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
        try:
            code = main([str(a) for a in args])
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue()


def refused(fn):
    from rlt_sdk.workspace import WorkspaceError
    try:
        fn()
    except WorkspaceError as exc:
        return exc.code
    return None


def c16():
    return {"THM": ("lean-export", "inputs/VelvetC16.ndjson", fx("o3/VelvetC16.ndjson")), "RUN": ("other", "inputs/run.log", fx("o3/D1_velvet_unused.log"))}


def exports(tmp, w="w"):
    return [cli("workspace", *a)[0] for a in (("freeze", tmp / w), ("report", tmp / w), ("verify", tmp / w), ("export", tmp / w, tmp / "p.zip"),
                                              ("inspect", tmp / "p.zip"), ("replay", tmp / "p.zip", "--out", tmp / "rep", "--allow-exec"))]


@probe("S01", "sdk", "A run that contradicts a theorem holds back a successful result")
def s01(tmp):
    """Velvet C16 under registration/2, the current format: theorem and contradicting log side by side, all the way through a replay."""
    workspace(tmp, c16(), [inv(["THM", "RUN"]), same("THM", "THM", "RLT.Case.unused_ne", "OB-THM")])
    code = cli("workspace", "reconcile", tmp / "w")[0]
    rest = exports(tmp)
    r = json.loads((tmp / "rep/replay.json").read_text())
    seen = {"reconcile": code, "freeze_report_verify_export_inspect_replay": rest, "replay": r["status"], "reviewer": r["reviewer"]["overall"]}
    return "GAP" if code == 0 and r["status"] == "REPRODUCED" else "HANDLED", seen


@probe("S02", "sdk", "A contradicted optional entry holds back a successful result")
def s02(tmp):
    """The accepted overall rule counts required obligations only. 006C's rule EA2 counts every entry."""
    files = {**c16(), "OTHER": ("lean-export", "inputs/Exec.ndjson", fx("o3/Exec.ndjson"))}
    ws = workspace(tmp, files, [inv(["THM"]), same("THM", "OTHER", "RLT.Case.unused_ne", "OB-OPT", required=False)])
    d = ws.reconcile()
    row = d["obligations"][1]["test_obligation"]["status"]
    return "GAP" if row == "CONTRADICTED" and d["overall"]["exit"] == 0 else "HANDLED", {"optional": row, "overall": d["overall"]["status"], "exit": d["overall"]["exit"]}


@probe("S03", "sdk", "An expectation cannot turn a negative result into success for a correspondence entry")
def s03(tmp):
    """Expecting the negative outcome in a control satisfies it. Right for controls; an entry added as a workflow would inherit it."""
    files = {**c16(), "OTHER": ("lean-export", "inputs/Exec.ndjson", fx("o3/Exec.ndjson"))}
    d = workspace(tmp, files, [same("THM", "OTHER", "RLT.Case.unused_ne", "OB-C", native="DIFFERS", role="control")]).reconcile()
    return "FACT", {"native": d["obligations"][0]["native"], "obligation": d["obligations"][0]["test_obligation"]["status"], "exit": d["overall"]["exit"]}


@probe("S04", "sdk", "This SDK refuses registrations that carry execution entries")
def s04(tmp):
    from rlt_sdk.workspace import model
    base = registration(c16(), [inv(["THM"])])
    extra = {"field `execution`": {**base, "execution": []}, "format registration/3": {**base, "format": "rlt-ws/registration/3"},
             "registration/3 with entries": {**base, "format": "rlt-ws/registration/3", "execution": []},
             "workflow RLT-OP-006": {**base, "obligations": [{**base["obligations"][0], "workflow": "RLT-OP-006"}]}}
    got = {k: refused(lambda v=v: model.validate_registration(v)) for k, v in extra.items()}
    return "HANDLED" if all(got.values()) and model.validate_registration(base) else "GAP", got


@probe("S05", "sdk", "A checker report placed in a workspace is never read as success")
def s05(tmp):
    """A report file that says CONTRADICTED, registered as an ordinary artifact."""
    doc = json.dumps({"format": "rlt-rv/execution-report/1", "outcome": "VERDICT", "result": {"result": "CONTRADICTED"}}).encode()
    d = workspace(tmp, {"REP": ("saved-result", "inputs/report.json", doc)}, [inv(["REP"])]).reconcile()
    return "GAP" if d["overall"]["exit"] == 0 else "HANDLED", {"overall": d["overall"]["status"], "exit": d["overall"]["exit"], "mentions_contradiction": "CONTRADICTED" in json.dumps(d["obligations"])}


@probe("S06", "sdk", "Reconciliation is a pure recomputation, so it leaves no room for a process start")
def s06(tmp):
    """How often one life of a workspace recomputes the reconciliation, including in commands that promise to execute nothing."""
    from rlt_sdk.workspace import Workspace
    workspace(tmp, c16(), [inv(["THM", "RUN"])])
    count, real = {}, Workspace.compute

    def counted(self):
        count[now[0]] = count.get(now[0], 0) + 1
        return real(self)
    now = [""]
    with mock.patch.object(Workspace, "compute", counted):
        for name, a in (("reconcile", (tmp / "w",)), ("freeze", (tmp / "w",)), ("report", (tmp / "w",)), ("verify", (tmp / "w",)), ("export", (tmp / "w", tmp / "p.zip")), ("inspect", (tmp / "p.zip",))):
            now[0] = name
            cli("workspace", name, *a)
    return "FACT", {"recomputations": count, "consequence": "the caller belongs in `execute`; reconcile reads the recorded outcome back"}


@probe("S07", "sdk", "Each command that shows a result reports a contradiction in its exit status")
def s07(tmp):
    """A required obligation is contradicted. Which commands still exit 0?"""
    files = {**c16(), "OTHER": ("lean-export", "inputs/Exec.ndjson", fx("o3/Exec.ndjson"))}
    workspace(tmp, files, [same("THM", "OTHER", "RLT.Case.unused_ne", "OB-X")])
    codes = dict(zip(("reconcile", "freeze", "report", "verify", "export", "inspect", "replay"), [cli("workspace", "reconcile", tmp / "w")[0], *exports(tmp)]))
    r = json.loads((tmp / "rep/replay.json").read_text())
    text = cli("workspace", "verify", tmp / "w")[1]
    return "FACT", {"exit": codes, "replay_status": r["status"], "verify_names_the_contradiction": "CONTRADICTED" in text}


@probe("S08", "sdk", "The SDK can run a registered program on a registered input and keep its output")
def s08(tmp):
    from rlt_rv.compare import sandbox
    from rlt_sdk.workspace import model, ops
    hidden = Path(tempfile.mkdtemp(dir=Path.home())) / "tool"
    hidden.write_text("#!/bin/sh\necho found\n")
    hidden.chmod(0o755)
    (tmp / "work").mkdir()
    try:
        r = sandbox.run_isolated(tmp / "work", ["/bin/sh", "-c", f"{hidden}"], timeout=20, memory_mb=512, max_output=4096)
        inside = "found" if b"found" in r.stdout else f"not reachable (exit {r.returncode})"
    except OSError as exc:
        inside = f"sandbox unavailable: {exc}"
    finally:
        shutil.rmtree(hidden.parent)
    return "GAP", {"workflows": sorted(model.DEFINITE), "workflow_that_keeps_a_program_value": None, "consents": sorted({c for p in ops.PROCEDURES.values() for c in p[2]}),
                   "toolchain_in_home_folder_seen_from_sandbox": inside, "hidden": list(sandbox.HIDDEN)}


@probe("S09", "sdk", "The word TIMEOUT has one meaning per place")
def s09(tmp):
    from rlt_rv.outcomes import load_spec
    from rlt_sdk.workspace import ops
    spec = load_spec()
    try:
        spec.check_outcome("TIMEOUT")
        kernel = True
    except Exception:
        kernel = False
    claim = Path(A.fixtures).parents[2] / "src/rlt_rv/data/execution-claim-2.schema.json"
    run = "TIMEOUT" in json.loads(claim.read_text())["$defs"]["case"]["properties"]["run"]["properties"]["status"]["enum"]
    caller = '"TIMEOUT"' in (claim.parents[1] / "execution/caller.py").read_text()
    row = ops.interpret({"workflow": "RLT-OP-003", "spec": {"action": "verify", "targets": ["T"]}}, None, {}, "TIMEOUT").normalized["declarations"]["T"]
    return "FACT", {"SDK execution status": ops.TIMEOUT == "TIMEOUT", "kernel outcome": kernel, "recorded program run": run, "006B3 caller code": caller,
                    "SDK turns its own TIMEOUT into a kernel outcome": row["closure"]["outcome"] == "TIMEOUT"}


@probe("S10", "sdk", "The installed label tells apart an RLT-RV with and without the checker")
def s10(tmp):
    """The same question is answered in the checker part (B01); compare the two answers."""
    with contextlib.suppress(ImportError):
        import rlt_rv.execution  # noqa: F401
        raise RuntimeError("run this part with the accepted code")
    return "FACT", {"rlt-rv": importlib.metadata.version("rlt-rv"), "has_checker": False, "rlt-sdk": importlib.metadata.version("rlt-sdk"),
                    "sdk_requires": importlib.metadata.requires("rlt-sdk")}


COUNT = """def count : Nat → Option Nat
  | 0 => some 0
  | n + 1 => (count n).map (· + 1)
def main (a : List String) : IO Unit := IO.println s!"returned {count (a.head!.toNat!)}"
"""


@probe("S11", "sdk", "The accepted sandbox can run a Lean program without a change")
def s11(tmp):
    """Needs --lean, a Lean executable outside the hidden folders. `lean --run` interprets the program; it is no native build."""
    from rlt_rv.compare import sandbox
    if not A.lean:
        return "SKIPPED", "--lean not given"
    (tmp / "Count.lean").write_text(COUNT)
    got = {}
    for mb in (512, 4096, 8192, 16384):
        r = sandbox.run_isolated(tmp, [A.lean, "--run", "Count.lean", "5"], timeout=60, memory_mb=mb, max_output=4096)
        got[f"{mb} MB address space"] = r.stdout.decode().strip() or f"exit {r.returncode}, no output"
    return "FACT", {"lean": "4.35.0", "runs": got}


# -------------------------------------------------------------------------------------------- checker
def claim(tmp, name="o3/VelvetC16", lean="o3/D1_velvet.lean", log="o3/D1_velvet_unused.log", theorem="RLT.Case.unused_ne", program="RLT.Case.unused",
          says=("excludes", "(some 0)"), value="(some 0)", export=None, doc=None, contract=None, inputs=()):
    """Write one execution-claim/2 record; returns (path, digest)."""
    tmp.mkdir(parents=True, exist_ok=True)

    def put(n, b):
        (tmp / n).write_bytes(b)
        return {"path": n, "sha256": sha(b)}
    src = put("program.lean", fx(lean))
    prog = {"declaration": program, "source_sha256": src["sha256"]}
    raw = fx(log) if isinstance(log, str) else log
    n = next(i for i, x in enumerate(raw.decode().split("\n"), 1) if x.startswith("returned "))
    rec = {"format": "rlt-rv/execution-claim/2", "id": "PROBE", "program": {"declaration": program, "source": src},
           "proof": {"basis": "export_replay", "theorem": theorem, "program": prog, "export": put("e.ndjson", export or fx(name + ".ndjson")), "document": put("d.json", doc or fx(name + ".comparison.json"))},
           "contract": contract or {"mode": "partial"}, "reading": {"text": f"{theorem} {says[0]} {says[1]}", "by": "probe"},
           "cases": [{"id": "c1", "theorem_says": {"relation": says[0], "value": says[1]}, "inputs": list(inputs),
                      "run": {"program": prog, "status": "RETURNED", "log": put("run.log", raw), "printed": {"number": n, "prefix": "returned ", "value": value, "suffix": ""}}}]}
    data = json.dumps(rec).encode()
    (tmp / "record.json").write_bytes(data)
    return tmp / "record.json", sha(data)


def brief(o):
    return {"kind": o.kind, "verdict": o.verdict, "code": o.code}


@probe("B01", "checker", "The installed label tells apart an RLT-RV with and without the checker")
def b01(tmp):
    from rlt_rv.execution import caller
    i = caller.identity()
    return "GAP" if importlib.metadata.version("rlt-rv") == "0.4.0+sdk004c" else "HANDLED", {"rlt-rv": importlib.metadata.version("rlt-rv"), "has_checker": True, "checker_version": i["version"], "checker_source_sha256": i["source_sha256"]}


@probe("B02", "checker", "The caller classifies Velvet C16 as CONTRADICTED")
def b02(tmp):
    from rlt_rv.execution import caller
    o = caller.classify(*claim(tmp))
    return "HANDLED" if o.verdict == "CONTRADICTED" else "GAP", brief(o)


def altered(tmp):
    """A copy of the installed package in which a contradiction is decided as agreement."""
    import rlt_rv
    shutil.copytree(Path(rlt_rv.__file__).parent, tmp / "alt/rlt_rv", ignore=shutil.ignore_patterns("__pycache__"))
    p = tmp / "alt/rlt_rv/execution/record.py"
    s = p.read_text()
    old = '("X4", {"relation": ("VIOLATED",)}, CONTRADICTED,'
    assert s.count(old) == 1
    p.write_text(s.replace(old, '("X4", {"relation": ("VIOLATED",)}, CONSISTENT,'))
    return tmp / "alt"


@probe("B03", "checker", "The default call notices that the installed checker was altered")
def b03(tmp):
    """Without `expected`, the caller compares the installed package with itself. With the registered identity, it refuses."""
    from rlt_rv.execution import caller
    good, (path, digest) = caller.identity(), claim(tmp / "r")
    code = ("import sys,json;sys.path.insert(0,sys.argv[1]);from rlt_rv.execution import caller;e=json.loads(sys.argv[4]);"
            "o=caller.classify(sys.argv[2],sys.argv[3],expected=e);print(json.dumps([o.kind,o.verdict,o.code]))")
    run = lambda e: json.loads(subprocess.run([sys.executable, "-I", "-c", code, str(altered(tmp) if not (tmp / "alt").exists() else tmp / "alt"), str(path), digest, json.dumps(e)], capture_output=True, text=True, check=True).stdout)
    default, pinned = run(None), run(good)
    return "GAP" if default[1] == "CONSISTENT" else "HANDLED", {"record": "Velvet C16, a contradiction", "altered checker, default call": default, "altered checker, registered identity": pinned}


@probe("B04", "checker", "The identity is the same for a checkout and an installation")
def b04(tmp):
    from rlt_rv.execution import caller
    here = caller.identity()
    with mock.patch.object(caller, "PACKAGE", Path(A.fixtures).parents[2] / "src/rlt_rv"):
        tree = caller.identity()
    root = tmp / "x/rlt_rv"
    shutil.copytree(caller.PACKAGE, root)
    (root / "execution_lane.py").write_text("# any new file of 006C\n")
    with mock.patch.object(caller, "PACKAGE", root):
        later = caller.identity()
    return "FACT", {"checkout_equals_installation": here == tree, "unchanged_by_a_new_file_elsewhere_in_rlt_rv": here == later,
                    "consequence": "006C and any later release give a new identity, so the pin belongs to the accepted SDK build"}


@probe("B05", "checker", "006B3 offers a public way to judge a stored outcome again without a process")
def b05(tmp):
    from rlt_rv.execution import caller
    public = sorted(n for n, v in vars(caller).items() if not n.startswith("_") and inspect.isfunction(v) and v.__module__ == caller.__name__)
    path, digest = claim(tmp)
    o = caller.classify(path, digest)
    stored = json.loads(json.dumps(dataclasses.asdict(o)))
    r = stored["report"]["result"]
    for x in (r, *r["cases"]):
        x["result"] = "CONSISTENT"
    r["cases"][0]["rule"], r["exit"], stored["verdict"] = "X7", 0, "CONSISTENT"
    r["result_sha256"] = caller.hashlib.sha256(caller.canonical({k: v for k, v in r.items() if k != "result_sha256"})).hexdigest()
    stored["report"]["report_sha256"] = caller.digest(stored["report"])
    ok = caller.digest(stored["report"]) == stored["report"]["report_sha256"]
    rebuilt = caller._rebuilt(r, json.loads(path.read_bytes()), digest)["result"]
    return "GAP", {"public_functions": public, "edited_outcome_passes_the_public_digest_check": ok, "edited_outcome_says": stored["verdict"], "private_rebuild_says": rebuilt}


@probe("B06", "checker", "Theorems of nontermination, and theorems about another input, give no support")
def b06(tmp):
    """Termination semantics as 006B2 corrected them, through the 006B3 caller."""
    from rlt_rv.execution import caller
    common = dict(name="b2/Shapes", lean="b2/Shapes.lean", program="B2.count", theorem="B2.count_all", says=("equals", "some 5"), value="some 5", log=b"returned some 5\n", inputs=[{"type": "Nat", "value": "5"}])
    rows = {"for every input": dict(contract={"mode": "total", "termination_theorem": "B2.count_all"}), "for this input": dict(contract={"mode": "total", "termination_theorem": "B2.count_five"}),
            "at 5, run at 7": dict(contract={"mode": "total", "termination_theorem": "B2.count_five"}, inputs=[{"type": "Nat", "value": "7"}]),
            "only names the program": dict(contract={"mode": "total", "termination_theorem": "B2.count_self"}), "no termination evidence": {},
            "never returns": dict(program="B2.stuck", theorem="B2.stuck_never", says=("equals", "none"), value="none", log=b"returned none\n", contract={"mode": "total", "termination_theorem": "B2.stuck_never"})}
    got = {k: caller.classify(*claim(tmp / str(i), **{**common, **v})).verdict for i, (k, v) in enumerate(rows.items())}
    want = ["CONSISTENT", "CONSISTENT", *["NOT_ESTABLISHED"] * 4]
    return "HANDLED" if list(got.values()) == want else "GAP", got


@probe("B07", "checker", "A supported termination theorem is recognised in every genuine export of it")
def b07(tmp):
    """Two unedited exports of one compiled Lean 4.35.0 file; only the names listed for export differ. The comparison document is adapted to each
    export and marked so: no second kernel ran on them. The statement check that decides here does not depend on that document."""
    from rlt_rv.backends import lean_export
    from rlt_rv.execution import caller
    out = {}
    for f in ("theorem-only", "ofnat-listed-first"):
        raw = (HERE / f"exports/{f}.ndjson").read_bytes()
        have, d = lean_export.read(HERE / f"exports/{f}.ndjson"), json.loads(fx("b2/Shapes.comparison.json"))
        d["export"]["sha256"], d["rows"] = have.sha256, [r for r in d["rows"] if r["record"] in have.declarations]
        for t in ("B2.count_five", "B2.count_all"):
            o = caller.classify(*claim(tmp / (f + t), lean="b2/Shapes.lean", program="B2.count", theorem="B2.count_five", says=("equals", "some 5"), value="some 5", log=b"returned some 5\n",
                                       inputs=[{"type": "Nat", "value": "5"}], contract={"mode": "total", "termination_theorem": t}, export=raw, doc=json.dumps(d).encode()))
            out[f"{f}, {t}"] = [o.verdict, o.report["result"]["cases"][0]["returns_open_because"]]
    return "GAP" if len({v[0] for v in out.values()}) > 1 else "HANDLED", out


@probe("B08", "checker", "Two calls on one record give the same outcome apart from the invocation")
def b08(tmp):
    from rlt_rv.execution import caller
    p = claim(tmp)
    a, b = (dataclasses.asdict(caller.classify(*p)) for _ in range(2))
    diff = sorted(k for k in a if a[k] != b[k])
    inner = sorted(k for k in a["report"] if a["report"][k] != b["report"][k])
    return "FACT", {"fields_that_differ": diff, "report_fields_that_differ": inner, "consequence": "these stay out of the stable fields that a replay compares"}


def main():
    global A
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=("sdk", "checker"), required=True)
    ap.add_argument("--fixtures", required=True)
    ap.add_argument("--lean", help="a Lean 4.35.0 executable outside /home, /root, /tmp, /var/tmp and /run/user (probe S11)")
    ap.add_argument("--out", required=True)
    A = ap.parse_args()
    A.fixtures = str(Path(A.fixtures).resolve())
    rows = []
    for pid, part, target, fn in PROBES:
        if part != A.part:
            continue
        with tempfile.TemporaryDirectory(prefix="p013-") as t:
            try:
                cls, seen = fn(Path(t))
            except Exception as exc:
                traceback.print_exc()
                cls, seen = "PROBE_ERROR", f"{type(exc).__name__}: {exc}"
        rows.append({"id": pid, "target": target, "class": cls, "observed": seen})
        print(pid, cls, json.dumps(seen)[:420])
    Path(A.out).write_text(json.dumps({"part": A.part, "rows": rows}, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    return any(r["class"] == "PROBE_ERROR" for r in rows)


if __name__ == "__main__":
    sys.exit(main())
