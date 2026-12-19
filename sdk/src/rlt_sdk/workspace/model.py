"""Formats, vocabulary and validation of research registrations (RLT-SDK-002).

Two layers: the published JSON Schema of each format (schemas/), then the rules a schema cannot say:
unique identities, references that resolve, expectations the workflow can produce. Nothing here executes.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .. import _pins
from ._io import HEX64, ID, WorkspaceError, safe_path

FORMATS = ("registration", "workspace", "procedures", "event", "execution", "run", "reconciliation", "freeze",
           "report", "package", "replay", "impact")
# Versioned formats of RLT-SDK-004C (docs/RLT-SDK-004C-SUPPLEMENT.md): a registration/2 workspace is judged under
# registered comparison policies; every format-1 record keeps the rules that created it.
FORMATS_2 = ("registration-2", "attempt-1", "reconciliation-2", "report-2", "replay-2", "impact-2", "reevaluation-1",
             "comparison-1", "comparison-policy-1")
REGISTRATION_2 = "rlt-ws/registration/2"
_SCHEMAS = Path(__file__).resolve().parent / "schemas"
_SCHEMAS_2 = Path(__file__).resolve().parent / "schemas-2"  # versioned formats; schemas/ holds format 1 exactly

# event -> (states it may start from, state it leads to). None is "no workspace yet".
TRANSITIONS = {
    "register": ((None,), "REGISTERED"),
    "acquire": (("REGISTERED", "ACQUIRED", "EXECUTED", "RECONCILED"), "ACQUIRED"),
    "execute": (("ACQUIRED", "EXECUTED", "RECONCILED"), "EXECUTED"),
    "reconcile": (("EXECUTED", "RECONCILED"), "RECONCILED"),
    "freeze": (("RECONCILED",), "FROZEN"),
    "report": (("FROZEN",), "REPORTED"),
}

# kind -> native statuses that are definite observations. Any other status (an error, a timeout, an absent
# tool, an inconclusive comparison) leaves the obligation unresolved, and cannot be registered as expected.
DEFINITE = {
    "RLT-OP-001": ("VERIFIED", "NOT_VERIFIED", "STATEMENT_MISMATCH", "INVALID_REQUEST"),
    "RLT-OP-002": ("VERIFIED", "NOT_VERIFIED", "STATEMENT_MISMATCH", "INVALID_REQUEST"),
    "RLT-OP-003-verify": ("VERIFIED_PASS", "PROOF_REJECTED", "NOT_ESTABLISHED"),
    "RLT-OP-003-compare": ("COMPARED",),  # the comparison has no overall verdict; its cells are in the fields
    "RLT-OP-003-correspond": ("CORRESPONDS", "DIFFERS", "REFUSED", "NOT_ESTABLISHED"),
    "RLT-OP-004": ("SUPPORTED", "NOT_SUPPORTED"),
    "RLT-OP-005": ("INVENTORY_COMPLETE", "INVENTORY_INCOMPLETE", "INVENTORY_ALTERED"),
}
# The only status a `claim` may expect. Everything else is a control: a registered negative outcome.
POSITIVE = {"RLT-OP-001": "VERIFIED", "RLT-OP-002": "VERIFIED", "RLT-OP-003-verify": "VERIFIED_PASS",
            "RLT-OP-003-compare": "COMPARED", "RLT-OP-003-correspond": "CORRESPONDS", "RLT-OP-004": "SUPPORTED",
            "RLT-OP-005": "INVENTORY_COMPLETE"}
# Stable semantic fields each workflow reports: exact names, and prefixes followed by ":<name>".
AUDIT_FIELDS = ("kernel_verdict", "mathematical", "discovery", "checked_goal", "proved", "axiom_set", "axiom_set_sha256",
                "axioms_used", "certificate_sha256", "statement_sha256", "replay", "open_obligations", "result_sha256")
FIELDS = {
    "RLT-OP-001": (AUDIT_FIELDS, ()),
    "RLT-OP-002": (AUDIT_FIELDS, ()),
    "RLT-OP-003-verify": ((), ("requirement", "outcome", "closure", "axioms", "statement_closure_sha256")),
    "RLT-OP-003-compare": ((), ("outcome", "closure", "class", "export_replay_class")),
    "RLT-OP-003-correspond": (("profile", "compared", "different", "not_established", "error_code", "result_sha256"), ()),
    "RLT-OP-004": (("assessment_sha256", "source_files_changed", "source_files_unchanged", "source_lines_added",
                    "source_lines_removed", "cases_changed", "cases_corrected", "cases_regressed", "unchanged_controls",
                    "controls_with_changed_observation"),
                   ("defect", "correction", "regression", "mathematical", "control", "case")),
    "RLT-OP-005": (("checksums",), ("artifact", "saved_result")),
}
HOST_DEPENDENT = ("execution.json: host (duration, tool builds)", "run.json: host, tools, operator",
                  "raw stdout and stderr files (temporary paths, tool builds)", "lifecycle events: at, operator",
                  "native documents: environment, timing, resources, executable digests")
BOUNDARIES = {
    "mathematical_proof": "established only for the exact checked goal, relative to the stated axiom set, convention and assumptions",
    "search_exhaustion": "finding no proof within bounds says nothing about the statement's truth",
    "rejected_proof": "a rejected or admitted proof is not a refutation of the statement",
    "computational_evidence": "covers the registered cases only; it is no proof of general correctness",
    "structural_correspondence": "compares exported terms; definitional equality stays open",
    "artifact_identity": "equal digests mean equal bytes; they show neither authorship nor truth, and replay no proof",
    "source_fidelity": "whether a formal statement says what its source says is not established by any check here",
    "physical_observation": "recorded as stated and never established by a kernel",
}
MEANING = ("whether the registered test obligations were met; a control is met by the negative outcome registered for it, so this is "
           "not a verdict on any statement")
# These texts are part of format 1: reconciliations and reports are recomputed and compared byte for byte. Changing one
# needs a new format version (tests/test_workspace.py pins their digest).
LEGACY_LIMITATIONS = (
    "Format 1 reconciliation checks registered field types at the top level only: a nested false equals an observed 0 (P-023).",
    "Format 1 replay and impact compare stable fields with Python equality (true equals 1) and render a missing field as the text "
    "'(absent)' (P-021, P-022).",
    "Format 1 keeps an earlier definite result SATISFIED with exit 0 after a later failed, timed-out or interrupted attempt (P-018).",
    "Format 1 records no comparison policy identity and does not distinguish raw, canonical and semantic identity.",
)
MAX_TIMEOUT, MAX_ARTIFACT, MAX_ITEMS = 3600, 1 << 30, 2000


def kind(ob: dict) -> str:
    return ob["workflow"] + (f"-{ob['spec']['action']}" if ob["workflow"] == "RLT-OP-003" else "")


@lru_cache(maxsize=None)
def _schema(name: str) -> dict:
    """`name` is a format-1 name (reconciliation) or a versioned one (reconciliation-2)."""
    path = _SCHEMAS_2 / f"{name}.schema.json" if name in FORMATS_2 else _SCHEMAS / f"{name}-1.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def schema(name: str) -> dict:
    """The published JSON Schema of rlt-ws/<name>/1, or of a versioned format named like reconciliation-2."""
    return json.loads(json.dumps(_schema(name)))


def version(reg: dict) -> int:
    """1 for a format-1 registration (legacy rules), 2 for rlt-ws/registration/2 (registered comparison policies)."""
    return 2 if reg.get("format") == REGISTRATION_2 else 1


def conform(doc, name: str, what: str | None = None, defn: str | None = None) -> dict:
    from rlt_rv.correspondence.result import ResultError, _validate
    root = _schema(name)
    try:
        _validate(doc, root["$defs"][defn] if defn else root, root, what or name)
    except ResultError as exc:
        raise WorkspaceError("SCHEMA", str(exc)) from None
    return doc


def _refuse(cond, code: str, msg: str) -> None:
    if cond:
        raise WorkspaceError(code, msg)


def _unique(values, what: str, code: str = "DUPLICATE_ID") -> None:
    seen = set()
    for v in values:
        _refuse(v in seen, code, f"duplicate {what}: {v}")
        seen.add(v)


def _text(v: str, what: str) -> None:
    _refuse(not v.strip() or len(v) > 20000 or any(ord(c) < 32 and c not in "\n\t" for c in v), "INVALID_TEXT",
            f"{what}: expected non-empty text")


def artifact_refs(ob: dict) -> list[str]:
    """Artifact ids an obligation reads, in a fixed order."""
    s, w = ob["spec"], ob["workflow"]
    if w == "RLT-OP-001":
        return []
    if w == "RLT-OP-002":
        return [s["certificate"]["artifact"]] if "artifact" in s["certificate"] else []
    if w == "RLT-OP-003":
        keys = ("left", "right") if s["action"] == "correspond" else ("export", "challenge")
        return [s[k] for k in keys if k in s]
    if w == "RLT-OP-004":
        return [s["experiment"], *s["files"]]
    return list(dict.fromkeys([*s["artifacts"], *([s["checksums"]] if "checksums" in s else []),
                               *(x["artifact"] for x in s.get("saved_results", []))]))


def validate_registration(doc) -> dict:
    """Validate a registration; return it unchanged or raise WorkspaceError."""
    _refuse(not isinstance(doc, dict), "SCHEMA", "registration: expected an object")
    conform(doc, "registration-2" if doc.get("format") == REGISTRATION_2 else "registration")
    if doc["format"] == REGISTRATION_2:
        _unique((f"{p['id']}@{p['version']}" for p in doc["policies"]), "policy reference", "POLICY_AMBIGUOUS")
    arts, obs = doc["artifacts"], doc["obligations"]
    ids = [doc["id"]] + [x["id"] for x in arts + obs + doc.get("physical_records", [])]
    _refuse(not all(ID.fullmatch(i) for i in ids), "SCHEMA", "registration: an identifier ends in a line break")
    _refuse(max(len(arts), len(obs)) > MAX_ITEMS, "TOO_LARGE", f"registration: more than {MAX_ITEMS} artifacts or obligations")
    _text(doc["title"], "title")
    _text(doc["question"], "question")
    b = doc["budget"]
    _refuse(not 1 <= b["obligation_timeout_seconds"] <= MAX_TIMEOUT, "INVALID_BUDGET",
            f"budget.obligation_timeout_seconds: 1 to {MAX_TIMEOUT}")
    _refuse(not 1 <= b["max_artifact_bytes"] <= MAX_ARTIFACT, "INVALID_BUDGET", f"budget.max_artifact_bytes: 1 to {MAX_ARTIFACT}")
    if doc["parent"]:
        _refuse(doc["parent"]["id"] == doc["id"], "DUPLICATE_ID", "an amendment needs its own id")
        _text(doc["parent"]["reason"], "parent.reason")

    _unique((x["id"] for x in arts), "artifact id")
    _unique((x["path"].casefold() for x in arts), "artifact path", "DUPLICATE_PATH")
    folded = {x["path"].casefold() for x in arts}
    for x in arts:
        safe_path(x["path"], f"artifact {x['id']}")
        top = x["path"].split("/")[0]
        _refuse(top != ("proofs" if x["role"] == "certificate" else "inputs") or "/" not in x["path"], "UNSAFE_PATH",
                f"artifact {x['id']}: a certificate lives below proofs/, every other artifact below inputs/")
        parents = x["path"].casefold().split("/")
        _refuse(any("/".join(parents[:i]) in folded for i in range(1, len(parents))), "DUPLICATE_PATH",
                f"artifact {x['id']}: its path runs through another artifact")
        _refuse(not HEX64.fullmatch(x["sha256"]), "SCHEMA", f"artifact {x['id']}: sha256")
        _refuse(x["bytes"] > b["max_artifact_bytes"], "INVALID_BUDGET", f"artifact {x['id']}: larger than budget.max_artifact_bytes")
    known = {x["id"] for x in arts}

    _unique((x["id"] for x in obs), "obligation id")
    _refuse(not any(o["required"] for o in obs), "NO_OBLIGATION", "at least one required obligation is needed")
    proved_before: set[str] = set()
    for o in obs:
        _obligation(o, known, proved_before)
        if o["workflow"] == "RLT-OP-001":
            proved_before.add(o["id"])
    _unique((x["id"] for x in doc.get("physical_records", [])), "physical record id")
    for x in doc.get("physical_records", []):
        _refuse("artifact" in x and x["artifact"] not in known, "UNKNOWN_REFERENCE",
                f"physical record {x['id']}: unknown artifact {x.get('artifact')}")
    scope = doc.get("review", {}).get("scope", [])
    _unique(scope, "review scope entry")
    _refuse(set(scope) - {o["id"] for o in obs}, "UNKNOWN_REFERENCE", "review.scope names an unknown obligation")
    return doc


def _obligation(o: dict, artifacts: set, proved_before: set) -> None:
    w, s, at = o["workflow"], o["spec"], f"obligation {o['id']}"
    _text(o["question"], f"{at}.question")
    defn = f"spec-{w}"
    if w == "RLT-OP-003":
        _refuse(s.get("action") not in ("verify", "compare", "correspond"), "SCHEMA", f"{at}.spec.action: verify, compare or correspond")
        defn += f"-{s['action']}"
    conform(s, "registration", f"{at}.spec", defn)
    k = kind(o)
    if w in ("RLT-OP-001", "RLT-OP-002"):
        _text(s["written"], f"{at}.written")
        asm = s.get("assumptions", [])
        _unique((a["name"] for a in asm), f"assumption in {o['id']}")
        _refuse(bool(asm) != (s.get("mode") == "conditional"), "INVALID_SPEC",
                f"{at}: assumptions and mode \"conditional\" go together, stated explicitly")
        for name, v in s.get("bounds", {}).items():
            _refuse(v > _pins.DISCOVERY_CEILINGS[name], "INVALID_SPEC", f"{at}.bounds.{name}: above {_pins.DISCOVERY_CEILINGS[name]}")
        if "source" in s:
            _refuse(s["source"]["artifact"] not in artifacts, "UNKNOWN_REFERENCE", f"{at}.source: unknown artifact")
    if w == "RLT-OP-002":
        c = s["certificate"]
        _refuse(len(c) != 1, "INVALID_SPEC", f"{at}.certificate: give one artifact or one earlier obligation")
        _refuse("obligation" in c and c["obligation"] not in proved_before, "UNKNOWN_REFERENCE",
                f"{at}.certificate: not an RLT-OP-001 obligation registered before this one")
    if w == "RLT-OP-003":
        _unique(s.get("targets", []), f"target in {o['id']}")
        _refuse("targets" in s and not s["targets"], "INVALID_SPEC", f"{at}.targets: empty")
        if s["action"] == "verify":
            _refuse("sorryAx" in s["permitted_axioms"], "INVALID_SPEC", f"{at}: sorryAx cannot be a permitted axiom")
            _refuse("challenge" in s and "statement_digests" in s, "INVALID_SPEC", f"{at}: a challenge or statement digests, not both")
            _refuse(set(s.get("statement_digests", {})) - set(s["targets"]), "INVALID_SPEC", f"{at}.statement_digests: not a target")
        if s["action"] == "compare":
            _unique(s["engines"], f"engine in {o['id']}")
            _refuse(not s["engines"] or {"nanoda", "nanoda-patched-candidate"} <= set(s["engines"]), "INVALID_SPEC",
                    f"{at}.engines: at least one, and one Nanoda variant at most")
    if w == "RLT-OP-005":
        _refuse(not s["artifacts"], "INVALID_SPEC", f"{at}.artifacts: empty")
    for a in artifact_refs(o):
        _refuse(a not in artifacts, "UNKNOWN_REFERENCE", f"{at}: unknown artifact {a}")

    e = o["expect"]
    _refuse(e["native"] not in DEFINITE[k], "INVALID_EXPECTATION",
            f"{at}.expect.native: {e['native']!r} is not a definite {k} outcome ({', '.join(DEFINITE[k])})")
    _refuse(o["role"] == "claim" and e["native"] != POSITIVE[k], "INVALID_EXPECTATION",
            f"{at}: a claim expects {POSITIVE[k]}; register a negative outcome as a control")
    names, prefixes = FIELDS[k]
    for f in e.get("fields", {}):
        _refuse(f not in names and f.split(":", 1)[0] not in (prefixes if ":" in f else ()), "INVALID_EXPECTATION",
                f"{at}.expect.fields: {f!r} is not a stable field of {k}")
    if k == "RLT-OP-003-compare":
        seen = e.get("fields", {})
        allowed = ("PASS",) if o["role"] == "claim" else ("PASS", "FAIL", "UNSUPPORTED")
        for f in (f"{c}:{g}:{t}" for c in ("outcome", "closure") for g in s["engines"] for t in s["targets"]):
            _refuse(f not in seen, "INVALID_EXPECTATION", f"{at}.expect.fields: a comparison registers the declaration and closure "
                    f"outcome of every engine on every target; {f} is missing")
            _refuse(seen[f] not in allowed, "INVALID_EXPECTATION", f"{at}.expect.fields: {f} may be {' or '.join(allowed)} for a {o['role']}; "
                    "an error, a timeout or a check that did not run is never an expected result")
