"""Synthetic fixture builders shared by the tests."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
import zipfile
from pathlib import Path

REQS = {
    "schema": "rlt-rv/requirements/v1",
    "requirements": [
        {"id": "R-1", "title": "Statement fidelity", "mandatory": True},
        {"id": "R-2", "title": "Axiom report", "mandatory": True},
        {"id": "R-3", "title": "Finite computation", "mandatory": True},
        {"id": "R-4", "title": "Optional extra", "mandatory": False},
    ],
}


def write_generic_submission(root: Path, claims: list[dict], evidence: dict[str, str], tamper: str | None = None) -> Path:
    """Create <root>/compliance.json, evidence files and SHA256SUMS. Optionally edit one file afterwards."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "evidence").mkdir(exist_ok=True)
    for name, text in evidence.items():
        (root / "evidence" / name).write_text(text)
    (root / "compliance.json").write_text(json.dumps({"schema": "rlt-rv/compliance/v1", "claims": claims}, indent=2))
    lines = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n")
    (root / "SHA256SUMS").write_text("".join(lines))
    if tamper:
        t = root / tamper
        t.write_text(t.read_text() + "tampered\n")
    return root


def zip_dir(src: Path, out: Path, prefix: str = "") -> Path:
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as zf:
        for p in sorted(src.rglob("*")):
            if p.is_file():
                info = zipfile.ZipInfo(prefix + p.relative_to(src).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                info.external_attr = 0o100644 << 16
                zf.writestr(info, p.read_bytes())
    return out


def zip_members(out: Path, members: list[tuple[str, bytes, int]]) -> Path:
    """members: (name, data, unix mode incl. file type)."""
    with zipfile.ZipFile(out, "w") as zf:
        for name, data, mode in members:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = mode << 16
            zf.writestr(info, data)
    return out


def tar_members(out: Path, members: list[tarfile.TarInfo], payloads: dict[str, bytes] | None = None) -> Path:
    payloads = payloads or {}
    with tarfile.open(out, "w") as tf:
        for m in members:
            data = payloads.get(m.name)
            if data is not None:
                m.size = len(data)
                tf.addfile(m, io.BytesIO(data))
            else:
                tf.addfile(m)
    return out
