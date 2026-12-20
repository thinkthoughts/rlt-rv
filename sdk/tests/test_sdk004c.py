"""RLT-SDK-004C: versioned semantic comparison under registered policies, and the current attempt of an obligation.

The full registered roster runs in docs/evidence/rlt-sdk-004c/controls.py; these tests keep the essentials in the
SDK's own suite. Everything is synthetic and runs without a kernel or a backend.
"""

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from rlt_sdk.workspace import (Workspace, WorkspaceError, example, export, impact, inspect, model, ops, reevaluate, replay, semantic,
                               validate_registration)
from rlt_sdk.workspace._io import canonical, inventory, sha256

REPO = Path(__file__).resolve().parents[2]
C14N = {"id": "rlt-sdk/json-canonical", "version": "1"}


def policy(*rules, **kw) -> semantic.Policy:
    return semantic.load_policy(canonical({"format": "rlt-sdk/comparison-policy/1", "id": "t", "version": "1.0.0", "applies_to": {"document": "t"},
                                           "canonicalization": C14N, "unknown_fields": "fail", "rules": list(rules), **kw}))


def rule(path, kind, presence="required", comparator="exact", **kw):
    return {"path": [path] if isinstance(path, str) else path, "presence": presence, "type": kind if isinstance(kind, dict) else {"kind": kind},
            "comparator": comparator, **kw}


def cmp(p, left: str, right: str):
    a, b = left.encode(), right.encode()
    return semantic.compare(p, semantic.raw(a, sha256(a)), semantic.raw(b, sha256(b)))


def ref(kind="RLT-OP-005"):
    i = {"RLT-OP-005": "op-005", "RLT-OP-001": "op-001", "RLT-OP-002": "op-002"}[kind]
    return {"id": f"rlt-sdk.stable.{i}", "version": "1.0.0", "sha256": semantic.BUILTIN[f"rlt-sdk.stable.{i}@1.0.0"]}


class Case(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory(prefix="rlt-004c-test-")
        self.tmp = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def inventory(self, ids=("A",), fmt=2, **kw):
        from rlt_rv.outcomes import load_spec
        from rlt_sdk import _pins
        spec = load_spec().identity()
        arts, obs = [], []
        for i in ids:
            data = f"{i}\n".encode()
            p = self.tmp / "mat" / f"inputs/data/{i}.txt"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            arts.append({"id": i, "role": "other", "path": f"inputs/data/{i}.txt", "sha256": sha256(data), "bytes": len(data), "required": True})
            obs.append({"id": f"OB-{i}", "workflow": "RLT-OP-005", "role": kw.get("roles", {}).get(i, "claim"), "required": True,
                        "question": f"Is {i} intact?", "spec": {"artifacts": [i]}, "expect": {"native": kw.get("expect", {}).get(i, "INVENTORY_COMPLETE")}})
        reg = {"format": "rlt-ws/registration/1", "id": "WS-T", "title": "t", "question": "q", "parent": None,
               "pins": {"rlt_commit": _pins.RLT_COMMIT, "outcome_spec": {"version": spec["version"], "sha256": spec["sha256"]}},
               "budget": {"obligation_timeout_seconds": 60, "max_artifact_bytes": 1 << 20}, "artifacts": arts, "obligations": obs}
        if fmt == 2:
            reg.update(format="rlt-ws/registration/2", policies=[ref()])
        ws = Workspace.register(reg, self.tmp / "ws")
        ws.acquire(self.tmp / "mat")
        return ws

    def fault(self, status=None, interrupt=False, only=None):
        orig = ops._inventory

        def fake(ob, at, states):
            if only and ob["id"] not in only:
                return orig(ob, at, states)
            if interrupt:
                raise KeyboardInterrupt
            return ops.Attempt(status, f"injected {status}")
        ops._inventory = fake
        self.addCleanup(setattr, ops, "_inventory", orig)
        return orig


class Comparison(Case):
    def test_types_are_distinct_at_every_depth(self):
        self.assertEqual(cmp(policy(rule("flag", "bool")), '{"flag":true}', '{"flag":1}')["verdict"], "INVALID")
        self.assertEqual(cmp(policy(rule("n", "int")), '{"n":0}', '{"n":false}')["verdict"], "INVALID")
        r = cmp(policy(rule("o", "object")), '{"o":{"k":[true]}}', '{"o":{"k":[1]}}')
        self.assertEqual((r["verdict"], [(f["pointer"], f["status"]) for f in r["findings"]]), ("DIFFERENT", [("/o/k/0", "TYPE_MISMATCH")]))

    def test_missing_null_and_the_text_absent_differ(self):
        p = policy(rule("x", {"kind": "union", "of": [{"kind": "string"}, {"kind": "null"}]}, "optional"))
        for left, right in (("{}", '{"x":"(absent)"}'), ("{}", '{"x":null}'), ('{"x":null}', '{"x":"(absent)"}')):
            self.assertEqual(cmp(p, left, right)["verdict"], "DIFFERENT", (left, right))

    def test_identity_never_rescues_a_nonconforming_document(self):
        for p, doc, verdict in ((policy(rule("n", "int")), '{"n":true}', "INVALID"), (policy(rule("n", "int")), "{}", "INCOMPLETE"),
                                (policy(rule("a", "int")), '{"a":1,"z":2}', "INCOMPLETE"), (policy(rule("a", "int")), '{"a":1,"a":1}', "NOT_COMPARABLE")):
            r = cmp(p, doc, doc)
            self.assertEqual(r["verdict"], verdict, doc)
        r = cmp(policy(rule("a", "int"), rule("b", "string")), '{"a":1,"b":"x"}', '{ "b" : "x", "a" : 1 }')
        self.assertEqual((r["verdict"], r["identities"]), ("EQUIVALENT", {"raw_byte_identical": False, "canonical_identical": True}))

    def test_sets_never_deduplicate_silently(self):
        diff = policy(rule("s", {"kind": "list", "items": {"kind": "int"}}, comparator="set", duplicates="different"))
        inv = policy(rule("s", {"kind": "list", "items": {"kind": "int"}}, comparator="set", duplicates="invalid"))
        self.assertEqual(cmp(diff, '{"s":[2,1]}', '{"s":[1,2]}')["verdict"], "EQUIVALENT")
        self.assertEqual(cmp(diff, '{"s":[1,1]}', '{"s":[1]}')["verdict"], "DIFFERENT")
        self.assertEqual(cmp(inv, '{"s":[1,1]}', '{"s":[1,1]}')["verdict"], "INVALID")

    def test_no_unicode_normalization_and_ignored_paths_are_counted(self):
        r = cmp(policy(rule("s", "string")), '{"s":"\u00e9"}', '{"s":"e\u0301"}')
        self.assertEqual((r["verdict"], r["identities"]["canonical_identical"]), ("DIFFERENT", False))
        r = cmp(policy(rule("a", "int"), {"path": ["h"], "comparator": "ignore", "reason": "host"}), '{"a":1}', '{"a":1,"h":"x"}')
        self.assertEqual((r["verdict"], r["coverage"]["ignored"], r["coverage"]["ignored_paths"]), ("EQUIVALENT", 1, ["/h"]))

    def test_null_roots_are_policy_invalid_not_integrity_failures(self):  # SDK-004C correction 001
        p = policy(rule("a", "int"))
        for left, right, raw_, canon in (("null", '{"a":1}', False, False), ("null", "null", True, True), ("null", " null\n", False, True)):
            r = cmp(p, left, right)
            self.assertEqual((r["verdict"], r["rule"], r["identities"]["raw_byte_identical"], r["identities"]["canonical_identical"]),
                             ("INVALID", "V2", raw_, canon), (left, right))
            self.assertEqual({r["inputs"][s]["integrity"] for s in ("left", "right")}, {"MATCH"})
            self.assertIn({"pointer": "", "code": "TYPE_INVALID", "rule": None}, r["validation"]["left"])
        r = semantic.compare(p, semantic.raw(b"null", "0" * 64), semantic.raw(b"null", sha256(b"null")))
        self.assertEqual((r["verdict"], r["rule"], r["inputs"]["left"]["integrity"], r["identities"]["canonical_identical"]),
                         ("NOT_COMPARABLE", "V1", "FAILED", None))
        self.assertIn("left", r["reason"])

    def test_order_independent_and_deterministic(self):
        p = policy(rule("x", "string", "optional"), rule("n", "int"))
        a, b = '{"n":1}', '{"n":2,"x":"y"}'
        r1, r2, rev = cmp(p, a, b), cmp(p, a, b), cmp(p, b, a)
        self.assertEqual(canonical(r1), canonical(r2))
        self.assertEqual([(f["pointer"], f["status"]) for f in semantic.swap(r1)["findings"]], [(f["pointer"], f["status"]) for f in rev["findings"]])

    def test_pointers_escape_and_precedence(self):
        p = policy(rule("a/b", "int"), rule("a", "object"))
        r = cmp(p, '{"a/b":1,"a":{"b":2}}', '{"a/b":1,"a":{"b":3}}')
        self.assertEqual({(f["pointer"], f["status"]) for f in r["findings"]}, {("/a~1b", "EQUAL"), ("/a/b", "DIFFERENT")})
        p = policy(rule([{"prefix": "p:"}], "int", "optional"), rule([{"prefix": "p:x"}], "string", "optional"))
        self.assertEqual(cmp(p, '{"p:x1":1}', '{"p:x1":"s"}')["verdict"], "INVALID")


class Policies(Case):
    def test_malformed_policies_are_refused(self):
        base = {"format": "rlt-sdk/comparison-policy/1", "id": "t", "version": "1.0.0", "applies_to": {"document": "t"}, "canonicalization": C14N,
                "unknown_fields": "fail", "rules": [rule("a", "int")]}
        for change, code in (({"canonicalization": {"id": "rlt-sdk/json-canonical", "version": "2"}}, "POLICY_CANONICALIZATION_UNKNOWN"),
                             ({"rules": [rule("a", "int"), rule("a", "string")]}, "POLICY_MALFORMED"),
                             ({"rules": [rule(["c", "d"], "int")]}, "POLICY_MALFORMED"),
                             ({"rules": [{"path": ["h"], "comparator": "ignore"}]}, "POLICY_MALFORMED"),
                             ({"rules": [rule("s", {"kind": "list", "items": {"kind": "int"}}, comparator="set")]}, "POLICY_MALFORMED"),
                             ({"unknown_fields": "allow"}, "POLICY_MALFORMED"), ({"rules": [rule("a", "float")]}, "POLICY_MALFORMED")):
            with self.assertRaises(WorkspaceError) as cm:
                semantic.load_policy(canonical({**base, **change}))
            self.assertEqual(cm.exception.code, code, change)
        with self.assertRaises(WorkspaceError) as cm:
            semantic.load_policy(json.dumps(base, indent=1).encode())
        self.assertEqual(cm.exception.code, "POLICY_MALFORMED")

    def test_builtin_policies_are_the_registered_bytes(self):
        reg = REPO / "docs" / "evidence" / "rlt-sdk-004c" / "registered" / "policies"
        for name, digest in semantic.BUILTIN.items():
            data = (semantic.BUILTIN_DIR / f"{name}.json").read_bytes()
            self.assertEqual(sha256(data), digest)
            if reg.is_dir():
                self.assertEqual(data, (reg / f"{name}.json").read_bytes())

    def test_registry_authority(self):
        doc = json.loads((semantic.BUILTIN_DIR / "rlt-sdk.stable.op-005@1.0.0.json").read_bytes())
        d = self.tmp / "reg"
        d.mkdir()
        (d / "rlt-sdk.stable.op-005@1.0.0.json").write_bytes(canonical({**doc, "description": "other"}))
        with self.assertRaises(WorkspaceError) as cm:
            semantic.Registry(d)
        self.assertEqual(cm.exception.code, "POLICY_CONFLICT")
        r = semantic.Registry()
        for bad, code in (({**ref(), "sha256": "0" * 64}, "POLICY_DIGEST_MISMATCH"), ({**ref(), "id": "nope"}, "POLICY_UNREGISTERED")):
            with self.assertRaises(WorkspaceError) as cm:
                r.resolve(bad)
            self.assertEqual(cm.exception.code, code)


class Registration2(Case):
    def test_expectations_are_validated_under_the_policy(self):
        reg = json.loads(Path(example("evidence", self.tmp / "ex")["registration"]).read_text())
        reg.update(format="rlt-ws/registration/2", policies=[ref()])
        Workspace.register(reg, self.tmp / "ok")
        bad = copy.deepcopy(reg)
        bad["obligations"][0]["expect"]["fields"] = {"checksums": {"status": "MATCH", "verified": [], "mismatch": [], "missing": [], "unparsed_lines": False}}
        for r, code in ((bad, "INVALID_EXPECTATION"), ({**reg, "policies": []}, "POLICY_MISSING"),
                        ({**reg, "policies": [ref(), ref("RLT-OP-001")]}, "POLICY_NOT_APPLICABLE")):
            with self.assertRaises(WorkspaceError) as cm:
                Workspace.register(r, self.tmp / f"ws-{code}")
            self.assertEqual(cm.exception.code, code)
        with self.assertRaises(WorkspaceError) as cm:
            validate_registration({k: v for k, v in reg.items() if k != "policies"})
        self.assertEqual(cm.exception.code, "SCHEMA")

    def test_registry_outside_the_workspace(self):
        ws = self.inventory()
        inner = ws.root / "policies"
        inner.mkdir()
        with self.assertRaises(WorkspaceError) as cm:
            Workspace(ws.root, policy_registry=inner).compute()
        self.assertEqual(cm.exception.code, "POLICY_NOT_INDEPENDENT")


class CurrentAttempt(Case):
    def test_a_later_failure_is_unresolved_and_the_past_success_is_kept(self):
        ws = self.inventory()
        ws.execute(allow_exec=True)
        self.assertEqual(ws.reconcile()["overall"]["exit"], 0)
        for status in (ops.ERROR, ops.TIMEOUT):
            orig = self.fault(status)
            ws.execute(allow_exec=True)
            ops._inventory = orig
            d = ws.reconcile()
            r = d["obligations"][0]
            self.assertEqual((r["test_obligation"]["status"], r["test_obligation"]["class"], d["overall"]["exit"]),
                             ("UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL", 3))
            self.assertEqual((r["current_attempt"]["execution"], r["last_definite"]["run"], r["last_definite"]["comparison_verdict"]),
                             (status, "run-0001", "EQUIVALENT"))
        ws.execute(allow_exec=True)
        self.assertEqual(ws.reconcile()["overall"]["exit"], 0)

    def test_interrupted_attempts(self):
        ws = self.inventory(("A", "B"))
        ws.execute(allow_exec=True)
        orig = self.fault(interrupt=True, only={"OB-B"})
        with self.assertRaises(KeyboardInterrupt):
            ws.execute(allow_exec=True, only=["OB-B"])
        ops._inventory = orig
        d = ws.reconcile()
        rows = {r["id"]: r["test_obligation"]["class"] for r in d["obligations"]}
        self.assertEqual(rows, {"OB-A": "CURRENT_DEFINITE_EQUIVALENT", "OB-B": "CURRENT_ATTEMPT_UNSUCCESSFUL"})
        self.assertEqual(d["interrupted"], [{"name": "interrupted-0001", "would_be_run": "run-0002", "selected": ["OB-B"]}])
        ws.execute(allow_exec=True)
        self.assertEqual(ws.reconcile()["overall"]["exit"], 0)

    def test_unselected_failed_and_contradicted_stay_apart(self):
        ws = self.inventory(("A", "B", "C"), roles={"C": "control"}, expect={"C": "INVENTORY_INCOMPLETE"})
        orig = self.fault(ops.ERROR, only={"OB-A"})
        ws.execute(allow_exec=True, only=["OB-A", "OB-C"])
        ops._inventory = orig
        d = ws.reconcile()
        got = {r["id"]: (r["test_obligation"]["status"], r["test_obligation"]["class"]) for r in d["obligations"]}
        self.assertEqual(got, {"OB-A": ("UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL"), "OB-B": ("UNRESOLVED", "NOT_ATTEMPTED"),
                               "OB-C": ("CONTRADICTED", "CURRENT_DEFINITE_DIFFERENT")})
        self.assertEqual(d["overall"]["exit"], 1)

    def test_format_one_keeps_its_rule(self):
        ws = self.inventory(fmt=1)
        ws.execute(allow_exec=True)
        orig = self.fault(ops.ERROR)
        ws.execute(allow_exec=True)
        ops._inventory = orig
        d = ws.reconcile()
        self.assertEqual((d["format"], d["overall"]["exit"]), ("rlt-ws/reconciliation/1", 0))  # model.LEGACY_LIMITATIONS, item 3


class Integration(Case):
    def test_lifecycle_replay_impact_and_reevaluation(self):
        r = example("evidence", self.tmp / "ex")
        reg = json.loads(Path(r["registration"]).read_text())
        reg.update(format="rlt-ws/registration/2", policies=[ref()])
        ws = Workspace.register(reg, self.tmp / "ws")
        ws.acquire(r["materials"])
        ws.execute(allow_exec=True)
        self.assertEqual(ws.reconcile()["format"], "rlt-ws/reconciliation/2")
        man = ws.freeze()
        self.assertEqual(ws.report()["format"], "rlt-ws/report/2")
        export(ws, self.tmp / "p.zip")
        self.assertEqual([p["id"] for p in inspect(self.tmp / "p.zip", expect_manifest=man)["policies"]], ["rlt-sdk.stable.op-005"])
        rp = replay(self.tmp / "p.zip", self.tmp / "rev", allow_exec=True, expect_manifest=man)
        self.assertEqual((rp["format"], rp["status"], rp["exit"]), ("rlt-ws/replay/2", "REPRODUCED", 0))
        im = impact(self.tmp / "ws", self.tmp / "rev" / "workspace")
        self.assertEqual((im["format"], len(im["outcomes"]["unchanged"])), ("rlt-ws/impact/2", 3))
        before = {p: sha256((self.tmp / "ws" / p).read_bytes()) for p in inventory(self.tmp / "ws")}
        rec = reevaluate(self.tmp / "ws", self.tmp / "re.json", policies=[ref()])
        self.assertEqual((rec["format"], rec["overall"]["status"]), ("rlt-ws/reevaluation/1", "OBLIGATIONS_SATISFIED"))
        self.assertEqual(before, {p: sha256((self.tmp / "ws" / p).read_bytes()) for p in inventory(self.tmp / "ws")})
        with self.assertRaises(WorkspaceError):
            reevaluate(self.tmp / "ws", self.tmp / "re.json", policies=[ref()])  # never overwritten

    def test_format_one_reevaluated_without_change(self):
        ws = self.inventory(fmt=1)
        ws.execute(allow_exec=True)
        ws.reconcile()
        rec = reevaluate(ws.root, self.tmp / "re.json", policies=[ref()])
        self.assertEqual((rec["recorded"]["format"], rec["legacy_limitations"]), ("rlt-ws/reconciliation/1", list(model.LEGACY_LIMITATIONS)))
        with self.assertRaises(WorkspaceError) as cm:
            reevaluate(ws.root, ws.root / "re.json", policies=[ref()])
        self.assertEqual(cm.exception.code, "UNSAFE_PATH")


if __name__ == "__main__":
    unittest.main()
