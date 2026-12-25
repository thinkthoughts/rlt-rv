"""The workflows RLT-OP-001 to RLT-OP-005, as adapters over interfaces the SDK and RLT-RV already have.

Each workflow has two halves. `execute` calls the existing interface on private copies of the registered
artifacts and returns the tool's own document, unchanged, with its raw output. `interpret` is a pure function
from that document to the stable fields, the normalized outcomes and the separate evidence dimensions, so a
recorded verdict can always be recomputed from the recorded native document. No verdict originates here.
"""

from __future__ import annotations

import contextlib
import difflib
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .. import _pins
from . import model
from ._io import digest, parse, pretty, read_bounded, sha256

COMPLETED, ERROR, TIMEOUT, UNAVAILABLE, NOT_RUN = "COMPLETED", "ERROR", "TIMEOUT", "UNAVAILABLE", "NOT_RUN"
SUBMITTER = {"kind": "tool", "name": "rlt-sdk workspace (RLT-SDK-002)"}  # no version: the claim's digest is replayable
MAX_RAW = 16 << 20

PROCEDURES = {
    "RLT-OP-001": ("RLT.audit of a discovery claim (rlt audit)", ["RLT kernel"], [],
                   "a proof is kernel-replayed; an exhausted search refutes nothing"),
    "RLT-OP-002": ("RLT.audit of a supplied certificate (rlt audit)", ["RLT kernel"], [],
                   "certificate identity and proof replay are separate results"),
    "RLT-OP-003-verify": ("OxiLean.verify (oxilean-verify through rlt_rv.backends.oxilean)", ["OxiLean (optional)"], [],
                          "replays a serialized export; checks no Lean source"),
    "RLT-OP-003-compare": ("lean_backends.compare_engines", ["the registered engines (optional)"], [],
                           "an engine that did not run contributes no agreement"),
    "RLT-OP-003-correspond": ("rlt_sdk.correspond", [], [], "structure of exported terms only; checks no proof"),
    "RLT-OP-004": ("RLT.compare (RLT-RV-004)", ["RLT kernel", "git", "Linux user namespaces"], ["trusted subject digest"],
                   "registered cases only; the subject is trusted by its digest and still sandboxed"),
    "RLT-OP-005": ("workspace inventory, rlt_rv.integrity, recorded-digest checks", [], [],
                   "bytes and internal consistency only; replays no proof"),
}


class Unavailable(Exception):
    """A tool the obligation needs is absent or is not the pinned one."""


@dataclass
class Attempt:
    """What one execution produced. `native` is the tool's document in a small envelope, or None."""
    status: str
    detail: str | None = None
    exit: int | None = None
    native: dict | None = None
    files: dict[str, bytes] = field(default_factory=dict)
    host: dict = field(default_factory=dict)


@dataclass
class Reading:
    """A pure reading of one native document."""
    native: str | None
    stable: dict
    dimensions: dict
    normalized: dict | None = None
    open: list = field(default_factory=list)
    measurements: dict | None = None
    problem: str | None = None  # the native document contradicts itself


def dimensions(**kw) -> dict:
    return {"artifact_identity": "NOT_APPLICABLE", "proof_replay": "NOT_RUN", "statement": "NOT_ASSESSED",
            "axiom_policy": "NOT_ASSESSED", "structural_correspondence": "NOT_ASSESSED",
            "software_comparison": "NOT_ASSESSED", "source_fidelity": "NOT_ESTABLISHED",
            "physical_observation": "NOT_ESTABLISHED", **kw}


_PATCH = threading.Lock()


@contextlib.contextmanager
def observed(module, name: str, note):
    """Pass every result of module.name in this thread to `note`, leaving the call itself unchanged.

    The SDK's typed results keep a parsed document, not the process's raw output; evidence needs both."""
    with _PATCH:
        original, me = getattr(module, name), threading.get_ident()

        def call(*a, **k):
            r = original(*a, **k)
            if threading.get_ident() == me:
                note(a, r)
            return r

        setattr(module, name, call)
        try:
            yield
        finally:
            setattr(module, name, original)


class Tools:
    """Lazily located tools of one run, each held to its pinned identity."""

    def __init__(self, timeout: int, *, rlt_root=None, rlt_bin=None):
        self.timeout, self._rlt, self._args = timeout, None, (rlt_root, rlt_bin)
        self.found: dict = {}

    def rlt(self):
        from ..client import RLT
        from ..discovery import SDKError
        if self._rlt is None:
            try:
                self._rlt = RLT(*self._args, timeout=self.timeout)
                i = self._rlt.identity
                self.found["rlt"] = {"status": "PINNED", "commit": i.commit, "commit_source": i.commit_source,
                                     "tracked_files_clean": i.tracked_files_clean, "binary_sha256": i.binary_sha256}
            except SDKError as exc:
                self._rlt = exc
                self.found["rlt"] = {"status": "UNAVAILABLE", "reason": type(exc).__name__}
        if isinstance(self._rlt, Exception):
            raise Unavailable(f"RLT kernel: {type(self._rlt).__name__}: {self._rlt}")
        return self._rlt

    def oxilean(self):
        from ..discovery import SDKError
        from ..lean_backends import OxiLean
        try:
            ox = OxiLean()
        except SDKError as exc:
            self.found["oxilean"] = {"status": "UNAVAILABLE"}
            raise Unavailable(str(exc)) from None
        self.found["oxilean"] = {"status": "PINNED", "source_commit": _pins.OXILEAN_SOURCE_COMMIT,
                                 "binary_sha256": ox.backend_block()["sha256"]}
        return ox


# ---------------------------------------------------------------- RLT-OP-001, RLT-OP-002
_AUDIT_EXECUTION = {"TIMEOUT": TIMEOUT, "VERIFIED": COMPLETED, "NOT_VERIFIED": COMPLETED, "STATEMENT_MISMATCH": COMPLETED,
                    "INVALID_REQUEST": COMPLETED}


def _audit(ob: dict, tools: Tools, certificate: Path | None) -> Attempt:
    from .. import _process
    s, rlt, raw = ob["spec"], tools.rlt(), []
    kw = dict(convention=s["convention"], axiom_set=s["axiom_set"], mode=s.get("mode", "unconditional"),
              assumptions=s.get("assumptions"), id=ob["id"])
    try:
        claim = rlt.claim(s["written"], certificate=certificate, discover=certificate is None, bounds=s.get("bounds"), **kw)
    except ValueError as exc:
        return Attempt(ERROR, f"the request could not be built: {exc}")
    claim["submitted_by"] = SUBMITTER
    with observed(_process, "run", lambda a, r: raw.append(r)):
        r = rlt.audit(claim)
    files = {"claim.json": pretty(claim), "stdout.txt": raw[0].stdout, "stderr.txt": raw[0].stderr}
    c = r.certificate or {}
    if certificate is None and r.verified and c.get("origin") == "discovered":
        data = read_bounded(rlt.root / c["path"], 1 << 20, "discovered certificate")
        if sha256(data) != c["sha256"]:
            return Attempt(ERROR, "the discovered certificate changed after the kernel checked it", r.exit, files=files)
        files["certificate.rlt"] = data
    native = {"kind": "audit", "status": r.status, "exit": r.exit, "detail": r.detail, "document": r.document}
    detail = r.detail or ("; ".join(map(str, r.errors)) or None)
    return Attempt(_AUDIT_EXECUTION.get(r.status, ERROR), detail, r.exit, native, files,
                   {"milliseconds": round(r.seconds * 1000), "environment": r.environment})


def _read_audit(ob: dict, native: dict, refs: dict) -> Reading:
    from ..client import _audit_digest
    status, d = native["status"], native["document"]
    supplied = ob["workflow"] == "RLT-OP-002"
    dims = dimensions(artifact_identity="MATCH" if supplied else "NOT_APPLICABLE")
    if d is None:
        return Reading(status, {}, dims)
    k, problem = d.get("kernel") or {}, None
    if status != "DIGEST_MISMATCH" and (_audit_digest(d) != d.get("result_sha256") or d.get("status") != status):
        problem = "the recorded audit does not match its own digest or status"
    ev, disc = (d.get("evidence") or {}).get("mathematical") or {}, d.get("discovery") or {}
    cert, ax = k.get("certificate") or {}, k.get("axiom_set") or {}
    if supplied and cert and cert.get("sha256") != refs.get("certificate"):
        problem = "the audit concerns another certificate than the registered one"
    stable = {"kernel_verdict": k.get("status"), "mathematical": ev.get("status"), "discovery": disc.get("status"),
              "checked_goal": k.get("checked_goal"), "proved": k.get("proved"), "axiom_set": ax.get("id"),
              "axiom_set_sha256": ax.get("sha256"), "axioms_used": k.get("axioms_used"), "certificate_sha256": cert.get("sha256"),
              "statement_sha256": (d.get("claim") or {}).get("statement_sha256"), "replay": (d.get("replay") or {}).get("status"),
              "open_obligations": sorted(o.get("kind", "") for o in d.get("obligations") or []),
              "result_sha256": d.get("result_sha256")}
    dims["proof_replay"] = {"ACCEPT": "ACCEPTED", "REJECT": "REJECTED", "MALFORMED": "MALFORMED"}.get(k.get("status"), "NOT_RUN")
    dims["statement"] = {"VERIFIED": "MATCH", "STATEMENT_MISMATCH": "MISMATCH"}.get(status, "NOT_ASSESSED")
    opened = [f"{o.get('kind')}: {o.get('detail')}" for o in d.get("obligations") or []]
    return Reading(status, stable, dims, None, opened, None, problem)


# ---------------------------------------------------------------- RLT-OP-003
def _lean(ob: dict, tools: Tools, at: dict) -> Attempt:
    from rlt_rv.backends import engines, oxilean
    s, raw = ob["spec"], []
    if s["action"] == "correspond":
        from .. import correspond
        r = correspond(at[s["left"]], at[s["right"]], profile=s["profile"], targets=s.get("targets"))
        return Attempt(COMPLETED, None, r.exit, {"kind": "correspondence", "document": r.document})

    def keep(name):
        def note(a, r):
            if r.get("started"):
                raw.append((name, r))
        return note

    if s["action"] == "verify":
        ox = tools.oxilean()
        with observed(oxilean, "run_backend", keep("oxilean")):
            r = ox.verify(at[s["export"]], s["targets"], challenge=at[s["challenge"]] if "challenge" in s else None,
                          statement_digests=s.get("statement_digests"), permitted_axioms=s["permitted_axioms"],
                          limits={"wall_timeout_s": tools.timeout})
        doc = r.report
        status = (COMPLETED if r.assessment in model.DEFINITE["RLT-OP-003-verify"] else
                  TIMEOUT if doc["resources"].get("timed_out") else ERROR if r.assessment == "INVALID" else COMPLETED)
        detail = None if status == COMPLETED else "; ".join(f"{k}: {r.requirements[k]['detail']}" for k in r.failed + r.unresolved)[:2000]
        return Attempt(status, detail, doc["resources"].get("exit_code"), {"kind": "lean-verify", "document": doc}, _raw(raw))

    from ..lean_backends import compare_engines, nanoda_status, oxilean_status
    want = s["engines"]
    nano = next((e for e in want if e.startswith("nanoda")), None)
    variant = "patched-candidate" if nano == "nanoda-patched-candidate" else "pinned"
    status = {"oxilean": oxilean_status(), **({nano: nanoda_status(variant=variant)} if nano else {})}
    for e, x in status.items():
        tools.found[e] = {"status": "AVAILABLE" if x.available else "UNAVAILABLE"}
    missing = [e for e in want if not status[e].available]
    if set(missing) == set(want):
        raise Unavailable("; ".join(f"{e}: {status[e].detail}" for e in missing))
    with observed(engines, "run_backend", lambda a, r: r.get("started") and raw.append((f"engine-{len(raw) + 1}", r))):
        doc = compare_engines(at[s["export"]], nanoda_variant=variant if nano and nano not in missing else "pinned",
                              timeout_s=tools.timeout)
    bad = [f"{e['engine']}: {e['status']}" for e in doc["engines"] if e["engine"] in want and e["status"] not in ("completed", "refused")]
    stop = UNAVAILABLE if missing else TIMEOUT if any(b.endswith(": timeout") for b in bad) else ERROR if bad else COMPLETED
    detail = "; ".join([f"{e} did not run: {status[e].detail}" for e in missing] + bad) or None
    return Attempt(stop, detail, None, {"kind": "lean-compare", "document": doc}, _raw(raw))


def _raw(runs) -> dict:
    out = {}
    for name, r in runs:
        out[f"raw/{name}.stdout"], out[f"raw/{name}.stderr"] = r["stdout"], r["stderr"]
    return out


_SUBKIND = {"RESOURCE_LIMIT": "resource_limit", "UNSUPPORTED_FEATURE": "feature", "UNSUPPORTED_DEPENDENCY": "dependency",
            "ABSENT": "missing_evidence"}


def _outcome(spec, outcome: str, subkind: str | None = None) -> dict:
    spec.check_outcome(outcome, subkind)
    return {"outcome": outcome, **({"subkind": subkind} if subkind else {})}


def _read_verify(ob: dict, doc: dict) -> Reading:
    import hashlib

    from rlt_rv.backends import oxilean
    from rlt_rv.outcomes import for_evidence
    spec, problem = for_evidence(doc["outcome_spec"]), None
    core = {k: v for k, v in doc.items() if k not in ("resources", "report_sha256")}
    if hashlib.sha256(oxilean.canonical(core)).hexdigest() != doc.get("report_sha256") or oxilean.assess(doc) != doc["assessment"]:
        problem = "the recorded backend report does not match its own digest or requirements"
    stable = {f"requirement:{k}": v["status"] for k, v in doc["requirements"].items()}
    cells, verdicts, policies, statements = {}, [], [], []
    order = ("TIMEOUT", "UNSUPPORTED", "ERROR", "NOT_RUN")  # the registered closure precedence
    for t in ob["spec"]["targets"]:
        tr = doc["targets"].get(t)
        if tr is None:  # the run stopped before any declaration-level verdict
            late = doc["resources"].get("timed_out")
            own = close = _outcome(spec, "TIMEOUT") if late else _outcome(spec, "ERROR", "missing_evidence")
        else:
            rest = doc.get("declarations_in_closure", {}).get(t)
            if rest is None:
                own = close = _outcome(spec, "ERROR", "missing_evidence")
            else:
                own = _outcome(spec, rest[t]["common"], _SUBKIND.get(rest[t]["outcome"])) if t in rest else _outcome(spec, "PASS")
                outs = [_outcome(spec, x["common"], _SUBKIND.get(x["outcome"])) for x in rest.values()]
                if any(x["outcome"] == "FAIL" for x in outs):
                    close = _outcome(spec, "FAIL")
                elif tr["dependency_closure"]["status"] == "FAILED":
                    close = _outcome(spec, "FAIL", "undeclared_constant")
                else:
                    close = min(outs, key=lambda x: order.index(x["outcome"]), default=_outcome(spec, "PASS"))
            for k, v in tr.items():
                stable[f"requirement:{t}:{k}"] = v["status"]
            stable[f"axioms:{t}"] = (tr.get("axiom_policy") or {}).get("axioms")
            policies.append((tr.get("axiom_policy") or {}).get("status"))
            statements.append((tr.get("statement_correspondence") or {}).get("status"))
            stable[f"statement_closure_sha256:{t}"] = (tr.get("statement_correspondence") or {}).get("rlt_statement_closure_sha256")
        cells[t] = {"declaration": own, "closure": close}
        stable[f"outcome:{t}"], stable[f"closure:{t}"] = own["outcome"], close["outcome"]
        verdicts.append(close["outcome"])
    dims = dimensions(artifact_identity="MATCH")
    if verdicts and all(v == "PASS" for v in verdicts):
        dims["proof_replay"] = "ACCEPTED"
    elif "FAIL" in verdicts:
        dims["proof_replay"] = "REJECTED"
    else:
        dims["proof_replay"] = "NOT_ESTABLISHED"
    if policies:
        dims["axiom_policy"] = "FAILED" if "FAILED" in policies else "SATISFIED" if set(policies) == {"SATISFIED"} else "NOT_ASSESSED"
        dims["statement"] = "MISMATCH" if "FAILED" in statements else "MATCH" if set(statements) == {"SATISFIED"} else "NOT_ASSESSED"
    opened = [f"{k}: {v}" for k, v in stable.items() if k.startswith("requirement:") and v != "SATISFIED"]
    return Reading(doc["assessment"], stable, dims, {"spec": doc["outcome_spec"], "basis": "export_replay", "declarations": cells},
                   opened, None, problem)


def _compare_problem(doc: dict, export_sha256: str | None) -> str | None:
    """Why a comparison document cannot stand for this obligation (RLT-OXI-003, G1 and G2), or None."""
    from collections import Counter

    from rlt_rv.backends import engines
    if export_sha256 is None or doc["export"]["sha256"] != export_sha256:
        return "the recorded comparison concerns another export than the registered one"
    rows, status = doc["rows"], {e["engine"]: e["status"] for e in doc["engines"]}
    if len({r["record"] for r in rows}) != len(rows) or len(rows) != doc["export"]["records"]:
        return "the recorded comparison does not hold exactly one row per record"
    replay = [e for e in status if engines.evidence_basis(e) == engines.EXPORT_REPLAY]
    for r in rows:
        cells, close = r["cells"], r["closure"]
        if set(cells) != set(status) or set(close) != set(status):
            return f"{r['record']}: the cells do not name exactly the engines of the comparison"
        for e in status:
            own, all_ = cells[e]["outcome"], close[e]["outcome"]
            if (all_ == "PASS" and own != "PASS") or (own == "FAIL" and all_ != "FAIL"):
                return f"{r['record']}: {e} closure {all_} contradicts its own outcome {own}"
            # an aborted or timed-out Nanoda keeps the verdicts it printed before it stopped; no other partial run gives one
            if own in ("PASS", "FAIL") and status[e] != "completed" and not (e.startswith("nanoda") and status[e] in ("aborted", "timeout")):
                return f"{r['record']}: {e} gives {own} although its run is {status[e]}"
        if r["class"] != engines.classify(cells, close) or \
                r["export_replay_class"] != engines.classify({e: cells[e] for e in replay}, {e: close[e] for e in replay}):
            return f"{r['record']}: the row class is not the one its cells give"
    if doc["classes"] != dict(Counter(r["class"] for r in rows)) or doc["export_replay_classes"] != dict(Counter(r["export_replay_class"] for r in rows)):
        return "the class counts are not those of the rows"
    return None


def _read_compare(ob: dict, doc: dict, export_sha256: str | None) -> Reading:
    from rlt_rv.outcomes import for_evidence
    spec, rows = for_evidence(doc["outcome_spec"]), {r["record"]: r for r in doc["rows"]}
    ran = {e["engine"] for e in doc["engines"]}
    stable, cells, problem, absent = {}, {}, _compare_problem(doc, export_sha256), []
    for t in ob["spec"]["targets"]:
        row = rows.get(t)
        cells[t] = {}
        if row is None:
            absent.append(t)
        for e in ob["spec"]["engines"]:
            if e not in ran:
                own = close = _outcome(spec, "NOT_RUN", "engine_unavailable")
            elif row is None:
                own = close = _outcome(spec, "ERROR", "missing_evidence")
            else:
                own = _outcome(spec, row["cells"][e]["outcome"], row["cells"][e].get("subkind"))
                close = _outcome(spec, row["closure"][e]["outcome"], row["closure"][e].get("subkind"))
            cells[t][e] = {"declaration": own, "closure": close}
            stable[f"outcome:{e}:{t}"], stable[f"closure:{e}:{t}"] = own["outcome"], close["outcome"]
        stable[f"class:{t}"], stable[f"export_replay_class:{t}"] = (row or {}).get("class"), (row or {}).get("export_replay_class")
    flat = [c["closure"]["outcome"] for t in cells.values() for c in t.values()]
    replay = "ACCEPTED" if set(flat) == {"PASS"} else "REJECTED" if set(flat) == {"FAIL"} else "NOT_ESTABLISHED"
    opened = [f"{e} did not run" for e in ob["spec"]["engines"] if e not in ran] + [f"{t}: not a record of the export" for t in absent]
    opened += [f"{e['engine']}: the build is unidentified (no build record)" for e in doc["engines"]
               if e["engine"] in ob["spec"]["engines"] and (e.get("identity") or {}).get("variant") == "unidentified"]
    return Reading("COMPARED", stable, dimensions(artifact_identity="MATCH", proof_replay=replay),
                   {"spec": doc["outcome_spec"], "basis": "export_replay", "declarations": cells}, opened, None, problem)


def _read_correspondence(doc: dict) -> Reading:
    from rlt_rv.correspondence.result import ResultError, check_result
    problem = None
    try:
        check_result(doc)
    except ResultError as exc:
        problem = f"the recorded correspondence result is inconsistent: {exc}"
    rows = doc["declarations"]

    def named(*st):
        return sorted(r["name"] for r in rows if set(r["levels"].values()) & set(st))

    stable = {"profile": doc["profile"], "compared": (doc["scope"] or {}).get("compared"), "different": named("DIFFERENT", "ABSENT"),
              "not_established": named("NOT_ESTABLISHED"), "error_code": (doc["error"] or {}).get("code"),
              "result_sha256": doc["result_sha256"]}
    return Reading(doc["status"], stable, dimensions(artifact_identity="MATCH", structural_correspondence=doc["status"]), None,
                   [f"{k.replace('_', ' ')}: {v}" for k, v in doc["boundaries"].items()], None, problem)


# ---------------------------------------------------------------- RLT-OP-004
def _compare(ob: dict, tools: Tools, at: dict, trusted) -> Attempt:
    from rlt_rv.compare import sandbox
    exp, raw = at[ob["spec"]["experiment"]], []
    data = exp.read_bytes()
    if sha256(data) not in trusted:
        return Attempt(NOT_RUN, f"subject code not authorized: name the experiment's SHA-256 {sha256(data)} as a trusted subject")
    rlt = tools.rlt()
    files: dict = {}
    with tempfile.TemporaryDirectory(prefix="rlt-ws-cmp-") as td:
        with observed(sandbox, "run_isolated", lambda a, r: raw.append((Path(a[0]).name, r))):
            r = rlt.compare(exp, Path(td) / "out", allow_exec=True)
        for p in sorted((Path(td) / "out").rglob("*")):
            if p.is_file():
                files["assessment/" + p.relative_to(Path(td) / "out").as_posix()] = p.read_bytes()
        source = None
        if r.status != "INVALID":
            source = _source_diff(parse(data, "experiment"), exp.parent, Path(td) / "diff")
    for name, x in raw:
        name = "isolation-probe" if name.startswith("rv-probe-") else name  # its directory name is random
        files[f"raw/{name}.stdout"], files[f"raw/{name}.stderr"] = x.stdout, x.stderr
    reason = "; ".join(r.reasons)
    status = COMPLETED if r.status != "INVALID" else UNAVAILABLE if reason.startswith("IsolationUnavailable") else ERROR
    a = {k: v for k, v in r.assessment.items() if k != "timing"}
    if status != COMPLETED:
        a["experiment"] = None  # the refusal names a temporary path
        a.pop("assessment_sha256", None)
    return Attempt(status, None if status == COMPLETED else reason, r.exit,
                   {"kind": "comparison", "document": a, "source_diff": source}, files)


def _source_diff(exp: dict, base: Path, work: Path) -> dict:
    """Lines the correction touched, from the two registered trees (exported by RLT-RV-004's own code)."""
    from rlt_rv.compare.runner import materialize
    work.mkdir()
    materialize(base / exp["subject"]["bundle"]["path"], exp["subject"], work)
    tree = {s: {p.relative_to(work / "src" / s).as_posix(): p.read_bytes() for p in sorted((work / "src" / s).rglob("*")) if p.is_file()}
            for s in ("baseline", "candidate")}
    changed, same = [], 0
    for name in sorted(set(tree["baseline"]) | set(tree["candidate"])):
        a, b = tree["baseline"].get(name), tree["candidate"].get(name)
        if a == b:
            same += 1
            continue
        la, lb = (a or b"").splitlines(keepends=True), (b or b"").splitlines(keepends=True)
        added = removed = 0
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes():
            if op != "equal":
                added, removed = added + j2 - j1, removed + i2 - i1
        changed.append({"path": name, "lines_added": added, "lines_removed": removed})
    return {"files_changed": changed, "files_unchanged": same}


def blast_radius(a: dict, source: dict | None) -> dict:
    """What a correction changed and what it left alone, measured on the registered cases."""
    def seen(x):
        return (x["observed"], x["reason"], x["exit"], x["observed_sha256"])

    cases = a["cases"]
    moved = [c for c in cases if seen(c["baseline"]) != seen(c["candidate"])]
    out = {c["id"]: (c["baseline"]["observed"], c["candidate"]["observed"]) for c in cases}
    controls = [c for c in cases if c["kind"] != "counterexample"]
    return {"cases": len(cases), "cases_changed": [c["id"] for c in moved],
            "cases_corrected": [i for i, o in out.items() if o == ("FAIL", "PASS")],
            "cases_regressed": [i for i, (b, c) in out.items() if b == "PASS" and c != "PASS"],
            "unchanged_controls": [c["id"] for c in controls if c not in moved],
            "controls_with_changed_observation": [c["id"] for c in controls if c in moved],
            "source": source, "scope": "the registered cases and the two registered source trees; nothing beyond them was measured"}


def _read_comparison(native: dict) -> Reading:
    from rlt_rv.compare.assess import assessment_digest
    a = native["document"]
    status = a["overall"]["status"]
    dims = dimensions(artifact_identity="MATCH", software_comparison=status)
    if status == "INVALID":
        return Reading(status, {}, dims, None, list(a["overall"]["reasons"]))
    problem = None if assessment_digest(a) == a.get("assessment_sha256") else "the recorded assessment does not match its own digest"
    m = blast_radius(a, native["source_diff"])
    stable = {"assessment_sha256": a["assessment_sha256"],
              **{k: m[k] for k in ("cases_changed", "cases_corrected", "cases_regressed", "unchanged_controls",
                                   "controls_with_changed_observation")},
              "source_files_changed": [f["path"] for f in m["source"]["files_changed"]],
              "source_files_unchanged": m["source"]["files_unchanged"],
              "source_lines_added": sum(f["lines_added"] for f in m["source"]["files_changed"]),
              "source_lines_removed": sum(f["lines_removed"] for f in m["source"]["files_changed"])}
    for r in a["requirements"]:
        for k in ("defect", "correction", "regression"):
            stable[f"{k}:{r['id']}"] = r[k]
        stable[f"mathematical:{r['id']}"] = r["mathematical"]["status"]
    for k, v in a["controls"].items():
        stable[f"control:{k}"] = v["status"]
    for c in a["cases"]:
        stable[f"case:{c['id']}"] = [c["baseline"]["observed"], c["candidate"]["observed"]]
    return Reading(status, stable, dims, None, ["universal correctness: NOT_ESTABLISHED"], m, problem)


# ---------------------------------------------------------------- RLT-OP-005
def _inventory(ob: dict, at: dict, states: dict) -> Attempt:
    from rlt_rv.compare.assess import assessment_digest
    from rlt_rv.correspondence.result import ResultError, check_result
    from rlt_rv.integrity import parse_checksum_text

    from ..client import _audit_digest
    from ._io import WorkspaceError
    s = ob["spec"]
    doc: dict = {"artifacts": {i: {k: states[i][k] for k in ("path", "role", "status", "registered_sha256", "observed_sha256")}
                               for i in s["artifacts"]}, "checksums": None, "saved_results": {}}
    if "checksums" in s:
        c = s["checksums"]
        if states[c]["status"] != "MATCH":
            doc["checksums"] = {"list": c, "status": states[c]["status"]}
        else:
            entries, unparsed = parse_checksum_text(at[c].read_text(encoding="utf-8", errors="replace"))
            base = states[c]["path"].rsplit("/", 1)[0]
            by_path = {v["path"]: v for v in states.values()}
            rows = {"verified": [], "mismatch": [], "missing": []}
            for d, name in entries:
                x = by_path.get(f"{base}/{name.removeprefix('./')}")  # a name outside the registered artifacts is missing
                seen = x and x["observed_sha256"]
                rows["missing" if not seen else "verified" if seen == d else "mismatch"].append(name)
            doc["checksums"] = {"list": c, "status": "MATCH", "unparsed_lines": len(unparsed),
                                **{k: sorted(set(v)) for k, v in rows.items()}}
    for x in s.get("saved_results", []):
        i = x["artifact"]
        if states[i]["status"] != "MATCH":
            doc["saved_results"][i] = {"kind": x["kind"], "digest": "NOT_CHECKED"}
            continue
        try:
            d = parse(at[i].read_bytes(), i)
            if x["kind"] == "correspondence":
                check_result(d)
                ok = True
            else:
                ok = (_audit_digest(d) == d["result_sha256"] if x["kind"] == "audit" else assessment_digest(d) == d["assessment_sha256"])
        except (WorkspaceError, ResultError, KeyError, TypeError, AttributeError):
            ok = False
        doc["saved_results"][i] = {"kind": x["kind"], "digest": "CONSISTENT" if ok else "INCONSISTENT", "proof_replay": "NOT_RUN"}
    return Attempt(COMPLETED, None, None, {"kind": "inventory", "document": doc})


def _read_inventory(doc: dict) -> Reading:
    st = {a["status"] for a in doc["artifacts"].values()}
    c, saved = doc["checksums"], doc["saved_results"]
    if c:
        st |= {c["status"]} | ({"MISMATCH"} if c.get("mismatch") or c.get("unparsed_lines") else set()) | ({"MISSING"} if c.get("missing") else set())
    st |= {"MISMATCH" for x in saved.values() if x["digest"] == "INCONSISTENT"} | {"MISSING" for x in saved.values() if x["digest"] == "NOT_CHECKED"}
    native = "INVENTORY_ALTERED" if "MISMATCH" in st else "INVENTORY_INCOMPLETE" if "MISSING" in st else "INVENTORY_COMPLETE"
    stable = {f"artifact:{i}": a["status"] for i, a in doc["artifacts"].items()}
    stable["checksums"] = c and {k: c.get(k) for k in ("status", "verified", "mismatch", "missing", "unparsed_lines")}
    stable.update({f"saved_result:{i}": x["digest"] for i, x in saved.items()})
    opened = [f"artifact {i}: {a['status']}" for i, a in doc["artifacts"].items() if a["status"] != "MATCH"]
    opened += [f"saved result {i}: digest {x['digest']}; its proof was not replayed" for i, x in saved.items()]
    worst = "MISMATCH" if "MISMATCH" in st else "MISSING" if "MISSING" in st else "MATCH"
    return Reading(native, stable, dimensions(artifact_identity=worst), None, opened)


# ---------------------------------------------------------------- dispatch
def execute(ob: dict, tools: Tools, at: dict, states: dict, trusted, certificate: Path | None) -> Attempt:
    """Run one obligation on staged, digest-checked copies. Failures of any kind become a typed attempt."""
    w, t0 = ob["workflow"], time.monotonic()
    try:
        if w in ("RLT-OP-001", "RLT-OP-002"):
            a = _audit(ob, tools, certificate)
        elif w == "RLT-OP-003":
            a = _lean(ob, tools, at)
        elif w == "RLT-OP-004":
            a = _compare(ob, tools, at, trusted)
        else:
            a = _inventory(ob, at, states)
    except Unavailable as exc:
        a = Attempt(UNAVAILABLE, str(exc))
    except Exception as exc:  # an adapter failure is an execution error, recorded, never a verdict
        a = Attempt(ERROR, f"{type(exc).__name__}: {exc}"[:2000])
    a.host.setdefault("milliseconds", round((time.monotonic() - t0) * 1000))
    for n, data in a.files.items():
        if len(data) > MAX_RAW and n.startswith(("raw/", "stdout", "stderr")):  # bounded, and said so
            a.host.setdefault("truncated", []).append({"path": n, "bytes": len(data), "sha256": sha256(data)})
            a.files[n] = data[:MAX_RAW]
    return a


def interpret(ob: dict, native: dict | None, refs: dict, status: str = NOT_RUN) -> Reading:
    """The reading of a native document; `refs` holds the registered digests the document must concern.

    Without a document there is no observation: `status`, the execution status, says why."""
    if native is None:
        stable, cells = {}, None
        if model.kind(ob) in ("RLT-OP-003-verify", "RLT-OP-003-compare"):
            from rlt_rv.outcomes import load_spec
            spec = load_spec()
            o = _outcome(spec, *{UNAVAILABLE: ("NOT_RUN", "engine_unavailable"), ERROR: ("ERROR", "execution_failure"),
                                 TIMEOUT: ("TIMEOUT",)}.get(status, ("NOT_RUN",)))
            none = {"declaration": o, "closure": o}
            engines = ob["spec"].get("engines")
            cells = {"spec": spec.identity(), "basis": "export_replay",
                     "declarations": {t: {e: none for e in engines} if engines else none for t in ob["spec"]["targets"]}}
        return Reading(None, stable, dimensions(), cells)
    from ._io import WorkspaceError
    try:
        return _read(ob, native, refs)
    except WorkspaceError:
        raise
    except Exception as exc:  # a native document no tool would have written: refused, never half-read
        raise WorkspaceError("NATIVE_MALFORMED", f"obligation {ob['id']}: unreadable native document ({type(exc).__name__}: {exc})") from None


def _read(ob: dict, native: dict, refs: dict) -> Reading:
    k, d = native["kind"], native["document"]
    if k == "audit":
        r = _read_audit(ob, native, refs)
    elif k == "lean-verify":
        r = _read_verify(ob, d)
    elif k == "lean-compare":
        r = _read_compare(ob, d, refs.get("certificate"))  # the first registered input, here the export
    elif k == "correspondence":
        r = _read_correspondence(d)
    elif k == "comparison":
        r = _read_comparison(native)
    else:
        r = _read_inventory(d)
    want = {"RLT-OP-001": "audit", "RLT-OP-002": "audit", "RLT-OP-003-verify": "lean-verify", "RLT-OP-003-compare": "lean-compare",
            "RLT-OP-003-correspond": "correspondence", "RLT-OP-004": "comparison", "RLT-OP-005": "inventory"}[model.kind(ob)]
    if k != want:
        r.problem = f"the native document is a {k}, the workflow produces a {want}"
    return r


def stable_digest(r: Reading) -> str:
    return digest({"native": r.native, **r.stable})
