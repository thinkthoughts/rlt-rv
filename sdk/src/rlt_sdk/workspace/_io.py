"""Strict reading, confined paths, bounded files and atomic publication for research workspaces.

Everything read from a workspace, a registration or a package goes through here and is untrusted: JSON
with duplicate keys, floats, NaN or unpaired surrogates is refused; paths are plain relative components; a
symbolic link anywhere below the root is refused; every read has a limit.
"""

from __future__ import annotations

import contextlib
import errno
import fcntl
import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path

from rlt_rv.compare.registry import RegistryError, _no_dupes, _no_float, strict_loads

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
HEX64 = re.compile(r"[0-9a-f]{64}")
PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
MAX_JSON = 64 << 20
MAX_DEPTH = 64


class WorkspaceError(Exception):
    """A refused operation. `code` is stable; the message is for people."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def digest(doc) -> str:
    return sha256(canonical(doc))


def pretty(doc) -> bytes:
    return (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def _depth(doc, limit: int = MAX_DEPTH) -> None:
    level = [doc]
    for _ in range(limit):
        level = [y for x in level if isinstance(x, (dict, list)) for y in (x.values() if isinstance(x, dict) else x)]
        if not level:
            return
    raise ValueError(f"nested deeper than {limit} levels")


def parse(data: bytes, what: str, *, floats: bool = False):
    """Strict JSON: one value per key, integers only, encodable text, bounded depth.

    `floats` admits finite non-integers, for the native documents of tools that report seconds."""
    try:
        if floats:
            doc = json.loads(data.decode("utf-8"), object_pairs_hook=_no_dupes, parse_constant=_no_float)
        else:
            doc = strict_loads(data)
        _depth(doc)
        canonical(doc)  # an unpaired surrogate has no UTF-8 form
    except (RegistryError, ValueError, RecursionError) as exc:
        raise WorkspaceError("MALFORMED_JSON", f"{what}: {exc}") from None
    return doc


def safe_path(rel, what: str) -> str:
    if not isinstance(rel, str) or len(rel) > 240 or not all(PART.fullmatch(p) for p in rel.split("/")):
        raise WorkspaceError("UNSAFE_PATH", f"{what}: {rel!r} is not a plain relative path (components of letters, digits, "
                             "'.', '_', '-', not starting with '.' or '-')")
    return rel


def regular(root: Path, rel: str) -> Path | None:
    """root/rel when it is a regular file reached without any symbolic link; None when it is absent."""
    safe_path(rel, "path")
    cur = root
    parts = rel.split("/")
    for i, part in enumerate(parts):
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            return None
        except NotADirectoryError:
            raise WorkspaceError("NOT_A_FILE", f"{rel}: a parent is not a directory") from None
        if stat.S_ISLNK(st.st_mode):
            raise WorkspaceError("SYMLINK", f"{rel} passes through a symbolic link")
        if not (stat.S_ISREG(st.st_mode) if i == len(parts) - 1 else stat.S_ISDIR(st.st_mode)):
            raise WorkspaceError("NOT_A_FILE", f"{rel} is not a regular file")
    return cur


def read_bounded(path: Path, limit: int, what: str) -> bytes:
    """At most `limit` bytes of a regular file, opened without following a final symbolic link."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as exc:
        code = "SYMLINK" if exc.errno == errno.ELOOP else "UNREADABLE"
        raise WorkspaceError(code, f"{what}: {exc.strerror}") from None
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise WorkspaceError("NOT_A_FILE", f"{what}: not a regular file")
        data = f.read(limit + 1)
    if len(data) > limit:
        raise WorkspaceError("TOO_LARGE", f"{what}: larger than the limit of {limit} bytes")
    return data


def read(root: Path, rel: str, limit: int = MAX_JSON) -> bytes | None:
    p = regular(root, rel)
    return None if p is None else read_bounded(p, limit, rel)


def load(root: Path, rel: str, *, floats: bool = False) -> tuple[dict, str]:
    """A JSON object below root and the SHA-256 of its bytes."""
    data = read(root, rel)
    if data is None:
        raise WorkspaceError("MISSING_FILE", f"{rel} is missing")
    doc = parse(data, rel, floats=floats)
    if not isinstance(doc, dict):
        raise WorkspaceError("MALFORMED_JSON", f"{rel}: expected an object")
    return doc, sha256(data)


def inventory(root: Path) -> list[str]:
    """Every file below root, sorted. Anything but regular files and directories is refused."""
    out: list[str] = []

    def walk(d: Path, prefix: str) -> None:
        with os.scandir(d) as it:
            entries = sorted(it, key=lambda e: e.name)
        for e in entries:
            rel = prefix + e.name
            if e.is_symlink():
                raise WorkspaceError("SYMLINK", f"{rel} is a symbolic link")
            if e.is_dir(follow_symlinks=False):
                walk(Path(e.path), rel + "/")
            elif e.is_file(follow_symlinks=False):
                out.append(rel)
            else:
                raise WorkspaceError("NOT_A_FILE", f"{rel} is neither a regular file nor a directory")

    walk(root, "")
    return sorted(out)


def _fsync_dir(d: Path) -> None:
    fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish(path: Path, data: bytes) -> str:
    """Create `path` with `data`, complete or not at all. An existing file is never replaced."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".partial-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        try:
            os.link(tmp, path)  # fails if path exists, unlike rename
        except FileExistsError:
            raise WorkspaceError("ALREADY_EXISTS", f"{path.name} already exists and is never overwritten") from None
    finally:
        os.unlink(tmp)
    _fsync_dir(path.parent)
    return sha256(data)


@contextlib.contextmanager
def locked(root: Path):
    """One writer at a time; the kernel drops the lock if the process dies."""
    try:
        fd = os.open(root / ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
    except OSError as exc:
        raise WorkspaceError("UNREADABLE", f"cannot lock the workspace: {exc.strerror}") from None
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise WorkspaceError("BUSY", "another process is writing to this workspace") from None
        yield
    finally:
        os.close(fd)
