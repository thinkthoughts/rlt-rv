"""Layout adapters: where a submission keeps its compliance table, evidence and
checksum lists, and how the table's columns map onto claims.

Adapters are plain data (JSON-serialisable). Built-ins live in BUILTIN; a custom
adapter is a JSON file passed with ``--adapter path/to/adapter.json``.
"""

from __future__ import annotations

import csv
import fnmatch
import io
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from .models import CLAIM_STATUSES, normalise_claim_status
from .util import RvError, load_json

FIELD_CANDIDATES = {
    "id": ["id", "requirement_id", "req_id", "req", "requirement"],
    "status": ["status", "verdict", "result", "outcome"],
    "basis": ["basis", "evidence_class", "class", "method", "how"],
    "evidence": ["evidence", "evidence_paths", "evidence_path", "evidence_refs", "evidence_files"],
    "notes": ["notes", "note", "comment", "comments", "rationale", "remarks"],
    "title": ["title", "requirement", "description", "text", "statement", "summary"],
    "mandatory": ["mandatory", "level", "priority", "required", "obligation"],
    "acceptance": ["acceptance", "acceptance_criterion", "acceptance_criteria", "criterion", "criteria", "pass_if"],
}


@dataclass
class Adapter:
    name: str
    description: str = ""
    format: str = "json"  # json | tsv | csv
    compliance_globs: list[str] = field(default_factory=lambda: ["compliance.json"])
    evidence_roots: list[str] = field(default_factory=lambda: ["evidence", "."])
    checksum_globs: list[str] = field(default_factory=lambda: ["SHA256SUMS*", "*.sha256"])
    evidence_separator: str = ";"
    aliases: dict[str, str] = field(default_factory=dict)
    null_refs: list[str] = field(default_factory=lambda: ["", "-", "—", "n/a", "none"])
    # Positional fallback (0-based) when header names are not recognised.
    positional: dict[str, int] = field(default_factory=dict)
    # Header-name overrides: field -> exact header text.
    columns: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


BUILTIN: dict[str, Adapter] = {
    "generic": Adapter(
        name="generic",
        description="rlt-rv native layout: compliance.json at the submission root, evidence/ beside it",
        format="json",
        compliance_globs=["compliance.json", "*/compliance.json"],
    ),
    "generic-tsv": Adapter(
        name="generic-tsv",
        description="Header-named TSV (id, status, basis, evidence, notes)",
        format="tsv",
        compliance_globs=["compliance.tsv", "*/compliance.tsv"],
    ),
    "euler1747": Adapter(
        name="euler1747",
        description=(
            "Euler 1747 reciprocal-verification pilot layout: COMPLIANCE.tsv (ID + four template "
            "columns, then status, basis, evidence, notes), evidence/, SHA256SUMS.review, REPORT.md"
        ),
        format="tsv",
        compliance_globs=["COMPLIANCE.tsv", "*/COMPLIANCE.tsv", "*/*/COMPLIANCE.tsv"],
        evidence_roots=["evidence", "."],
        checksum_globs=["SHA256SUMS", "SHA256SUMS.*"],
        aliases={"this report": "REPORT.md", "report": "REPORT.md"},
        positional={"id": 0, "status": 5, "basis": 6, "evidence": 7, "notes": 8},
    ),
}


def load_adapter(spec: str) -> Adapter:
    if spec in BUILTIN:
        return BUILTIN[spec]
    p = Path(spec)
    if p.is_file():
        data = load_json(p)
        try:
            return Adapter(**data)
        except TypeError as exc:
            raise RvError(f"{p}: invalid adapter definition ({exc})") from exc
    raise RvError(f"unknown adapter {spec!r} (built-ins: {', '.join(sorted(BUILTIN))}, or a JSON file)")


def _norm_header(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def find_compliance(adapter: Adapter, files: list[str]) -> list[str]:
    hits = [f for f in files if any(fnmatch.fnmatchcase(f, g) for g in adapter.compliance_globs)]
    if not hits:
        return []
    depth = min(f.count("/") for f in hits)
    return sorted(f for f in hits if f.count("/") == depth)


def detect_adapter(files: list[str]) -> Adapter:
    for name in ("euler1747", "generic", "generic-tsv"):
        if find_compliance(BUILTIN[name], files):
            return BUILTIN[name]
    raise RvError("could not detect a layout adapter: no compliance table found; pass --adapter")


def checksum_lists(adapter: Adapter, files: list[str], root: str) -> list[str]:
    out = []
    for f in files:
        rel = _rel_to(f, root)
        if rel is None:
            continue
        name = PurePosixPath(rel).name
        if any(fnmatch.fnmatchcase(name, g) for g in adapter.checksum_globs):
            out.append(f)
    return sorted(out)


def _rel_to(path: str, root: str) -> str | None:
    if not root:
        return path
    if path.startswith(root + "/"):
        return path[len(root) + 1:]
    return None


# --------------------------------------------------------------------------- tables


def _read_table(adapter: Adapter, text: str) -> list[list[str]]:
    delim = "\t" if adapter.format == "tsv" else ","
    return [row for row in csv.reader(io.StringIO(text), delimiter=delim)]


def map_columns(adapter: Adapter, header: list[str], wanted: list[str]) -> tuple[dict[str, int], bool]:
    """Return (field -> column index, header_recognised)."""
    normed = [_norm_header(h) for h in header]
    mapping: dict[str, int] = {}
    for fld in wanted:
        if fld in adapter.columns:
            target = _norm_header(adapter.columns[fld])
            if target in normed:
                mapping[fld] = normed.index(target)
                continue
        for cand in FIELD_CANDIDATES.get(fld, []):
            if cand in normed and normed.index(cand) not in mapping.values():
                mapping[fld] = normed.index(cand)
                break
    recognised = "id" in mapping and ("status" in mapping or "title" in mapping)
    return mapping, recognised


def parse_compliance(adapter: Adapter, path: Path, display: str) -> tuple[list[dict], list[dict], dict]:
    """Parse a compliance file into (claims, findings, meta)."""
    text = path.read_text(encoding="utf-8-sig")
    if adapter.format == "json":
        return _parse_json_compliance(text, display)
    return _parse_table_compliance(adapter, text, display)


def _finding(severity: str, code: str, message: str, **kw: Any) -> dict:
    d = {"severity": severity, "code": code, "message": message}
    d.update({k: v for k, v in kw.items() if v is not None})
    return d


def _claim(rid: str, status_raw: str, basis: str, refs: list[str], notes: str, src: str) -> dict:
    status = normalise_claim_status(status_raw)
    return {
        "requirement": rid.strip(),
        "status": status,
        "status_raw": status_raw,
        "status_valid": status in CLAIM_STATUSES,
        "basis": (basis or "").strip(),
        "evidence_refs": refs,
        "notes": (notes or "").strip(),
        "source": src,
    }


def split_refs(adapter: Adapter, value: Any) -> list[str]:
    if isinstance(value, list):
        items = [str(v) for v in value]
    else:
        items = str(value or "").split(adapter.evidence_separator)
    nulls = {n.casefold() for n in adapter.null_refs}
    return [i.strip() for i in items if i.strip().casefold() not in nulls]


def _parse_json_compliance(text: str, display: str) -> tuple[list[dict], list[dict], dict]:
    from .strictjson import DUPLICATE_KEY, StrictJSONError, loads

    findings: list[dict] = []
    try:
        data = loads(text)
    except StrictJSONError as exc:
        code = "COMPLIANCE_DUPLICATE_KEY" if exc.code == DUPLICATE_KEY else "COMPLIANCE_UNPARSEABLE"
        return [], [_finding("error", code, f"{display}: invalid JSON ({exc})")], {}
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
        return [], [_finding("error", "COMPLIANCE_UNPARSEABLE", f"{display}: expected an object with a 'claims' list")], {}
    if data.get("schema") not in (None, "rlt-rv/compliance/v1"):
        findings.append(_finding("warning", "COMPLIANCE_SCHEMA", f"{display}: unrecognised schema {data.get('schema')!r}"))
    sep_adapter = BUILTIN["generic"]
    claims = []
    for i, c in enumerate(data["claims"]):
        if not isinstance(c, dict) or not c.get("requirement"):
            findings.append(_finding("error", "CLAIM_MALFORMED", f"{display}: claims[{i}] lacks 'requirement'"))
            continue
        claims.append(
            _claim(
                str(c["requirement"]),
                str(c.get("status", "")),
                str(c.get("basis", "")),
                split_refs(sep_adapter, c.get("evidence", [])),
                str(c.get("notes", "")),
                f"{display}#claims[{i}]",
            )
        )
    meta = {k: data[k] for k in ("reviewer", "title") if k in data}
    return claims, findings, meta


def _parse_table_compliance(adapter: Adapter, text: str, display: str) -> tuple[list[dict], list[dict], dict]:
    rows = _read_table(adapter, text)
    findings: list[dict] = []
    if not rows:
        return [], [_finding("error", "COMPLIANCE_EMPTY", f"{display}: empty table")], {}
    header = rows[0]
    mapping, recognised = map_columns(adapter, header, ["id", "status", "basis", "evidence", "notes"])
    if not all(k in mapping for k in ("id", "status", "evidence")):
        if adapter.positional:
            mapping = dict(adapter.positional)
            findings.append(
                _finding(
                    "info",
                    "COLUMNS_POSITIONAL",
                    f"{display}: header names not recognised; using positional columns {mapping}",
                )
            )
        else:
            return [], [_finding("error", "COLUMNS_UNKNOWN", f"{display}: cannot locate id/status/evidence columns in header {header}")], {}
    claims = []
    for ln, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue

        def cell(fld: str) -> str:
            idx = mapping.get(fld)
            return row[idx] if idx is not None and idx < len(row) else ""

        rid = cell("id").strip()
        if not rid:
            findings.append(_finding("error", "CLAIM_MALFORMED", f"{display}:{ln}: empty requirement id"))
            continue
        status_raw = cell("status")
        if not status_raw.strip():
            # template row left blank: no claim made
            findings.append(_finding("info", "CLAIM_BLANK", f"{display}:{ln}: {rid} has no status (treated as no claim)", requirement=rid))
            continue
        claims.append(_claim(rid, status_raw, cell("basis"), split_refs(adapter, cell("evidence")), cell("notes"), f"{display}:{ln}"))
    return claims, findings, {"header": header}


def requirements_from_table(adapter: Adapter, text: str, display: str) -> list[dict]:
    """Extract requirement definitions from a compliance *template* table."""
    rows = _read_table(adapter, text)
    if not rows:
        raise RvError(f"{display}: empty table")
    header = rows[0]
    claim_cols = set()
    cmap, _ = map_columns(adapter, header, ["id", "status", "basis", "evidence", "notes"])
    if not all(k in cmap for k in ("status", "evidence")) and adapter.positional:
        cmap = dict(adapter.positional)
    claim_cols = {v for k, v in cmap.items() if k != "id"}
    id_col = cmap.get("id", 0)
    rmap, _ = map_columns(adapter, header, ["title", "mandatory", "acceptance"])
    rmap = {k: v for k, v in rmap.items() if v != id_col and v not in claim_cols}
    out = []
    for ln, row in enumerate(rows[1:], start=2):
        if not row or not row[id_col].strip():
            continue
        fields = {}
        for i, h in enumerate(header):
            if i != id_col and i not in claim_cols and i < len(row):
                fields[h.strip() or f"col{i}"] = row[i].strip()
        title_idx = rmap.get("title")
        if title_idx is None:
            free = [i for i in range(len(header)) if i != id_col and i not in claim_cols and i not in rmap.values()]
            title_idx = free[-1] if free else None
        req = {
            "id": row[id_col].strip(),
            "title": row[title_idx].strip() if title_idx is not None and title_idx < len(row) else "",
            "mandatory": _truthy(row[rmap["mandatory"]]) if "mandatory" in rmap and rmap["mandatory"] < len(row) else True,
            "acceptance": row[rmap["acceptance"]].strip() if "acceptance" in rmap and rmap["acceptance"] < len(row) else "",
            "fields": fields,
            "source": f"{display}:{ln}",
        }
        out.append(req)
    return out


def _truthy(v: str) -> bool:
    s = (v or "").strip().lower()
    if s in ("", "yes", "y", "true", "1", "mandatory", "must", "required", "m", "shall"):
        return True
    return False
