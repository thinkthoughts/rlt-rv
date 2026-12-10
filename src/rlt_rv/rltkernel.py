"""Structured access to an RLT checkout: kernel identity, `rlt check` reports,
`rlt explain --format json` records, and registered-statement identity.

RLT itself is used as-is through its CLI; nothing here alters or re-implements
the kernel. Location comes from the environment:

    RLT_RV_RLT_ROOT   an RLT git checkout (required)
    RLT_RV_RLT_BIN    the `rlt` binary (default: $RLT_RV_RLT_ROOT/target/release/rlt)
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from .util import sha256_file

STATEMENT_FIELDS = ("checked_goal", "kernel_form", "mode", "assumptions", "axiom_set", "axiom_set_sha256", "convention")
STATEMENT_DEFAULTS = {"mode": "unconditional", "assumptions": "Γ = ∅"}


def locate() -> tuple[Path | None, Path | None, str]:
    root = os.environ.get("RLT_RV_RLT_ROOT")
    if not root:
        return None, None, "RLT_RV_RLT_ROOT is not set"
    r = Path(root).resolve()
    b = Path(os.environ.get("RLT_RV_RLT_BIN") or r / "target" / "release" / "rlt").resolve()
    if not (r / "kernel").is_dir():
        return None, None, f"{r} is not an RLT checkout (no kernel/)"
    if not b.is_file():
        return None, None, f"rlt binary {b} not found"
    return r, b, ""


def _git(root: Path, *args: str) -> str | None:
    try:
        cp = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return cp.stdout.strip() if cp.returncode == 0 else None


def kernel_identity(root: Path, binary: Path) -> dict:
    """Commit, cleanliness of tracked files, crate versions and binary digest."""
    commit = _git(root, "rev-parse", "HEAD")
    status = _git(root, "status", "--porcelain", "--untracked-files=no")
    versions = {}
    for crate in ("kernel", "syntax", "cli"):
        p = root / crate / "Cargo.toml"
        if p.is_file():
            m = re.search(r'^version\s*=\s*"([^"]+)"', p.read_text(encoding="utf-8"), re.M)
            versions[crate] = m.group(1) if m else "workspace"
    ws = root / "Cargo.toml"
    if ws.is_file():
        m = re.search(r'^version\s*=\s*"([^"]+)"', ws.read_text(encoding="utf-8"), re.M)
        versions["workspace"] = m.group(1) if m else None
    return {
        "commit": commit,
        "tree_clean": status == "" if status is not None else None,
        "crate_versions": versions,
        "binary_sha256": sha256_file(binary),
    }


def parse_check_report(text: str) -> list[dict]:
    """Split a (possibly multi-file) `rlt check` report into per-file field maps.

    Lines are `label` padded to 16 columns, then the value; indented lines
    (two spaces) attach to the preceding top-level label as `label/sublabel`.
    """
    reports: list[dict] = []
    cur: dict | None = None
    parent = ""
    for line in text.splitlines():
        if not line.strip():
            continue
        label, value = line[:16].strip(), line[16:]
        if line.startswith("RLT check"):
            cur = {"file": value.strip()}
            reports.append(cur)
            parent = ""
            continue
        if cur is None:
            continue
        if line.startswith("  "):
            key = f"{parent}/{label}"
        else:
            key, parent = label, label
        cur.setdefault(key, value)
    return reports


def statement_from_report(r: dict) -> dict:
    axiom = r.get("axiom set", "")
    return {
        "checked_goal": r.get("checked goal", "").strip(),
        "kernel_form": r.get("checked goal/kernel form", "").strip(),
        "mode": r.get("mode", "").split(" ")[0].strip(),
        "assumptions": r.get("assumptions", "").strip(),
        "axiom_set": axiom.split(" ")[0].strip(),
        "axiom_set_sha256": r.get("axiom set/sha256", "").strip(),
        "convention": r.get("convention", "").split(" ")[0].strip(),
    }


def statement_from_explain(doc: dict) -> dict:
    k = doc.get("kernel", {}) or {}
    rep = parse_check_report(k.get("check_report", "") or "")
    st = statement_from_report(rep[0]) if rep else {}
    st.update({
        "checked_goal": k.get("checked_goal", st.get("checked_goal", "")),
        "assumptions": k.get("assumptions", st.get("assumptions", "")),
        "axiom_set": k.get("axiom_set", st.get("axiom_set", "")),
        "axiom_set_sha256": k.get("axiom_set_sha256", st.get("axiom_set_sha256", "")),
        "convention": k.get("convention", st.get("convention", "")),
    })
    return st


def registered_statement(spec_statement: dict) -> dict:
    """The registered statement identity a check requires (defaults: unconditional, Γ = ∅)."""
    st = dict(STATEMENT_DEFAULTS)
    st.update({k: v for k, v in spec_statement.items() if k in STATEMENT_FIELDS})
    return st


def statement_digest(st: dict) -> str:
    canon = json.dumps({k: st.get(k) for k in sorted(st)}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode()).hexdigest()


def mismatches(required: dict, actual: dict) -> list[str]:
    return [f"{k}: registered {required[k]!r}, proved {actual.get(k)!r}" for k in sorted(required) if actual.get(k) != required[k]]


def verdict_of(report: dict) -> str:
    v = report.get("verdict", "").strip()
    for word in ("ACCEPT", "EXPLORATORY", "REJECT", "MALFORMED"):
        if v.startswith(word):
            return word
    return "UNKNOWN"


def run(binary: Path, root: Path, args: list[str], timeout: int) -> tuple[int | None, str, str]:
    try:
        cp = subprocess.run([str(binary), "--root", str(root), *args], cwd=root, capture_output=True, text=True,
                            timeout=timeout, stdin=subprocess.DEVNULL)
        return cp.returncode, cp.stdout, cp.stderr
    except subprocess.TimeoutExpired:
        return None, "", f"timeout after {timeout}s"
    except OSError as exc:
        return None, "", f"cannot execute rlt: {exc}"
