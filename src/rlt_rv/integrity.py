"""SHA-256 artifact integrity.

Three layers:
  * import pin      - sha256 of the imported archive (optionally checked against --sha256)
  * workspace pin   - per-file sha256 manifest written at import; re-checked by validate
  * embedded lists  - SHA256SUMS-style lists inside a submission, checked file by file
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from .util import UnsafePath, safe_relpath, sha256_file

_GNU = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")
_BSD = re.compile(r"^SHA256 \((.+)\) = ([0-9a-fA-F]{64})$")


def parse_checksum_text(text: str) -> tuple[list[tuple[str, str]], list[int]]:
    entries, unparsed = [], []
    for ln, line in enumerate(text.splitlines(), start=1):
        s = line.rstrip("\r")
        if not s.strip() or s.lstrip().startswith("#"):
            continue
        m = _GNU.match(s)
        if m:
            entries.append((m.group(1).lower(), m.group(2)))
            continue
        m = _BSD.match(s)
        if m:
            entries.append((m.group(2).lower(), m.group(1)))
            continue
        unparsed.append(ln)
    return entries, unparsed


def check_list(files_dir: Path, list_path: str, file_set: set[str]) -> dict:
    """Check one embedded checksum list. Paths are relative to the list's directory."""
    base = str(PurePosixPath(list_path).parent)
    base = "" if base == "." else base
    text = (files_dir / list_path).read_text(encoding="utf-8", errors="replace")
    entries, unparsed = parse_checksum_text(text)
    result = {"list": list_path, "entries": len(entries), "verified": [], "mismatch": [], "missing": [], "unsafe": [], "unparsed_lines": unparsed}
    for digest, name in entries:
        name = name.strip()
        if name.startswith("./"):
            name = name[2:]
        try:
            rel = safe_relpath(name).as_posix()
        except UnsafePath:
            result["unsafe"].append(name)
            continue
        target = f"{base}/{rel}" if base else rel
        if target not in file_set:
            result["missing"].append(target)
            continue
        actual = sha256_file(files_dir / target)
        (result["verified"] if actual == digest else result["mismatch"]).append(target)
    for k in ("verified", "mismatch", "missing", "unsafe"):
        result[k] = sorted(set(result[k]))
    return result


def coverage(list_results: list[dict]) -> dict[str, str]:
    """Map file path -> 'verified' | 'mismatch' | 'missing' (mismatch dominates)."""
    cov: dict[str, str] = {}
    rank = {"verified": 0, "missing": 1, "mismatch": 2}
    for r in list_results:
        for state in ("verified", "missing", "mismatch"):
            for p in r[state]:
                if p not in cov or rank[state] > rank[cov[p]]:
                    cov[p] = state
    return dict(sorted(cov.items()))


def manifest(files_dir: Path, files: list[str]) -> dict[str, dict]:
    return {f: {"sha256": sha256_file(files_dir / f), "bytes": (files_dir / f).stat().st_size} for f in files}
