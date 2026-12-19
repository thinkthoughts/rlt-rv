"""RLT-RV-004 bridge to `rlt audit` (RLT-AGENT-001).

RLT is the verifier, not subject code: it runs outside the sandbox, from a
located checkout and binary, without network or AI. Each registered
`rlt-claim/1` file is audited; the `rlt-audit/1` response's result_sha256 is
recomputed here independently before the result is used.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from ..util import sha256_bytes, sha256_file
from ..strictjson import loads as strict_loads_json

AUDIT_FORMAT = "rlt-audit/1"


def rust_canonical(v) -> str:
    """Byte-identical to rlt's strictjson::canonical (explain::json_string escaping)."""
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        out = ['"']
        for c in v:
            o = ord(c)
            if c == '"':
                out.append('\\"')
            elif c == "\\":
                out.append("\\\\")
            elif c == "\n":
                out.append("\\n")
            elif c == "\r":
                out.append("\\r")
            elif c == "\t":
                out.append("\\t")
            elif o == 0x08:
                out.append("\\b")
            elif o == 0x0C:
                out.append("\\f")
            elif o < 0x20 or o == 0x7F or o in (0x2028, 0x2029):
                out.append("\\u%04x" % o)
            else:
                out.append(c)
        out.append('"')
        return "".join(out)
    if isinstance(v, list):
        return "[" + ",".join(rust_canonical(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ",".join(rust_canonical(k) + ":" + rust_canonical(v[k]) for k in sorted(v)) + "}"
    raise TypeError(f"unsupported JSON value {type(v).__name__}")


def audit_digest(doc: dict) -> str:
    body = {k: v for k, v in doc.items() if k not in ("result_sha256", "environment")}
    return sha256_bytes(rust_canonical(body).encode("utf-8"))


def locate(root: str | None, binary: str | None) -> tuple[Path, Path]:
    r = root or os.environ.get("RLT_RV_AUDIT_ROOT")
    if not r:
        raise FileNotFoundError("no RLT checkout: pass --rlt-root or set RLT_RV_AUDIT_ROOT")
    rp = Path(r).resolve()
    b = Path(binary or os.environ.get("RLT_RV_AUDIT_BIN") or rp / "target" / "release" / "rlt").resolve()
    if not (rp / "kernel").is_dir() or not b.is_file():
        raise FileNotFoundError(f"{rp} is not a built RLT checkout ({b})")
    return rp, b


def identity(root: Path, binary: Path) -> dict:
    def git(*a):
        try:
            cp = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=60)
            return cp.stdout.strip() if cp.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    status = git("status", "--porcelain", "--untracked-files=no")
    return {"commit": git("rev-parse", "HEAD"), "tracked_files_clean": status == "" if status is not None else None,
            "binary_sha256": sha256_file(binary)}


def audit(root: Path, binary: Path, claim: Path, timeout: int = 600) -> dict:
    """Run one audit; return a typed outcome. Never raises for audit failures."""
    try:
        cp = subprocess.run([str(binary), "--root", str(root), "audit", str(claim)], capture_output=True,
                            timeout=timeout, stdin=subprocess.DEVNULL, cwd=root,
                            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LC_ALL": "C.UTF-8"})
    except subprocess.TimeoutExpired:
        return {"status": "AUDIT_ERROR", "detail": f"rlt audit exceeded {timeout}s"}
    except OSError as exc:
        return {"status": "AUDIT_ERROR", "detail": f"cannot run rlt: {exc}"}
    try:
        doc = strict_loads_json(cp.stdout)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "AUDIT_ERROR", "detail": f"rlt audit exit {cp.returncode}: output is not JSON",
                "stderr": cp.stderr.decode("utf-8", "replace")[:2000]}
    if not isinstance(doc, dict) or doc.get("format") != AUDIT_FORMAT:
        return {"status": "AUDIT_ERROR", "detail": "not an rlt-audit/1 response"}
    recomputed = audit_digest(doc)
    if recomputed != doc.get("result_sha256"):
        return {"status": "AUDIT_ERROR", "detail": "result_sha256 does not match the response"}
    if doc.get("exit") != cp.returncode:
        return {"status": "AUDIT_ERROR", "detail": f"process exit {cp.returncode} differs from response exit"}
    doc.pop("environment", None)
    return {"status": doc.get("status"), "exit": cp.returncode, "result_sha256": recomputed, "document": doc}
