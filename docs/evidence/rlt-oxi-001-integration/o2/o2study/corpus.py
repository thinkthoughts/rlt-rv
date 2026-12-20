"""Re-read and validate the frozen O2 corpus roster against the exact bytes in a checkout (registration 001 §1)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import registration as R
from .util import sha256_bytes

_EXPORT_KEYS = {"path", "aliases", "sha256", "size_bytes", "lean_version", "format_version", "records"}
_RECORD_KEYS = {"record", "kind", "members"}


class CorpusError(ValueError):
    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems[:12]) + (f"; and {len(problems) - 12} more" if len(problems) > 12 else ""))
        self.problems = problems


@dataclass
class Entry:
    index: int              # 1-based position in the roster
    path: str               # roster path (checkout-relative)
    abspath: str
    sha256: str
    size_bytes: int
    aliases: list
    lean_version: str
    records: list           # roster records: {"record", "kind", "members"}
    group: str
    export: object = field(default=None, repr=False)  # rlt_rv.backends.lean_export.Export


def _safe(root: Path, rel) -> tuple[Path | None, str | None]:
    if not isinstance(rel, str) or not rel:
        return None, f"path {rel!r}: not a string"
    if "\\" in rel or "\0" in rel:
        return None, f"path {rel!r}: unsafe characters"
    p = PurePosixPath(rel)
    if p.is_absolute():
        return None, f"path {rel!r}: absolute (unsafe)"
    if any(part in ("..", ".", "") for part in rel.split("/")):
        return None, f"path {rel!r}: '..' or empty component (unsafe)"
    cur = root
    for part in p.parts:
        cur = cur / part
        if cur.is_symlink():
            return None, f"path {rel!r}: symlink component {part!r} (unsafe)"
    full = root / Path(*p.parts)
    try:
        full.resolve().relative_to(root.resolve())
    except ValueError:
        return None, f"path {rel!r}: outside the checkout (unsafe)"
    if not full.is_file():
        return None, f"path {rel!r}: not a regular file"
    return full, None


def group_of(path: str) -> str | None:
    for name, prefix, _n, _r in R.GROUPS:
        if path == prefix or (prefix.endswith((".", "/")) and path.startswith(prefix)):
            return name
    return None


def load(root, *, roster_path=None, expect_sha256: str = R.ROSTER_SHA256) -> tuple[dict, list[Entry]]:
    """Validate everything registration 001 §1 freezes. Raises CorpusError listing every problem found."""
    from rlt_rv.backends import lean_export
    from rlt_rv.strictjson import loads
    root = Path(root).resolve()
    rp = Path(roster_path) if roster_path else root / R.ROSTER_PATH
    problems: list[str] = []
    try:
        raw = rp.read_bytes()
    except OSError as exc:
        raise CorpusError([f"roster unreadable: {exc}"]) from None
    got = sha256_bytes(raw)
    if got != expect_sha256:
        raise CorpusError([f"roster SHA-256 {got} differs from the registered {expect_sha256}"])
    try:
        doc = loads(raw)
    except ValueError as exc:
        raise CorpusError([f"roster is not strict JSON: {exc}"]) from None
    if not isinstance(doc, dict) or doc.get("format") != R.ROSTER_FORMAT or not isinstance(doc.get("exports"), list):
        raise CorpusError(["roster: unexpected format"])
    if doc.get("source_candidate") != R.ACCEPTED_SOURCE:
        problems.append("roster: source_candidate is not the accepted source")
    entries: list[Entry] = []
    seen_paths: dict[str, int] = {}
    seen_sha: dict[str, int] = {}
    for i, e in enumerate(doc["exports"], 1):
        where = f"export {i}"
        if not isinstance(e, dict) or set(e) != _EXPORT_KEYS:
            problems.append(f"{where}: fields {sorted(e) if isinstance(e, dict) else type(e).__name__}")
            continue
        where = f"export {i} ({e['path']})"
        for p in [e["path"], *(e["aliases"] if isinstance(e["aliases"], list) else [])]:
            if p in seen_paths:
                problems.append(f"{where}: duplicate path {p!r} (also export {seen_paths[p]})")
            seen_paths[p] = i
        if e["sha256"] in seen_sha:
            problems.append(f"{where}: duplicate export digest {e['sha256']} (also export {seen_sha[e['sha256']]})")
        seen_sha[e["sha256"]] = i
        full, why = _safe(root, e["path"])
        if why:
            problems.append(f"{where}: {why}")
            continue
        data = full.read_bytes()
        if sha256_bytes(data) != e["sha256"] or len(data) != e["size_bytes"]:
            problems.append(f"{where}: bytes differ from the roster (SHA-256 {sha256_bytes(data)}, {len(data)} bytes; "
                            f"registered {e['sha256']}, {e['size_bytes']})")
            continue
        if not isinstance(e["aliases"], list):
            problems.append(f"{where}: aliases not a list")
            continue
        for a in e["aliases"]:
            af, why = _safe(root, a)
            if why:
                problems.append(f"{where}: alias {why}")
            elif sha256_bytes(af.read_bytes()) != e["sha256"]:
                problems.append(f"{where}: alias {a!r} is not byte-identical (SHA-256 differs)")
        if e["format_version"] != R.FORMAT_VERSION or e["lean_version"] not in R.LEAN_VERSIONS:
            problems.append(f"{where}: format {e['format_version']!r} / Lean {e['lean_version']!r} outside registration")
        try:
            exp = lean_export.read(full)
        except Exception as exc:  # the accepted reader refusing a frozen export is itself a finding
            problems.append(f"{where}: accepted reader refused it: {exc}")
            continue
        if exp.sha256 != e["sha256"]:
            problems.append(f"{where}: reader digest differs")
        if exp.format_version != e["format_version"] or exp.lean_version != e["lean_version"]:
            problems.append(f"{where}: file states format {exp.format_version!r}, Lean {exp.lean_version!r}")
        recs = e["records"] if isinstance(e["records"], list) else []
        names = [r.get("record") for r in recs if isinstance(r, dict)]
        dups = sorted({n for n in names if names.count(n) > 1})
        if dups:
            problems.append(f"{where}: duplicate record(s) {dups[:5]}")
        if any(not isinstance(r, dict) or set(r) != _RECORD_KEYS for r in recs):
            problems.append(f"{where}: malformed record entries")
            continue
        actual = [{"record": rec, "kind": kind,
                   "members": sorted(n for n in exp.declarations if exp.record_of(n) == rec)} for rec, kind in exp.records]
        if len(actual) != len(recs):
            problems.append(f"{where}: {len(recs)} roster records, the export holds {len(actual)} (omission or addition)")
        for j, (a, r) in enumerate(zip(actual, recs)):
            if a["record"] != r["record"] or a["kind"] != r["kind"]:
                problems.append(f"{where}: record {j + 1} is {a['record']!r} ({a['kind']}) in the export, "
                                f"{r['record']!r} ({r['kind']}) in the roster (order, substitution or kind)")
            elif a["members"] != r["members"]:
                problems.append(f"{where}: record {r['record']!r} bundle members {a['members']} in the export, "
                                f"{r['members']} in the roster")
        g = group_of(e["path"])
        if g is None:
            problems.append(f"{where}: outside every registered group")
        entries.append(Entry(i, e["path"], str(full), e["sha256"], e["size_bytes"], list(e["aliases"]), e["lean_version"],
                             recs, g or "?", exp))
    n_rec = sum(len(x.records) for x in entries)
    n_mem = sum(len(r["members"]) for x in entries for r in x.records)
    n_alias = sum(len(x.aliases) for x in entries)
    want = R.COUNTS
    if len(doc["exports"]) != want["exports"]:
        problems.append(f"roster: {len(doc['exports'])} exports, registered {want['exports']} (omission or extra export)")
    if not problems:
        if (n_rec, n_mem, n_alias) != (want["records"], want["members"], want["aliases"]):
            problems.append(f"roster: {n_rec} records / {n_mem} members / {n_alias} aliases, registered "
                            f"{want['records']} / {want['members']} / {want['aliases']}")
        for name, _p, n, r in R.GROUPS:
            got_n = sum(1 for x in entries if x.group == name)
            got_r = sum(len(x.records) for x in entries if x.group == name)
            if (got_n, got_r) != (n, r):
                problems.append(f"group {name}: {got_n} exports / {got_r} records, registered {n} / {r}")
    if problems:
        raise CorpusError(problems)
    return doc, entries


def record_order(entries: list[Entry]) -> list[tuple[str, str]]:
    return [(e.sha256, r["record"]) for e in entries for r in e.records]


def safe_exists(root, rel) -> bool:
    return _safe(Path(root).resolve(), rel)[1] is None and os.path.isfile(Path(root) / rel)
