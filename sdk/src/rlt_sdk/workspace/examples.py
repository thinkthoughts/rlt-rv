"""Synthetic example registrations with their artifacts (arithmetic, lean, comparison, evidence).

`materialize` writes registration.json and a materials/ directory to acquire from. The Lean exports and the
RLT-RV-004 subject are the SDK's existing demonstration data, not copies.
"""

from __future__ import annotations

from pathlib import Path

from ._io import WorkspaceError, parse, publish, read, safe_path

HERE = Path(__file__).resolve().parent / "examples"
DEMOS = Path(__file__).resolve().parents[1] / "demos" / "data"
SHARED = {"inputs/lean/": DEMOS / "lean", "inputs/rv004/": DEMOS / "rv004-synthetic"}
NAMES = ("arithmetic", "lean", "comparison", "evidence")


def registration(name: str) -> dict:
    if name not in NAMES:
        raise WorkspaceError("UNKNOWN_EXAMPLE", f"examples: {', '.join(NAMES)}")
    return parse((HERE / name / "registration.json").read_bytes(), name)


def material(name: str, path: str) -> bytes | None:
    safe_path(path, "artifact")
    for prefix, d in SHARED.items():
        if path.startswith(prefix):
            return read(d, path[len(prefix):])
    return read(HERE / name / "materials", path)


def materialize(name: str, dest) -> dict:
    """Write the example below `dest`; returns the registration path and the materials directory."""
    reg, dest = registration(name), Path(dest)
    publish(dest / "registration.json", (HERE / name / "registration.json").read_bytes())
    (dest / "materials").mkdir(exist_ok=True)
    for a in reg["artifacts"]:
        data = material(name, a["path"])
        if data is not None:  # an artifact the example registers as unavailable stays missing
            publish(dest / "materials" / a["path"], data)
    return {"registration": str(dest / "registration.json"), "materials": str(dest / "materials")}
