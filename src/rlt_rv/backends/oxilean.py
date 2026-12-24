"""OxiLean as an optional, independent Lean-export verification backend (RLT-OXI-001).

``oxilean-verify`` (cool-japan/oxilean) replays a lean4export NDJSON file through its own
kernel and reports one verdict per declaration record: verified, unsupported or rejected.
This adapter treats that report as *evidence to be held to account*, never as a verdict
in itself. A run counts only when every requirement below is established:

    backend_identity          the executable is the registered build (SHA-256, version, pins)
    export_identity           the export is the registered file (SHA-256), and the report says so
    export_readable           RLT's own reader (lean_export) parses the export unambiguously
    backend_execution         the process completed within its limits with a consistent exit code
    backend_report            the JSON report is well formed, complete (one verdict for every
                              record RLT read, in file order) and internally consistent
    target_present            each target is declared, with a permitted kind
    target_verified           the backend verified each target's own record
    dependency_closure        every record in each target's dependency closure (computed by RLT)
                              is verified, and every constant it names is declared
    axiom_policy              the closure's axioms are permitted (sorryAx never is) and are the axioms
                              meant: a permitted name is held to a canonical, registered or challenge
                              identity (RV-DEV-017, axiom_identity); the closure holds no unsafe or
                              partial declaration
    statement_correspondence  each target states the registered statement: either a challenge
                              export (checked by OxiLean ``--compare`` AND by RLT's structural
                              digests, which must agree) or a registered statement-closure digest

Each requirement is SATISFIED, FAILED or UNRESOLVED. The assessment is

    VERIFIED_PASS    every requirement SATISFIED for every target
    PROOF_REJECTED   the backend rejected a target or a record in its closure. This is a
                     rejection of the *proof*; it is not a refutation of the statement
    NOT_ESTABLISHED  another requirement FAILED (wrong statement, forbidden axiom, missing
                     target or dependency)
    UNRESOLVED       nothing FAILED but something could not be established (resource limits,
                     unsupported features, no registered statement, checker disagreement)
    INVALID          the request, the backend's identity, the export or the report itself is
                     not what was registered (fail closed)

A zero exit status from ``oxilean-verify`` is never sufficient: it also exits 0 when
declarations are unsupported, and when every declaration of a file type-checks but rests
on an admitted proof or a foreign axiom.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import resource
import signal
import subprocess
import time
from pathlib import Path

from . import axiom_identity, lean_export
from .lean_export import ExportError
from ..strictjson import loads as strict_loads_json

REQUEST_FORMAT = "rlt-rv/lean-backend-request/1"
REPORT_FORMAT = "rlt-rv/lean-backend-report/1"
BACKEND = "oxilean-verify"

REQUIREMENTS = ("backend_identity", "export_identity", "export_readable", "backend_execution", "backend_report",
                "target_present", "target_verified", "dependency_closure", "axiom_policy", "statement_correspondence")
_RUN_LEVEL = REQUIREMENTS[:5]
_INVALID_ON_FAIL = ("backend_identity", "export_identity", "export_readable", "backend_report")
SATISFIED, FAILED, UNRESOLVED = "SATISFIED", "FAILED", "UNRESOLVED"

# Per-declaration outcomes (typed; derived from the backend's verdict and detail text).
VERIFIED = "VERIFIED"
REJECTED = "REJECTED"
REJECTED_DEPENDENCY = "REJECTED_DEPENDENCY"
RESOURCE_LIMIT = "RESOURCE_LIMIT"
UNSUPPORTED_FEATURE = "UNSUPPORTED_FEATURE"
UNSUPPORTED_DEPENDENCY = "UNSUPPORTED_DEPENDENCY"
ABSENT = "ABSENT"

# The registered common declaration-level vocabulary (RLT-OXI-001 registry/outcomes.json).
COMMON_OUTCOME = {VERIFIED: "PASS", REJECTED: "FAIL", REJECTED_DEPENDENCY: "FAIL", RESOURCE_LIMIT: "UNSUPPORTED",
                  UNSUPPORTED_FEATURE: "UNSUPPORTED", UNSUPPORTED_DEPENDENCY: "UNSUPPORTED", ABSENT: "ERROR"}

SORRY = lean_export.SORRY_AXIOM
DEFAULT_LIMITS = {"preset": "default", "decl_fuel": "2^24", "decl_timeout_s": None, "wall_timeout_s": 600,
                  "memory_mib": 4096, "stack_size_mib": 512}
_FUEL = re.compile(r"^(?:[1-9][0-9]{0,18}|2\^(?:[0-9]|[1-5][0-9]|6[0-3]))$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_HEX40 = re.compile(r"^[0-9a-f]{40}$")


class RequestError(ValueError):
    pass


# --------------------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------------------
def sha256_file(p: str | Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _req(status: str, detail: str, **extra) -> dict:
    return {"status": status, "detail": detail, **extra}


def _exact_keys(obj, required: set, optional: set = frozenset(), where: str = "") -> list[str]:
    if not isinstance(obj, dict):
        return [f"{where}: expected an object"]
    errs = []
    missing = required - set(obj)
    extra = set(obj) - required - set(optional)
    if missing:
        errs.append(f"{where}: missing field(s) {sorted(missing)}")
    if extra:
        errs.append(f"{where}: unexpected field(s) {sorted(extra)}")
    return errs


def _is_uint(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _is_str_or_null(v) -> bool:
    return v is None or isinstance(v, str)


# --------------------------------------------------------------------------------------
# request
# --------------------------------------------------------------------------------------
def validate_request(req: dict) -> list[str]:
    """Static validation of a backend request. Unknown fields are errors (fail closed)."""
    errs = _exact_keys(req, {"format", "backend", "export", "targets", "permitted_axioms"},
                       {"challenge", "limits", "kinds", "id", "axiom_identities"}, "request")
    if errs:
        return errs
    if req["format"] != REQUEST_FORMAT:
        errs.append(f"request.format must be {REQUEST_FORMAT!r}")
    b = req["backend"]
    errs += _exact_keys(b, {"executable", "sha256", "version", "lean4export_commit", "source"}, {"provenance"},
                        "backend")
    if not errs:
        if not isinstance(b["executable"], str) or not b["executable"]:
            errs.append("backend.executable must be a path")
        if not isinstance(b["sha256"], str) or not _HEX64.match(b["sha256"]):
            errs.append("backend.sha256 must be 64 lowercase hex digits")
        if not isinstance(b["version"], str):
            errs.append("backend.version must be a string")
        if not isinstance(b["lean4export_commit"], str) or not _HEX40.match(b["lean4export_commit"]):
            errs.append("backend.lean4export_commit must be a 40-hex commit")
        errs += _exact_keys(b["source"], {"repository", "commit", "cargo_lock_sha256", "rust_toolchain"},
                            {"cargo_lock_origin"}, "backend.source")
        if not errs:
            if not _HEX40.match(str(b["source"]["commit"])):
                errs.append("backend.source.commit must be a 40-hex commit")
            if not _HEX64.match(str(b["source"]["cargo_lock_sha256"])):
                errs.append("backend.source.cargo_lock_sha256 must be 64 hex digits")
        if "provenance" in b and not isinstance(b["provenance"], str):
            errs.append("backend.provenance must be a path")
    for key in ("export", "challenge"):
        if key not in req:
            continue
        e = req[key]
        errs += _exact_keys(e, {"path", "sha256"}, set(), key)
        if isinstance(e, dict) and not _HEX64.match(str(e.get("sha256", ""))):
            errs.append(f"{key}.sha256 must be 64 lowercase hex digits")
    t = req["targets"]
    if not isinstance(t, list) or not t:
        errs.append("targets must be a non-empty list")
    else:
        names = []
        for i, x in enumerate(t):
            e = _exact_keys(x, {"name"}, {"statement_closure_sha256"}, f"targets[{i}]")
            if not e and not isinstance(x["name"], str):
                e.append(f"targets[{i}].name must be a string")
            if not e and "statement_closure_sha256" in x and not _HEX64.match(str(x["statement_closure_sha256"])):
                e.append(f"targets[{i}].statement_closure_sha256 must be 64 hex digits")
            errs += e
            if not e:
                names.append(x["name"])
        if len(set(names)) != len(names):
            errs.append("targets must be distinct")
        if "challenge" in req and any("statement_closure_sha256" in x for x in t if isinstance(x, dict)):
            errs.append("give either a challenge export or registered statement digests, not both")
    pa = req["permitted_axioms"]
    if not isinstance(pa, list) or not all(isinstance(x, str) and x for x in pa) or len(set(pa)) != len(pa):
        errs.append("permitted_axioms must be a list of distinct names")
    elif SORRY in pa:
        errs.append("sorryAx cannot be a permitted axiom (it admits any statement)")
    if "axiom_identities" in req:
        ai = req["axiom_identities"]
        if not isinstance(ai, dict) or not all(isinstance(v, str) and _HEX64.match(v) for v in ai.values()):
            errs.append("axiom_identities must map names to 64 lowercase hex digits")
        elif isinstance(pa, list):
            for n in sorted(ai):
                if n in axiom_identity.CANONICAL or n == SORRY:
                    errs.append(f"axiom_identities: {n} cannot be redefined by a request")
                elif n not in pa:
                    errs.append(f"axiom_identities: {n} is not a permitted axiom")
    if "kinds" in req and (not isinstance(req["kinds"], list) or not set(req["kinds"]) <= {"thm", "def", "opaque", "axiom", "inductive"}):
        errs.append("kinds must be a list drawn from thm, def, opaque, axiom, inductive")
    if "limits" in req:
        lim = req["limits"]
        errs += _exact_keys(lim, set(), set(DEFAULT_LIMITS), "limits")
        if isinstance(lim, dict):
            if "preset" in lim and lim["preset"] not in ("default", "corpus"):
                errs.append("limits.preset must be default or corpus")
            if "decl_fuel" in lim and not _FUEL.match(str(lim["decl_fuel"])):
                errs.append("limits.decl_fuel must be N or 2^K (K <= 63)")
            if "decl_timeout_s" in lim and lim["decl_timeout_s"] is not None and not (
                    _is_uint(lim["decl_timeout_s"]) and lim["decl_timeout_s"] > 0):
                errs.append("limits.decl_timeout_s must be a positive integer or null")
            for k in ("wall_timeout_s", "memory_mib", "stack_size_mib"):
                if k in lim and not (_is_uint(lim[k]) and lim[k] > 0):
                    errs.append(f"limits.{k} must be a positive integer")
    return errs


# --------------------------------------------------------------------------------------
# backend identity and execution
# --------------------------------------------------------------------------------------
def check_identity(b: dict) -> dict:
    exe = Path(b["executable"])
    if not exe.is_file() or not os.access(exe, os.X_OK):
        return _req(FAILED, f"{exe} is not an executable file")
    actual = sha256_file(exe)
    facts = {"executable_sha256": actual, "source": b["source"]}
    if actual != b["sha256"]:
        return _req(FAILED, f"executable SHA-256 {actual} differs from the registered {b['sha256']}", **facts)
    if "provenance" in b:
        try:
            prov = strict_loads_json(Path(b["provenance"]).read_bytes())
        except (OSError, json.JSONDecodeError) as exc:
            return _req(FAILED, f"build provenance unreadable: {exc}", **facts)
        want = {"executable_sha256": actual, "source_commit": b["source"]["commit"],
                "cargo_lock_sha256": b["source"]["cargo_lock_sha256"], "rust_toolchain": b["source"]["rust_toolchain"],
                "version": b["version"]}
        got = {k: prov.get(k) for k in want}
        if got != want:
            diff = sorted(k for k in want if got[k] != want[k])
            return _req(FAILED, f"build provenance disagrees with the request on {diff}", **facts)
        facts["provenance_sha256"] = sha256_file(b["provenance"])
    try:
        cp = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return _req(FAILED, f"--version failed: {exc}", **facts)
    first = cp.stdout.splitlines()[0] if cp.stdout else ""
    m = re.search(r"lean4export commit:\s*([0-9a-f]{40})", cp.stdout)
    if cp.returncode != 0 or first.strip() != f"{BACKEND} {b['version']}":
        return _req(FAILED, f"--version reports {first!r}, registered {BACKEND} {b['version']}", **facts)
    if not m or m.group(1) != b["lean4export_commit"]:
        return _req(FAILED, "--version does not report the registered lean4export commit", **facts)
    facts["version_output_sha256"] = hashlib.sha256(cp.stdout.encode()).hexdigest()
    return _req(SATISFIED, f"{BACKEND} {b['version']} at {actual[:16]}…", **facts)


def _limits(req: dict) -> dict:
    lim = dict(DEFAULT_LIMITS)
    lim.update(req.get("limits", {}))
    return lim


def build_argv(req: dict, export_path: str, challenge_path: str | None) -> list[str]:
    lim = _limits(req)
    argv = [req["backend"]["executable"], "--no-color", "--quiet", "--json", "-", "--json-full",
            "--limits", lim["preset"], "--decl-fuel", str(lim["decl_fuel"]),
            "--decl-timeout", "none" if lim["decl_timeout_s"] is None else str(lim["decl_timeout_s"]),
            "--stack-size", str(lim["stack_size_mib"])]
    if challenge_path is not None:
        argv += ["--compare", challenge_path, "--theorems", ",".join(t["name"] for t in req["targets"]),
                 "--axioms", ",".join(req["permitted_axioms"]) if req["permitted_axioms"] else ","]
    return argv + [export_path]


def run_backend(argv: list[str], *, wall_timeout_s: int, memory_mib: int) -> dict:
    """Run with an address-space limit and a whole-run deadline (process group killed on expiry)."""
    limit = memory_mib * 1024 * 1024

    def pre():  # pragma: no cover - runs in the child
        os.setsid()
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    t0 = time.monotonic()
    try:
        p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=pre)
    except OSError as exc:
        return {"started": False, "error": str(exc)}
    timed_out = False
    try:
        out, err = p.communicate(timeout=wall_timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = p.communicate()
    wall = time.monotonic() - t0
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"started": True, "exit_code": p.returncode, "timed_out": timed_out, "stdout": out, "stderr": err,
            "wall_s": round(wall, 3), "max_rss_kib_children": ru.ru_maxrss}


# --------------------------------------------------------------------------------------
# report schema (oxilean-verify 0.1.7, docs/VERIFY.md and crates/oxilean-verify/src/{report,compare}.rs)
# --------------------------------------------------------------------------------------
def report_schema_errors(doc, *, expect_compare: bool) -> list[str]:
    errs = _exact_keys(doc, {"tool", "pins", "input", "totals", "unsupported_features", "rejected", "decls"},
                       {"compare"}, "report")
    if errs:
        return errs
    if expect_compare != ("compare" in doc):
        errs.append("report: compare section " + ("missing" if expect_compare else "unexpected"))
    errs += _exact_keys(doc["tool"], {"name", "version"}, set(), "tool")
    errs += _exact_keys(doc["pins"], {"lean4export_commit", "lean_toolchain", "reader_format_version",
                                      "file_format_version", "file_lean_version", "file_lean_githash"}, set(), "pins")
    errs += _exact_keys(doc["input"], {"path", "sha256", "size_bytes", "format_version"}, set(), "input")
    errs += _exact_keys(doc["totals"], {"verified", "unsupported", "rejected", "wall_ms"}, set(), "totals")
    if errs:
        return errs
    if doc["tool"]["name"] != BACKEND or not isinstance(doc["tool"]["version"], str):
        errs.append("tool: not oxilean-verify")
    for k in ("lean4export_commit", "lean_toolchain", "reader_format_version"):
        if not isinstance(doc["pins"][k], str):
            errs.append(f"pins.{k}: expected a string")
    for k in ("file_format_version", "file_lean_version", "file_lean_githash"):
        if not _is_str_or_null(doc["pins"][k]):
            errs.append(f"pins.{k}: expected a string or null")
    inp = doc["input"]
    if not isinstance(inp["path"], str) or not _is_str_or_null(inp["sha256"]) or not _is_str_or_null(inp["format_version"]) \
            or not (inp["size_bytes"] is None or _is_uint(inp["size_bytes"])):
        errs.append("input: field types")
    if not all(_is_uint(doc["totals"][k]) for k in doc["totals"]):
        errs.append("totals: expected non-negative integers")
    if not isinstance(doc["unsupported_features"], list):
        errs.append("unsupported_features: expected a list")
    else:
        for i, g in enumerate(doc["unsupported_features"]):
            e = _exact_keys(g, {"feature", "count", "decls_capped", "decls"}, set(), f"unsupported_features[{i}]")
            if not e and not (isinstance(g["feature"], str) and _is_uint(g["count"]) and isinstance(g["decls_capped"], bool)
                              and isinstance(g["decls"], list) and all(isinstance(x, str) for x in g["decls"])):
                e.append(f"unsupported_features[{i}]: field types")
            errs += e
    if not isinstance(doc["rejected"], list):
        errs.append("rejected: expected a list")
    else:
        for i, r in enumerate(doc["rejected"]):
            e = _exact_keys(r, {"name", "reason"}, set(), f"rejected[{i}]")
            if not e and not (isinstance(r["name"], str) and isinstance(r["reason"], str)):
                e.append(f"rejected[{i}]: field types")
            errs += e
    if not isinstance(doc["decls"], list):
        errs.append("decls: expected a list (run with --json-full)")
    else:
        for i, d in enumerate(doc["decls"]):
            e = _exact_keys(d, {"name", "kind", "verdict", "micros", "detail"}, set(), f"decls[{i}]")
            if not e and not (isinstance(d["name"], str) and isinstance(d["kind"], str) and _is_uint(d["micros"])
                              and d["verdict"] in ("verified", "unsupported", "rejected") and _is_str_or_null(d["detail"])):
                e.append(f"decls[{i}]: field types or verdict")
            errs += e
            if len(errs) > 20:
                break
    if "compare" in doc:
        errs += _compare_schema_errors(doc["compare"])
    return errs


def _compare_schema_errors(c) -> list[str]:
    errs = _exact_keys(c, {"challenge_path", "challenge_sha256", "challenge_declarations", "challenge_identical",
                           "established", "targets", "differ_count", "differ", "missing", "duplicates", "closure_size",
                           "axioms_used", "forbidden_axioms", "allowed_axioms", "axioms_in_file", "not_verified",
                           "unsafe_in_closure", "undeclared_count", "undeclared"}, set(), "compare")
    if errs:
        return errs
    ok = (isinstance(c["challenge_path"], str) and isinstance(c["challenge_sha256"], str) and isinstance(c["established"], bool)
          and all(_is_uint(c[k]) for k in ("challenge_declarations", "challenge_identical", "differ_count",
                                            "closure_size", "undeclared_count")))
    for k in ("duplicates", "axioms_used", "forbidden_axioms", "allowed_axioms", "axioms_in_file", "undeclared"):
        ok = ok and isinstance(c[k], list) and all(isinstance(x, str) for x in c[k])
    for k in ("missing", "not_verified", "unsafe_in_closure"):
        e = _exact_keys(c[k], {"count", "names"}, set(), f"compare.{k}")
        errs += e
        ok = ok and not e and _is_uint(c[k]["count"]) and isinstance(c[k]["names"], list)
    ok = ok and isinstance(c["differ"], list) and all(
        not _exact_keys(x, {"name", "reason"}) for x in c["differ"])
    if not isinstance(c["targets"], list):
        ok = False
    else:
        for i, t in enumerate(c["targets"]):
            st = t.get("statement") if isinstance(t, dict) else None
            e = _exact_keys(t, {"name", "statement", "verified"}, {"reason"} if st == "differs" else set(),
                            f"compare.targets[{i}]")
            if not e and (st not in ("identical", "differs", "missing") or not isinstance(t["verified"], bool)):
                e.append(f"compare.targets[{i}]: field values")
            errs += e
    if not ok:
        errs.append("compare: field types")
    return errs


def compare_established(c: dict) -> bool:
    """Recompute oxilean's ``established()`` (compare.rs) from the reported fields."""
    return (all(t["statement"] == "identical" and t["verified"] for t in c["targets"]) and c["differ_count"] == 0
            and c["missing"]["count"] == 0 and not c["duplicates"] and not c["forbidden_axioms"]
            and c["not_verified"]["count"] == 0 and c["unsafe_in_closure"]["count"] == 0 and c["undeclared_count"] == 0)


def decl_outcome(verdict: str, detail: str | None) -> str:
    d = detail or ""
    if verdict == "verified":
        return VERIFIED
    if verdict == "rejected":
        return REJECTED_DEPENDENCY if d.startswith("depends on rejected declaration") else REJECTED
    if "dependency on an unsupported declaration" in d:
        return UNSUPPORTED_DEPENDENCY
    if "resource limit" in d or "deadline" in d or "fuel" in d:
        return RESOURCE_LIMIT
    return UNSUPPORTED_FEATURE


# --------------------------------------------------------------------------------------
# the assessment
# --------------------------------------------------------------------------------------
def _resolve(base: Path | None, p: str) -> str:
    q = Path(p)
    return str(q if q.is_absolute() or base is None else base / q)


def verify(req: dict, *, base_dir: str | Path | None = None) -> dict:
    """Run the backend for one request and return the deterministic RLT backend report."""
    base = Path(base_dir) if base_dir is not None else None
    from ..outcomes import load_spec
    sp = load_spec()
    for o in COMMON_OUTCOME.values():
        sp.check_outcome(o)
    report = {"format": REPORT_FORMAT, "backend": BACKEND, "outcome_spec": sp.identity(),
              "request_sha256": hashlib.sha256(canonical(req)).hexdigest(),
              "requirements": {}, "targets": {}, "declarations": {}, "disagreements": [], "resources": {}}
    reqs = report["requirements"]

    def finish():
        report["assessment"] = assess(report)
        core = {k: v for k, v in report.items() if k not in ("resources", "report_sha256")}
        report["report_sha256"] = hashlib.sha256(canonical(core)).hexdigest()
        return report

    errs = validate_request(req)
    if errs:
        reqs["request"] = _req(FAILED, "; ".join(errs[:10]))
        return finish()
    report["id"] = req.get("id")
    reqs["backend_identity"] = check_identity({**req["backend"], "executable": _resolve(base, req["backend"]["executable"]),
                                               **({"provenance": _resolve(base, req["backend"]["provenance"])}
                                                  if "provenance" in req["backend"] else {})})
    exp_path = _resolve(base, req["export"]["path"])
    ch_path = _resolve(base, req["challenge"]["path"]) if "challenge" in req else None
    for key, path in (("export", exp_path), ("challenge", ch_path)):
        if path is None:
            continue
        try:
            actual = sha256_file(path)
        except OSError as exc:
            reqs["export_identity"] = _req(FAILED, f"{key} unreadable: {exc}")
            break
        if actual != req[key]["sha256"]:
            reqs["export_identity"] = _req(FAILED, f"{key} SHA-256 {actual} differs from the registered {req[key]['sha256']}")
            break
    else:
        reqs["export_identity"] = _req(SATISFIED, "export" + (" and challenge" if ch_path else "") + " match their registered SHA-256")
    if reqs["backend_identity"]["status"] != SATISFIED or reqs["export_identity"]["status"] != SATISFIED:
        return finish()  # never run an unidentified executable, or on an unidentified file

    try:
        exp = lean_export.read(exp_path)
        chal = lean_export.read(ch_path) if ch_path else None
        reqs["export_readable"] = _req(SATISFIED, f"{len(exp.records)} records, {len(exp.declarations)} declarations; "
                                                  f"format {exp.format_version}, Lean {exp.lean_version}")
    except ExportError as exc:
        reqs["export_readable"] = _req(FAILED, f"RLT reader: {exc}")
        exp = chal = None

    lim = _limits(req)
    argv = build_argv({**req, "backend": {**req["backend"], "executable": _resolve(base, req["backend"]["executable"])}},
                      exp_path, ch_path)
    run = run_backend(argv, wall_timeout_s=lim["wall_timeout_s"], memory_mib=lim["memory_mib"])
    report["resources"] = {"limits": lim, **{k: run.get(k) for k in ("exit_code", "timed_out", "wall_s", "max_rss_kib_children")}}
    shown = {exp_path: "<export>", **({ch_path: "<challenge>"} if ch_path else {})}
    report["invocation"] = {"argv": ["<oxilean-verify>"] + [shown.get(a, a) for a in argv[1:]], "limits": lim}
    if not run["started"]:
        reqs["backend_execution"] = _req(FAILED, f"could not start: {run['error']}")
        return finish()
    code = run["exit_code"]
    if run["timed_out"]:
        reqs["backend_execution"] = _req(UNRESOLVED, f"whole-run timeout after {lim['wall_timeout_s']} s (killed)",
                                         failure_class="resource_limit")
        return finish()
    if code == 2:
        msg = run["stderr"].decode(errors="replace").strip().splitlines()[-1:] or [""]
        if exp is None:
            reqs["backend_execution"] = _req(SATISFIED, f"backend refused the malformed input (exit 2): {msg[0][:300]}")
        else:
            reqs["backend_execution"] = _req(FAILED, f"backend refused an input RLT reads (exit 2): {msg[0][:300]}",
                                             failure_class="export_compatibility")
            report["disagreements"].append({"kind": "input_acceptance", "rlt": "readable", "backend": "malformed (exit 2)"})
        return finish()
    if exp is None:
        reqs["backend_execution"] = _req(FAILED, f"backend accepted an input RLT refuses (exit {code})",
                                         failure_class="export_compatibility")
        report["disagreements"].append({"kind": "input_acceptance", "rlt": reqs["export_readable"]["detail"],
                                        "backend": f"exit {code}"})
        return finish()
    if code not in (0, 1, 3):
        tail = run["stderr"].decode(errors="replace").strip()[-300:]
        if any(x in tail for x in ("memory allocation of", "overflowed its stack", "out of memory")):
            reqs["backend_execution"] = _req(UNRESOLVED, f"resource limit (exit {code}): {tail.splitlines()[-1] if tail else ''}"[:300],
                                             failure_class="resource_limit")
        else:
            reqs["backend_execution"] = _req(FAILED, f"unexpected exit status {code}" + (" (signal)" if code < 0 else ""),
                                             failure_class="execution_error")
        return finish()

    # ---- the report: well formed, complete, consistent --------------------------------
    try:
        doc = strict_loads_json(run["stdout"])
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        reqs["backend_execution"] = _req(SATISFIED, f"exit {code}")
        reqs["backend_report"] = _req(FAILED, f"report is not JSON: {exc}")
        return finish()
    problems = report_schema_errors(doc, expect_compare=ch_path is not None)
    if not problems:
        problems += _consistency(doc, code, req, exp)
    reqs["backend_execution"] = _req(SATISFIED, f"exit {code} within {lim['wall_timeout_s']} s")
    if problems:
        reqs["backend_report"] = _req(FAILED, "; ".join(problems[:8]))
        return finish()
    t = doc["totals"]
    reqs["backend_report"] = _req(SATISFIED, f"{t['verified']} verified · {t['unsupported']} unsupported · {t['rejected']} rejected; "
                                             f"one verdict per record, in order")
    report["backend_report_sha256"] = hashlib.sha256(canonical({k: v for k, v in doc.items() if k != "totals"}
                                                               | {"totals": {k: v for k, v in t.items() if k != "wall_ms"}}
                                                               | {"decls": [{k: v for k, v in d.items() if k != "micros"} for d in doc["decls"]]})).hexdigest()
    by_record = {d["name"]: d for d in doc["decls"]}
    outcomes = {}
    for name in sorted(exp.declarations):
        rec = by_record[exp.record_of(name)]
        o = decl_outcome(rec["verdict"], rec["detail"])
        outcomes[name] = {"record": rec["name"], "outcome": o, "common": COMMON_OUTCOME[o],
                          "native_verdict": rec["verdict"], **({"detail": rec["detail"]} if rec["detail"] else {})}

    # ---- per target ------------------------------------------------------------------
    kinds = set(req.get("kinds", ["thm"]))
    permitted = set(req["permitted_axioms"])
    cmp = doc.get("compare")
    known = None  # identities of the permitted axioms, read once and only when a target rests on one
    for tgt in req["targets"]:
        name = tgt["name"]
        tr: dict = {}
        report["targets"][name] = tr
        d = exp.declarations.get(name)
        if d is None:
            tr["target_present"] = _req(FAILED, "not declared in the export")
            continue
        if d.kind not in kinds:
            tr["target_present"] = _req(FAILED, f"declared as {d.kind}, permitted kinds {sorted(kinds)}")
            continue
        tr["target_present"] = _req(SATISFIED, f"{d.kind} at record {exp.record_of(name)!r}")
        o = outcomes[name]["outcome"]
        if o == VERIFIED:
            tr["target_verified"] = _req(SATISFIED, "verified by the backend")
        elif o in (REJECTED, REJECTED_DEPENDENCY):
            tr["target_verified"] = _req(FAILED, f"{o}: {outcomes[name].get('detail', '')}"[:400],
                                         note="proof rejection, not mathematical refutation")
        else:
            tr["target_verified"] = _req(UNRESOLVED, f"{o}: {outcomes[name].get('detail', '')}"[:400],
                                         failure_class="resource_limit" if o == RESOURCE_LIMIT else "missing_feature")
        closure, missing = exp.closure({name})
        records = sorted({exp.record_of(n) for n in closure})
        bad = {n: outcomes[n]["outcome"] for n in sorted(closure) if outcomes[n]["outcome"] != VERIFIED and n != name}
        rejected = sorted(n for n, x in bad.items() if x in (REJECTED, REJECTED_DEPENDENCY))
        cl = {"declarations": len(closure), "records": len(records)}
        if missing:
            tr["dependency_closure"] = _req(FAILED, f"names undeclared constants {sorted(missing)[:10]}", **cl)
        elif rejected:
            tr["dependency_closure"] = _req(FAILED, f"rests on rejected declarations {rejected[:10]}",
                                            note="proof rejection, not mathematical refutation",
                                            failure_class="dependency_propagation", **cl)
        elif bad:
            tr["dependency_closure"] = _req(UNRESOLVED, f"rests on unverified declarations {sorted(bad)[:10]}",
                                            failure_class="dependency_propagation", **cl)
        else:
            tr["dependency_closure"] = _req(SATISFIED, f"all {len(records)} records of the closure verified", **cl)
        axioms = sorted(exp.axioms_in(closure))
        unsafe = sorted(n for n in closure if exp.declarations[n].unsafe or exp.declarations[n].partial)
        forbidden = sorted(set(axioms) - permitted)
        ax = {"axioms": axioms}
        if SORRY in axioms:
            tr["axiom_policy"] = _req(FAILED, "rests on sorryAx (an admitted proof)", **ax)
        elif forbidden:
            tr["axiom_policy"] = _req(FAILED, f"rests on axioms outside the permitted set: {forbidden}", **ax)
        elif unsafe:
            tr["axiom_policy"] = _req(FAILED, f"closure holds unsafe or partial declarations {unsafe[:10]}", **ax)
        else:
            if axioms and known is None:
                known = _axiom_identities(req, exp_path, ch_path)
            tr["axiom_policy"] = _axioms(axioms, known, req.get("axiom_identities", {}), missing, ax)
        if cmp is not None and tr["axiom_policy"]["status"] == SATISFIED and set(cmp["axioms_used"]) != set(axioms):
            report["disagreements"].append({"kind": "axiom_closure", "target": name, "rlt": axioms,
                                            "backend": sorted(cmp["axioms_used"])})
            tr["axiom_policy"] = _req(UNRESOLVED, "RLT and the backend disagree on the axioms used", **ax)
        tr["statement_correspondence"] = _statement(name, tgt, exp, chal, cmp, report,
                                                    {t["name"] for t in req["targets"]})
        report["declarations_in_closure"] = report.get("declarations_in_closure", {})
        report["declarations_in_closure"][name] = {n: outcomes[n] for n in sorted(closure) if outcomes[n]["outcome"] != VERIFIED}
    report["declarations"] = {"totals": {k: sum(1 for x in outcomes.values() if x["outcome"] == k)
                                         for k in sorted({x["outcome"] for x in outcomes.values()})},
                              "records": len(exp.records)}
    return finish()


def _axiom_identities(req: dict, export: str, challenge: str | None) -> tuple:
    """(identities in the export, identities in the challenge, why they could not be read)."""
    permitted = set(req["permitted_axioms"])
    try:
        return (axiom_identity.identities(export, permitted, req["export"]["sha256"]),
                axiom_identity.identities(challenge, permitted, req["challenge"]["sha256"]) if challenge else {}, None)
    except (OSError, axiom_identity.reader.ExportError) as exc:
        return {}, {}, str(exc)


def _axioms(axioms: list, known: tuple | None, registered: dict, missing: set, facts: dict) -> dict:
    """The policy for axioms whose names are permitted. A name alone never establishes permission (RV-DEV-017)."""
    found, challenge, problem = known or ({}, {}, None)
    rows = axiom_identity.judge(axioms, found, registered, challenge)
    facts = {**facts, "axiom_rule": axiom_identity.RULE, "identities": rows}
    by = {s: sorted(n for n, r in rows.items() if axiom_identity.STANDING[r["basis"]] == s) for s in (FAILED, UNRESOLVED)}
    if by[FAILED]:
        return _req(FAILED, f"rests on axioms that state something else than their permitted names: {by[FAILED]}", **facts)
    if missing:
        return _req(UNRESOLVED, "closure incomplete (undeclared constants)", **facts)
    if by[UNRESOLVED]:
        why = f"identities unreadable: {problem}"[:300] if problem else "permitted by name, without an established identity"
        return _req(UNRESOLVED, f"{why}: {by[UNRESOLVED]}", **facts)
    return _req(SATISFIED, f"axioms {axioms or 'none'} within the permitted set, each with its established identity"
                if axioms else "axioms none within the permitted set", **facts)


def _consistency(doc: dict, code: int, req: dict, exp) -> list[str]:
    p = []
    b = req["backend"]
    if doc["tool"]["version"] != b["version"]:
        p.append(f"tool.version {doc['tool']['version']!r} differs from the registered {b['version']!r}")
    if doc["pins"]["lean4export_commit"] != b["lean4export_commit"]:
        p.append("pins.lean4export_commit differs from the registered commit")
    if doc["input"]["sha256"] != req["export"]["sha256"]:
        p.append("input.sha256 is not the registered export")
    if exp is not None and doc["input"]["size_bytes"] != exp.size_bytes:
        p.append("input.size_bytes differs from the file")
    decls = doc["decls"]
    counts = {v: sum(1 for d in decls if d["verdict"] == v) for v in ("verified", "unsupported", "rejected")}
    if any(doc["totals"][k] != counts[k] for k in counts):
        p.append(f"totals {[doc['totals'][k] for k in counts]} disagree with the per-declaration list {list(counts.values())}")
    if [r["name"] for r in doc["rejected"]] != [d["name"] for d in decls if d["verdict"] == "rejected"]:
        p.append("rejected list differs from the rejected declarations")
    if sum(g["count"] for g in doc["unsupported_features"]) != counts["unsupported"]:
        p.append("unsupported_features counts do not sum to the unsupported total")
    if exp is not None:
        mine = [n for n, _ in exp.records]
        theirs = [d["name"] for d in decls]
        if theirs != mine:
            extra = [x for x in theirs if x not in set(mine)][:5]
            absent = [x for x in mine if x not in set(theirs)][:5]
            p.append(f"report does not hold exactly one verdict per record in file order "
                     f"({len(theirs)} reported, {len(mine)} records; absent {absent}, unknown {extra})")
    rej = counts["rejected"] > 0
    cmp = doc.get("compare")
    if cmp is not None:
        if cmp["challenge_sha256"] != req["challenge"]["sha256"]:
            p.append("compare.challenge_sha256 is not the registered challenge")
        if [t["name"] for t in cmp["targets"]] != [t["name"] for t in req["targets"]]:
            p.append("compare.targets differ from the requested targets")
        if set(cmp["allowed_axioms"]) != set(req["permitted_axioms"]):
            p.append("compare.allowed_axioms differ from the permitted axioms")
        if cmp["established"] != compare_established(cmp):
            p.append("compare.established contradicts the reported comparison fields")
        expected_code = 1 if rej else (0 if cmp["established"] else 3)
    else:
        expected_code = 1 if rej else 0
    if code != expected_code:
        p.append(f"exit status {code} inconsistent with the report (expected {expected_code})")
    return p


def _statement(name, tgt, exp, chal, cmp, report, target_names) -> dict:
    mine, missing = exp.statement_closure_sha256(name)
    if chal is not None:
        cd = chal.declarations.get(name)
        if cd is None:
            return _req(FAILED, "target absent from the challenge")
        theirs, cmissing = chal.statement_closure_sha256(name)
        same_stmt = cd.statement_sha256 == exp.declarations[name].statement_sha256
        # every non-target challenge declaration must be present and structurally identical
        differ = sorted(n for n, x in chal.declarations.items()
                        if n not in target_names and n != SORRY
                        and (n not in exp.declarations or exp.declarations[n].record_sha256 != x.record_sha256))
        rlt_ok = same_stmt and mine == theirs and not missing and not cmissing and not differ
        ct = next((t for t in cmp["targets"] if t["name"] == name), None)
        ox_target_ok = ct is not None and ct["statement"] == "identical"
        ox_ok = ox_target_ok and cmp["differ_count"] == 0 and cmp["missing"]["count"] == 0 and not cmp["duplicates"]
        facts = {"rlt_statement_closure_sha256": mine, "challenge_statement_closure_sha256": theirs,
                 "rlt_statement_identical": same_stmt, "backend_statement": ct["statement"] if ct else None,
                 "backend_established": cmp["established"], "challenge_records_differing": differ[:20]}
        if rlt_ok and ox_ok:
            return _req(SATISFIED, "statement and every definition it rests on identical to the challenge (RLT and backend agree)", **facts)
        if not rlt_ok and not ox_ok:
            why = "statement differs" if not same_stmt else "a definition the statement rests on differs"
            return _req(FAILED, f"{why} from the challenge (RLT and backend agree)", **facts)
        report["disagreements"].append({"kind": "statement_correspondence", "target": name,
                                        "rlt": "identical" if rlt_ok else "differs",
                                        "backend": "identical" if ox_ok else "differs"})
        return _req(UNRESOLVED, "RLT and the backend disagree on statement correspondence", **facts)
    want = tgt.get("statement_closure_sha256")
    if want is None:
        return _req(UNRESOLVED, "no registered statement (give a challenge export or statement_closure_sha256)",
                    rlt_statement_closure_sha256=mine)
    if missing:
        return _req(FAILED, f"statement mentions undeclared constants {sorted(missing)[:10]}", rlt_statement_closure_sha256=mine)
    if mine == want:
        return _req(SATISFIED, "statement closure digest equals the registered digest", rlt_statement_closure_sha256=mine)
    return _req(FAILED, "statement closure digest differs from the registered digest", rlt_statement_closure_sha256=mine)


def assess(report: dict) -> str:
    reqs = report["requirements"]
    if "request" in reqs:
        return "INVALID"
    if any(reqs.get(k, {}).get("status") == FAILED for k in _INVALID_ON_FAIL):
        return "INVALID"
    run_missing = any(k not in reqs for k in _RUN_LEVEL)
    ex = reqs.get("backend_execution", {}).get("status")
    if ex == FAILED:
        return "UNRESOLVED"  # an execution error or an input-acceptance disagreement establishes nothing
    if ex == UNRESOLVED or run_missing:
        return "UNRESOLVED"
    per = [r for t in report["targets"].values() for r in t.values()]
    tv = [t.get(k, {}) for t in report["targets"].values() for k in ("target_verified", "dependency_closure")]
    if any(r.get("status") == FAILED and r.get("note") == "proof rejection, not mathematical refutation" for r in tv):
        return "PROOF_REJECTED"
    if any(r["status"] == FAILED for r in per):
        return "NOT_ESTABLISHED"
    if any(r["status"] == UNRESOLVED for r in per) or any(
            k not in t for t in report["targets"].values() for k in REQUIREMENTS[5:]):
        return "UNRESOLVED"
    return "VERIFIED_PASS"


# --------------------------------------------------------------------------------------
# rlt-rv verification engine
# --------------------------------------------------------------------------------------
class OxileanEngine:
    """{"engine": "oxilean", "request": {<rlt-rv/lean-backend-request/1>}, "reject_as": "BLOCKED" | "FAIL"}

    Paths in the request are workspace-relative (or absolute). PASS only for VERIFIED_PASS.
    A proof rejection leaves the statement's truth undetermined, so it maps to BLOCKED unless
    the check says "reject_as": "FAIL" (as with the rlt engine). Every other assessment is
    BLOCKED. The full backend report is the result's evidence.
    """

    name = "oxilean"
    requires_exec = True
    version = "2"  # 2: axioms by identity (RV-DEV-017); results bound to version 1 are never reused
    kinds = ("semantic",)

    def inputs(self, spec: dict) -> list[str]:
        r = spec.get("request") if isinstance(spec.get("request"), dict) else {}
        out = []
        for k in ("export", "challenge"):
            p = (r.get(k) or {}).get("path") if isinstance(r.get(k), dict) else None
            if isinstance(p, str) and not os.path.isabs(p):
                out.append(p)
        return out

    def check_spec(self, spec: dict) -> list[str]:
        errs = []
        if not isinstance(spec.get("request"), dict):
            return ["oxilean: 'request' (rlt-rv/lean-backend-request/1) required"]
        errs += [f"oxilean: {e}" for e in validate_request(spec["request"])]
        if spec.get("reject_as", "BLOCKED") not in ("BLOCKED", "FAIL"):
            errs.append("oxilean: reject_as must be BLOCKED or FAIL")
        return errs

    def environment(self, spec: dict, ctx) -> dict:
        b = spec["request"]["backend"]
        return {"oxilean": {"executable_sha256": b["sha256"], "version": b["version"],
                            "lean4export_commit": b["lean4export_commit"], "source": b["source"]}}

    def run(self, spec: dict, ctx):
        from ..engines import Result
        if not ctx.allow_exec:
            return Result("BLOCKED", "execution not permitted (run reconcile with --allow-exec)")
        rep = verify(spec["request"], base_dir=ctx.workspace)
        a = rep["assessment"]
        why = "; ".join(f"{k}: {v['detail']}" for k, v in rep["requirements"].items() if v["status"] != SATISFIED)
        why += "".join(f"; {t}.{k}: {v['detail']}" for t, reqs in rep["targets"].items()
                       for k, v in reqs.items() if v["status"] != SATISFIED)
        detail = f"oxilean {a}" + (f" ({why.lstrip('; ')[:500]})" if why else "")
        log = json.dumps(rep, indent=1, sort_keys=True)
        if a == "VERIFIED_PASS":
            return Result("PASS", detail, log, evidence=rep)
        if a == "PROOF_REJECTED" and spec.get("reject_as", "BLOCKED") == "FAIL":
            return Result("FAIL", detail, log, evidence=rep)
        return Result("BLOCKED", detail, log, evidence=rep)
