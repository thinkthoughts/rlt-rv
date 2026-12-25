"""Requests, engine runs, target statuses and evidence of RLT-OXI-003.

:func:`run` keeps what each program printed. :func:`_assemble` derives every result from those raw bytes,
through the accepted adapters. :func:`check` calls the same function on recorded bytes and requires an
identical document, so no result in the evidence is believed because it is written there.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
import threading
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from ..backends import engines, lean_export, nanoda, oxilean
from ..backends.oxilean import canonical, sha256_file
from ..strictjson import loads as strict_loads

REQUEST_FORMAT = "rlt-rv/cross-kernel-request/1"
EVIDENCE_FORMAT = "rlt-rv/cross-kernel-evidence/1"
PROFILES_FORMAT = "rlt-rv/engine-profiles/1"
ACCEPTED, REJECTED, DISAGREEMENT, NOT_ESTABLISHED, INCOMPLETE, INVALID = (
    "ACCEPTED", "REJECTED", "DISAGREEMENT", "NOT_ESTABLISHED", "INCOMPLETE", "INVALID")
STATUSES = (DISAGREEMENT, REJECTED, NOT_ESTABLISHED, INCOMPLETE, ACCEPTED)  # the first that any target has is the overall one
EXIT = {ACCEPTED: 0, REJECTED: 1, DISAGREEMENT: 1, NOT_ESTABLISHED: 1, INCOMPLETE: 3, INVALID: 2}
LIMITS = {"timeout_s": 900, "memory_mib": 4096}
LISTED = 50
TRUST_BOUNDARY = ("The engines read the same bytes. Their agreement shows neither that the export matches its source nor that a "
                  "kernel is correct. A rejection concerns the proof and leaves the statement undecided.")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_PROFILES = Path(__file__).resolve().parents[1] / "data" / "engine-profiles-1.json"
_SEAM = threading.Lock()


class RequestInvalid(ValueError):
    """The request breaks a rule; nothing was run."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tool_sha256() -> str:
    """One digest over the code that turns raw output into results."""
    files = [Path(__file__), _PROFILES] + [Path(m.__file__) for m in (engines, lean_export, nanoda, oxilean, engines._spec_mod)]
    return _sha("\n".join(f"{p.name} {sha256_file(p)}" for p in files).encode())


def load_profiles(profiles: dict | None = None) -> tuple[dict, bool]:
    registered = strict_loads(_PROFILES.read_bytes())
    return (registered, True) if profiles is None else (profiles, canonical(profiles) == canonical(registered))


# ------------------------------------------------------------------ request
def validate_request(req, profiles: dict | None = None) -> None:
    prof, _ = load_profiles(profiles)

    def need(cond, msg):
        if not cond:
            raise RequestInvalid(msg)

    def names(v):
        return isinstance(v, list) and all(isinstance(x, str) and x for x in v) and len(set(v)) == len(v)

    need(isinstance(req, dict), "request: expected an object")
    want = {"format", "id", "export", "targets", "engines", "permitted_axioms", "scope"}
    extra = set(req) - want - {"reported_axioms", "limits"}
    need(want <= set(req) and not extra, f"request: missing {sorted(want - set(req))}, unknown {sorted(extra)}")
    need(req["format"] == REQUEST_FORMAT, f"request.format must be {REQUEST_FORMAT}")
    need(isinstance(req["id"], str) and req["id"], "request.id")
    x = req["export"]
    need(isinstance(x, dict) and set(x) == {"path", "sha256"} and isinstance(x["path"], str)
         and isinstance(x["sha256"], str) and _HEX64.fullmatch(x["sha256"]), "export needs path and sha256")
    need(isinstance(req["targets"], list) and req["targets"], "targets must be a non-empty list")
    for t in req["targets"]:
        need(isinstance(t, dict) and {"name"} <= set(t) <= {"name", "statement_closure_sha256"} and isinstance(t["name"], str)
             and _HEX64.fullmatch(str(t.get("statement_closure_sha256", "0" * 64))), "target needs a name and at most a statement digest")
    need(names([t["name"] for t in req["targets"]]), "targets must be distinct")
    need(names(req["permitted_axioms"]), "permitted_axioms must be distinct names")
    need(lean_export.SORRY_AXIOM not in req["permitted_axioms"], "sorryAx admits any statement and cannot be permitted")
    need(req["scope"] in ("full", "kernel"), "scope must be full or kernel")
    rep = req.get("reported_axioms", {})
    need(isinstance(rep, dict) and set(rep) <= {t["name"] for t in req["targets"]} and all(names(v) for v in rep.values()),
         "reported_axioms must map targets to distinct names")
    lim = req.get("limits", {})
    need(isinstance(lim, dict) and set(lim) <= set(LIMITS) and all(type(v) is int and v > 0 for v in lim.values()), "limits")
    eng = req["engines"]
    need(isinstance(eng, dict) and eng, "engines must name at least one engine")
    families = Counter()
    for n, e in eng.items():
        need(n not in prof.get("ineligible", {}), f"engine {n}: {prof.get('ineligible', {}).get(n)}")
        need(n in prof["engines"], f"engine {n} has no registered profile")
        need(isinstance(e, dict) and set(e) == {"role", "executable_sha256"} and isinstance(e["executable_sha256"], str)
             and _HEX64.fullmatch(e["executable_sha256"]), f"engine {n} needs a role and executable_sha256, pinned by the requester")
        need(e["role"] in ("required", "optional"), f"engine {n}: role")
        families[prof["engines"][n]["family"]] += 1
    twice = sorted(f for f, c in families.items() if c > 1)
    need(not twice, f"engines of the same family are not independent: {twice}")
    need(any(e["role"] == "required" for e in eng.values()), "at least one engine must be required")


# ------------------------------------------------------------------ identity
def _identity(profile: dict, pin: str, exe_sha: str | None, record: bytes | None, observed: str | None) -> tuple[str, str]:
    """(status, detail), from recorded facts only. `observed` is what the program itself contradicted, if anything."""
    if exe_sha is None:
        return "ABSENT", "no executable was supplied"
    if exe_sha != pin:
        return "MISMATCH", f"executable {exe_sha} differs from the pinned {pin}"
    if profile.get("build_record"):
        if record is None:
            return "NOT_ESTABLISHED", f"no {profile['build_record']} beside the executable"
        try:
            doc = strict_loads(record)
        except ValueError as exc:
            return "MISMATCH", f"build record unreadable: {exc}"
        want = {**profile["pins"], "executable_sha256": exe_sha}
        diff = sorted(k for k, v in want.items() if not isinstance(doc, dict) or k not in doc or doc[k] != v)
        if diff:
            return "MISMATCH", f"build record differs from the registered profile on {diff}"
    if observed:
        return "MISMATCH", observed
    return "ESTABLISHED", "pinned digest" + (" and registered build record" if profile.get("build_record") else "")


def _self_report(profile: dict, exe: Path, record: Path) -> str | None:
    """Ask the already pinned program, or its bytes, whether they contradict the build record."""
    pins = profile["pins"]
    if profile["protocol"] == "oxilean-report":
        r = oxilean.check_identity({"executable": str(exe), "sha256": sha256_file(exe), "version": pins["version"],
                                    "lean4export_commit": pins["lean4export_commit"],
                                    "source": {"commit": pins["source_commit"], "cargo_lock_sha256": pins["cargo_lock_sha256"],
                                               "rust_toolchain": pins["rust_toolchain"]}, "provenance": str(record)})
        return None if r["status"] == oxilean.SATISFIED else r["detail"]
    if profile["family"] == "nanoda":
        try:
            nanoda.identify(exe, record)
        except nanoda.NanodaIdentityError as exc:
            return str(exc).replace(str(exe), "<executable>").replace(str(record), "<build record>")
    return None


# ------------------------------------------------------------------ engine runs
@contextmanager
def _seam(fn):
    """The accepted adapters start programs through engines.run_backend; `fn` stands there meanwhile."""
    with _SEAM:
        kept, engines.run_backend = engines.run_backend, fn
        try:
            yield kept
        finally:
            engines.run_backend = kept


def _adapter(protocol: str, name: str, exe: str, export: str, exp, lim: dict):
    if protocol == "oxilean-report":
        return engines.run_oxilean(exe, export, exp, timeout_s=lim["timeout_s"], memory_mib=lim["memory_mib"])
    if protocol == "declaration-lines":
        return engines.run_nanoda(exe, export, exp, timeout_s=lim["timeout_s"], memory_mib=lim["memory_mib"], name=name)
    if protocol != "whole-file":
        raise RequestInvalid(f"engine {name}: unknown protocol {protocol!r}")
    r = engines.run_backend([exe, export], wall_timeout_s=lim["timeout_s"], memory_mib=lim["memory_mib"])
    if not r["started"]:
        c, status = engines.cell("ERROR", None, r["error"], "execution_failure"), "failed"
    elif r["timed_out"]:
        c, status = engines.cell("TIMEOUT", None, f"killed after {lim['timeout_s']} s"), "timeout"
    else:  # an exit status names no declaration (specification v1.0.0, evidence_rule)
        c, status = engines.cell("ERROR", f"exit {r['exit_code']}", "a whole-file result names no declaration", "missing_evidence"), "completed"
    return engines.EngineRun(name, status, f"exit {r.get('exit_code')}", {rec: dict(c) for rec, _ in exp.records})


def _capture(profile: dict, name: str, exe: Path, export: Path, exp, lim: dict) -> dict:
    """Run one identified program once, on its own copy of the export, and keep what it gave."""
    got: dict = {}

    def recorder(argv, **kw):
        got.update(oxilean.run_backend(argv, **kw))
        return dict(got)

    with tempfile.TemporaryDirectory(prefix="rlt-ck-") as td:
        copy = Path(td) / "export.ndjson"
        copy.write_bytes(export.read_bytes())
        before = (sha256_file(exe), sha256_file(copy))
        with _seam(recorder):
            _adapter(profile["protocol"], name, str(exe), str(copy), exp, lim)
        changed = [w for w, p, b in (("executable", exe, before[0]), ("export", copy, before[1])) if not p.is_file() or sha256_file(p) != b]
        if before[1] != exp.sha256:
            changed.append("export copy")
    return {"process": {k: got.get(k) for k in ("started", "error", "exit_code", "timed_out", "wall_s", "max_rss_kib_children")} | {"changed": changed},
            "stdout": got.get("stdout", b""), "stderr": got.get("stderr", b"")}


def _cells(profile: dict, name: str, export: str, exp, lim: dict, identity: str, cap: dict | None):
    """The adapter's reading of recorded raw output. Without an identified run there is no kernel outcome."""
    def every(status, detail, *c):
        return engines.EngineRun(name, status, detail, {rec: engines.cell(c[0], None, detail, c[1]) for rec, _ in exp.records})

    if identity != "ESTABLISHED":
        return every("not_run", f"identity {identity}", "NOT_RUN", "engine_unavailable")
    if cap is None:
        return every("failed", "no recorded run", "ERROR", "execution_failure")
    if cap["process"]["changed"]:
        return every("failed", f"{' and '.join(cap['process']['changed'])} changed during the run", "ERROR", "execution_failure")
    r = {**cap["process"], "stdout": cap["stdout"], "stderr": cap["stderr"]}
    with _seam(lambda argv, **kw: dict(r)):
        return _adapter(profile["protocol"], name, name, export, exp, lim)


# ------------------------------------------------------------------ assessment
def _word(c: dict) -> str:
    return c["outcome"] + (f"/{c['subkind']}" if c.get("subkind") else "")


def _target(t: dict, req: dict, exp, runs: dict, closures: dict, registered: bool) -> dict:
    name, scope = t["name"], req["scope"]
    if name not in exp.declarations:
        return {"status": NOT_ESTABLISHED, "reasons": ["target is not declared in the export"], "open": [], "record": None, "engines": {},
                "not_covered_by": sorted(runs), "axioms": None, "statement": None, "closure_declarations": 0}
    rec = exp.record_of(name)
    members, missing = exp.closure({name})
    close = {e: closures[e][rec] for e in runs}
    out = {e: c["outcome"] for e, c in close.items()}
    accepts, rejects = sorted(e for e in out if out[e] == "PASS"), sorted(e for e in out if out[e] == "FAIL")
    lacking = sorted(e for e, x in req["engines"].items() if x["role"] == "required" and out[e] != "PASS")
    # known violations count in every scope
    axioms, violated, opened = sorted(exp.axioms_in(members)), [], []
    if exp.declarations[name].kind == "axiom":
        violated.append("declared as an axiom: there is no proof to check")
    unsafe = sorted(n for n in members if exp.declarations[n].unsafe or exp.declarations[n].partial)
    if unsafe:
        violated.append(f"rests on unsafe or partial declarations: {unsafe[:LISTED]}")
    if lean_export.SORRY_AXIOM in axioms:
        violated.append("rests on sorryAx, an admitted proof")
    foreign = sorted(set(axioms) - set(req["permitted_axioms"]) - {lean_export.SORRY_AXIOM})
    if foreign:
        violated.append(f"rests on axioms outside the permitted set: {foreign}")
    told = req.get("reported_axioms", {}).get(name)
    if told is not None and set(told) != set(axioms):
        violated.append(f"reported axioms {sorted(told)} differ from those the closure holds {axioms}")
    digest, undeclared = exp.statement_closure_sha256(name)
    want = t.get("statement_closure_sha256")
    statement = "NOT_REGISTERED" if want is None else "NOT_ESTABLISHED" if undeclared else "MATCH" if want == digest else "DIFFERS"
    if want is not None and statement != "MATCH":
        violated.append(f"statement {statement}: registered {want}, computed {digest}")
    # what stays open; scope kernel is the user's choice to leave these out, and the evidence shows them either way
    if want is None:
        opened.append("no registered statement digest")
    opened.append("axioms are recognised by name only until RV-DEV-017 is accepted")
    opened.append("dependencies of literals are NOT_ASSESSED until RV-DEV-018 is accepted")
    if accepts and rejects:
        status, why = DISAGREEMENT, [f"accepted by {accepts}, rejected by {rejects}"]
    elif rejects:
        status, why = REJECTED, [f"proof or a dependency rejected by {rejects}"]
    elif violated:
        status, why = NOT_ESTABLISHED, []
    elif lacking:
        status, why = INCOMPLETE, [f"{e}: {_word(close[e])}" for e in lacking]
    elif not registered:
        status, why = INCOMPLETE, ["an engine profile is not registered"]
    elif scope == "full" and opened:
        status, why = INCOMPLETE, list(opened)
    else:
        status, why = ACCEPTED, []
    return {"status": status, "reasons": why + violated, "open": opened, "record": rec,
            "engines": {e: {"local": _word(runs[e].records[rec]), "closure": _word(close[e])} for e in runs},
            "not_covered_by": sorted(e for e in out if out[e] not in ("PASS", "FAIL")), "axioms": axioms,
            "statement": {"status": statement, "computed_closure_sha256": digest},
            "closure_declarations": len(members), "undeclared": sorted(missing)[:LISTED]}


def _assemble(req: dict, export: Path, captures: dict, prof: dict, registered: bool) -> dict:
    """The whole evidence document, from the request, the export and the recorded raw facts."""
    exp = lean_export.read(str(export))
    lim = {**LIMITS, **req.get("limits", {})}
    runs, rows = {}, []
    for n in sorted(req["engines"]):
        p, e, c = prof["engines"][n], req["engines"][n], captures[n]
        status, detail = _identity(p, e["executable_sha256"], c["executable_sha256"], c["record"], c["observed"])
        r = runs[n] = _cells(p, n, "<export>", exp, lim, status, c["run"])
        tally = Counter(_word(x) for x in r.records.values())
        gap = [k for k, x in r.records.items() if x["outcome"] not in ("PASS", "FAIL")]
        rows.append({"engine": n, "role": e["role"], "family": p["family"], "evidence_basis": engines.EXPORT_REPLAY,
                     "identity": {"status": status, "detail": detail, "executable_sha256": c["executable_sha256"], "observed": c["observed"],
                                  "build_record_sha256": None if c["record"] is None else _sha(c["record"]),
                                  "build": "ACCEPTED_BUILD" if c["executable_sha256"] in p.get("accepted_builds", ()) else "OTHER_BUILD"},
                     "run": {"status": r.status, "detail": r.detail}, "process": c["run"] and c["run"]["process"],
                     "raw": c["run"] and {k: _sha(c["run"][k]) for k in ("stdout", "stderr")},
                     "coverage": {"records": len(exp.records), "with_verdict": len(exp.records) - len(gap), "outcomes": dict(sorted(tally.items())),
                                  "uncovered": gap[:LISTED], "uncovered_truncated": len(gap) > LISTED}})
    closures = {n: engines.closure_outcomes(exp, r) for n, r in runs.items()}
    records = {rec: {"kind": kind, "class": engines.classify({n: runs[n].records[rec] for n in runs}, {n: closures[n][rec] for n in runs}),
                     "engines": {n: {"local": runs[n].records[rec], "closure": closures[n][rec]} for n in runs}} for rec, kind in exp.records}
    targets = {t["name"]: _target(t, req, exp, runs, closures, registered) for t in req["targets"]}
    counts = Counter(t["status"] for t in targets.values())
    overall = next(s for s in STATUSES if counts[s])
    raw = export.read_bytes()
    doc = {"format": EVIDENCE_FORMAT, "format_status": "PROVISIONAL", "id": req["id"], "scope": req["scope"],
           "request_sha256": _sha(canonical(req)), "outcome_spec": engines.spec().identity(), "tool_sha256": tool_sha256(),
           "profiles": {"sha256": _sha(canonical(prof)), "registered": registered},
           "export": {"sha256": exp.sha256, "size_bytes": exp.size_bytes, "records": len(exp.records), "lean_version": exp.lean_version,
                      "format": exp.format_version},
           "limits": lim, "engines": rows, "records": records, "classes": dict(sorted(Counter(r["class"] for r in records.values()).items())),
           "dependencies": {"assessment": "NOT_ASSESSED", "gate": "RV-DEV-018", "literals_in_export": b'"natVal"' in raw or b'"strVal"' in raw},
           "targets": targets, "target_counts": dict(sorted(counts.items())), "status": overall, "exit": EXIT[overall],
           "trust_boundary": TRUST_BOUNDARY}
    return doc


def _pretty(doc) -> bytes:
    return (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


# ------------------------------------------------------------------ run
def run(req: dict, executables: dict, out, *, base=".", profiles: dict | None = None) -> dict:
    """Run a request and write its evidence directory. Raises RequestInvalid before anything is run."""
    prof, registered = load_profiles(profiles)
    validate_request(req, profiles)
    unknown = sorted(set(executables) - set(req["engines"]))
    if unknown:
        raise RequestInvalid(f"executables for engines the request leaves out: {unknown}")
    export, out = (Path(base) / req["export"]["path"]).resolve(), Path(out)
    if not export.is_file() or sha256_file(export) != req["export"]["sha256"]:
        raise RequestInvalid("the export is missing or differs from its registered digest")
    try:
        exp = lean_export.read(str(export))
    except lean_export.ExportError as exc:
        raise RequestInvalid(f"the export is unreadable: {exc}") from None
    out.mkdir(parents=True)
    files, captures = {"request.json": _pretty(req)}, {}
    for n in sorted(req["engines"]):
        p, pin = prof["engines"][n], req["engines"][n]["executable_sha256"]
        exe = Path(executables[n]).resolve() if n in executables else None
        exe = exe if exe is not None and exe.is_file() else None
        rec = exe.parent / p["build_record"] if exe and p.get("build_record") else None
        c = captures[n] = {"executable_sha256": exe and sha256_file(exe), "record": rec.read_bytes() if rec and rec.is_file() else None,
                           "observed": None, "run": None}
        if _identity(p, pin, c["executable_sha256"], c["record"], None)[0] == "ESTABLISHED":
            c["observed"] = _self_report(p, exe, rec) if rec else None
            if not c["observed"]:
                c["run"] = _capture(p, n, exe, export, exp, {**LIMITS, **req.get("limits", {})})
        if c["record"] is not None:
            files[f"raw/{n}.build-record.json"] = c["record"]
        if c["run"]:
            files[f"raw/{n}.stdout"], files[f"raw/{n}.stderr"] = c["run"]["stdout"], c["run"]["stderr"]
    if sha256_file(export) != req["export"]["sha256"]:  # results are derived from the registered bytes only
        raise RequestInvalid("the registered export changed during the run; no evidence was written")
    doc = _assemble(req, export, captures, prof, registered)
    files["evidence.json"] = _pretty(doc)
    seal(out, files)
    return doc


def seal(out: Path, files: dict) -> None:
    for rel, data in files.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes(data)
    (out / "SHA256SUMS").write_text("".join(f"{_sha(d)}  {r}\n" for r, d in sorted(files.items())))


# ------------------------------------------------------------------ check
def check(directory, req: dict, *, base=".", profiles: dict | None = None) -> dict:
    """Is this evidence what its raw output gives, for this request and this export? Runs no kernel."""
    d, problems = Path(directory), []

    def result(doc=None):
        return {"status": "REFUSED" if problems else "CONSISTENT", "problems": problems,
                "evidence_status": None if problems or doc is None else doc["status"], "evidence_exit": None if problems or doc is None else doc["exit"]}

    try:
        prof, registered = load_profiles(profiles)
        validate_request(req, profiles)
        found = {p.relative_to(d).as_posix(): p for p in d.rglob("*") if p.is_symlink() or not p.is_dir()}
        if any(p.is_symlink() for p in found.values()):
            raise ValueError("the evidence holds a symbolic link")
        listed = {}
        for line in (d / "SHA256SUMS").read_text().splitlines():
            digest, rel = line.split("  ", 1)
            if rel in listed:
                raise ValueError(f"SHA256SUMS lists {rel} twice")
            listed[rel] = digest
        if set(listed) != set(found) - {"SHA256SUMS"}:
            raise ValueError(f"files and SHA256SUMS differ: {sorted(set(listed) ^ (set(found) - {'SHA256SUMS'}))}")
        data = {r: p.read_bytes() for r, p in found.items() if r != "SHA256SUMS"}
        bad = sorted(r for r in data if _sha(data[r]) != listed[r])
        if bad:
            raise ValueError(f"digest differs: {bad}")
        doc = strict_loads(data["evidence.json"])
        if canonical(strict_loads(data["request.json"])) != canonical(req) or doc.get("request_sha256") != _sha(canonical(req)):
            raise ValueError("the evidence was made for another request")
        export = (Path(base) / req["export"]["path"]).resolve()
        if not export.is_file() or sha256_file(export) != req["export"]["sha256"]:
            raise ValueError("the export is missing or no longer the registered one")
        if doc.get("tool_sha256") != tool_sha256():
            raise ValueError("the evidence was made by other adapter code")
        captures = {}
        for row in doc["engines"]:
            n = row["engine"]
            r = None
            if row["process"] is not None:
                r = {"process": row["process"], "stdout": data[f"raw/{n}.stdout"], "stderr": data[f"raw/{n}.stderr"]}
            captures[n] = {"executable_sha256": row["identity"]["executable_sha256"], "record": data.get(f"raw/{n}.build-record.json"),
                           "observed": row["identity"]["observed"], "run": r}
        again = _assemble(req, export, captures, prof, registered)
        if canonical(again) != canonical(doc):
            raise ValueError(f"results differ from what the raw output gives: {sorted(k for k in set(again) | set(doc) if again.get(k) != doc.get(k))}")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        problems.append(f"{type(exc).__name__}: {exc}" if isinstance(exc, (KeyError, TypeError, AttributeError)) else str(exc))
        return result()
    return result(doc)


# ------------------------------------------------------------------ corpus
def corpus(doc: dict, root, executables: dict, *, limits: dict | None = None) -> dict:
    """Run a registered corpus and compare every local and closure outcome with its registered value.

    Digests are measured here, since a corpus run concerns the behaviour of a build and accepts no target."""
    prof, _ = load_profiles()
    lim, rows, seen = {**LIMITS, **(limits or {})}, [], {}
    for n, exe in sorted(executables.items()):
        exe = Path(exe).resolve()
        rec = exe.parent / prof["engines"][n]["build_record"]
        sha, data = sha256_file(exe), rec.read_bytes() if rec.is_file() else None
        status, detail = _identity(prof["engines"][n], sha, sha, data, None)
        if status == "ESTABLISHED" and (told := _self_report(prof["engines"][n], exe, rec)):
            status, detail = "MISMATCH", told
        seen[n] = {"executable_sha256": sha, "identity": status, "detail": detail,
                   "expectations": "REGISTERED" if n in doc["engines"] else "NOT_REGISTERED"}
    for x in doc["exports"]:
        path = Path(root) / x["path"]
        row = {"path": x["path"], "sha256": x["sha256"], "engines": {}}
        rows.append(row)
        if not path.is_file() or sha256_file(path) != x["sha256"]:
            row["problem"] = "missing or altered"
            continue
        exp = lean_export.read(str(path))
        for n, exe in sorted(executables.items()):
            if seen[n]["identity"] != "ESTABLISHED" or seen[n]["expectations"] != "REGISTERED":
                continue
            p = prof["engines"][n]
            r = _cells(p, n, str(path), exp, lim, "ESTABLISHED", _capture(p, n, Path(exe).resolve(), path.resolve(), exp, lim))
            close = engines.closure_outcomes(exp, r)
            want = x["expect"].get(n, {})
            got = {rec: [_word(r.records[rec]), _word(close[rec])] for rec, _ in exp.records}
            dev = {rec: {"registered": want.get(rec, ["PASS", "PASS"]), "observed": g} for rec, g in got.items() if g != want.get(rec, ["PASS", "PASS"])}
            stray = sorted(set(want) - set(got))
            row["engines"][n] = {"records": len(got), "as_registered": len(got) - len(dev), "deviations": dev, "unknown_records": stray}
    ran = [e for r in rows for e in r["engines"].values()]
    whole = all("problem" not in r for r in rows) and all(s["identity"] == "ESTABLISHED" for s in seen.values()) \
        and set(seen) == set(doc["engines"])
    dev = sum(len(e["deviations"]) + len(e["unknown_records"]) for e in ran) + sum(e["records"] != r_["records"] for r_ in doc["exports"]
              for q in rows if q["sha256"] == r_["sha256"] for e in q["engines"].values())
    return {"format": "rlt-rv/cross-kernel-corpus-result/1", "status": "DEVIATES" if dev else "AS_REGISTERED" if whole and ran else "INCOMPLETE",
            "corpus_sha256": _sha(canonical(doc)), "tool_sha256": tool_sha256(), "outcome_spec": engines.spec().identity(), "engines": seen,
            "cells": sum(e["records"] for e in ran), "as_registered": sum(e["as_registered"] for e in ran), "deviations": dev, "exports": rows}
