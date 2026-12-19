"""Identity of the optional Nanoda comparison engine, and its indexed-projection regression (RLT-SDK-003).

Two builds of the RLT-OXI-001 per-declaration harness exist, and they behave differently:

``pinned``             nanoda_lib at ``COMMIT``, as upstream publishes it. On a projection out of a
                       one-constructor inductive family with an index it stops on an internal
                       ``Option::unwrap()``: an execution ERROR, saying nothing about the proof.
``patched-candidate``  the same commit with the RLT-NANODA-001 candidate correction (``PATCH_SHA256``,
                       resulting tree ``PATCHED_TREE``). It checks those projections and rejects the
                       malformed ones. A research candidate: not an upstream release.

Nothing here installs or chooses a build. ``backends/nanoda/build.sh`` makes one, only for the variant
named on its command line, and writes ``nanoda-provenance.json`` beside it. :func:`identify` holds an
executable to that record; an executable without one is ``unidentified``. The corrected build carries
diagnostics the pinned one lacks (``_MARKER``), so a record that names the wrong variant is refused and
a corrected build without a record is never taken for the pinned one.

:func:`run_regression` runs the registered fixture against one explicitly identified build and compares
each record with the behaviour registered for *that* variant. Reproducing the pinned build's execution
error is the registered expectation for ``pinned``; it is reported as ERROR, never as PASS or FAIL.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import engines, lean_export
from .oxilean import sha256_file
from ..strictjson import loads as strict_loads_json

REPOSITORY = "https://github.com/ammkrn/nanoda_lib"
COMMIT = "7aa17cf6d5aca6a298db935f5a317076db2d1e25"
TREE = "cf94c44954e71bc4085c49337491d23f49513b08"
PATCH_SHA256 = "33ab0aa5eccbb83850f1c5ca2ec5ad9f24cd08169ca0064cead37010d9249f21"
PATCHED_TREE = "7fa75d0c7ee002e5c472e831088308d71f6d14aa"
HARNESS_SHA256 = "9f24b29f8e3ca22fc3ef57d029559f211f5670b30c8e6ffe387299a22dbc66b9"  # harness/src/main.rs
TOOLCHAIN = "1.97.0"
STUDY = {"repository": "https://github.com/thinkthoughts/oxilean", "commit": "52f275cbf2c05634c4ad37b04c281a1ceff53681",
         "record": "rlt-nanoda-001/INDEPENDENT-ACCEPTANCE.md"}

PROVENANCE_FORMAT = "rlt-rv/nanoda-backend-provenance/1"
PROVENANCE_NAME = "nanoda-provenance.json"
REGRESSION_FORMAT = "rlt-rv/nanoda-regression/1"
VARIANTS = {"pinned": {"nanoda_tree": TREE, "patch_sha256": None},
            "patched-candidate": {"nanoda_tree": PATCHED_TREE, "patch_sha256": PATCH_SHA256}}
ENGINE = {"pinned": "nanoda", "patched-candidate": "nanoda-patched-candidate", "unidentified": "nanoda"}
_MARKER = b"is not an inductive type with exactly one constructor"
EXIT = {"AS_REGISTERED": 0, "UNEXPECTED": 1, "REFUSED": 2}

DATA = Path(__file__).resolve().parents[1] / "data" / "nanoda"


class NanodaIdentityError(ValueError):
    """The executable is not the build it is said to be."""


@dataclass(frozen=True)
class NanodaIdentity:
    variant: str                 # pinned | patched-candidate | unidentified
    executable: str
    executable_sha256: str
    provenance: str | None
    detail: str

    def to_dict(self) -> dict:
        v = VARIANTS.get(self.variant)
        return {"variant": self.variant, "executable_sha256": self.executable_sha256,
                "nanoda_commit": COMMIT if v else None, **(v or {"nanoda_tree": None, "patch_sha256": None}),
                "harness_sha256": HARNESS_SHA256 if v else None, "toolchain": TOOLCHAIN if v else None}


def expected_provenance(variant: str) -> dict:
    """The fields a build record of `variant` must hold (besides the executable's own digest)."""
    return {"format": PROVENANCE_FORMAT, "variant": variant, "nanoda_repository": REPOSITORY, "nanoda_commit": COMMIT,
            **VARIANTS[variant], "harness_sha256": HARNESS_SHA256, "toolchain": TOOLCHAIN}


def identify(executable, provenance=None) -> NanodaIdentity:
    """Identify a harness executable by its build record. Raises NanodaIdentityError on any disagreement."""
    exe = Path(executable).resolve()
    if not exe.is_file():
        raise NanodaIdentityError(f"{exe} is not a file")
    sha, patched = sha256_file(exe), _MARKER in exe.read_bytes()
    prov = Path(provenance).resolve() if provenance else exe.parent / PROVENANCE_NAME
    if not provenance and not prov.is_file():
        if patched:
            raise NanodaIdentityError(f"{exe} carries the patched candidate's diagnostics but has no {PROVENANCE_NAME}; "
                                      "it is not used as the pinned Nanoda")
        return NanodaIdentity("unidentified", str(exe), sha, None, f"no {PROVENANCE_NAME} beside the executable")
    try:
        doc = strict_loads_json(prov.read_bytes())
    except (OSError, ValueError) as exc:
        raise NanodaIdentityError(f"build record {prov} is unreadable: {exc}") from None
    variant = doc.get("variant") if isinstance(doc, dict) else None
    if variant not in VARIANTS:
        raise NanodaIdentityError(f"build record {prov}: unknown variant {variant!r}")
    diff = sorted(k for k, v in expected_provenance(variant).items() if doc.get(k) != v)
    if diff:
        raise NanodaIdentityError(f"build record {prov} differs from the pins of {variant} on {diff}")
    if doc.get("executable_sha256") != sha:
        raise NanodaIdentityError(f"{exe} is not the executable its build record describes")
    if patched != (variant == "patched-candidate"):
        raise NanodaIdentityError(f"{exe} is recorded as {variant}, but its diagnostics are those of the other variant")
    return NanodaIdentity(variant, str(exe), sha, str(prov), f"{variant} build of nanoda_lib {COMMIT[:7]}")


# ------------------------------------------------------------------ the registered fixture
_UNWRAP = r"internal panic 'called `Option::unwrap\(\)` on a `None` value' at src/tc\.rs:%d$"


def _case(file, sha256, role, records, pinned, patched, reference):
    return {"file": file, "sha256": sha256, "role": role, "records": records,
            "expected": {"pinned": pinned, "patched-candidate": patched, "oxilean": reference}}


# Per engine: the records that are not PASS, as {record: (outcome, subkind, diagnostic pattern)}. Every other
# record must be PASS. Observed and registered in RLT-NANODA-001 (STUDY).
_E499, _E496 = ("ERROR", "execution_failure", _UNWRAP % 499), ("ERROR", "execution_failure", _UNWRAP % 496)
CASES = (
    _case("ProjRecIndexed.ndjson", "53905a2f589da6eccda8081eb04bd88794b2374e39fcb9c2d98a5f448c93b28b", "positive", 22,
          {"ProjRecIndexed.Tagged.val": _E499, "ProjRecIndexed.Tagged.tag": _E499}, {}, {}),
    _case("IndexedProj.ndjson", "c31f3d7f49aa641056cbac36518f432f518f7ea28e5c229e74d8f11ebd0e4085", "positive", 3,
          {"Idx.get": _E499}, {}, {}),
    _case("IndexedProjParam.ndjson", "65d7f6623f9595274394d501a808f91fe990284cae583073e764a94bbe47fde6", "positive", 8,
          {"Tagged.val": _E499, "Tagged.tag": _E499}, {}, {}),
    _case("IndexedProj-control.ndjson", "7d0e881b6fea41199f9d771c519fbd2006fdfc6ecaf264f4110ed93ee52b9f08",
          "non-indexed control", 3, {}, {}, {}),
    _case("IndexedProj-N1-two-constructors.ndjson", "47407cc0761ca0799889cda4fa77c1555c435e48cb607e4e2421137517bb443b",
          "negative", 3, {"Idx.get": _E499},
          {"Idx.get": ("FAIL", None, r"Invalid projection: Nat is not an inductive type with exactly one constructor")},
          {"Idx.get": ("FAIL", None, r"invalid projection: Nat has 2 constructors")}),
    _case("IndexedProj-N2-field-out-of-range.ndjson", "99c1b4963ceba55e121ec97521eb22b19dd8d2e27df1ce3d6bedf26e8d1f04f1",
          "negative", 3, {"Idx.get": _E499},
          {"Idx.get": ("FAIL", None, r"Ran out of constructor telescope getting field")},
          {"Idx.get": ("FAIL", None, r"field index 2 out of range")}),
    _case("IndexedProj-N3-not-an-inductive.ndjson", "b7e861ba35a08a2c6fa9246f547dce1047fb29534986c8027673397eff7a8f4b",
          "negative", 3, {"Idx.get": _E496},
          {"Idx.get": ("FAIL", None, r"Invalid projection: the type of the projected value is not an inductive type")},
          {"Idx.get": ("FAIL", None, r"invalid projection: expected an element of Idx")}),
)
BEHAVIOUR = {"pinned": "the upstream execution error is reproduced (ERROR: no verdict about the proofs)",
             "patched-candidate": "the candidate correction checks the indexed projections and rejects the malformed ones"}


def _portable(diagnostic: str | None) -> str | None:
    """The diagnostic without the build machine's source path (`…/src/tc.rs:499` → `src/tc.rs:499`)."""
    return re.sub(r"(?:/?[\w.@+~-]+)*/(src/[\w./]+:\d+)", r"\1", diagnostic) if diagnostic else diagnostic


def _judge(run, case, who) -> dict:
    want = case["expected"][who]
    unexpected, shown = [], {}
    for rec, c in sorted(run.records.items()):
        got = (c["outcome"], c.get("subkind"), _portable(c["diagnostic"]))
        w = want.get(rec, ("PASS", None, None))
        ok = got[:2] == w[:2] and (w[2] is None or re.search(w[2], got[2] or "") is not None)
        if not ok:
            unexpected.append(rec)
        if got[0] != "PASS" or not ok:
            shown[rec] = {"outcome": got[0], "subkind": got[1], "diagnostic": got[2],
                          "expected": {"outcome": w[0], "subkind": w[1]}}
    complete = len(run.records) == case["records"] and set(want) <= set(run.records)
    return {"status": "AS_REGISTERED" if complete and not unexpected else "UNEXPECTED", "run": run.status,
            "records": len(run.records), "pass": sum(c["outcome"] == "PASS" for c in run.records.values()),
            "not_pass": shown, "unexpected": unexpected}


def _finish(doc: dict) -> dict:
    doc["exit"] = EXIT[doc["status"]]
    doc["result_sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False,
                                                     separators=(",", ":")).encode()).hexdigest()
    return doc


def run_regression(executable, *, variant: str, provenance=None, oxilean=None, data=None, timeout_s: int = 120) -> dict:
    """Run the registered fixture on one Nanoda build whose `variant` the caller names.

    The build must be identified as exactly that variant; otherwise the result is REFUSED and nothing
    runs. `oxilean` (optional, an oxilean-verify executable) is a second checker reading the same bytes."""
    if variant not in VARIANTS:
        raise ValueError(f"variant must be one of {', '.join(VARIANTS)} (got {variant!r})")
    doc = {"format": REGRESSION_FORMAT, "variant": variant, "study": dict(STUDY), "status": "REFUSED", "reason": None,
           "backend": None, "reference": "NOT_RUN" if oxilean is None else {"engine": "oxilean",
                                                                            "executable_sha256": sha256_file(oxilean)},
           "outcome_spec": engines.spec().identity(), "cases": [],
           "scope": "registered fixture only; every checker reads the same export bytes, so agreement says nothing about "
                    "how those bytes were exported; not a claim about any other declaration or about kernel correctness"}
    try:
        ident = identify(executable, provenance)
        if ident.variant != variant:
            raise NanodaIdentityError(f"{ident.executable} is {ident.variant}, not {variant}"
                                      + ("" if ident.provenance else f" ({ident.detail})"))
        root = Path(data) if data else DATA
        for c in CASES:
            if not (root / c["file"]).is_file() or sha256_file(root / c["file"]) != c["sha256"]:
                raise NanodaIdentityError(f"fixture {c['file']} is missing or differs from its registered digest")
    except NanodaIdentityError as exc:
        doc["reason"] = str(exc)
        return _finish(doc)
    doc["backend"] = ident.to_dict()
    bad = []
    for c in CASES:
        path = str(root / c["file"])
        exp = lean_export.read(path)
        row = {"case": c["file"].removesuffix(".ndjson"), "role": c["role"], "export_sha256": c["sha256"],
               "nanoda": _judge(engines.run_nanoda(ident.executable, path, exp, timeout_s=timeout_s), c, variant),
               "reference": None if oxilean is None else
               _judge(engines.run_oxilean(oxilean, path, exp, timeout_s=timeout_s), c, "oxilean")}
        bad += [f"{row['case']}:{k}" for k in ("nanoda", "reference") if row[k] and row[k]["status"] != "AS_REGISTERED"]
        doc["cases"].append(row)
    doc["status"] = "UNEXPECTED" if bad else "AS_REGISTERED"
    doc["reason"] = "differs from the registered behaviour: " + ", ".join(bad) if bad else BEHAVIOUR[variant]
    return _finish(doc)
