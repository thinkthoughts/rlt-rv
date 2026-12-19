"""RLT-SDK-004C: Studio keeps working with registration/2 workspaces through the keys it already reads (no interface
change), with the SDK's built-in policy registry, and refuses a registration naming a policy outside it."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from rlt_sdk.workspace import Workspace, WorkspaceError, example, semantic
from rlt_studio.service import Service
from rlt_studio.store import Store


class Registration2InStudio(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory(prefix="rlt-studio-004c-")
        self.tmp = Path(self._td.name)
        self.svc = Service(Store(self.tmp / "studio", reserve=0))
        r = example("evidence", self.tmp / "ex")
        self.materials = r["materials"]
        self.reg = json.loads(Path(r["registration"]).read_text())
        self.reg.update(format="rlt-ws/registration/2",
                        policies=[{"id": "rlt-sdk.stable.op-005", "version": "1.0.0", "sha256": semantic.BUILTIN["rlt-sdk.stable.op-005@1.0.0"]}])

    def tearDown(self):
        self._td.cleanup()

    def test_registered_and_shown(self):
        self.svc.create({"name": "v2", "registration": json.dumps(self.reg)})
        ws = Workspace(self.tmp / "studio" / "workspaces" / "v2")
        ws.acquire(self.materials)
        ws.execute(allow_exec=True)
        ws.reconcile()
        shown = self.svc.workspace("v2")
        rec = shown["reconciliation"]
        self.assertEqual((rec["format"], rec["overall"]["status"]), ("rlt-ws/reconciliation/2", "OBLIGATIONS_SATISFIED"))
        self.assertEqual({r["test_obligation"]["status"] for r in rec["obligations"]}, {"SATISFIED"})

    def test_unregistered_policy_is_refused(self):
        bad = dict(self.reg, policies=[{"id": "acme.op-005", "version": "1.0.0", "sha256": "0" * 64}])
        with self.assertRaises(WorkspaceError) as cm:
            self.svc.create({"name": "bad", "registration": json.dumps(bad)})
        self.assertEqual(cm.exception.code, "POLICY_UNREGISTERED")


if __name__ == "__main__":
    unittest.main()
