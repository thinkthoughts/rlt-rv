"""Research workspaces (RLT-SDK-002, development): registered questions, evidence kept, independent replay.

    from rlt_sdk.workspace import Workspace, export, replay

    ws = Workspace.register("registration.json", "ws")     # nothing runs
    ws.acquire("materials/")                                 # registered bytes only; nothing is downloaded
    ws.execute(allow_exec=True)                              # explicit consent, pinned checkers
    ws.reconcile()["overall"]["status"]                      # registered expectations against observed outcomes
    manifest = ws.freeze()                                   # keep this digest outside the workspace
    ws.report()
    export(ws, "ws.zip")
    replay("ws.zip", "review/", allow_exec=True, expect_manifest=manifest)["status"]

Mathematics comes from the pinned RLT kernel and the optional Lean engines, comparison from RLT-RV-004 and
structure from rlt_sdk.correspond. This layer records, compares and repeats; it issues no verdict of its own.
"""

from ._io import WorkspaceError
from .core import Workspace
from .examples import materialize as example
from .model import BOUNDARIES, DEFINITE, FORMATS, TRANSITIONS, schema, validate_registration
from .package import export, impact, inspect, open_package, replay

__all__ = ["Workspace", "WorkspaceError", "export", "open_package", "inspect", "replay", "impact", "example", "schema",
           "validate_registration", "FORMATS", "TRANSITIONS", "DEFINITE", "BOUNDARIES"]
