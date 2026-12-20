"""Independent checker of O2 evidence (registration 002 §3).

Everything is recomputed from the raw files and the registered constants. Cells are re-derived by replaying
each captured process result through the accepted adapter; closures and row classes are re-derived twice, by
an implementation of specification v1.0.0's rules written here and by the accepted functions, and both must
equal the recorded rows. Counts, lists, transitions, registered-case judgements and the status are recounted
with code written here (not the runner's summary code).
"""

from __future__ import annotations

import json
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from . import registration as R
from .util import check_seal, read_json, sha256_bytes, sha256_file

_SUMMARY_KEYS = {"format", "status", "status_reasons", "outcome_spec", "counts", "engine_totals", "primary", "sensitivity",
                 "transitions", "registered_cases", "notes"}
_MATRIX_SUMMARY_KEYS = {"engines", "classes", "disagreements"}
_NANODA_CONFIG = {"unsafe_permit_all_axioms": True, "unpermitted_axiom_hard_error": False, "nat_extension": True,
                  "string_extension": True, "num_threads": 1, "print_success_message": False}


class _P(list):
    def add(self, msg: str):
        if len(self) < 400:
            self.append(msg)


@contextmanager
def _replay(result: dict):
    from rlt_rv.backends import engines
    accepted = engines.run_backend
    engines.run_backend = lambda argv, *, wall_timeout_s, memory_mib: dict(result)
    try:
        yield
    finally:
        engines.run_backend = accepted


def _spec_doc() -> dict:
    from rlt_rv.backends import engines
    s = engines.spec()
    if s.identity() != R.SPEC:
        raise RuntimeError(f"outcome specification {s.identity()} is not the registered {R.SPEC}")
    return s.doc


# ---------------------------------------------------------------- spec v1.0.0 rules, written here
def closure_rule(exp, cells: dict, rec: str, order: list) -> dict:
    names, missing = exp.closure({rec})
    members = sorted({exp.record_of(n) for n in names})
    cs = [cells.get(m) or {"outcome": "ERROR", "subkind": "missing_evidence"} for m in members]
    outs = [c["outcome"] for c in cs]
    if "FAIL" in outs:
        return {"outcome": "FAIL"}
    if missing:
        return {"outcome": "FAIL", "subkind": "undeclared_constant"}
    if all(o == "PASS" for o in outs):
        return {"outcome": "PASS"}
    for o in order:
        for c in cs:
            if c["outcome"] == o:
                return {"outcome": o, **({"subkind": c["subkind"]} if c.get("subkind") else {})}
    raise ValueError(f"closure of {rec}: no rule applies to {outs}")


def class_rule(cells: dict, closures: dict) -> str:
    ran = [e for e in cells if cells[e]["outcome"] != "NOT_RUN" and closures[e]["outcome"] != "NOT_RUN"]
    cl = [closures[e]["outcome"] for e in ran]
    if "PASS" in cl and "FAIL" in cl:
        return "kernel_disagreement"
    if len(ran) >= 2 and cl and all(o == "PASS" for o in cl):
        return "agree_pass" if all(cells[e]["outcome"] == "PASS" for e in ran) else "dependency_propagation"
    if len(ran) >= 2 and cl and all(o == "FAIL" for o in cl):
        return "agree_fail" if len({cells[e]["outcome"] for e in ran}) == 1 else "dependency_propagation"
    every = [(c["outcome"], c.get("subkind")) for e in cells for c in (cells[e], closures[e])]
    if any(o == "ERROR" and s in ("malformed_input", "export_incompatibility") for o, s in every):
        return "export_failure"
    if any(o == "ERROR" and s in ("execution_failure", "missing_evidence") for o, s in every):
        return "execution_error"
    if any(o == "TIMEOUT" or (o == "UNSUPPORTED" and s == "resource_limit") for o, s in every):
        return "resource_limitation"
    if any(o == "UNSUPPORTED" for o, _ in every) and any(closures[e]["outcome"] in ("PASS", "FAIL") for e in ran):
        return "coverage_difference"
    return "not_run"


def _k(c) -> str:
    return c["outcome"] + (f"/{c['subkind']}" if c.get("subkind") else "")


def _diff(a, b) -> str:
    if isinstance(a, dict) and isinstance(b, dict):
        keys = sorted(set(a) | set(b), key=str)
        return ", ".join(str(k) for k in keys if a.get(k) != b.get(k))[:300]
    return ""


# ---------------------------------------------------------------- the checker
def validate(d, *, root, synthetic: bool = False) -> dict:
    from rlt_rv.backends import engines, lean_export, nanoda
    from .capture import nanoda_members
    from .corpus import CorpusError, load
    d = Path(d)
    P = _P()
    rep = {"directory": str(d), "problems": P, "recorded_status": None, "recomputed_status": None}

    def finish(status):
        rep["recomputed_status"] = status
        if status is not None and rep["recorded_status"] is not None and status != rep["recorded_status"]:
            P.add(f"status: recorded {rep['recorded_status']}, recomputed {status} ({'; '.join(rep.get('reasons', [])[:6])})")
        rep["verdict"] = "INCONSISTENT" if P else "VERIFIED"
        rep["exit"] = 1 if P else (0 if status == "COMPLETE" else 3)
        rep["problems"] = list(P)
        return rep

    from .identity import installed_files
    for p in installed_files()[1]:
        P.add(f"validator environment: {p} (replay needs the accepted adapter)")
    for p in check_seal(d):
        P.add(p)
    try:
        run = read_json(d / "run.json")
    except (OSError, ValueError) as exc:
        P.add(f"run.json unreadable: {exc}")
        return finish(None)
    rep["recorded_status"] = run.get("status")
    spec = _spec_doc()
    order = list(spec["closure_rule"]["otherwise"])
    outcomes, subkinds = set(spec["outcomes"]), spec["subkinds"]
    is_synth = bool(run.get("synthetic")) or run.get("mode") == "synthetic"
    if is_synth and not synthetic:
        P.add("synthetic label: synthetic evidence presented for live validation")
    if synthetic and not is_synth:
        P.add("synthetic label: evidence labelled live validated in synthetic mode")
    if run.get("format") != R.RUN_FORMAT or run.get("roster", {}).get("sha256") != R.ROSTER_SHA256:
        P.add("run.json: format or roster digest differs from registration")
    if run.get("outcome_spec") != R.SPEC:
        P.add("run.json: outcome specification differs from v1.0.0")
    if not is_synth and run.get("limits") != R.LIMITS:
        P.add(f"run.json: limits {run.get('limits')} differ from the registered {R.LIMITS}")
    try:
        pre = read_json(d / "preflight.json")
    except (OSError, ValueError) as exc:
        P.add(f"preflight.json unreadable: {exc}")
        return finish(None)
    if run.get("preflight", {}).get("status") == "REFUSED":
        if not pre.get("problems"):
            P.add("preflight: recorded REFUSED without problems")
        for f in ("observations", "matrix-primary.json", "matrix-sensitivity.json", "summary.json"):
            if (d / f).exists():
                P.add(f"preflight refused, yet {f} exists (execution after refusal)")
        rep["reasons"] = ["preflight refused"]
        return finish("INVALID")
    if pre.get("problems"):
        P.add("preflight: problems recorded, yet the run went on")
    # roster: evidence copy and checkout bytes
    ev_roster = d / "corpus.json"
    if not ev_roster.is_file() or sha256_file(ev_roster) != R.ROSTER_SHA256:
        P.add("roster digest: the evidence copy of corpus.json differs from the registered roster")
    try:
        _doc, entries = load(root)
    except CorpusError as exc:
        P.add(f"roster: the checkout does not hold the registered corpus: {exc}")
        return finish(None)
    by_idx = {e.index: e for e in entries}
    # adapter identity recorded at preflight
    for rel, want in {**R.ADAPTER_SHA256, **R.SDK_SHA256}.items():
        got = (pre.get("adapter") or {}).get(rel, {}).get("sha256")
        if got != want:
            P.add(f"adapter: {rel} recorded {got}, accepted {want}")
    backends = pre.get("backends") or {}
    limits = run.get("limits") or {}
    # ------------------------------------------------ observations
    od = d / "observations"
    want_ids = {f"{e.index:02d}-{eng}": (e, eng) for e in entries for eng in R.ENGINES}
    have = {p.name for p in od.iterdir() if p.is_dir()} if od.is_dir() else set()
    for x in sorted(have - set(want_ids)):
        P.add(f"observation {x}: not a registered observation")
    obs, runs, reasons = {}, {}, []
    for oid, (e, eng) in want_ids.items():
        op = od / oid / "observation.json"
        if not op.is_file():
            reasons.append(f"{e.path}: no {eng} observation")
            continue
        try:
            o = read_json(op)
        except ValueError as exc:
            P.add(f"observation {oid}: unreadable ({exc})")
            continue
        obs[(e.index, eng)] = o
        where = f"observation {oid}"
        if o.get("format") != R.OBSERVATION_FORMAT or o.get("id") != oid or o.get("engine") != eng:
            P.add(f"{where}: format, id or engine name differs")
        if o.get("evidence_basis") != engines.EXPORT_REPLAY:
            P.add(f"{where}: evidence basis {o.get('evidence_basis')!r} (expected export_replay)")
        if bool(o.get("synthetic")) != is_synth:
            P.add(f"{where}: synthetic label differs from the run")
        if o.get("export", {}).get("path") != e.path or o.get("export", {}).get("registered_sha256") != e.sha256:
            P.add(f"{where}: export path or registered digest differs from the roster")
        b = backends.get(eng) or {}
        if o.get("unavailable"):
            if b.get("available"):
                P.add(f"{where}: recorded unavailable, yet preflight found {eng}")
            reasons.append(f"{e.path}: {eng} unavailable")
            want = {r["record"]: {"outcome": "NOT_RUN", "subkind": "engine_unavailable"} for r in e.records}
            got = {k: {"outcome": v.get("outcome"), "subkind": v.get("subkind")} for k, v in (o.get("cells") or {}).items()}
            if got != want:
                P.add(f"{where}: an unavailable engine must hold NOT_RUN/engine_unavailable for every record")
            runs[(e.index, eng)] = engines.EngineRun(eng, "not_run", o["run"]["detail"], dict(o["cells"]))
            continue
        # identity
        exe = o.get("executable") or {}
        reg = R.IDENTITIES[eng]["executable_sha256"] if not is_synth else (b.get("identity") or {}).get("synthetic_expected_sha256")
        if exe.get("sha256") != reg or b.get("executable_sha256") != reg or (not is_synth and b.get("synthetic")):
            P.add(f"{where}: engine identity {exe.get('sha256')} (preflight {b.get('executable_sha256')}) differs from the registered {reg}")
        if exe.get("path") != b.get("executable"):
            P.add(f"{where}: executable path differs from the one identified at preflight")
        for rel, want in R.ADAPTER_SHA256.items():
            if (o.get("adapter") or {}).get(rel, {}).get("sha256") != want:
                P.add(f"{where}: adapter {rel} differs from the accepted file")
        par = o.get("parameters") or {}
        if par.get("timeout_s") != limits.get("timeout_s") or par.get("memory_mib") != limits.get("memory_mib") or \
                (eng == R.OXILEAN and par.get("extra_args") != list(R.OXILEAN_EXTRA_ARGS)) or \
                (eng != R.OXILEAN and par.get("stack_bytes") != limits.get("stack_bytes")):
            P.add(f"{where}: parameters {par} differ from the run's registered limits")
        ex = o.get("export") or {}
        if ex.get("sha256_before") != e.sha256 or ex.get("sha256_after") != e.sha256:
            reasons.append(f"INVALID {e.path}: {eng} input digest before/after differs from the roster")
        if o.get("harness_exception"):
            reasons.append(f"{e.path}: {eng} harness exception")
            if o.get("cells") is not None:
                P.add(f"{where}: cells recorded beside a harness exception")
            continue
        if o.get("calls") != 1:
            reasons.append(f"INVALID {e.path}: {eng} made {o.get('calls')} backend calls")
        proc = o.get("process")
        if not isinstance(proc, dict):
            P.add(f"{where}: missing raw report (no process record)")
            continue
        raw = {}
        for stream in ("stdout", "stderr"):
            f = od / oid / f"{stream}.bin"
            if not f.is_file():
                P.add(f"{where}: missing raw report {stream}.bin")
                continue
            data = f.read_bytes()
            raw[stream] = data
            if sha256_bytes(data) != proc.get(f"{stream}_sha256") or len(data) != proc.get(f"{stream}_bytes"):
                P.add(f"{where}: raw report digest: {stream}.bin differs from its recorded SHA-256/size")
        if len(raw) != 2:
            continue
        # effective argv and configuration
        argv = proc.get("argv") or []
        if eng == R.OXILEAN:
            want_argv = [exe.get("path"), "--no-color", "--quiet", "--json", "-", "--json-full", *R.OXILEAN_EXTRA_ARGS, e.abspath]
            if argv != want_argv and not (argv[:-1] == want_argv[:-1] and argv and argv[-1].endswith(e.path)):
                P.add(f"{where}: effective argv {argv} differs from the accepted run_oxilean argv")
        else:
            cf = od / oid / "config.json"
            if len(argv) != 2 or argv[0] != exe.get("path") or not cf.is_file():
                P.add(f"{where}: effective argv or configuration missing")
            else:
                cb = cf.read_bytes()
                if sha256_bytes(cb) != proc.get("config_sha256"):
                    P.add(f"{where}: configuration bytes differ from their recorded digest")
                cfg = json.loads(cb)
                want_cfg = dict(_NANODA_CONFIG, stack_size_bytes=limits.get("stack_bytes"))
                if {k: cfg.get(k) for k in want_cfg} != want_cfg or set(cfg) != set(want_cfg) | {"export_file_path"} \
                        or not str(cfg.get("export_file_path", "")).endswith(e.path):
                    P.add(f"{where}: effective configuration {cfg} differs from the registered Nanoda configuration")
        if proc.get("wall_timeout_s") != limits.get("timeout_s") or proc.get("memory_mib") != limits.get("memory_mib"):
            P.add(f"{where}: effective deadline or address-space bound differs from the run's limits")
        # replay through the accepted adapter
        result = {"started": proc.get("started")}
        if proc.get("started"):
            result.update({k: proc.get(k) for k in ("exit_code", "timed_out", "wall_s", "max_rss_kib_children")})
            result.update({"stdout": raw["stdout"], "stderr": raw["stderr"]})
        else:
            result["error"] = proc.get("error")
        exp = e.export
        with _replay(result):
            if eng == R.OXILEAN:
                rr = engines.run_oxilean(exe.get("path"), e.abspath, exp, args=R.OXILEAN_EXTRA_ARGS,
                                         timeout_s=par.get("timeout_s"), memory_mib=par.get("memory_mib"))
            else:
                rr = engines.run_nanoda(exe.get("path"), e.abspath, exp, timeout_s=par.get("timeout_s"),
                                        memory_mib=par.get("memory_mib"), stack_bytes=par.get("stack_bytes"), name=eng)
        rec_run = o.get("run") or {}
        if (rr.status, rr.detail, rr.resources) != (rec_run.get("status"), rec_run.get("detail"), rec_run.get("resources")):
            P.add(f"{where}: re-derived cells differ: run status/detail/resources ({rr.status!r} vs {rec_run.get('status')!r})")
        cells = o.get("cells") or {}
        if set(cells) != {r["record"] for r in e.records}:
            P.add(f"{where}: cells do not cover exactly the roster records")
        bad = [r for r in rr.records if rr.records[r] != cells.get(r)]
        if bad:
            P.add(f"{where}: re-derived cells differ for {len(bad)} record(s), e.g. {bad[0]!r}: {_diff(rr.records[bad[0]], cells.get(bad[0]) or {})}")
        if eng != R.OXILEAN and o.get("raw_members") != nanoda_members(raw["stdout"], exp):
            P.add(f"{where}: raw per-member Nanoda emissions differ from stdout.bin")
        runs[(e.index, eng)] = engines.EngineRun(eng, rr.status, rr.detail, rr.records, rr.resources, rr.identity)
    # ------------------------------------------------ matrices
    mats = {}
    for name, pair in R.MATRICES.items():
        try:
            m = read_json(d / f"matrix-{name}.json")
        except (OSError, ValueError) as exc:
            P.add(f"matrix {name}: unreadable ({exc})")
            continue
        mats[name] = m
        where = f"matrix {name}"
        if m.get("format") != R.MATRIX_FORMAT or m.get("matrix") != name or m.get("outcome_spec") != R.SPEC:
            P.add(f"{where}: format, name or specification differs")
        names = [x.get("engine") for x in m.get("engines", [])]
        bases = [x.get("evidence_basis") for x in m.get("engines", [])]
        if "lean" in names or engines.NATIVE_SOURCE in bases:
            P.add(f"{where}: native source in replay matrix (engine lean or basis native_source)")
        if names != list(pair):
            P.add(f"{where}: engines {names}, registered {list(pair)} (pooled/misnamed engine)")
        if any(b != engines.EXPORT_REPLAY for b in bases):
            P.add(f"{where}: evidence basis {bases} (every matrix engine replays the export)")
        rows = m.get("rows") or []
        keys = [(r.get("export_sha256"), r.get("record")) for r in rows]
        dup = [k for k, c in Counter(keys).items() if c > 1]
        if dup:
            P.add(f"{where}: duplicate row {dup[0]}")
        want_keys = [(e.sha256, r["record"]) for e in entries for r in e.records]
        missing = [k for k in want_keys if k not in set(keys)]
        if missing:
            P.add(f"{where}: missing row {missing[0]} ({len(missing)} missing)")
        if len(rows) != R.COUNTS["records"] or (not dup and not missing and keys != want_keys):
            P.add(f"{where}: {len(rows)} rows, registered {R.COUNTS['records']} in roster order")
        roster = {(e.sha256, r["record"]): (e, r) for e in entries for r in e.records}
        closures_acc = {}
        for row in rows:
            k = (row.get("export_sha256"), row.get("record"))
            if k not in roster:
                continue
            e, r = roster[k]
            rw = f"{where} row {e.path}:{r['record']}"
            if row.get("members") != r["members"] or row.get("kind") != r["kind"] or row.get("export_index") != e.index \
                    or row.get("export_path") != e.path:
                P.add(f"{rw}: members, kind or export differ from the roster")
            want_obs = {eng: f"{e.index:02d}-{eng}" for eng in pair}
            got_obs = row.get("observations") or {}
            if got_obs.get(R.OXILEAN) != want_obs[R.OXILEAN]:
                P.add(f"{rw}: shared OxiLean observation: cites {got_obs.get(R.OXILEAN)!r}, registered {want_obs[R.OXILEAN]!r}")
            if got_obs != want_obs:
                P.add(f"{rw}: observations {got_obs} differ from {want_obs} (pooled/misnamed engine)")
            pr = {eng: runs.get((e.index, eng)) for eng in pair}
            if any(v is None for v in pr.values()):
                if row.get("cells") is not None:
                    P.add(f"{rw}: cells recorded although an observation holds none")
                continue
            cells, clos, cls = row.get("cells") or {}, row.get("closure") or {}, row.get("class")
            for eng in pair:
                c = cells.get(eng) or {}
                if c.get("outcome") not in outcomes or (c.get("subkind") is not None and c["subkind"] not in subkinds.get(c.get("outcome"), [])):
                    P.add(f"{rw}: unknown outcome {c.get('outcome')!r}/{c.get('subkind')!r} for {eng}")
                cc = clos.get(eng) or {}
                if cc.get("outcome") not in outcomes:
                    P.add(f"{rw}: unknown closure outcome {cc.get('outcome')!r} for {eng}")
                if c != pr[eng].records.get(r["record"]):
                    P.add(f"{rw}: {eng} cell differs from its observation")
            mine, theirs = {}, {}
            for eng in pair:
                mine[eng] = closure_rule(e.export, pr[eng].records, r["record"], order)
                if (eng, e.index) not in closures_acc:
                    closures_acc[(eng, e.index)] = engines.closure_outcomes(e.export, pr[eng])
                theirs[eng] = closures_acc[(eng, e.index)][r["record"]]
            if mine != theirs:
                P.add(f"{rw}: rule divergence: closure by the specification's rule {mine} differs from the accepted adapter {theirs}")
            if clos != mine:
                P.add(f"{rw}: closure {clos} differs from the recomputed {mine}")
            cells_ok = {eng: pr[eng].records[r["record"]] for eng in pair}
            mc, tc = class_rule(cells_ok, mine), engines.classify(cells_ok, theirs)
            if mc != tc:
                P.add(f"{rw}: rule divergence: row class by the specification's rule {mc!r} differs from the accepted {tc!r}")
            if cls != mc:
                P.add(f"{rw}: row class {cls!r} differs from the recomputed {mc!r}")
        tsv = d / f"matrix-{name}.tsv"
        from .study import matrix_tsv
        if not tsv.is_file() or tsv.read_text(encoding="utf-8") != matrix_tsv(m):
            P.add(f"{where}: TSV differs from the JSON matrix")
    # ------------------------------------------------ summary, recounted here
    try:
        s = read_json(d / "summary.json")
    except (OSError, ValueError) as exc:
        P.add(f"summary unreadable: {exc}")
        rep["reasons"] = reasons
        return finish(None)
    if set(s) != _SUMMARY_KEYS:
        P.add(f"summary: unexpected or missing field(s) {sorted(set(s) ^ _SUMMARY_KEYS)} (pooled results?)")
    if set(s.get("engine_totals") or {}) != set(R.ENGINES):
        P.add(f"summary engine totals: engines {sorted(s.get('engine_totals') or {})} (pooled results or unregistered engine)")
    for k in R.MATRICES:
        if set(s.get(k) or {}) != _MATRIX_SUMMARY_KEYS or (s.get(k) or {}).get("engines") != list(R.MATRICES[k]):
            P.add(f"summary {k}: fields or engines differ (pooled results?)")
    if len(mats) == 2:
        good = {k: [r for r in mats[k]["rows"] if r.get("cells") is not None] for k in mats}
        tot = {}
        for eng, k in ((R.OXILEAN, "primary"), (R.NANODA, "primary"), (R.NANODA_PATCHED, "sensitivity")):
            rows = good[k]
            tot[eng] = {"records": len(rows),
                        "local": dict(sorted(Counter(r["cells"][eng]["outcome"] for r in rows).items())),
                        "local_subkind": dict(sorted(Counter(_k(r["cells"][eng]) for r in rows).items())),
                        "closure": dict(sorted(Counter(r["closure"][eng]["outcome"] for r in rows).items())),
                        "closure_subkind": dict(sorted(Counter(_k(r["closure"][eng]) for r in rows).items()))}
        ox_p = [(r["cells"][R.OXILEAN], r["closure"][R.OXILEAN]) for r in good["primary"]]
        ox_s = [(r["cells"][R.OXILEAN], r["closure"][R.OXILEAN]) for r in good["sensitivity"]]
        if len(good["primary"]) == len(good["sensitivity"]) and ox_p != ox_s:
            P.add("shared OxiLean observation: OxiLean cells or closures differ between the two matrices")
        if s.get("engine_totals") != tot:
            P.add(f"summary engine totals: recorded differ from recomputed ({_diff(s.get('engine_totals') or {}, tot)})")
        for k in R.MATRICES:
            cl = dict(sorted(Counter(r["class"] for r in good[k]).items()))
            if (s.get(k) or {}).get("classes") != cl:
                P.add(f"summary counts: {k} classes {(s.get(k) or {}).get('classes')} differ from recomputed {cl}")
            dis = [(r["export_sha256"], r["record"]) for r in good[k] if spec_kind(spec, r["class"]) == "contradiction"]
            got = [(x.get("export_sha256"), x.get("record")) for x in (s.get(k) or {}).get("disagreements", [])]
            if got != dis:
                P.add(f"disagreement list: {k} records {len(got)} entries, recomputed {len(dis)}")
            else:
                for x, r in zip((s.get(k) or {}).get("disagreements", []), [r for r in good[k] if (r["export_sha256"], r["record"]) in set(dis)]):
                    if x.get("cells") != {eng: {f: r["cells"][eng].get(f) for f in ("outcome", "subkind", "native_verdict", "diagnostic")}
                                          for eng in R.MATRICES[k]} or x.get("closure") != r["closure"]:
                        P.add(f"disagreement list: {k} entry {r['record']} does not quote the recorded cells")
        # transitions
        ch, cnt = [], Counter()
        for a, b in zip(mats["primary"]["rows"], mats["sensitivity"]["rows"]):
            if a.get("cells") is None or b.get("cells") is None:
                cnt["not_comparable"] += 1
                continue
            t = (_k(a["cells"][R.NANODA]), _k(b["cells"][R.NANODA_PATCHED]), _k(a["closure"][R.NANODA]),
                 _k(b["closure"][R.NANODA_PATCHED]), a["class"], b["class"])
            if (t[0], t[2], t[4]) == (t[1], t[3], t[5]):
                cnt["unchanged"] += 1
            else:
                cnt[f"local {t[0]} -> {t[1]}; closure {t[2]} -> {t[3]}"] += 1
                ch.append((a["export_sha256"], a["record"], t))
        tr = s.get("transitions") or {}
        got = [(x.get("export_sha256"), x.get("record"), (x["local"][0], x["local"][1], x["closure"][0], x["closure"][1],
                                                          x["class"][0], x["class"][1])) for x in tr.get("pinned_to_patched", [])]
        if got != ch or tr.get("counts") != dict(sorted(cnt.items())):
            P.add(f"transitions: recorded {len(got)} changed rows / counts differ from recomputed {len(ch)}")
        # notes for exploratory exports
        regs = {c["sha256"] for c in nanoda.CASES}
        notes = [(a["export_path"], a["record"], a["class"], b["class"]) for a, b in zip(mats["primary"]["rows"], mats["sensitivity"]["rows"])
                 if a["export_sha256"] not in regs and (a["class"] != "agree_pass" or b["class"] != "agree_pass")]
        if [(x.get("export_path"), x.get("record"), x.get("primary"), x.get("sensitivity")) for x in s.get("notes", [])] != notes:
            P.add("summary notes: rows outside agree_pass on exploratory exports differ from recomputed")
        n_ok = len(good["primary"]) if len(good["primary"]) == len(good["sensitivity"]) else None
        want_counts = {"exports": len(entries), "records_per_matrix": {k: len(mats[k]["rows"]) for k in R.MATRICES},
                       "observations": sum(1 for o in obs.values() if not o.get("unavailable")),
                       "local_cells": None if n_ok is None else 3 * n_ok, "closure_cells": None if n_ok is None else 3 * n_ok}
        if s.get("counts") != want_counts:
            P.add(f"summary counts: {s.get('counts')} differ from recomputed {want_counts}")
        for k in R.MATRICES:
            if any(r.get("cells") is None for r in mats[k]["rows"]):
                reasons.append(f"{k}: rows without cells")
    # registered cases, judged by the accepted judge on the re-derived runs
    cases_got = {(c.get("case"), c.get("sha256")): c.get("engines") for c in s.get("registered_cases", [])}
    full = {}
    try:
        full = {(c["case"], c["sha256"]): c for c in read_json(d / "registered-cases.json")["cases"]}
    except (OSError, ValueError, KeyError) as exc:
        P.add(f"registered cases: registered-cases.json unreadable ({exc})")
    by_sha = {e.sha256: e for e in entries}
    unexpected = []
    if len(cases_got) != len(nanoda.CASES):
        P.add(f"registered case: {len(cases_got)} cases recorded, registered {len(nanoda.CASES)}")
    for c in nanoda.CASES:
        e = by_sha.get(c["sha256"])
        want, wfull = {}, {}
        for eng in R.ENGINES:
            rr = runs.get((e.index, eng)) if e else None
            if rr is None or (obs.get((e.index, eng)) or {}).get("unavailable"):
                j = {"status": "NOT_OBSERVED", "expected_as": R.CASE_WHO[eng]} if rr is None else \
                    {"expected_as": R.CASE_WHO[eng], **nanoda._judge(rr, c, R.CASE_WHO[eng])}
            else:
                j = {"expected_as": R.CASE_WHO[eng], **nanoda._judge(rr, c, R.CASE_WHO[eng])}
            want[eng], wfull[eng] = j["status"], j
            if j["status"] != "AS_REGISTERED":
                unexpected.append(f"{c['file']}: {eng}")
        if cases_got.get((c["file"], c["sha256"])) != want:
            P.add(f"registered case {c['file']}: recorded {cases_got.get((c['file'], c['sha256']))}, recomputed {want}")
        fc = full.get((c["file"], c["sha256"]))
        if fc is not None and fc.get("engines") != wfull:
            P.add(f"registered case {c['file']}: registered-cases.json judgement differs from recomputed")
    # status, recomputed here
    inv = [x for x in reasons if x.startswith("INVALID ")]
    inc = [x for x in reasons if not x.startswith("INVALID ")] + [f"worker failed: {f.get('observation')}" for f in run.get("worker_failures", [])]
    status = "INVALID" if inv else "INCOMPLETE" if inc else "UNEXPECTED" if unexpected else "COMPLETE"
    rep["reasons"] = inv or inc or unexpected
    if s.get("status") != status:
        P.add(f"status: summary records {s.get('status')}, recomputed {status} ({'; '.join(rep['reasons'][:6])})")
    if run.get("status") != s.get("status"):
        P.add(f"status: run.json {run.get('status')} differs from summary {s.get('status')}")
    return finish(status)


def spec_kind(spec: dict, row_class) -> str | None:
    for c in spec["row_classes"]:
        if c["name"] == row_class:
            return c["kind"]
    return None
