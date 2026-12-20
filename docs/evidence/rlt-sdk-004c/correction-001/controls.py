"""RLT-SDK-004C controls (correction 001 roster: the registered controls plus N01-N07), run against one target (the SDK-004B baseline or the SDK-004C candidate).

    PYTHON -I controls.py --target {baseline,candidate} --roster controls-roster.json --out RESULTS.json \
        [--rlt-root BUILT_RLT_AT_SDK_PIN] [--sdk-src DIR] [--only ID ...]

Run it with the target's own interpreter. Every fixture is synthetic and domain-neutral and lives in a fresh
temporary directory. Each control reduces its observations to one token and PASSES only when the token equals the
registered expectation for the target: on the baseline every new-contract control must observe UNSUPPORTED (the
format or module does not exist); legacy controls record their observation, which the acceptance check compares
between the two targets. `--sdk-src` (mutation runs only) imports rlt_sdk from another source tree.

Exit status: 0 every applicable control passed; 1 a control failed or errored or the roster and the harness disagree;
3 a prerequisite was unavailable; 2 usage.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

CTX: dict = {}
CONTROLS: dict = {}
NEW, LEGACY = "new", "legacy"


class Unavailable(Exception):
    pass


class Unsupported(Exception):
    """The target has no registration/2, no rlt_sdk.workspace.semantic or no reevaluate."""


def control(cid, group=NEW):
    def wrap(fn):
        assert cid not in CONTROLS, cid
        CONTROLS[cid] = (fn, group)
        return fn
    return wrap


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def semantic():
    try:
        from rlt_sdk.workspace import semantic as s
    except ImportError as exc:
        raise Unsupported(f"no rlt_sdk.workspace.semantic: {exc}") from None
    return s


def WE():
    from rlt_sdk.workspace import WorkspaceError
    return WorkspaceError


def sdk_cli() -> list[str]:
    """The target's `rlt-sdk` command line, from --sdk-src when given."""
    src = CTX.get("sdk_src")
    boot = "import sys; " + (f"sys.path.insert(0, {src!r}); " if src else "") + "from rlt_sdk.cli import main; sys.exit(main())"
    return [sys.executable, "-I", "-c", boot]


def code(fn):
    """The refusal code of fn(), or ACCEPTED."""
    try:
        fn()
    except WE() as exc:
        return exc.code
    return "ACCEPTED"


# =============================================================================== fixtures (C2)

def _fixture_policy(s, d: dict):
    return s.load_policy(canonical(d))


def run_fixture(f: dict):
    s = semantic()
    p = _fixture_policy(s, f["policy"])
    L = f["left"].encode("utf-8")
    R = L if f["right"] == "same" else f["right"].encode("utf-8")
    lsha = f.get("left_recorded_sha256") or sha(L)
    rsha = f.get("right_recorded_sha256") or sha(R)
    left, right = s.raw(L, lsha, "left"), s.raw(R, rsha, "right")
    rec = s.compare(p, left, right)
    again = s.compare(p, s.raw(L, lsha, "left"), s.raw(R, rsha, "right"))
    rev = s.compare(p, s.raw(R, rsha, "left"), s.raw(L, lsha, "right"))
    e, probs = f["expected"], []
    if rec["verdict"] != e["verdict"]:
        probs.append(f"verdict {rec['verdict']}")
    if canonical(rec) != canonical(again):
        probs.append("not deterministic")
    if rev["verdict"] != rec["verdict"]:
        probs.append(f"reverse order verdict {rev['verdict']}")
    sw = s.swap(rec)
    if [(x["pointer"], x["status"]) for x in sw["findings"]] != [(x["pointer"], x["status"]) for x in rev["findings"]] or \
            {k: [(v["pointer"], v["code"]) for v in sw["validation"][k]] for k in ("left", "right")} != \
            {k: [(v["pointer"], v["code"]) for v in rev["validation"][k]] for k in ("left", "right")}:
        probs.append("reverse order findings are not the mirrored findings")
    for k in ("raw_byte_identical", "canonical_identical"):
        if k in e and rec["identities"][k] != e[k]:
            probs.append(f"{k} {rec['identities'][k]}")
    have = {(x["pointer"], x["status"]) for x in rec["findings"]}
    probs += [f"finding {p_} {st} absent" for p_, st in e.get("findings", []) if (p_, st) not in have]
    hv = {(sd, x["pointer"], x["code"]) for sd in ("left", "right") for x in rec["validation"][sd]}
    probs += [f"validation {sd} {p_} {c} absent" for sd, p_, c in e.get("validation", []) if (sd, p_, c) not in hv]
    probs += [f"coverage {k} {rec['coverage'][k]}" for k, v in e.get("coverage", {}).items() if rec["coverage"][k] != v]
    for side, want in e.get("integrity", {}).items():  # correction 001: integrity and canonical reporting per side
        if rec["inputs"][side]["integrity"] != want:
            probs.append(f"{side} integrity {rec['inputs'][side]['integrity']}")
        other = "right" if side == "left" else "left"
        if rev["inputs"][other]["integrity"] != want:
            probs.append(f"reverse order: {other} integrity {rev['inputs'][other]['integrity']}")
    for side, want in e.get("canonical_reported", {}).items():
        if (rec["inputs"][side]["canonical_sha256"] is not None) != want:
            probs.append(f"{side} canonical digest {'missing' if want else 'reported'}")
    for side in e.get("reason_names", []):
        if f" {side} " not in f" {rec['reason']} ".replace(" and ", " "):
            probs.append(f"reason names no {side} side: {rec['reason']!r}")
    if f["id"] == "F20" and (L, R) != (f["left"].encode(), f["right"].encode()):
        probs.append("inputs modified")
    if f["id"] == "F20":  # derived inputs are not modified either
        dl, dr = json.loads(L), json.loads(R)
        keep = copy.deepcopy((dl, dr))
        s.compare(p, s.derived(dl, "l"), s.derived(dr, "r"))
        if (dl, dr) != keep:
            probs.append("derived inputs modified")
    return ("AS_REGISTERED" if not probs else "UNEXPECTED: " + "; ".join(probs)), {"verdict": rec["verdict"], "rule": rec["rule"],
                                                                                    "reason": rec["reason"], "identities": rec["identities"]}


def run_refusal(c: dict):
    s = semantic()
    base = {"format": "rlt-sdk/comparison-policy/1", "id": "fixture", "version": "1.0.0", "applies_to": {"document": "rlt-sdk/fixture/1"},
            "canonicalization": {"id": "rlt-sdk/json-canonical", "version": "1"}, "unknown_fields": "fail",
            "rules": [{"path": ["a"], "presence": "required", "type": {"kind": "int"}, "comparator": "exact"}]}
    ch = c["change"]
    if ch == "digest-mismatch":  # F16: edited without a new version, against the digest its reference names
        with tempfile.TemporaryDirectory() as td:
            data = canonical({**base, "id": "fixture-f16"})
            Path(td, "fixture-f16@1.0.0.json").write_bytes(data)
            ref = {"id": "fixture-f16", "version": "1.0.0", "sha256": sha(data)}
            edited = canonical({**base, "id": "fixture-f16", "rules": [{**base["rules"][0], "type": {"kind": "json"}}]})
            Path(td, "fixture-f16@1.0.0.json").write_bytes(edited)
            tok = code(lambda: s.Registry(td).resolve(ref))
        return tok, None
    data = json.dumps(base, indent=1).encode() if ch == "non-canonical" else canonical({**base, **ch})
    return code(lambda: s.load_policy(data)), None


# =============================================================================== workspaces

SLUG = {"RLT-OP-001": "op-001", "RLT-OP-002": "op-002", "RLT-OP-003-verify": "op-003-verify", "RLT-OP-003-compare": "op-003-compare",
        "RLT-OP-003-correspond": "op-003-correspond", "RLT-OP-004": "op-004", "RLT-OP-005": "op-005"}


def builtin_ref(kind: str) -> dict:
    s = semantic()
    i = f"rlt-sdk.stable.{SLUG[kind]}"
    return {"id": i, "version": "1.0.0", "sha256": s.BUILTIN[f"{i}@1.0.0"]}


def to_v2(reg: dict, refs=None) -> dict:
    from rlt_sdk.workspace import model
    kinds = sorted({model.kind(o) for o in reg["obligations"]})
    return {**reg, "format": "rlt-ws/registration/2", "policies": refs if refs is not None else [builtin_ref(k) for k in kinds]}


def register(reg, path, **kw):
    from rlt_sdk.workspace import Workspace
    try:
        return Workspace.register(reg, path, **kw)
    except WE() as exc:
        if exc.code == "SCHEMA" and reg.get("format") == "rlt-ws/registration/2" and "registration/2" not in str(exc) and _no_v2():
            raise Unsupported(f"registration/2 refused: {exc}") from None
        raise


def _no_v2() -> bool:
    try:
        from rlt_sdk.workspace import model
        return not hasattr(model, "REGISTRATION_2")
    except ImportError:
        return True


def need_v2():
    if _no_v2():
        raise Unsupported("this SDK has no registration/2")
    semantic()


def example(name: str, tmp: Path):
    from rlt_sdk.workspace import example as ex
    r = ex(name, tmp / f"ex-{name}")
    return json.loads(Path(r["registration"]).read_text()), r["materials"]


def operator_policy(tmp: Path, name: str, doc: dict) -> Path:
    d = tmp / name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{doc['id']}@{doc['version']}.json").write_bytes(canonical(doc))
    return d


def builtin_doc(kind="RLT-OP-005") -> dict:
    s = semantic()
    i = f"rlt-sdk.stable.{SLUG[kind]}@1.0.0"
    return json.loads((s.BUILTIN_DIR / f"{i}.json").read_bytes())


def inventory_reg(tmp: Path, ids=("A",), **kw) -> dict:
    """A domain-neutral RLT-OP-005 registration (one inventory obligation per artifact); materials below tmp/mat."""
    from rlt_rv.outcomes import load_spec
    from rlt_sdk import _pins
    spec = load_spec().identity()
    arts, obs = [], []
    for i in ids:
        data = f"{i.lower()}-bytes\n".encode()
        p = tmp / "mat" / f"inputs/data/{i}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        arts.append({"id": i, "role": "other", "path": f"inputs/data/{i}.txt", "sha256": sha(data), "bytes": len(data), "required": True})
        obs.append({"id": f"OB-{i}", "workflow": "RLT-OP-005", "role": kw.get("roles", {}).get(i, "claim"), "required": True,
                    "question": f"Is artifact {i} present with its registered bytes?", "spec": {"artifacts": [i]},
                    "expect": {"native": kw.get("expect", {}).get(i, "INVENTORY_COMPLETE")}})
    return {"format": "rlt-ws/registration/1", "id": "WS-CTRL", "title": "Synthetic inventory", "question": "Are the synthetic artifacts intact?",
            "parent": None, "pins": {"rlt_commit": _pins.RLT_COMMIT, "outcome_spec": {"version": spec["version"], "sha256": spec["sha256"]}},
            "budget": {"obligation_timeout_seconds": 60, "max_artifact_bytes": 1 << 20}, "artifacts": arts, "obligations": obs}


class Fault:
    """Injects an execution outcome for chosen obligations into ops._inventory (the RLT-OP-005 adapter)."""

    def __init__(self, status=None, only=None, native_doc=None, interrupt=False):
        from rlt_sdk.workspace import ops
        self.ops, self.status, self.only, self.native_doc, self.interrupt = ops, status, only, native_doc, interrupt

    def __enter__(self):
        ops, orig = self.ops, self.ops._inventory
        self.orig = orig

        def fake(ob, at, states):
            if self.only and ob["id"] not in self.only:
                return orig(ob, at, states)
            if self.interrupt:
                raise KeyboardInterrupt("injected interruption")
            if self.native_doc is not None:
                a = orig(ob, at, states)
                d = copy.deepcopy(a.native)
                self.native_doc(d["document"])
                return ops.Attempt(ops.COMPLETED, None, None, d)
            return ops.Attempt(self.status, f"injected {self.status} (control fault injection)")
        ops._inventory = fake
        return self

    def __exit__(self, *a):
        self.ops._inventory = self.orig


def execute(ws, **kw):
    try:
        return ws.execute(allow_exec=True, **kw)
    except KeyboardInterrupt:
        return None


def row(doc, i="OB-A"):
    return next(r for r in doc["obligations"] if r["id"] == i)


def ws_v2(tmp: Path, ids=("A",), **kw):
    need_v2()
    reg = to_v2(inventory_reg(tmp, ids, **kw))
    ws = register(reg, tmp / "ws")
    ws.acquire(tmp / "mat")
    return ws


# =============================================================================== authority (C1)

def _evidence_v2(tmp: Path, refs=None, edit=None):
    need_v2()
    reg, mat = example("evidence", tmp)
    reg = to_v2(reg, refs)
    if edit:
        edit(reg)
    return reg, mat


def acme(kind="RLT-OP-005", pid="acme.op-005", version="1.0.0", rules=None, applies=None) -> dict:
    d = builtin_doc(kind)
    d.update(id=pid, version=version)
    if rules is not None:
        d["rules"] = rules
    if applies is not None:
        d["applies_to"] = applies
    return d


def ref_of(doc) -> dict:
    return {"id": doc["id"], "version": doc["version"], "sha256": sha(canonical(doc))}


def authority(cid: str, tmp: Path):
    s = semantic()
    need_v2()
    if cid == "A01":
        reg, _ = _evidence_v2(tmp, [{"id": "nope", "version": "1.0.0", "sha256": "0" * 64}])
        return code(lambda: register(reg, tmp / "ws"))
    if cid == "A02":
        reg, _ = _evidence_v2(tmp, [{**builtin_ref("RLT-OP-005"), "sha256": "1" * 64}])
        return code(lambda: register(reg, tmp / "ws"))
    if cid in ("A03", "A04"):
        d = builtin_doc()
        if cid == "A03":
            d["description"] = d["description"] + " (edited)"
        r = operator_policy(tmp, "reg", d)
        reg, _ = _evidence_v2(tmp)
        return code(lambda: register(reg, tmp / "ws", policy_registry=r))
    if cid == "A05":
        reg, mat = _evidence_v2(tmp)
        ws = register(reg, tmp / "ws")
        inner = operator_policy(tmp / "ws", "zz-registry", acme())
        from rlt_sdk.workspace import Workspace
        return code(lambda: Workspace(tmp / "ws", policy_registry=inner).compute())
    if cid == "A06":
        from rlt_sdk.workspace import replay
        reg, mat = _evidence_v2(tmp)
        ws = register(reg, tmp / "ws")
        ws.acquire(mat)
        execute(ws)
        ws.reconcile()
        ws.freeze()
        inner = tmp / "ws" / "zz-registry"
        os.chmod(tmp / "ws", 0o755)
        operator_policy(tmp / "ws", "zz-registry", acme())
        return code(lambda: replay(tmp / "ws", tmp / "rev", allow_exec=True, policy_registry=inner))
    if cid in ("A07", "A07B"):
        from rlt_sdk.workspace import export, replay
        pol = acme()
        dev = operator_policy(tmp, "dev-registry", pol)
        reg, mat = _evidence_v2(tmp, [ref_of(pol)])
        data = canonical(pol)
        Path(mat, "inputs/policy").mkdir(parents=True, exist_ok=True)
        Path(mat, "inputs/policy/acme-op-005-policy.json").write_bytes(data)
        reg["artifacts"].append({"id": "POLICY-BYTES", "role": "other", "path": "inputs/policy/acme-op-005-policy.json", "sha256": sha(data),
                                 "bytes": len(data), "required": False})
        ws = register(reg, tmp / "ws", policy_registry=dev)
        ws.acquire(mat)
        execute(ws)
        ws.reconcile()
        man = ws.freeze()
        export(ws, tmp / "pkg.zip")
        rev = None if cid == "A07" else operator_policy(tmp, "reviewer-registry", pol)
        out = {}

        def go():
            out["doc"] = replay(tmp / "pkg.zip", tmp / "rev", allow_exec=True, expect_manifest=man, policy_registry=rev)
        tok = code(go)
        if tok == "ACCEPTED" and out["doc"]["status"] != "REPRODUCED":
            tok = f"replay {out['doc']['status']}"
        return tok
    if cid == "A08":
        r = operator_policy(tmp, "reg", acme())
        reg, _ = _evidence_v2(tmp, [builtin_ref("RLT-OP-005"), ref_of(acme())])
        return code(lambda: register(reg, tmp / "ws", policy_registry=r))
    if cid == "A09":
        reg, _ = _evidence_v2(tmp, [])
        return code(lambda: register(reg, tmp / "ws"))
    if cid == "A10":
        doc = acme(applies={"document": "rlt-sdk/fixture/1", "kind": "RLT-OP-005"})
        r = operator_policy(tmp, "reg", doc)
        reg, _ = _evidence_v2(tmp, [ref_of(doc)])
        return code(lambda: register(reg, tmp / "ws", policy_registry=r))
    if cid == "A11":
        from rlt_rv.outcomes import load_spec  # noqa: F401
        reg = to_v2(p023_registration(tmp, False))
        return code(lambda: register(reg, tmp / "ws"))
    if cid in ("A12", "A13"):
        base = builtin_doc()
        rules = [r for r in base["rules"] if r["path"] != [{"prefix": "saved_result:"}]]
        if cid == "A12":
            rules.append({"path": [{"prefix": "saved_result:"}], "comparator": "ignore", "reason": "control: ignored path"})
        doc = acme(rules=rules)
        r = operator_policy(tmp, "reg", doc)
        reg, _ = _evidence_v2(tmp, [ref_of(doc)])
        return code(lambda: register(reg, tmp / "ws", policy_registry=r))
    if cid == "A14":
        d = tmp / "reg"
        d.mkdir()
        (d / "acme.op-005@1.0.1.json").write_bytes(canonical(acme()))
        return code(lambda: s.Registry(d))
    if cid == "A15":
        d = operator_policy(tmp, "reg", acme())
        (d / "README.txt").write_text("not a policy\n")
        return code(lambda: s.Registry(d))
    if cid == "A16":
        d = tmp / "builtin"
        d.mkdir()
        for name in s.BUILTIN:
            (d / f"{name}.json").write_bytes((s.BUILTIN_DIR / f"{name}.json").read_bytes())
        p = d / "rlt-sdk.stable.op-005@1.0.0.json"
        p.write_bytes(p.read_bytes().replace(b"Stable reading", b"Stable  reading"))
        return code(lambda: s.Registry(builtin_dir=d))
    if cid == "A17":
        reg, _ = _evidence_v2(tmp)
        del reg["policies"]
        from rlt_sdk.workspace import validate_registration
        return code(lambda: validate_registration(reg))
    if cid == "A18":
        d = tmp / "reg"
        d.mkdir()
        src = operator_policy(tmp, "real", acme()) / "acme.op-005@1.0.0.json"
        (d / "acme.op-005@1.0.0.json").symlink_to(src)
        return code(lambda: s.Registry(d))
    raise KeyError(cid)


def p023_registration(tmp: Path, unparsed) -> dict:
    files = [("DATA", b"alpha\n")]
    sums = f"{sha(b'alpha' + bytes([10]))}  DATA.txt\n".encode()
    reg = inventory_reg(tmp, ())
    for i, data in files + [("SUMS", sums)]:
        p = tmp / "mat" / f"inputs/data/{i}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        reg["artifacts"].append({"id": i, "role": "checksum-list" if i == "SUMS" else "other", "path": f"inputs/data/{i}.txt",
                                 "sha256": sha(data), "bytes": len(data), "required": True})
    reg["obligations"] = [{"id": "OB-SUMS", "workflow": "RLT-OP-005", "role": "claim", "required": True,
                           "question": "Does the checksum list match the registered artifacts?", "spec": {"artifacts": ["DATA"], "checksums": "SUMS"},
                           "expect": {"native": "INVENTORY_COMPLETE", "fields": {"checksums": {"status": "MATCH", "verified": ["DATA.txt"], "mismatch": [],
                                                                                              "missing": [], "unparsed_lines": unparsed}}}}]
    return reg


# =============================================================================== current attempt (C3)

def current(cid: str, tmp: Path):
    from rlt_sdk.workspace import ops
    E = ops.ERROR

    def one(doc, i="OB-A"):
        r = row(doc, i)
        out = {"status": r["test_obligation"]["status"], "class": r["test_obligation"]["class"], "exit": doc["overall"]["exit"],
               "current": [r["current_attempt"]["run"], r["current_attempt"]["execution"]] if r["current_attempt"] else None,
               "last_definite": r["last_definite"]["run"] if r["last_definite"] else None}
        return out
    if cid in ("CA-01", "CA-02"):
        ws = ws_v2(tmp)
        execute(ws)
        ws.reconcile()
        with Fault(E if cid == "CA-01" else ops.TIMEOUT):
            execute(ws)
        return one(ws.reconcile())
    if cid == "CA-03":
        ws = ws_v2(tmp)
        execute(ws)
        ws.reconcile()
        with Fault(interrupt=True):
            execute(ws)
        return one(ws.reconcile())
    if cid == "CA-04":
        ws = ws_v2(tmp)
        execute(ws)
        with Fault(E):
            execute(ws)
        execute(ws)
        return one(ws.reconcile())
    if cid == "CA-05":
        ws = ws_v2(tmp)
        execute(ws)
        with Fault(interrupt=True):
            execute(ws)
        execute(ws)
        return one(ws.reconcile())
    if cid == "CA-06":
        ws = ws_v2(tmp, ("A", "B"))
        execute(ws)
        with Fault(E, only={"OB-B"}):
            execute(ws, only=["OB-B"])
        d = ws.reconcile()
        return {"rows": {i: [row(d, i)["test_obligation"]["status"], row(d, i)["test_obligation"]["class"]] for i in ("OB-A", "OB-B")}, "exit": d["overall"]["exit"]}
    if cid == "CA-07":
        ws = ws_v2(tmp, ("A", "B"))
        with Fault(E):
            execute(ws, only=["OB-A"])
        d = ws.reconcile()
        return {"rows": {i: [row(d, i)["test_obligation"]["status"], row(d, i)["test_obligation"]["class"]] for i in ("OB-A", "OB-B")}, "exit": d["overall"]["exit"]}
    if cid == "CA-08":
        ws = ws_v2(tmp, ("A", "B"), roles={"A": "control"}, expect={"A": "INVENTORY_INCOMPLETE"})
        execute(ws)
        with Fault(E, only={"OB-B"}):
            execute(ws, only=["OB-B"])
        d = ws.reconcile()
        return {"rows": {i: [row(d, i)["test_obligation"]["status"], row(d, i)["test_obligation"]["class"]] for i in ("OB-A", "OB-B")}, "exit": d["overall"]["exit"]}
    if cid == "CA-09":
        ws = ws_v2(tmp)
        execute(ws)

        def altered(doc):
            for a in doc["artifacts"].values():
                a["status"] = "MISMATCH"
        with Fault(native_doc=altered):
            execute(ws)
        d = ws.reconcile()
        r = one(d)
        return {k: r[k] for k in ("status", "class", "exit")}
    if cid == "CA-10":
        ws = ws_v2(tmp)
        with Fault(E):
            execute(ws)
        r = one(ws.reconcile())
        return {k: r[k] for k in ("status", "class", "exit", "last_definite")}
    if cid == "CA-11":
        ws = ws_v2(tmp, ("A", "B"))
        execute(ws)
        with Fault(interrupt=True, only={"OB-B"}):
            execute(ws, only=["OB-B"])
        d = ws.reconcile()
        return {"rows": {i: [row(d, i)["test_obligation"]["status"], row(d, i)["test_obligation"]["class"]] for i in ("OB-A", "OB-B")}, "exit": d["overall"]["exit"]}
    if cid == "CA-12":
        from rlt_sdk.workspace import export, replay
        ws = ws_v2(tmp)
        execute(ws)
        with Fault(E):
            execute(ws)
        d = ws.reconcile()
        man = ws.freeze()
        rep = ws.report()
        export(ws, tmp / "pkg.zip")
        rp = replay(tmp / "pkg.zip", tmp / "rev", allow_exec=True, expect_manifest=man)
        return {"reconcile_exit": d["overall"]["exit"], "report_exit": rep["overall"]["exit"], "replay_row": rp["rows"][0]["status"], "replay_exit": rp["exit"]}
    if cid == "CA-13":
        ws = ws_v2(tmp)
        execute(ws)
        ws.reconcile()
        orig = type(ws)._event

        def lost(self, name, operator, binds):
            if name == "execute":
                raise KeyboardInterrupt("injected: the run finished, its event was never written")
            return orig(self, name, operator, binds)
        type(ws)._event = lost
        try:
            execute(ws)
        finally:
            type(ws)._event = orig
        r = one(ws.reconcile())
        return {k: r[k] for k in ("status", "class", "exit", "current")}
    raise KeyError(cid)


def current_token(cid, tmp, want):
    need_v2()
    got = current(cid, tmp)
    sub = {k: got.get(k) for k in want}
    return ("AS_REGISTERED" if sub == want else "UNEXPECTED"), got


# =============================================================================== legacy (C4): observed on both targets

def legacy(cid: str, tmp: Path):
    from rlt_sdk.workspace import Workspace, ops
    if cid == "L-02":
        reg = inventory_reg(tmp)
        ws = Workspace.register(reg, tmp / "ws")
        ws.acquire(tmp / "mat")
        execute(ws)
        ws.reconcile()
        with Fault(ops.ERROR):
            execute(ws)
        d = ws.reconcile()
        return f"{d['format']} {row(d)['test_obligation']['status']} exit {d['overall']['exit']} reasons {len(row(d)['test_obligation']['reasons'])}"
    if cid == "L-03":
        from rlt_sdk.workspace.package import _fields
        a = _fields({"native": "X", "stable": {"flag": True}}, {"native": "X", "stable": {"flag": 1}})
        b = _fields({"native": "X", "stable": {}}, {"native": "X", "stable": {"note": "(absent)"}})
        c = _fields({"native": "X", "stable": {}}, {"native": "X", "stable": {"note": None}})
        return f"true~1 {a}; missing~(absent) {b}; missing~null {c}"
    if cid == "L-04":
        reg = p023_registration(tmp, False)
        ws = Workspace.register(reg, tmp / "ws")
        ws.acquire(tmp / "mat")
        execute(ws)
        d = ws.reconcile()
        return f"{d['format']} {row(d, 'OB-SUMS')['test_obligation']['status']}"
    if cid == "L-05":
        from rlt_sdk.workspace import model, render
        from rlt_sdk.workspace._io import digest
        return digest([model.BOUNDARIES, model.MEANING, model.HOST_DEPENDENT, render.LIMITATIONS])
    if cid == "L-06":
        from rlt_sdk.workspace import model
        return sha(canonical({p.name: sha(p.read_bytes()) for p in sorted(model._SCHEMAS.iterdir())}))
    if cid == "L-07":
        reg, mat = example("evidence", tmp)
        Path(tmp / "reg.json").write_text(json.dumps(reg))
        env = {k: v for k, v in os.environ.items() if not k.startswith("RLT_SDK_")}

        def cli(*a):
            cp = subprocess.run([*sdk_cli(), "--json", "workspace", *map(str, a)], capture_output=True, text=True, cwd="/", env=env, timeout=600)
            return cp.returncode, cp.stdout
        out = []
        for step in (("register", tmp / "reg.json", tmp / "ws"), ("acquire", tmp / "ws", "--from", mat), ("execute", tmp / "ws", "--allow-exec"),
                     ("reconcile", tmp / "ws")):
            c, o = cli(*step)
            keys = sorted(json.loads(o)) if o.strip().startswith("{") else []
            out.append(f"{step[0]}:{c}:{','.join(keys)}")
        return " ".join(out)
    raise KeyError(cid)


# =============================================================================== integration (C4)

def integration(cid: str, tmp: Path):
    need_v2()
    from rlt_sdk.workspace import Workspace, export, impact, inspect, reevaluate, replay
    from rlt_sdk.workspace._io import inventory
    if cid == "I-01":
        reg, mat = _evidence_v2(tmp)
        ws = register(reg, tmp / "ws")
        ws.acquire(mat)
        execute(ws)
        d = ws.reconcile()
        man = ws.freeze()
        v = ws.verify(expect_manifest=man)
        rep = ws.report()
        export(ws, tmp / "pkg.zip")
        i = inspect(tmp / "pkg.zip", expect_manifest=man)
        rp = replay(tmp / "pkg.zip", tmp / "rev", allow_exec=True, expect_manifest=man)
        im = impact(tmp / "ws", tmp / "rev" / "workspace")
        ok = (d["format"], d["overall"]["status"], d["overall"]["exit"], rep["format"], v["frozen"], [p["id"] for p in i["policies"]],
              rp["format"], rp["status"], rp["exit"], im["format"], len(im["outcomes"]["unchanged"]), len(im["outcomes"]["changed"])) == \
            ("rlt-ws/reconciliation/2", "OBLIGATIONS_SATISFIED", 0, "rlt-ws/report/2", True, ["rlt-sdk.stable.op-005"], "rlt-ws/replay/2", "REPRODUCED", 0,
             "rlt-ws/impact/2", 3, 0)
        return ("AS_DESCRIBED" if ok else "UNEXPECTED"), {"reconcile": d["overall"]["status"], "replay": rp["status"], "impact": {k: len(x) for k, x in im["outcomes"].items()}}
    if cid in ("I-02", "I-03"):
        if not CTX.get("rlt_root"):
            raise Unavailable("--rlt-root (built RLT kernel at the SDK pin) not given")
        os.environ["RLT_SDK_RLT_ROOT"] = CTX["rlt_root"]
        name = "arithmetic" if cid == "I-02" else "comparison"
        reg, mat = example(name, tmp)
        reg = to_v2(reg)
        ws = register(reg, tmp / "ws")
        ws.acquire(mat)
        trust = [a["sha256"] for o in reg["obligations"] if o["workflow"] == "RLT-OP-004" for a in reg["artifacts"] if a["id"] == o["spec"]["experiment"]]
        execute(ws, trust_subjects=trust)
        d = ws.reconcile()
        verdicts = sorted({r["comparison"]["verdict"] if r["comparison"] else None for r in d["obligations"]}, key=str)
        ok = d["overall"]["exit"] == 0 and verdicts == ["EQUIVALENT"]
        if cid == "I-03":
            ok = ok and d["obligations"][0]["stable"]["assessment_sha256"] == "7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63"
        return ("AS_DESCRIBED" if ok else "UNEXPECTED"), {"overall": d["overall"]["status"], "verdicts": verdicts}
    if cid == "I-04":
        saved = dict(os.environ)
        for k in list(os.environ):
            if k.startswith(("RLT_SDK_OXILEAN", "RLT_SDK_NANODA")):
                del os.environ[k]
        os.environ["PATH"] = ":".join(d for d in os.environ.get("PATH", "").split(":")
                                      if d and not (Path(d, "oxilean-verify").exists() or Path(d, "rlt-oxi-nanoda-perdecl").exists()))
        try:
            reg, mat = example("lean", tmp)
            reg = to_v2(reg)
            for o in reg["obligations"]:  # every obligation required, so an unavailable backend shows in the overall result
                o["required"] = True
            ws = register(reg, tmp / "ws")
            ws.acquire(mat)
            execute(ws)
            d = ws.reconcile()
        finally:
            os.environ.clear()
            os.environ.update(saved)
        backend = [r for r in d["obligations"] if r["workflow"] == "RLT-OP-003" and r["id"].startswith(("OX-", "EN-"))]
        ok = d["overall"]["exit"] == 3 and backend and all(r["current_attempt"]["execution"] == "UNAVAILABLE" and r["test_obligation"]["status"] == "UNRESOLVED"
                                                            for r in backend)
        return ("AS_DESCRIBED" if ok else "UNEXPECTED"), {"overall": d["overall"]["status"], "backend_rows": [(r["id"], r["current_attempt"]["execution"]) for r in backend]}
    if cid == "I-05":
        reg = p023_registration(tmp, False)
        ws = Workspace.register(reg, tmp / "ws")
        ws.acquire(tmp / "mat")
        execute(ws)
        d = ws.reconcile()
        before = {p: sha((tmp / "ws" / p).read_bytes()) for p in inventory(tmp / "ws")}
        rec = reevaluate(tmp / "ws", tmp / "reeval.json", policies=[builtin_ref("RLT-OP-005")])
        after = {p: sha((tmp / "ws" / p).read_bytes()) for p in inventory(tmp / "ws")}
        o = rec["obligations"][0]
        ok = (o["status"], o["class"], o["recorded_status"], rec["recorded"]["format"], before == after, bool(rec["legacy_limitations"])) == \
            ("NOT_EVALUATED", "INVALID_EXPECTATION", "SATISFIED", "rlt-ws/reconciliation/1", True, True) and d["format"] == "rlt-ws/reconciliation/1"
        return ("AS_DESCRIBED" if ok else "UNEXPECTED"), {"obligation": {k: o[k] for k in ("status", "class", "recorded_status")}, "unchanged": before == after}
    if cid == "I-06":
        reg, mat = _evidence_v2(tmp)
        ws = register(reg, tmp / "ws")
        ws.acquire(mat)
        execute(ws)
        ws.reconcile()
        rec_path, rec_sha = ws.reconciliation()[1:]
        old = (tmp / "ws" / rec_path).read_bytes()
        newer = builtin_doc()
        newer["version"] = "1.1.0"
        newer["rules"] = [r for r in newer["rules"] if r["path"] != [{"prefix": "saved_result:"}]] + \
            [{"path": [{"prefix": "saved_result:"}], "comparator": "ignore", "reason": "1.1.0: saved results reported, not judged"}]
        r = operator_policy(tmp, "reg", newer)
        rec = reevaluate(Workspace(tmp / "ws", policy_registry=r), tmp / "reeval.json", policies=[ref_of(newer)])
        same = (tmp / "ws" / rec_path).read_bytes() == old and sha(old) == rec_sha
        names = [(p["id"], p["version"]) for p in rec["policies"]]
        recorded_names = [(p["id"], p["version"]) for p in json.loads(old)["policies"]]
        ok = same and names == [("rlt-sdk.stable.op-005", "1.1.0")] and recorded_names == [("rlt-sdk.stable.op-005", "1.0.0")]
        return ("AS_DESCRIBED" if ok else "UNEXPECTED"), {"reevaluated_under": names, "recorded_under": recorded_names, "recorded_unchanged": same,
                                                          "statuses": {o["id"]: o["status"] for o in rec["obligations"]}}
    if cid == "I-07":
        reg, mat = _evidence_v2(tmp)
        (tmp / "reg.json").write_text(json.dumps(reg))
        r = operator_policy(tmp, "reg", acme())

        def cli(*a):
            cp = subprocess.run([*sdk_cli(), "--json", "workspace", *map(str, a)], capture_output=True, text=True, cwd="/", timeout=600)
            return cp.returncode
        ref = builtin_ref("RLT-OP-005")
        refarg = f"{ref['id']}@{ref['version']}={ref['sha256']}"
        codes = [cli("register", tmp / "reg.json", tmp / "ws", "--policy-registry", r), cli("acquire", tmp / "ws", "--from", mat),
                 cli("execute", tmp / "ws", "--allow-exec"), cli("reconcile", tmp / "ws", "--policy-registry", r),
                 cli("reevaluate", tmp / "ws", "--policy", refarg, "--out", tmp / "re.json"),
                 cli("reevaluate", tmp / "ws", "--policy", refarg, "--out", tmp / "re.json"),
                 cli("reevaluate", tmp / "ws", "--policy", refarg, "--out", tmp / "ws" / "inside.json"),
                 cli("reconcile", tmp / "ws", "--policy-registry", tmp / "ws")]
        ok = codes == [0, 0, 0, 0, 0, 2, 2, 2] and json.loads((tmp / "re.json").read_text())["format"] == "rlt-ws/reevaluation/1"
        return ("AS_DESCRIBED" if ok else "UNEXPECTED"), {"exits": codes}
    if cid == "I-08":
        reg, mat = example("evidence", tmp)
        w1 = Workspace.register(reg, tmp / "w1")
        w2 = register(to_v2(reg), tmp / "w2")
        for w in (w1, w2):
            w.acquire(mat)
            execute(w)
            w.reconcile()
        tok = code(lambda: impact(tmp / "w1", tmp / "w2"))
        return ("AS_DESCRIBED" if tok == "FORMAT_MIXED" else "UNEXPECTED"), tok
    if cid == "I-09":
        try:
            from rlt_studio.service import Service
            from rlt_studio.store import Store
        except ImportError as exc:
            raise Unavailable(f"rlt_studio: {exc}") from None
        reg, mat = _evidence_v2(tmp)
        svc = Service(Store(tmp / "studio"))
        svc.create({"name": "v2", "registration": json.dumps(reg)})
        w = Workspace(tmp / "studio" / "workspaces" / "v2")
        w.acquire(mat)
        execute(w)
        w.reconcile()
        shown = svc.workspace("v2")
        bad = dict(reg, policies=[{"id": "acme.op-005", "version": "1.0.0", "sha256": sha(canonical(acme()))}])
        refused = code(lambda: svc.create({"name": "v2-bad", "registration": json.dumps(bad)}))
        rec = shown.get("reconciliation") or {}
        ok = rec.get("format") == "rlt-ws/reconciliation/2" and rec.get("overall", {}).get("status") == "OBLIGATIONS_SATISFIED" and refused == "POLICY_UNREGISTERED"
        return ("AS_DESCRIBED" if ok else "UNEXPECTED"), {"shown": rec.get("format"), "overall": rec.get("overall", {}).get("status"), "refused": refused}
    raise KeyError(cid)


# =============================================================================== main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=("baseline", "candidate"), required=True)
    ap.add_argument("--roster", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rlt-root")
    ap.add_argument("--sdk-src")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    if a.sdk_src:
        sys.path.insert(0, a.sdk_src)
    CTX.update(rlt_root=a.rlt_root, sdk_src=a.sdk_src)
    roster = json.loads(Path(a.roster).read_text())
    entries: dict = {}
    for f in roster["fixtures"]:
        entries[f["id"]] = ("fixture", f, NEW)
    for c in roster["policy_refusals"]:
        entries[c["id"]] = ("refusal", c, NEW)
    for c in roster["authority"]:
        entries[c["id"]] = ("authority", c, NEW)
    for c in roster["current_attempt"]:
        entries[c["id"]] = ("current", c, NEW)
    for c in roster["integration"]:
        entries[c["id"]] = ("integration", c, NEW)
    for c in roster["legacy"]:
        entries[c["id"]] = ("legacy", c, LEGACY)
    implemented = set(entries) - {"L-01"}  # L-01 (baseline-made format-1 workspaces) is its own procedure stage
    import rlt_rv
    import rlt_sdk
    results, status = [], 0
    for cid in sorted(implemented):
        if a.only and cid not in a.only:
            continue
        kind, c, group = entries[cid]
        rec = {"id": cid, "group": kind, "description": c["description"]}
        with tempfile.TemporaryDirectory(prefix=f"rlt-004c-{cid}-") as td:
            tmp = Path(td)
            try:
                if kind == "fixture":
                    want = "AS_REGISTERED"
                    tok, obs = run_fixture(c)
                elif kind == "refusal":
                    want, (tok, obs) = c["expected"], run_refusal(c)
                elif kind == "authority":
                    want, tok, obs = c["expected"], authority(cid, tmp), None
                elif kind == "current":
                    want = "AS_REGISTERED"
                    tok, obs = current_token(cid, tmp, c["expected"])
                elif kind == "integration":
                    want = "AS_DESCRIBED"
                    tok, obs = integration(cid, tmp)
                else:
                    want, tok, obs = None, legacy(cid, tmp), None
            except Unsupported as exc:
                tok, obs = "UNSUPPORTED", str(exc)
            except Unavailable as exc:
                rec.update(result="UNAVAILABLE", observed=str(exc))
                results.append(rec)
                print(f"{cid:8} UNAVAILABLE  {exc}", flush=True)
                continue
            except Exception:
                rec.update(result="ERROR", observed=traceback.format_exc()[-3000:])
                results.append(rec)
                print(f"{cid:8} ERROR", flush=True)
                continue
        if group == LEGACY:
            rec.update(expected="BASELINE_EQUAL", token=tok, observed=obs, result="RECORDED")
        else:
            want = "UNSUPPORTED" if a.target == "baseline" else want
            rec.update(expected=want, token=tok, observed=obs, result="PASS" if tok == want else "FAIL")
        results.append(rec)
        print(f"{cid:8} {rec['result']:12} expected {rec['expected']}" + (f"  observed {tok}" if tok != rec["expected"] else ""), flush=True)
    summary = {k: sum(r["result"] == k for r in results) for k in ("PASS", "FAIL", "ERROR", "UNAVAILABLE", "RECORDED")}
    if summary["FAIL"] or summary["ERROR"]:
        status = 1
    elif summary["UNAVAILABLE"]:
        status = 3
    doc = {"format": "rlt-sdk-004c/control-results/1", "target": a.target, "roster_sha256": sha(Path(a.roster).read_bytes()),
           "environment": {"python": platform.python_version(), "executable": sys.executable, "rlt_rv": rlt_rv.__version__,
                           "rlt_sdk": rlt_sdk.__version__, "rlt_root": a.rlt_root, "sdk_src": a.sdk_src},
           "implemented": sorted(implemented), "only": a.only, "summary": summary, "exit": status, "controls": results}
    Path(a.out).write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n")
    print(f"controls ({a.target}): {summary}; exit {status}")
    return status


if __name__ == "__main__":
    sys.exit(main())
