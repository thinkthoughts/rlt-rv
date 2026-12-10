"""Automatic evidence-reference resolution.

A reviewer cites evidence as free text, e.g.

    evidence/A09_check.py
    A03_audit_output.txt            (bare file name)
    REPORT.md sec 3                 (file + locator)
    subject/ci-evidence receipt F8Final.out
    this report (header)            (adapter alias)

Resolution order for each reference, relative to the submission root:
  1. alias table of the adapter (case-insensitive, on the leading words)
  2. the whole reference as a path, under the root and each evidence root
  3. each whitespace token that looks like a path (contains '.' or '/'),
     as a path under the root / evidence roots, then as a unique basename anywhere
     in the submission; remaining text becomes the locator
  4. a token naming a directory of the submission
Result kinds: file, directory, unresolved, ambiguous, unsafe.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from .adapters import Adapter
from .util import UnsafePath, safe_relpath


class FileIndex:
    def __init__(self, files: list[str], root: str):
        self.files = set(files)
        self.root = root
        self.dirs: set[str] = set()
        self.by_name: dict[str, list[str]] = {}
        for f in files:
            parts = f.split("/")
            for i in range(1, len(parts)):
                self.dirs.add("/".join(parts[:i]))
            self.by_name.setdefault(parts[-1], []).append(f)

    def join(self, *parts: str) -> str:
        return "/".join(p for p in [self.root, *parts] if p and p != ".")


def _clean(token: str) -> str:
    return token.strip().strip("`'\"()[]{}<>,").rstrip(":")


def _try_path(idx: FileIndex, adapter: Adapter, token: str) -> tuple[str, str] | None:
    """Return (kind, path) for an exact path match under the root or evidence roots."""
    try:
        rel = safe_relpath(token).as_posix()
    except UnsafePath:
        return None
    for base in ["."] + [r for r in adapter.evidence_roots if r != "."]:
        cand = idx.join(base, rel)
        if cand in idx.files:
            return "file", cand
    for base in ["."] + [r for r in adapter.evidence_roots if r != "."]:
        cand = idx.join(base, rel)
        if cand in idx.dirs:
            return "directory", cand
    return None


def resolve_ref(ref: str, idx: FileIndex, adapter: Adapter) -> dict:
    ref = ref.strip()
    out = {"ref": ref, "kind": "unresolved", "path": None, "locator": "", "candidates": []}

    if ".." in re.split(r"[\s/]+", ref) or ref.startswith("/"):
        out["kind"] = "unsafe"
        return out

    low = ref.casefold()
    for alias in sorted(adapter.aliases, key=len, reverse=True):
        if low == alias.casefold() or low.startswith(alias.casefold() + " "):
            hit = _try_path(idx, adapter, adapter.aliases[alias])
            if hit:
                out.update(kind=hit[0], path=hit[1], locator=ref[len(alias):].strip(), via="alias")
                return out

    whole = _try_path(idx, adapter, _clean(ref))
    if whole and whole[0] == "file":
        out.update(kind="file", path=whole[1])
        return out

    tokens = [t for t in (_clean(x) for x in ref.split()) if t]
    pathish = [t for t in tokens if "." in PurePosixPath(t).name or "/" in t]
    dir_hit = (whole[1], "") if whole and whole[0] == "directory" else None
    for tok in pathish:
        hit = _try_path(idx, adapter, tok)
        locator = " ".join(t for t in ref.split() if _clean(t) != tok).strip()
        if hit and hit[0] == "file":
            out.update(kind="file", path=hit[1], locator=locator)
            return out
        if hit and hit[0] == "directory" and dir_hit is None:
            dir_hit = (hit[1], locator)
        name = PurePosixPath(tok).name
        cands = sorted(c for c in idx.by_name.get(name, []) if tok.count("/") == 0 or c.endswith("/" + tok) or c == tok)
        if len(cands) == 1:
            out.update(kind="file", path=cands[0], locator=locator, via="basename")
            return out
        if len(cands) > 1:
            out.update(kind="ambiguous", candidates=cands, locator=locator)
            return out
    if dir_hit:
        out.update(kind="directory", path=dir_hit[0], locator=dir_hit[1])
        return out
    return out
