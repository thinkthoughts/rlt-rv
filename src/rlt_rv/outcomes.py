"""The RLT-RV declaration-level verification-outcome specification (``spec/verification-outcomes.json``).

One versioned, machine-readable file defines the common outcome vocabulary (PASS, FAIL,
UNSUPPORTED, TIMEOUT, ERROR, NOT_RUN), its subkinds, the closure rule and the ordered row
classes that separate kernel disagreements from coverage, export, execution and resource
differences. Comparative harnesses, adapters and report generators load that same file
through :func:`load_spec` and record its version and SHA-256 in every assessment.

Fail closed. :func:`load_spec` accepts a file only when

* its version is a published version pinned here (``PINNED``) and its SHA-256 is the pinned one
  (an edited definition without a new version cannot load);
* it defines exactly the outcomes, subkinds, closure precedence and row classes the code
  implements for that version, each with a non-empty definition (no unknown and no missing
  vocabulary).

Published versions are immutable and kept in ``spec/history/`` (and as package data), so
evidence produced under a version is always read under that version: :func:`load_spec` with
``version=`` returns the historical file, never the current one.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

SPEC_ID = "rlt-rv/verification-outcomes"
CURRENT_VERSION = "1.0.0"
# version -> SHA-256 of the published file. A new version adds an entry; entries never change.
PINNED = {"1.0.0": "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c"}
# What the code implements for each version (checked against the file, both directions).
IMPLEMENTED = {
    "1.0.0": {
        "outcomes": ("PASS", "FAIL", "UNSUPPORTED", "TIMEOUT", "ERROR", "NOT_RUN"),
        "subkinds": {"PASS": (), "FAIL": ("undeclared_constant",), "UNSUPPORTED": ("feature", "resource_limit", "dependency"),
                     "TIMEOUT": (), "ERROR": ("malformed_input", "export_incompatibility", "execution_failure", "missing_evidence"),
                     "NOT_RUN": ("engine_unavailable", "not_in_scope", "after_abort")},
        "closure_otherwise": ("TIMEOUT", "UNSUPPORTED", "ERROR", "NOT_RUN"),
        "row_classes": (("kernel_disagreement", "contradiction"), ("agree_pass", "agreement"), ("agree_fail", "agreement"),
                        ("dependency_propagation", "agreement"), ("export_failure", "export"), ("execution_error", "execution"),
                        ("resource_limitation", "resource"), ("coverage_difference", "coverage"), ("not_run", "incomplete")),
    },
}

_REPO_SPEC = Path(__file__).resolve().parents[2] / "spec"
_PKG_DATA = Path(__file__).resolve().parent / "data"


class SpecError(ValueError):
    """The outcome specification is unknown, altered or inconsistent with the implementation."""


@dataclass(frozen=True)
class OutcomeSpec:
    version: str
    sha256: str
    doc: dict

    @property
    def outcomes(self) -> tuple[str, ...]:
        return tuple(self.doc["outcomes"])

    @property
    def row_classes(self) -> tuple[str, ...]:
        return tuple(c["name"] for c in self.doc["row_classes"])

    def kind_of(self, row_class: str) -> str:
        for c in self.doc["row_classes"]:
            if c["name"] == row_class:
                return c["kind"]
        raise SpecError(f"row class {row_class!r} is not defined by {SPEC_ID} {self.version}")

    def subkinds(self, outcome: str) -> tuple[str, ...]:
        return tuple(self.doc["subkinds"][outcome])

    def check_outcome(self, outcome: str, subkind: str | None = None) -> None:
        if outcome not in self.doc["outcomes"]:
            raise SpecError(f"unknown outcome {outcome!r} (not defined by {SPEC_ID} {self.version})")
        if subkind is not None and subkind not in self.doc["subkinds"][outcome]:
            raise SpecError(f"unknown subkind {subkind!r} for {outcome} ({SPEC_ID} {self.version})")

    def check_row_class(self, name: str) -> None:
        if name not in self.row_classes:
            raise SpecError(f"unknown row class {name!r} (not defined by {SPEC_ID} {self.version})")

    def is_disagreement(self, row_class: str) -> bool:
        return self.kind_of(row_class) == "contradiction"

    def identity(self) -> dict:
        return {"spec": SPEC_ID, "version": self.version, "sha256": self.sha256}


def _validate(doc: dict, version: str) -> None:
    impl = IMPLEMENTED.get(version)
    if impl is None:
        raise SpecError(f"{SPEC_ID} {version}: no implementation for this version")
    if doc.get("spec") != SPEC_ID or doc.get("version") != version:
        raise SpecError(f"file declares {doc.get('spec')!r} {doc.get('version')!r}, expected {SPEC_ID} {version}")
    outs = doc.get("outcomes")
    if not isinstance(outs, dict) or tuple(outs) != impl["outcomes"]:
        raise SpecError(f"outcome vocabulary {list(outs or {})} differs from the implemented {list(impl['outcomes'])}")
    for k, v in outs.items():
        if not isinstance(v, str) or not v.strip():
            raise SpecError(f"outcome {k} has no definition")
    sub = doc.get("subkinds")
    if not isinstance(sub, dict) or {k: tuple(v) for k, v in sub.items()} != impl["subkinds"]:
        raise SpecError("subkinds differ from the implemented set")
    sdefs = doc.get("subkind_definitions") or {}
    for s in {x for v in impl["subkinds"].values() for x in v}:
        if not isinstance(sdefs.get(s), str) or not sdefs[s].strip():
            raise SpecError(f"subkind {s} has no definition")
    if set(sdefs) - {x for v in impl["subkinds"].values() for x in v}:
        raise SpecError(f"unknown subkind definitions {sorted(set(sdefs) - {x for v in impl['subkinds'].values() for x in v})}")
    cr = doc.get("closure_rule") or {}
    if tuple(cr.get("otherwise", ())) != impl["closure_otherwise"] or not all(
            isinstance(cr.get(k), str) and cr[k].strip() for k in ("PASS", "FAIL", "otherwise_rule")):
        raise SpecError("closure rule differs from the implemented rule")
    rc = doc.get("row_classes")
    if not isinstance(rc, list) or tuple((c.get("name"), c.get("kind")) for c in rc) != impl["row_classes"]:
        raise SpecError("row classes (names, kinds or order) differ from the implemented classes")
    for c in rc:
        if not isinstance(c.get("definition"), str) or not c["definition"].strip():
            raise SpecError(f"row class {c.get('name')} has no definition")
    for k in ("evidence_rule", "row_class_rule", "disagreement_rule", "engine_with_outcome"):
        if not isinstance(doc.get(k), str) or not doc[k].strip():
            raise SpecError(f"rule {k} missing")


def load_spec(path: str | os.PathLike | None = None, *, version: str | None = None) -> OutcomeSpec:
    """Load and verify a published specification.

    path     an explicit file (its declared version must be pinned and its digest match);
    version  a historical version (read from spec/history or package data);
    neither  ``RLT_RV_OUTCOMES_SPEC`` if set, else the current version.
    """
    if path is None and version is None and os.environ.get("RLT_RV_OUTCOMES_SPEC"):
        path = os.environ["RLT_RV_OUTCOMES_SPEC"]
    if path is None:
        v = version or CURRENT_VERSION
        cands = [_REPO_SPEC / "history" / f"verification-outcomes-{v}.json", _PKG_DATA / f"verification-outcomes-{v}.json"]
        path = next((c for c in cands if c.is_file()), None)
        if path is None:
            raise SpecError(f"{SPEC_ID} {v}: no published file")
    raw = Path(path).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    try:
        doc = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SpecError(f"{path}: not JSON ({exc})") from None
    v = doc.get("version") if isinstance(doc, dict) else None
    if version is not None and v != version:
        raise SpecError(f"{path} declares version {v!r}, expected {version!r}")
    if v not in PINNED:
        raise SpecError(f"{SPEC_ID} version {v!r} is not a published version (published: {sorted(PINNED)})")
    if sha != PINNED[v]:
        raise SpecError(f"{path}: SHA-256 {sha} differs from the published {v} digest {PINNED[v]} "
                        "(a changed definition needs a new version)")
    _validate(doc, v)
    return OutcomeSpec(v, sha, doc)


def for_evidence(identity: dict) -> OutcomeSpec:
    """The specification an existing piece of evidence was produced under (never a later one)."""
    if not isinstance(identity, dict) or identity.get("spec") != SPEC_ID:
        raise SpecError("evidence carries no rlt-rv/verification-outcomes identity")
    s = load_spec(version=identity.get("version"))
    if s.sha256 != identity.get("sha256"):
        raise SpecError(f"evidence records {identity.get('version')} with digest {identity.get('sha256')}, "
                        f"published digest is {s.sha256}")
    return s
