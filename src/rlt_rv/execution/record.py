"""Read one ``rlt-rv/execution-claim/2`` (or older ``/1``) record and the files it names; compute ``rlt-rv/execution-correspondence/2``."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from ..backends import lean_export
from ..correspondence.result import OUTCOMES_FORMAT, _validate, canonical, read_outcomes
from ..outcomes import for_evidence
from ..strictjson import loads
from ..util import UnsafePath, safe_relpath
from .axioms import listing
from .statement import Statements, Unsupported

DATA = Path(__file__).resolve().parents[1] / "data"
CLAIM, OLD_CLAIM, TERMINATION, RESULT = "rlt-rv/execution-claim/2", "rlt-rv/execution-claim/1", "rlt-rv/execution-termination/1", "rlt-rv/execution-correspondence/2"
CONSISTENT, CONTRADICTED, NOT_ESTABLISHED = "CONSISTENT", "CONTRADICTED", "NOT_ESTABLISHED"
EXIT = {CONSISTENT: 0, CONTRADICTED: 1, NOT_ESTABLISHED: 3}
MAX_BYTES = 256 << 20
# The first rule whose conditions all hold decides one case (docs/evidence/rlt-rv-006b/controls.json).
RULES = (
    ("X1", {"same_program": (False,)}, NOT_ESTABLISHED, "the proof and the run concern different programs"),
    ("X2", {"proof": ("REJECTED", "UNSETTLED")}, NOT_ESTABLISHED, "the theorem is not accepted by every engine that ran"),
    ("X3", {"run": ("NO_VALUE",)}, NOT_ESTABLISHED, "the run ended without a value: timeout, crash or not run"),
    ("X4", {"relation": ("VIOLATED",)}, CONTRADICTED, "an accepted theorem excludes the value that was returned"),
    ("X5", {"relation": ("NOT_EXCLUDED",)}, NOT_ESTABLISHED, "the theorem only excludes another value, so this one gains no support"),
    ("X6", {"contract": ("partial", "unstated"), "termination": (False,)}, NOT_ESTABLISHED,
     "a partial or unstated contract without separate termination evidence"),
    ("X7", {}, CONSISTENT, "an accepted theorem states the value that was returned"),
)
LIMITS = (
    "The operator read the theorem and said which value it states or excludes. That reading is unchecked here; a wrong reading gives a wrong result.",
    "The operator states which inputs each run received. The termination theorem is compared with those stated inputs.",
    "The termination theorem speaks of the program as the kernel defines it; the run tests the compiled program.",
    "Run status and logs are as recorded. Digests show unchanged bytes and leave open who ran the program.",
    "The result covers the listed cases and says nothing about any other input.",
    "A value printed before a crash is kept and decides nothing, even when the theorem excludes it.",
    "Axiom classes follow names. They say what a proof trusts, and leave open whether that trust is sound.",
)


class Refused(ValueError):
    """The record is malformed, altered or incomplete. Carries a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


def _need(ok, code: str, message: str) -> None:
    if not ok:
        raise Refused(code, message)


def decide(case: dict) -> tuple[str, str, str]:
    """(result, rule, reason) for one case's six inputs."""
    return next((result, rule, why) for rule, when, result, why in RULES if all(case[k] in v for k, v in when.items()))


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _document(data: bytes, what: str, schema: str | None = None) -> dict:
    try:
        doc = loads(data)
        if schema:
            root = json.loads((DATA / schema).read_text(encoding="utf-8"))
            _validate(doc, root, root, what)
    except (ValueError, RecursionError) as exc:
        raise Refused("INVALID_DOCUMENT", f"{what}: {exc}") from None
    _need(isinstance(doc, dict), "INVALID_DOCUMENT", f"{what}: expected an object")
    return doc


def _single_line(x, at: str) -> None:
    if isinstance(x, str):
        _need("\n" not in x and "\r" not in x, "INVALID_DOCUMENT", f"{at}: line break")
        _need(not re.search("[\ud800-\udfff]", x), "INVALID_DOCUMENT", f"{at}: a character that has no UTF-8 form")
    for k, v in x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ():
        _single_line(v, f"{at}.{k}")


class _Files:
    """Files below the record's own folder, each held to its registered digest."""

    def __init__(self, root: Path):
        self.root, self.seen = root, {}

    def read(self, ref: dict, what: str) -> tuple[Path, bytes]:
        try:
            p = self.root
            for part in safe_relpath(ref["path"]).parts:
                p = p / part
                _need(not p.is_symlink(), "UNSAFE_PATH", f"{what}: {ref['path']} runs through a link")
        except UnsafePath as exc:
            raise Refused("UNSAFE_PATH", f"{what}: {exc}") from None
        if p not in self.seen:
            _need(p.is_file(), "MISSING_FILE", f"{what}: {ref['path']}")
            _need(p.stat().st_size <= MAX_BYTES, "TOO_LARGE", f"{what}: {ref['path']}")
            self.seen[p] = p.read_bytes()
        _need(_sha(self.seen[p]) == ref["sha256"], "DIGEST_MISMATCH", f"{what}: {ref['path']} differs from its registered digest")
        return p, self.seen[p]


def _export(path: Path, sha256: str | None = None):
    try:
        exp = lean_export.read(path)
    except (ValueError, OSError, RecursionError) as exc:
        raise Refused("INVALID_EXPORT", str(exc)) from None
    _need(sha256 in (None, exp.sha256), "DIGEST_MISMATCH", f"{path.name} changed while it was read")
    return exp


def _closure_axioms(exp, theorem: str) -> list[str]:
    _need(theorem in exp.declarations, "UNKNOWN_THEOREM", f"{theorem} is not in the export")
    _need(exp.declarations[theorem].kind == "thm", "UNKNOWN_THEOREM", f"{theorem} is a {exp.declarations[theorem].kind}, not a theorem")
    return sorted(exp.axioms_in(exp.closure({theorem})[0]))


def export_axioms(path: str | Path, theorems: list[str]) -> dict:
    """The axioms of each theorem by class. Works for any proof claim, with or without a run."""
    exp = _export(Path(path))
    return {"format": "rlt-rv/axiom-classes/1", "export_sha256": exp.sha256, "theorems": {t: listing(_closure_axioms(exp, t)) for t in theorems}}


class _Proof:
    """What the proof document says about its declarations. Issues no verdict of its own."""

    def __init__(self, p: dict, files: _Files):
        _need(set(p) == {"basis", "theorem", "program", "document"} | ({"export"} if p["basis"] == "export_replay" else {"source", "axioms"}),
              "INVALID_DOCUMENT", f"proof: fields do not fit basis {p['basis']}")
        doc = _document(files.read(p["document"], "proof document")[1], "proof document")
        self.export, self.outcomes, self.statements = None, {}, None
        try:
            if p["basis"] == "export_replay":
                _need("rows" in doc and doc.get("format") != OUTCOMES_FORMAT, "NO_CLOSURE_OUTCOMES",
                      "an export replay needs the comparison document, which carries closure outcomes")
                path, self.data = files.read(p["export"], "export")
                _need(doc["export"]["sha256"] == p["export"]["sha256"], "OTHER_EXPORT", "the proof document is about another export")
                self.export = _export(path, p["export"]["sha256"])
                spec, ran = for_evidence(doc["outcome_spec"]), [e["engine"] for e in doc["engines"] if e["status"] != "not_run"]
                for row in doc["rows"]:
                    _need(row["record"] not in self.outcomes, "INVALID_DOCUMENT", f"proof document: {row['record']} appears twice")
                    self.outcomes[row["record"]] = {e: row["closure"][e]["outcome"] for e in ran}
                    for o in self.outcomes[row["record"]].values():
                        spec.check_outcome(o)
            else:
                doc = read_outcomes(doc)
                _need(doc["basis"] == "native_source", "NO_CLOSURE_OUTCOMES", "these outcomes come from an export replay without closures")
                files.read(p["source"], "theorem source")
                _need(doc["source_sha256"] == p["source"]["sha256"], "OTHER_EXPORT", "the proof document is about another source")
                self.outcomes = {n: {doc["engine"]: o["outcome"]} for n, o in doc["outcomes"].items()}
        except Refused:
            raise
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            raise Refused("INVALID_DOCUMENT", f"proof document: {type(exc).__name__}: {exc}") from None
        _need(p["theorem"] in self.outcomes, "UNKNOWN_THEOREM", f"{p['theorem']} is absent from the proof document")
        axioms = _closure_axioms(self.export, p["theorem"]) if self.export else p["axioms"]
        self.status = "REJECTED" if "sorryAx" in axioms else self.of(p["theorem"])
        self.block = {"theorem": p["theorem"], "basis": p["basis"], "document_sha256": p["document"]["sha256"],
                      ("export_sha256" if self.export else "source_sha256"): p["export" if self.export else "source"]["sha256"],
                      "closure_outcomes": self.outcomes[p["theorem"]], "status": self.status, "axioms": listing(axioms),
                      "axioms_and_program_from": "read from the export" if self.export else "stated by the operator"}

    def of(self, name: str) -> str:
        got = set(self.outcomes.get(name, {}).values())
        return "ACCEPTED" if got == {"PASS"} else "REJECTED" if "FAIL" in got else "UNSETTLED"

    def names(self, theorem: str, declaration: str) -> bool:
        """Does the theorem's own statement name the program? A native check has no export, so that stays the operator's statement."""
        return self.export is None or declaration in self.export._type_consts.get(theorem, ())

    def returns(self, theorem: str, declaration: str) -> tuple[object, str | None, str | None]:
        """(what `theorem` says about results of `declaration`, or None; the reason when None; its statement as text)."""
        if theorem not in self.outcomes:
            return None, f"{theorem} is absent from the proof document", None
        if self.of(theorem) != "ACCEPTED":
            return None, f"{theorem} is not accepted by every engine that ran", None
        if self.export is None:
            return None, "a native Lean check carries no export, so the theorem's statement cannot be read here", None
        _closure_axioms(self.export, theorem)  # refuses a name that is no theorem
        self.statements = self.statements or Statements(self.export, self.data)
        try:
            return self.statements.returns(theorem, declaration), None, self.statements.text(theorem)
        except Unsupported as exc:
            return None, f"{exc.code}: {exc}", self.statements.text(theorem)


def _termination(claim: dict, proof: _Proof, program: dict, files: _Files) -> tuple[dict, dict]:
    """(block for the result, reason per case id that a returned result is not established; None where it is)."""
    c, ref = claim["contract"], claim.get("termination")
    _need((c["mode"] == "total") == ("termination_theorem" in c), "INVALID_DOCUMENT",
          "contract: a total contract, and only a total one, names its termination theorem")
    block, why, listed = {"stated_mode": c["mode"]}, None, {x["id"] for x in claim["cases"]}
    if c["mode"] == "total":
        _need(ref is None, "INVALID_DOCUMENT", "termination: separate evidence goes with a partial or unstated contract")
        theorem = c["termination_theorem"]
    elif ref is None:
        theorem, why = None, "no termination evidence given"
    else:
        _need(ref["sha256"] not in {x["run"]["log"]["sha256"] for x in claim["cases"] if "log" in x["run"]}, "NOT_SEPARATE",
              "the termination evidence is a run's own log")
        e = _document(files.read(ref, "termination evidence")[1], "termination evidence", "execution-termination-1.schema.json")
        _need(set(e["cases"]) <= listed, "INVALID_DOCUMENT", "termination evidence: it lists a case that the record lacks")
        theorem, listed, block["evidence_sha256"] = e["theorem"], set(e["cases"]), ref["sha256"]
        if e["program"] != program:
            why = "the evidence is about another program"
        elif e["contract"] != {"theorem": claim["proof"]["theorem"], "mode": c["mode"], "proof_document_sha256": claim["proof"]["document"]["sha256"]}:
            why = "the evidence is about another contract"
    says, text = None, None
    if why is None:
        says, why, text = proof.returns(theorem, program["declaration"])
    block.update(theorem=theorem, statement=text, form=says.form if says else None, reason=why)
    return block, {x["id"]: why or _uncovered(says, x, listed) for x in claim["cases"]}


def _uncovered(says, case: dict, listed: set) -> str | None:
    if case["id"] not in listed:
        return "the evidence leaves this case out"
    if "inputs" not in case:
        return "a record in the older format states no inputs"
    try:
        return says.covers(case["inputs"])
    except Unsupported as exc:
        return f"{exc.code}: {exc}"


def _printed(run: dict, files: _Files, at: str) -> str | None:
    """The value in the quoted log line, after the log and the quotation are checked."""
    status, line = run["status"], run.get("printed")
    _need(("log" in run) == (status != "NOT_RUN"), "INVALID_DOCUMENT", f"{at}: a run has a log, and a run that never started has none")
    _need(line is not None or status != "RETURNED", "INVALID_DOCUMENT", f"{at}: a returned value needs its log line")
    _need(line is None or status in ("RETURNED", "CRASHED"), "INVALID_DOCUMENT", f"{at}: {status} carries no value")
    if status == "NOT_RUN":
        return None
    lines = files.read(run["log"], f"{at}: log")[1].decode("utf-8", "replace").split("\n")
    if line is None:
        return None
    _need(line["number"] <= len(lines) and lines[line["number"] - 1] == line["prefix"] + line["value"] + line["suffix"], "VALUE_MISMATCH",
          f"{at}: line {line['number']} of the log differs from the recorded value")
    _need(line["value"].strip() and (line["prefix"] or " ")[-1].isspace() and (line["suffix"] or " ")[0].isspace(),
          "PARTIAL_VALUE", f"{at}: the value must be whole, with space or a line end on both sides")
    return line["value"]


def check(path: str | Path) -> dict:
    """The correspondence result of one record. Raises Refused; runs and writes nothing."""
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise Refused("MISSING_FILE", f"record: {exc.strerror}") from None
    old = _document(data, "record").get("format") == OLD_CLAIM
    claim, files = _document(data, "record", f"execution-claim-{1 if old else 2}.schema.json"), _Files(path.resolve().parent)
    _single_line(claim, "record")
    ids = [c["id"] for c in claim["cases"]]
    _need(ids, "NO_CASES", "the record lists no case")
    _need(len(ids) == len(set(ids)), "DUPLICATE_ID", "two cases share an id")
    _need(claim["reading"]["text"].strip() and claim["reading"]["by"].strip(), "INVALID_DOCUMENT", "reading: its text and its reader are needed")
    _need(all(x["type"] != "Nat" or re.fullmatch(r"0|[1-9][0-9]*", x["value"]) for c in claim["cases"] for x in c.get("inputs", ())), "INVALID_DOCUMENT",
          "inputs: a Nat is written in decimal digits without leading zeros")
    files.read(claim["program"]["source"], "program source")
    program = {"declaration": claim["program"]["declaration"], "source_sha256": claim["program"]["source"]["sha256"]}
    proof = _Proof(claim["proof"], files)
    about = claim["proof"]["program"] == program and proof.names(claim["proof"]["theorem"], program["declaration"])
    termination, open_because = _termination(claim, proof, program, files)
    total = claim["contract"]["mode"] == "total"
    rows = []
    for c in claim["cases"]:
        run, says = c["run"], c["theorem_says"]
        value = _printed(run, files, f"case {c['id']}")
        equal = value == says["value"]
        relation = ("SATISFIED" if equal else "VIOLATED") if says["relation"] == "equals" else "VIOLATED" if equal else "NOT_EXCLUDED"
        missing = open_because[c["id"]]
        result, rule, why = decide({"same_program": about and run["program"] == program, "proof": proof.status,
                                    "contract": "unstated" if total and missing else claim["contract"]["mode"], "termination": not total and not missing,
                                    "run": "RETURNED" if run["status"] == "RETURNED" else "NO_VALUE", "relation": relation})
        rows.append({"id": c["id"], "result": result, "rule": rule, "reason": why, "theorem_says": says, "inputs": c.get("inputs"),
                     "returns_established": missing is None, "returns_open_because": missing, "run_status": run["status"], "value": value,
                     "line": "".join(run["printed"][k] for k in ("prefix", "value", "suffix")) if "printed" in run else None,
                     "program": run["program"], "log_sha256": run["log"]["sha256"] if "log" in run else None})
    result = next(r for r in (CONTRADICTED, NOT_ESTABLISHED, CONSISTENT) if any(x["result"] == r for x in rows))
    doc = {"format": RESULT, "id": claim["id"], "record_sha256": _sha(data), "result": result, "exit": EXIT[result],
           "scope": f"{len(rows)} case{'s' if len(rows) != 1 else ''}", "decided_by": [x["id"] for x in rows if x["result"] == result],
           "program": program, "proof": proof.block, "contract": termination,
           "reading": {**claim["reading"], "checked": False}, "cases": rows, "limits": list(LIMITS)}
    doc["result_sha256"] = _sha(canonical(doc))
    return doc
