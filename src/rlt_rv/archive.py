"""Safe ingestion of submission archives (zip, tar[.gz|.bz2|.xz]) or directories.

Every member is checked before any byte is written:
  * relative POSIX path only (no absolute, drive, backslash, '..');
  * regular files and directories only (symlinks, hard links, devices, FIFOs rejected);
  * no duplicate or case-colliding names;
  * encrypted zip members rejected;
  * member count, per-file size, total size and compression ratio bounded.
Archive permission bits are ignored; files are written 0644.
"""

from __future__ import annotations

import os
import shutil
import stat
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .util import RvError, UnsafePath, safe_relpath


class ArchiveError(RvError):
    pass


@dataclass(frozen=True)
class Limits:
    max_members: int = 50_000
    max_file_bytes: int = 2 << 30
    max_total_bytes: int = 8 << 30
    max_ratio: int = 1000  # uncompressed/compressed, checked for members > 1 MiB


def detect_kind(src: Path) -> str:
    if src.is_dir():
        return "directory"
    if not src.is_file():
        raise ArchiveError(f"{src}: no such file or directory")
    if zipfile.is_zipfile(src):
        return "zip"
    try:
        if tarfile.is_tarfile(src):
            return "tar"
    except OSError:
        pass
    raise ArchiveError(f"{src}: unsupported archive format (expected zip, tar, or directory)")


class _Writer:
    def __init__(self, dest: Path, limits: Limits):
        self.dest = dest
        self.limits = limits
        self.count = 0
        self.total = 0
        self.seen: dict[str, str] = {}
        self.written: list[str] = []

    def _claim(self, name: str) -> str:
        try:
            rel = safe_relpath(name).as_posix()
        except UnsafePath as exc:
            raise ArchiveError(str(exc)) from exc
        key = rel.casefold()
        if key in self.seen:
            raise ArchiveError(f"duplicate or case-colliding member {name!r} (vs {self.seen[key]!r})")
        self.seen[key] = rel
        self.count += 1
        if self.count > self.limits.max_members:
            raise ArchiveError(f"too many members (> {self.limits.max_members})")
        return rel

    def _target(self, rel: str) -> Path:
        target = self.dest.joinpath(*rel.split("/"))
        parent = target.parent
        parent.mkdir(parents=True, exist_ok=True)
        if not parent.resolve().is_relative_to(self.dest.resolve()):
            raise ArchiveError(f"member {rel!r} escapes destination")
        if target.exists() or target.is_symlink():
            raise ArchiveError(f"member {rel!r} collides with an existing entry")
        return target

    def directory(self, name: str) -> None:
        rel = self._claim(name.rstrip("/"))
        d = self.dest.joinpath(*rel.split("/"))
        if d.exists() and not d.is_dir():
            raise ArchiveError(f"directory member {rel!r} collides with a file")
        d.mkdir(parents=True, exist_ok=True)

    def file(self, name: str, declared: int, stream) -> None:
        rel = self._claim(name)
        if declared > self.limits.max_file_bytes:
            raise ArchiveError(f"member {rel!r} too large ({declared} bytes)")
        target = self._target(rel)
        n = 0
        with open(target, "wb") as out:
            while True:
                chunk = stream.read(1 << 20)
                if not chunk:
                    break
                n += len(chunk)
                self.total += len(chunk)
                if n > declared:
                    raise ArchiveError(f"member {rel!r} larger than declared size")
                if self.total > self.limits.max_total_bytes:
                    raise ArchiveError("archive exceeds total size limit")
                out.write(chunk)
        os.chmod(target, 0o644)
        self.written.append(rel)


def _extract_zip(src: Path, w: _Writer) -> None:
    with zipfile.ZipFile(src) as zf:
        for info in zf.infolist():
            mode = (info.external_attr >> 16) & 0xFFFF
            ftype = stat.S_IFMT(mode)
            if info.flag_bits & 0x1:
                raise ArchiveError(f"encrypted member {info.filename!r} rejected")
            if ftype == stat.S_IFLNK:
                raise ArchiveError(f"symlink member {info.filename!r} rejected")
            if info.is_dir():
                if ftype not in (0, stat.S_IFDIR):
                    raise ArchiveError(f"special member {info.filename!r} rejected")
                w.directory(info.filename)
                continue
            if ftype not in (0, stat.S_IFREG):
                raise ArchiveError(f"special member {info.filename!r} rejected")
            if (
                info.file_size > (1 << 20)
                and info.compress_size > 0
                and info.file_size / info.compress_size > w.limits.max_ratio
            ):
                raise ArchiveError(f"member {info.filename!r} compression ratio too high")
            with zf.open(info) as stream:
                w.file(info.filename, info.file_size, stream)


def _extract_tar(src: Path, w: _Writer) -> None:
    with tarfile.open(src, "r:*") as tf:
        for m in tf:
            if m.isdir():
                w.directory(m.name)
            elif m.isreg():
                stream = tf.extractfile(m)
                if stream is None:
                    raise ArchiveError(f"unreadable member {m.name!r}")
                with stream:
                    w.file(m.name, m.size, stream)
            else:
                kind = "symlink" if m.issym() else "hard link" if m.islnk() else "special"
                raise ArchiveError(f"{kind} member {m.name!r} rejected")


def _copy_dir(src: Path, w: _Writer) -> None:
    for dirpath, dirnames, filenames in os.walk(src, followlinks=False):
        dirnames.sort()
        for d in list(dirnames):
            full = os.path.join(dirpath, d)
            if os.path.islink(full):
                raise ArchiveError(f"symlink {Path(full).relative_to(src).as_posix()!r} rejected")
        for fn in sorted(filenames):
            full = Path(dirpath, fn)
            rel = full.relative_to(src).as_posix()
            st = os.lstat(full)
            if not stat.S_ISREG(st.st_mode):
                raise ArchiveError(f"non-regular file {rel!r} rejected")
            with open(full, "rb") as fh:
                w.file(rel, st.st_size, fh)


def extract(src: Path, dest: Path, limits: Limits | None = None) -> tuple[str, list[str]]:
    """Extract src into dest (which must not exist). Returns (kind, sorted file list).

    On any error the partially written destination is removed.
    """
    limits = limits or Limits()
    kind = detect_kind(src)
    if dest.exists():
        raise ArchiveError(f"destination {dest} already exists")
    dest.mkdir(parents=True)
    w = _Writer(dest, limits)
    try:
        if kind == "zip":
            _extract_zip(src, w)
        elif kind == "tar":
            _extract_tar(src, w)
        else:
            _copy_dir(src, w)
    except (ArchiveError, zipfile.BadZipFile, tarfile.TarError, OSError) as exc:
        shutil.rmtree(dest, ignore_errors=True)
        if isinstance(exc, ArchiveError):
            raise
        raise ArchiveError(f"{src}: {exc}") from exc
    return kind, sorted(w.written)
