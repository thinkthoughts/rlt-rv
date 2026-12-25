"""Read-only baseline for the G3 and G7 registrations and for interactions I1 and I2. Changes no code.

    probe.py CHECKOUT LITSORRY_NDJSON     needs RLT_SDK_OXILEAN_VERIFY, its build record and RLT_SDK_NANODA_PINNED
LITSORRY_NDJSON: docs/evidence/rv-dev-018/probe/LitSorry.ndjson of branch rv-dev-018-literal-closure."""
import copy, hashlib, io, os, sys, tempfile, contextlib, shutil
from pathlib import Path
from unittest import mock
W, LIT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HELP = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(W / "src"), str(W / "sdk/src"), str(HELP)]
sys.dont_write_bytecode = True
from rlt_rv.backends import lean_export
from rlt_sdk import cli, lean_backends as LB
from rlt_sdk.workspace import Workspace, examples
import rlt_sdk.workspace as WS
D = W / "sdk/src/rlt_sdk/demos/data/lean"
GOOD, BAD = D / "simple_add.solution.ndjson", D / "simple_add.invalid-term.ndjson"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
NANO = os.environ["RLT_SDK_NANODA_PINNED"]
os.environ["RLT_SDK_NANODA_PERDECL"] = NANO

def quiet(*a):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as e:
        try: return cli.main(list(map(str, a)))
        except SystemExit as x: return x.code

def workspace(d, export, spec, expect):
    d.mkdir(); (d / "m/inputs").mkdir(parents=True); shutil.copy(export, d / "m/inputs/e.ndjson")
    reg = {**examples.registration("arithmetic"), "id": "P", "artifacts": [{"id": "E", "path": "inputs/e.ndjson", "sha256": sha(export),
           "bytes": export.stat().st_size, "required": True, "role": "lean-export"}],
           "obligations": [{"id": "OB", "workflow": "RLT-OP-003", "role": "claim", "required": True, "question": "accepted?",
                            "spec": {**spec, "export": "E"}, "expect": expect}]}
    w = Workspace.register(reg, d / "ws", operator="probe"); w.acquire(d / "m"); return w

def outcome(w):
    c = w.compute(); return c["obligations"][0]["test_obligation"]["status"], c["overall"]["status"], c["overall"]["exit"]

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    dig = LB.statement_digest(GOOD, "simple_add")
    spec = {"action": "verify", "targets": ["simple_add"], "statement_digests": {"simple_add": dig}, "permitted_axioms": []}
    ox, real = LB.OxiLean(), LB.OxiLean.verify
    good = ox.verify(GOOD, ["simple_add"], statement_digests={"simple_add": dig}, permitted_axioms=[])
    w = workspace(t / "g7", BAD, spec, {"native": "VERIFIED_PASS", "fields": {}})
    with mock.patch.object(LB.OxiLean, "verify", lambda *a, **k: LB.LeanBackendResult(copy.deepcopy(good.report))):
        w.execute(allow_exec=True)
    print("G7 report of the valid proof recorded for the rejected one:", *outcome(w))
    w.reconcile(); w.freeze(); w.report(); w.export(t / "p.zip") if hasattr(w, "export") else WS.export(w, t / "p.zip")
    r = WS.replay(t / "p.zip", t / "r", allow_exec=True, trust_subjects=[], only=None, artifacts=None, expect_manifest=None, operator="probe")
    print("G7 replay on the registered export:", r.get("status") or r.get("overall"), r.get("exit"))
    w = workspace(t / "ok", BAD, spec, {"native": "VERIFIED_PASS", "fields": {}}); w.execute(allow_exec=True)
    print("G7 honest run on the rejected proof:", *outcome(w))
    # G3: a real, pinned harness without its build record, as in an installation that has none
    (t / "bare").mkdir(); bare = shutil.copy(NANO, t / "bare/rlt-oxi-nanoda-perdecl")
    f = {f"{c}:{e}:simple_add": "PASS" for c in ("outcome", "closure") for e in ("oxilean", "nanoda")}
    with mock.patch.dict(os.environ, RLT_SDK_NANODA_PERDECL=str(bare)):
        w = workspace(t / "g3", GOOD, {"action": "compare", "engines": ["oxilean", "nanoda"], "targets": ["simple_add"]}, {"native": "COMPARED", "fields": f})
        w.execute(allow_exec=True); print("G3 claim resting on an unidentified Nanoda:", *outcome(w))
    # interactions with the dependency rule of RV-DEV-018 / RLT-SDK-018
    print("I1 lean compare --verdict-exit, sorryAx behind a literal:", quiet("lean", "compare", LIT, "--verdict-exit"),
          "| sorryAx declared:", "sorryAx" in lean_export.read(str(LIT)).declarations)
    print("I1 lean compare --verdict-exit, simple_add with literals:", quiet("lean", "compare", GOOD, "--verdict-exit"))
    try:
        from rlt_rv import crosskernel as CK
    except ImportError:
        print("I2 no crosskernel package in this checkout")
    else:
        for engines in (["oxilean"], ["oxilean", "nanoda"]):
            exe = {"oxilean": ox.executable, "nanoda": NANO}
            req = {"format": CK.core.REQUEST_FORMAT, "id": "I2", "export": {"path": str(LIT), "sha256": sha(LIT)}, "targets": [{"name": "Fx.target"}], "scope": "kernel",
                   "permitted_axioms": [], "engines": {n: {"role": "required", "executable_sha256": sha(exe[n])} for n in engines}}
            x = CK.run(req, {n: exe[n] for n in engines}, t / f"ck{len(engines)}")
            print("I2 crosskernel scope kernel, Fx.target,", "+".join(engines) + ":", x["status"], x["exit"], x["targets"]["Fx.target"]["reasons"],
                  "axioms", x["targets"]["Fx.target"]["axioms"], x["dependencies"]["assessment"], [r["run"]["detail"][:160] for r in x["engines"] if r["run"]["status"] != "completed"])
