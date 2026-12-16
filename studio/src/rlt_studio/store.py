"""The configured local root: the only place Studio reads research data from or writes it to.

    studio.json              marks the directory as a Studio root
    backends.json            optional checkers registered by `rlt-studio backend register`
    sources/NAME/            a registration and, for an example, its materials
    workspaces/NAME/         SDK workspaces (rlt_sdk.workspace), developer role
    packages/ID.zip          exported packages, with ID.json
    replays/NAME/            independent replays: package/, workspace/ (reviewer role), replay.json
    uploads/SHA256           files given through the browser, by content; SHA256.json holds the given name
    inspections/SHA256.json  what a package says about itself, after its digests were checked
    records/KIND-0001/       proofs, audits, comparisons and reading points; added, never replaced
    incomplete/              output of a replay that did not finish; carries no result
    runtime/                 the running server: address, session key, tool links, job files

A client never sends a path. It sends names, which must match NAME, and file paths inside a workspace, which go
through the SDK's own confinement (plain relative components, no symbolic link at any level).
"""

from __future__ import annotations

import contextlib
import datetime
import fcntl
import json
import os
import re
import shutil
from pathlib import Path

from rlt_sdk.workspace._io import HEX64, WorkspaceError, load, pretty, publish, read_bounded, sha256

ROOT_FORMAT = "rlt-studio/root/1"
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,47}")
RECORD = re.compile(r"(proof|structure|replay|export|reading)-\d{4,}")
PACKAGE = re.compile(r"[a-z0-9][a-z0-9-]{0,47}-[0-9a-f]{12}")
AREAS = ("sources", "workspaces", "packages", "replays", "uploads", "inspections", "records", "incomplete", "runtime")
MAX_UPLOAD = 64 << 20
RESERVE = 256 << 20  # free bytes kept on the disk; operations that write are refused below it


class StudioError(Exception):
    """A refused request: an HTTP status, a stable code and a message for people."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code = status, code


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_root() -> Path:
    return Path(os.environ.get("RLT_STUDIO_ROOT") or Path.home() / ".local" / "share" / "rlt-studio")


class Store:
    def __init__(self, root, *, reserve: int = RESERVE):
        from rlt_sdk.discovery import sdk_home
        given = Path(root).expanduser()
        if given.is_symlink():
            raise StudioError(400, "UNSAFE_ROOT", f"{given} is a symbolic link")
        self.root, self.reserve = given.resolve(), reserve
        home = sdk_home().resolve()
        if self.root == home or self.root.is_relative_to(home) or home.is_relative_to(self.root):
            raise StudioError(400, "UNSAFE_ROOT", f"the Studio root and the SDK installation {home} must be separate directories")
        if self.root.exists() and any(self.root.iterdir()) and not (self.root / "studio.json").is_file():
            raise StudioError(400, "UNSAFE_ROOT", f"{self.root} holds other files and is not a Studio root")
        self.root.mkdir(parents=True, exist_ok=True)
        os.chmod(self.root, 0o700)
        if not (self.root / "studio.json").exists():
            publish(self.root / "studio.json", pretty({"format": ROOT_FORMAT, "created": now()}))
        if load(self.root, "studio.json")[0].get("format") != ROOT_FORMAT:
            raise StudioError(400, "UNSAFE_ROOT", f"{self.root}/studio.json is of another format")
        for a in AREAS:
            p = self.root / a
            if p.is_symlink():
                raise StudioError(400, "UNSAFE_ROOT", f"{p} is a symbolic link")
            p.mkdir(exist_ok=True)

    # ------------------------------------------------------------------ names
    def entry(self, area: str, name, *, pattern=NAME, exists: bool | None = True, suffix: str = "") -> Path:
        """root/area/name for a well-formed name; never through a symbolic link."""
        if not isinstance(name, str) or not pattern.fullmatch(name):
            raise StudioError(422, "INVALID_NAME", f"{area}: a name is lower-case letters, digits and hyphens, at most 48" if pattern is NAME
                              else f"{area}: not a valid identifier")
        p = self.root / area / (name + suffix)
        if p.is_symlink():
            raise StudioError(409, "SYMLINK", f"{area}/{name} is a symbolic link")
        if exists is True and not p.exists():
            raise StudioError(404, "NOT_FOUND", f"{area}: there is no {name}")
        if exists is False and p.exists():
            raise StudioError(409, "ALREADY_EXISTS", f"{area}: {name} exists; choose another name")
        return p

    def names(self, area: str, pattern=NAME) -> list[str]:
        return sorted(p.name for p in (self.root / area).iterdir() if pattern.fullmatch(p.name) and p.is_dir() and not p.is_symlink())

    # ------------------------------------------------------------------ storage
    def storage(self) -> dict:
        u = shutil.disk_usage(self.root)
        return {"root": str(self.root), "free_bytes": u.free, "total_bytes": u.total, "reserve_bytes": self.reserve}

    def need(self, n: int = 0) -> None:
        free = shutil.disk_usage(self.root).free
        if free - n < self.reserve:
            raise StudioError(507, "STORAGE_LOW", f"{free >> 20} MiB free; this needs {n >> 20} MiB and {self.reserve >> 20} MiB are kept in reserve")

    # ------------------------------------------------------------------ uploads
    def keep_upload(self, data: bytes, name: str) -> dict:
        """Keep bytes under their digest. They are stored, not opened, unpacked or run."""
        self.need(len(data))
        sha = sha256(data)
        name = "".join(c for c in name if c.isprintable() and c not in "/\\")[:120] or "unnamed"
        doc = {"sha256": sha, "name": name, "bytes": len(data), "at": now()}
        for rel, d in ((sha, data), (f"{sha}.json", pretty(doc))):
            with contextlib.suppress(FileExistsError):
                try:
                    publish(self.root / "uploads" / rel, d)
                except WorkspaceError as exc:
                    if exc.code != "ALREADY_EXISTS":
                        raise
        return load(self.root, f"uploads/{sha}.json")[0]

    def upload(self, sha) -> Path:
        p = self.entry("uploads", sha, pattern=HEX64)
        if sha256(read_bounded(p, MAX_UPLOAD, "upload")) != sha:
            raise StudioError(409, "UPLOAD_ALTERED", f"the stored file no longer has SHA-256 {sha}")
        return p

    def uploads(self) -> list[dict]:
        out = [load(self.root, f"uploads/{p.name}")[0] for p in (self.root / "uploads").glob("*.json") if HEX64.fullmatch(p.stem)]
        return sorted(out, key=lambda d: (d["at"], d["name"]), reverse=True)

    # ------------------------------------------------------------------ records
    def add_record(self, kind: str, doc: dict, files: dict[str, bytes] | None = None) -> dict:
        """Add one immutable record. Its number is taken by creating its directory."""
        self.need(sum(map(len, (files or {}).values())))
        n = 1 + max([int(p.name.rsplit("-", 1)[1]) for p in (self.root / "records").iterdir() if p.name.startswith(kind + "-")], default=0)
        while True:
            d = self.root / "records" / f"{kind}-{n:04d}"
            try:
                d.mkdir()
                break
            except FileExistsError:
                n += 1
        kept = [{"path": f, "sha256": publish(d / f, data), "bytes": len(data)} for f, data in sorted((files or {}).items())]
        doc = {"format": "rlt-studio/record/1", "id": d.name, "kind": kind, "at": now(), **doc, "files": kept}
        publish(d / "record.json", pretty(doc))
        return doc

    def record(self, rid, *, kind: str | None = None) -> dict:
        p = self.entry("records", rid, pattern=RECORD)
        doc = load(p, "record.json", floats=True)[0]
        if doc.get("id") != rid or kind and doc.get("kind") != kind:
            raise StudioError(422, "INVALID_REFERENCE", f"{rid} is not a {kind or 'matching'} record")
        return doc

    def records(self, *kinds: str) -> list[dict]:
        out = []
        for n in self.names("records", RECORD):
            if n.split("-")[0] in kinds and (self.root / "records" / n / "record.json").is_file():
                out.append(self.record(n))
        return sorted(out, key=lambda d: (d["at"], d["id"]), reverse=True)

    # ------------------------------------------------------------------ one server per root
    def lock(self):
        f = open(self.root / "runtime" / "lock", "a+")
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            raise StudioError(409, "ALREADY_RUNNING", f"a Studio server already uses {self.root}") from None
        return f

    def session(self) -> dict | None:
        try:
            return json.loads((self.root / "runtime" / "session.json").read_text())
        except (OSError, ValueError):
            return None
