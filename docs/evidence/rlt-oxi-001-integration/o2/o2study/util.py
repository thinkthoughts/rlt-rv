"""Small shared helpers of the O2 study (hashing, canonical JSON, manifests)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dumps(doc) -> str:
    return json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def write_json(path, doc) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(dumps(doc), encoding="utf-8")


def read_json(path):
    from rlt_rv.strictjson import loads
    return loads(Path(path).read_bytes())


def files_under(root) -> list[str]:
    root = Path(root)
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for f in sorted(filenames):
            rel = (Path(dirpath) / f).relative_to(root).as_posix()
            if rel != "SHA256SUMS":
                out.append(rel)
    return sorted(out)


def seal(root) -> str:
    """Write SHA256SUMS over every file under root (except itself); return its digest."""
    root = Path(root)
    lines = [f"{sha256_file(root / rel)}  {rel}\n" for rel in files_under(root)]
    (root / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")
    return sha256_file(root / "SHA256SUMS")


def check_seal(root) -> list[str]:
    root = Path(root)
    p = root / "SHA256SUMS"
    if not p.is_file():
        return ["manifest: SHA256SUMS missing"]
    problems, listed = [], {}
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            problems.append(f"manifest: line {i} malformed")
            continue
        if parts[1] in listed:
            problems.append(f"manifest: {parts[1]} listed twice")
        listed[parts[1]] = parts[0]
    present = set(files_under(root))
    for rel in sorted(present - set(listed)):
        problems.append(f"manifest: {rel} present but not listed")
    for rel in sorted(set(listed) - present):
        problems.append(f"manifest: {rel} listed but absent")
    for rel in sorted(present & set(listed)):
        if sha256_file(root / rel) != listed[rel]:
            problems.append(f"manifest: {rel} digest differs from the listed digest")
    return problems
