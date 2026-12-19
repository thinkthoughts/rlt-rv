"""Shared helpers: hashing, deterministic JSON/text output, path safety."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


class RvError(Exception):
    """User-facing error; the CLI prints the message and exits with code 2."""


class UnsafePath(RvError):
    pass


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, bufsize: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(bufsize)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def dump_json(obj: Any, path: Path) -> None:
    atomic_write_text(path, canonical_json(obj))


def load_json(path: Path) -> Any:
    """Read a JSON file strictly (RLT-SDK-004B): duplicate keys and nonfinite numbers are refused."""
    from .strictjson import loads

    with open(path, "rb") as fh:
        data = fh.read()
    try:
        return loads(data)
    except json.JSONDecodeError as exc:
        raise RvError(f"{path}: invalid JSON ({exc})") from exc


def safe_relpath(name: str) -> PurePosixPath:
    """Validate an archive member / reference path and return it normalised.

    Accepts relative POSIX paths only: no absolute paths, drive letters,
    backslashes, NUL or control characters, and no '..' components.
    """
    if not name or "\x00" in name or any(ord(c) < 32 for c in name):
        raise UnsafePath(f"unsafe path {name!r}: empty or control characters")
    if "\\" in name:
        raise UnsafePath(f"unsafe path {name!r}: backslash")
    if name.startswith("/"):
        raise UnsafePath(f"unsafe path {name!r}: absolute")
    parts = [p for p in name.split("/") if p not in ("", ".")]
    if not parts:
        raise UnsafePath(f"unsafe path {name!r}: empty after normalisation")
    if re.match(r"^[A-Za-z]:", parts[0]):
        raise UnsafePath(f"unsafe path {name!r}: drive letter")
    if any(p == ".." for p in parts):
        raise UnsafePath(f"unsafe path {name!r}: parent reference")
    return PurePosixPath(*parts)


def resolve_within(root: Path, rel: str) -> Path:
    """Join a validated relative path onto root and confirm it stays inside."""
    if rel.strip() in (".", "./"):
        return root.resolve()
    p = safe_relpath(rel)
    target = (root / Path(*p.parts)).resolve()
    if not target.is_relative_to(root.resolve()):
        raise UnsafePath(f"path {rel!r} escapes {root}")
    return target


def walk_files(root: Path) -> list[str]:
    """Sorted POSIX relative paths of regular files under root (symlinks skipped)."""
    out: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not os.path.islink(os.path.join(dirpath, d)))
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            st = os.lstat(full)
            if stat.S_ISREG(st.st_mode):
                out.append(PurePosixPath(Path(full).relative_to(root).as_posix()).as_posix())
    return sorted(out)


def check_id(value: str, what: str) -> str:
    if not ID_RE.match(value or ""):
        raise RvError(f"invalid {what} {value!r}: use 1-64 chars [A-Za-z0-9._-], starting alphanumeric")
    return value


def sorted_unique(items: Iterable[str]) -> list[str]:
    return sorted(set(items))
