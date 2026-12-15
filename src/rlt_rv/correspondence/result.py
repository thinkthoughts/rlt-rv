"""Versioned, machine-readable correspondence results under one explicit profile (RLT-SDK-003).

:func:`correspond` compares two lean4export files and returns one ``rlt-rv/correspondence-result/1``
document. Unlike the research report (:func:`rlt_rv.correspondence.compare`, format
``rlt-rv/declaration-correspondence/1``, kept unchanged for the RLT-OXI-002 evidence), every level
here, including the dependency closure, is computed under the single profile the caller names.

Status (and exit status of the command-line interfaces):

    CORRESPONDS      0  every level of every compared declaration is identical under the profile
    DIFFERS          1  at least one level differs, or a declaration is on one side only
    REFUSED          2  an input was refused; ``error.code`` is one of ``lean4export.CODES``
    NOT_ESTABLISHED  3  nothing differs, but a dependency closure is incomplete or nothing was compared

None of these is a verification outcome. ``boundaries`` states in every document what structural
correspondence leaves open: definitional equality, proof replay, source fidelity, physical evidence.

Declaration outcomes can be shown beside the structure (``rlt-rv/declaration-outcomes/1``). They
never change the status, and each carries its basis: ``export_replay`` (a checker read the export's
bytes; bound to its SHA-256) or ``native_source`` (Lean checked the source; bound to the source's
SHA-256). Outcomes with different bases are ``NOT_COMPARABLE``: Lean accepting a source is not a
replay of an export.

``result_sha256`` covers the whole document except itself; file names and times are left out, so the
same inputs give the same bytes. :func:`check_result` validates a document against the published
schema, its digest, and the status recomputed from its rows.
"""

from __future__ import annotations

import collections
import hashlib
import json
import re
from pathlib import Path

from .compare import Side, _dotted, _select, _sha, _shared_displays
from .lean4export import CODES, PROFILES, ExportError, _no_constant, _unique_keys, read_export

RESULT_FORMAT = "rlt-rv/correspondence-result/1"
OUTCOMES_FORMAT = "rlt-rv/declaration-outcomes/1"
EXIT = {"CORRESPONDS": 0, "DIFFERS": 1, "REFUSED": 2, "NOT_ESTABLISHED": 3}
RESULT_LEVELS = ("declaration", "header", "statement", "body", "closure", "axioms")
BASES = ("export_replay", "native_source")
BOUNDARIES = {"definitional_equality": "NOT_ESTABLISHED", "proof_replay": "NOT_RUN",
              "source_fidelity": "NOT_ESTABLISHED", "physical_evidence": "NOT_ASSESSED"}
LISTED = 50  # names listed per closure difference; `truncated` says when there are more
SCHEMA_FILE = "correspondence-result-1.schema.json"
_DATA = Path(__file__).resolve().parents[1] / "data"
_SHA256 = re.compile(r"[0-9a-f]{64}")


class ResultError(ValueError):
    """A correspondence result is malformed, altered or inconsistent with its own rows."""


def canonical(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def result_digest(doc: dict) -> str:
    return hashlib.sha256(canonical({k: v for k, v in doc.items() if k != "result_sha256"})).hexdigest()


# ------------------------------------------------------------------ outcomes documents
def _refuse_outcomes(cond: bool, msg: str, code: str = "INVALID_OUTCOMES") -> None:
    if not cond:
        raise ExportError(msg, code)


def read_outcomes(source) -> dict:
    """Load and validate an ``rlt-rv/declaration-outcomes/1`` document (a path or a dict)."""
    from rlt_rv.outcomes import SpecError, for_evidence
    if isinstance(source, dict):
        doc = source
    else:
        try:
            doc = json.loads(Path(source).read_text(encoding="utf-8"), object_pairs_hook=_unique_keys,
                             parse_constant=_no_constant)
        except OSError as exc:
            raise ExportError(f"outcomes document: {exc.strerror}", "UNREADABLE_INPUT") from None
        except ExportError as exc:
            raise ExportError(f"outcomes document: {exc}", exc.code if exc.code == "AMBIGUOUS_IDENTITY" else "INVALID_OUTCOMES") from None
        except (ValueError, RecursionError) as exc:
            raise ExportError(f"outcomes document: not JSON ({exc})", "INVALID_OUTCOMES") from None
    _refuse_outcomes(isinstance(doc, dict) and doc.get("format") == OUTCOMES_FORMAT,
                     f"outcomes document: expected format {OUTCOMES_FORMAT}")
    basis = doc.get("basis")
    _refuse_outcomes(basis in BASES, f"outcomes document: basis {basis!r} (one of {', '.join(BASES)})")
    bound = "export_sha256" if basis == "export_replay" else "source_sha256"
    want = {"format", "basis", "engine", bound, "outcome_spec", "outcomes"}
    _refuse_outcomes(set(doc) == want, f"outcomes document: {basis} needs exactly the fields {sorted(want)}")
    _refuse_outcomes(isinstance(doc[bound], str) and bool(_SHA256.fullmatch(doc[bound])), f"outcomes document: {bound}")
    _refuse_outcomes(isinstance(doc["engine"], str) and bool(doc["engine"].strip()), "outcomes document: engine")
    try:
        spec = for_evidence(doc["outcome_spec"])
        _refuse_outcomes(isinstance(doc["outcomes"], dict), "outcomes document: outcomes")
        for name, o in doc["outcomes"].items():
            _refuse_outcomes(isinstance(o, dict) and {"outcome"} <= set(o) <= {"outcome", "subkind"},
                             f"outcomes document: {name}: expected {{outcome[, subkind]}}")
            _refuse_outcomes(isinstance(o["outcome"], str) and isinstance(o.get("subkind", ""), str),
                             f"outcomes document: {name}: outcome")
            spec.check_outcome(o["outcome"], o.get("subkind"))
    except SpecError as exc:
        raise ExportError(f"outcomes document: {exc}", "INVALID_OUTCOMES") from None
    return doc


def _bind(doc: dict, side: str, export_sha: str, source_sha: str | None) -> dict:
    """The outcomes' provenance, held to the files being compared."""
    if doc["basis"] == "export_replay":
        _refuse_outcomes(doc["export_sha256"] == export_sha,
                         f"{side} outcomes were produced on export {doc['export_sha256']}, not on the compared {export_sha}",
                         "OUTCOME_BINDING_MISMATCH")
        binding, digest = "VERIFIED", export_sha
    else:
        _refuse_outcomes(source_sha in (None, doc["source_sha256"]),
                         f"{side} outcomes were produced on source {doc['source_sha256']}, not on the given {source_sha}",
                         "OUTCOME_BINDING_MISMATCH")
        binding, digest = ("VERIFIED" if source_sha else "STATED"), doc["source_sha256"]
    return {"basis": doc["basis"], "engine": doc["engine"], "bound_sha256": digest, "binding": binding,
            "outcome_spec": doc["outcome_spec"]}


# ------------------------------------------------------------------ comparison
def _st(a, b) -> str:
    if a is None and b is None:
        return "NOT_APPLICABLE"
    return "IDENTICAL" if a == b else "DIFFERENT"


class _Profiled:
    def __init__(self, export, profile):
        self.side, self.profile, self._d = Side(export), profile, {}

    def digests(self, n):
        if n not in self._d:
            self._d[n] = self.side.digests(n, self.profile)
        return self._d[n]


def _names(ns) -> list:
    return sorted(map(_dotted, ns))[:LISTED]


def _row(L: _Profiled, R: _Profiled, n: tuple) -> dict:
    cl, cr = L.side.x.constants.get(n), R.side.x.constants.get(n)
    row = {"name": _dotted(n), "components": list(n), "kind": {"left": cl and cl.kind, "right": cr and cr.kind},
           "levels": {}, "closure": None, "axioms": None, "outcome": None}
    lv = row["levels"]
    if cl is None or cr is None:
        lv.update({k: "ABSENT" for k in RESULT_LEVELS})
        return row
    lv["declaration"] = _st(cl.kind, cr.kind)
    for k, a, b in zip(("header", "statement", "body"), L.digests(n), R.digests(n)):
        lv[k] = _st(a, b)
    (ml, xl), (mr, xr) = L.side.closure(n), R.side.closure(n)
    diff = [m for m in ml & mr if L.digests(m) != R.digests(m)]
    lv["closure"] = ("NOT_ESTABLISHED" if xl or xr else "DIFFERENT" if ml != mr or diff else "IDENTICAL")
    lists = {"missing_left": xl, "missing_right": xr, "only_left": ml - mr, "only_right": mr - ml, "different": diff}
    row["closure"] = {"size_left": len(ml), "size_right": len(mr), **{k: _names(v) for k, v in lists.items()},
                      "truncated": any(len(v) > LISTED for v in lists.values())}

    def ax(S, members):
        return {m: S.digests(m)[1] for m in members if S.side.x.constants[m].kind in ("axiom", "quot")}

    al, ar = ax(L, ml), ax(R, mr)
    lv["axioms"] = "NOT_ESTABLISHED" if xl or xr else _st(al, ar)
    row["axioms"] = {"left": sorted(map(_dotted, al)), "right": sorted(map(_dotted, ar))}
    return row


def _status(rows: list) -> tuple[str, str]:
    seen = {s for r in rows for s in r["levels"].values()}
    if not rows:
        return "NOT_ESTABLISHED", "no declaration was compared"
    if seen & {"DIFFERENT", "ABSENT"}:
        n = sum(bool(set(r["levels"].values()) & {"DIFFERENT", "ABSENT"}) for r in rows)
        return "DIFFERS", f"{n} of {len(rows)} compared declaration(s) differ or are on one side only"
    if "NOT_ESTABLISHED" in seen:
        n = sum("NOT_ESTABLISHED" in r["levels"].values() for r in rows)
        return "NOT_ESTABLISHED", f"{n} of {len(rows)} compared declaration(s) have an incomplete dependency closure"
    return "CORRESPONDS", f"all {len(rows)} compared declaration(s) are structurally identical under the profile"


def _summary(rows: list) -> dict:
    return {k: dict(sorted(collections.Counter(r["levels"][k] for r in rows).items())) for k in RESULT_LEVELS}


def _document(profile: str, status: str, reason: str, *, inputs=None, scope=None, summary=None, outcomes=None,
              rows=(), error=None) -> dict:
    doc = {"format": RESULT_FORMAT, "kind": "structural_correspondence", "profile": profile, "status": status,
           "exit": EXIT[status], "reason": reason, "inputs": inputs, "scope": scope, "summary": summary,
           "outcomes": outcomes, "declarations": list(rows), "boundaries": dict(BOUNDARIES), "error": error}
    doc["result_sha256"] = result_digest(doc)
    return doc


def _read(path, side: str):
    try:
        return read_export(path)
    except ExportError as exc:
        exc.side = side
        raise
    except OSError as exc:
        e = ExportError(f"cannot read the {side} export: {exc.strerror}", "UNREADABLE_INPUT")
        e.side = side
        raise e from None


def _source(path, side: str) -> str | None:
    if path is None:
        return None
    try:
        return _sha(path)
    except OSError as exc:
        e = ExportError(f"cannot read the {side} source: {exc.strerror}", "UNREADABLE_INPUT")
        e.side = side
        raise e from None


def correspond(left, right, *, profile: str, targets=None, left_source=None, right_source=None,
               left_outcomes=None, right_outcomes=None) -> dict:
    """Compare two lean4export files under `profile` ("strict" or "kernel"; there is no default).

    Refused inputs give a document with status REFUSED and a stable error code; only a misuse of
    this function itself (an unknown profile, outcomes for one side only) raises ValueError."""
    if profile not in PROFILES:
        raise ValueError(f"profile must be one of {', '.join(PROFILES)} (got {profile!r})")
    if (left_outcomes is None) != (right_outcomes is None):
        raise ValueError("left_outcomes and right_outcomes go together")
    if (left_source is None) != (right_source is None):
        raise ValueError("left_source and right_source go together")
    try:
        return _correspond(left, right, profile, targets, left_source, right_source, left_outcomes, right_outcomes)
    except ExportError as exc:
        return _document(profile, "REFUSED", "an input was refused; nothing was established",
                         error={"code": exc.code, "side": getattr(exc, "side", None), "message": str(exc)})


def _correspond(left, right, profile, targets, left_source, right_source, left_outcomes, right_outcomes) -> dict:
    xl, xr = _read(left, "left"), _read(right, "right")
    sl, sr = _source(left_source, "left"), _source(right_source, "right")
    names = set(xl.constants) | set(xr.constants)
    try:
        tg = _select(names, targets)
    except ExportError:
        raise
    except (ValueError, TypeError) as exc:
        raise ExportError(f"requested declaration: {exc}", "TARGET_NOT_FOUND") from None
    L, R = _Profiled(xl, profile), _Profiled(xr, profile)
    rows = [_row(L, R, n) for n in tg]
    outcomes = None
    if left_outcomes is not None:
        outcomes = _attach(rows, names, read_outcomes(left_outcomes), read_outcomes(right_outcomes), xl, xr, sl, sr)

    def side(x):
        return {"sha256": x.sha256, "lines": x.lines, "declaration_records": x.records, "constants": len(x.constants),
                "meta": x.meta}

    inputs = {"left": side(xl), "right": side(xr), "bytes": _st(xl.sha256, xr.sha256), "meta": _st(xl.meta, xr.meta),
              "source": {"left": sl, "right": sr, "bytes": "NOT_RUN" if sl is None else _st(sl, sr)}}
    scope = {"selection": "all" if targets is None else "targets", "compared": len(rows),
             "not_compared": len(names) - len(rows)}
    status, reason = _status(rows)
    return _document(profile, status, reason, inputs=inputs, scope=scope, summary=_summary(rows), outcomes=outcomes,
                     rows=rows)


def _attach(rows, names, dl, dr, xl, xr, sl, sr) -> dict:
    shared = _shared_displays(names)
    for side, d in (("left", dl), ("right", dr)):
        bad = sorted(shared & set(d["outcomes"]))
        if bad:
            raise ExportError(f"{side} outcomes name {bad[0]}, which two constants display", "AMBIGUOUS_IDENTITY")
    bl, br = _bind(dl, "left", xl.sha256, sl), _bind(dr, "right", xr.sha256, sr)
    same_basis = dl["basis"] == dr["basis"] and dl["outcome_spec"] == dr["outcome_spec"]
    for r in rows:
        a, b = dl["outcomes"].get(r["name"]), dr["outcomes"].get(r["name"])
        r["outcome"] = {"left": a, "right": b,
                        "agreement": "NOT_COMPARABLE" if not same_basis else "ABSENT" if a is None or b is None else _st(a, b)}
    shown = {_dotted(n) for n in names}
    return {"left": bl, "right": br, "comparable": same_basis,
            "shared_export": dl["basis"] == dr["basis"] == "export_replay" and xl.sha256 == xr.sha256,
            "unmatched": {"left": len(set(dl["outcomes"]) - shown), "right": len(set(dr["outcomes"]) - shown)}}


# ------------------------------------------------------------------ validation
def schema() -> dict:
    """The published JSON Schema of ``rlt-rv/correspondence-result/1`` (draft 2020-12 subset)."""
    return json.loads((_DATA / SCHEMA_FILE).read_text(encoding="utf-8"))


_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _is(x, t: str) -> bool:
    if t == "integer":
        return isinstance(x, int) and not isinstance(x, bool)
    return isinstance(x, _TYPES[t])


def _validate(x, s: dict, root: dict, at: str) -> None:
    """The keywords the published schema uses, no others (an unknown keyword is an error)."""
    unknown = set(s) - {"$ref", "$defs", "$schema", "$id", "title", "description", "type", "const", "enum", "pattern",
                        "minimum", "required", "properties", "additionalProperties", "items"}
    if unknown:
        raise ResultError(f"schema keyword(s) {sorted(unknown)} not implemented")
    if "$ref" in s:
        return _validate(x, root["$defs"][s["$ref"].rsplit("/", 1)[1]], root, at)
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_is(x, t) for t in ts):
            raise ResultError(f"{at}: expected {' or '.join(ts)}")
    if "const" in s and (x != s["const"] or type(x) is not type(s["const"])):
        raise ResultError(f"{at}: expected {s['const']!r}")
    if "enum" in s and not any(x == e and type(x) is type(e) for e in s["enum"]):
        raise ResultError(f"{at}: {x!r} is not one of {s['enum']}")
    if isinstance(x, str) and "pattern" in s and not re.search(s["pattern"], x):
        raise ResultError(f"{at}: {x!r} does not match {s['pattern']}")
    if "minimum" in s and _is(x, "integer") and x < s["minimum"]:
        raise ResultError(f"{at}: below {s['minimum']}")
    if isinstance(x, dict):
        props = s.get("properties", {})
        for k in s.get("required", ()):
            if k not in x:
                raise ResultError(f"{at}: {k} is missing")
        extra = s.get("additionalProperties", True)
        for k, v in x.items():
            if k in props:
                _validate(v, props[k], root, f"{at}.{k}")
            elif extra is False:
                raise ResultError(f"{at}: unknown field {k}")
            elif isinstance(extra, dict):
                _validate(v, extra, root, f"{at}.{k}")
    if isinstance(x, list) and "items" in s:
        for i, v in enumerate(x):
            _validate(v, s["items"], root, f"{at}[{i}]")


def check_result(doc) -> dict:
    """Validate a result document: schema, digest, and the status its own rows imply. Returns it.

    Internal consistency only: the exports are not re-read and no proof is checked."""
    sc = schema()
    _validate(doc, sc, sc, "result")
    if doc["result_sha256"] != result_digest(doc):
        raise ResultError("result_sha256 does not match the document")
    if doc["exit"] != EXIT[doc["status"]]:
        raise ResultError("exit disagrees with the status")
    refused = doc["status"] == "REFUSED"
    if refused != (doc["error"] is not None) or refused != (doc["inputs"] is None) or (refused and doc["declarations"]):
        raise ResultError("REFUSED and error disagree")
    if refused:
        if doc["error"]["code"] not in CODES:
            raise ResultError(f"unknown error code {doc['error']['code']}")
        return doc
    rows = doc["declarations"]
    if (doc["status"], doc["reason"]) != _status(rows) or doc["summary"] != _summary(rows) \
            or doc["scope"]["compared"] != len(rows):
        raise ResultError("status, reason, summary or scope disagrees with the declarations")
    return doc
