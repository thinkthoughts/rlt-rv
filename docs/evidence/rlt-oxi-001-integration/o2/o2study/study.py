"""Matrices, registered-case judgements and the summary, assembled from observations with the accepted adapter.

Rows use ``engines.closure_outcomes`` and ``engines.classify`` (the functions ``compare_engines`` uses) on the
EngineRun each observation records; the same OxiLean observation enters both matrices.
"""

from __future__ import annotations

from collections import Counter

from . import registration as R


def engine_run(obs: dict):
    from rlt_rv.backends.engines import EngineRun
    if obs is None or obs.get("cells") is None or obs.get("run") is None:
        return None
    r = obs["run"]
    return EngineRun(obs["engine"], r["status"], r["detail"], dict(obs["cells"]), r.get("resources") or {}, r.get("identity") or {})


def build_matrix(name: str, entries, observations: dict) -> dict:
    """observations: (export index, engine) -> observation document."""
    from rlt_rv.backends import engines
    pair = R.MATRICES[name]
    rows, incomplete = [], []
    for e in entries:
        obs = {eng: observations.get((e.index, eng)) for eng in pair}
        runs = {eng: engine_run(o) for eng, o in obs.items()}
        closures = {eng: engines.closure_outcomes(e.export, r) for eng, r in runs.items() if r is not None}
        for rec in e.records:
            row = {"export_index": e.index, "export_sha256": e.sha256, "export_path": e.path, "record": rec["record"],
                   "kind": rec["kind"], "members": list(rec["members"]),
                   "observations": {eng: (obs[eng] or {}).get("id") for eng in pair}}
            if all(runs[eng] is not None for eng in pair):
                cells = {eng: runs[eng].records[rec["record"]] for eng in pair}
                cls = {eng: closures[eng][rec["record"]] for eng in pair}
                row.update({"cells": cells, "closure": cls, "class": engines.classify(cells, cls)})
            else:
                row.update({"cells": None, "closure": None, "class": None})
                incomplete.append(f"{e.path}:{rec['record']}")
            rows.append(row)
    return {"format": R.MATRIX_FORMAT, "matrix": name, "engines": [{"engine": eng, "evidence_basis": engines.evidence_basis(eng)}
                                                                    for eng in pair],
            "outcome_spec": engines.spec().identity(), "rows": rows, "incomplete_rows": incomplete}


def registered_cases(entries, observations: dict) -> list[dict]:
    """The seven registered Nanoda cases (nanoda.CASES), each engine judged against its registered behaviour."""
    from rlt_rv.backends import nanoda
    by_sha = {e.sha256: e for e in entries}
    out = []
    for c in nanoda.CASES:
        e = by_sha.get(c["sha256"])
        row = {"case": c["file"], "sha256": c["sha256"], "role": c["role"], "export_index": e.index if e else None,
               "export_path": e.path if e else None, "engines": {}}
        for eng in R.ENGINES:
            run = engine_run(observations.get((e.index, eng))) if e else None
            if run is None:
                row["engines"][eng] = {"status": "NOT_OBSERVED", "expected_as": R.CASE_WHO[eng]}
            else:
                j = nanoda._judge(run, c, R.CASE_WHO[eng])
                row["engines"][eng] = {"expected_as": R.CASE_WHO[eng], **j}
        out.append(row)
    return out


def _key(c) -> str:
    return c["outcome"] + (f"/{c['subkind']}" if c.get("subkind") else "")


def engine_totals(matrices: dict) -> dict:
    """Local and closure totals per engine; OxiLean once (from the primary matrix)."""
    tot = {}
    for eng, mname in ((R.OXILEAN, "primary"), (R.NANODA, "primary"), (R.NANODA_PATCHED, "sensitivity")):
        rows = [r for r in matrices[mname]["rows"] if r["cells"] is not None]
        tot[eng] = {"records": len(rows),
                    "local": dict(sorted(Counter(r["cells"][eng]["outcome"] for r in rows).items())),
                    "local_subkind": dict(sorted(Counter(_key(r["cells"][eng]) for r in rows).items())),
                    "closure": dict(sorted(Counter(r["closure"][eng]["outcome"] for r in rows).items())),
                    "closure_subkind": dict(sorted(Counter(_key(r["closure"][eng]) for r in rows).items()))}
    return tot


def _disagreement(row, pair) -> dict:
    return {"export_path": row["export_path"], "export_sha256": row["export_sha256"], "record": row["record"],
            "cells": {eng: {k: row["cells"][eng].get(k) for k in ("outcome", "subkind", "native_verdict", "diagnostic")}
                      for eng in pair},
            "closure": {eng: row["closure"][eng] for eng in pair}}


def transitions(matrices: dict) -> dict:
    p, s = matrices["primary"]["rows"], matrices["sensitivity"]["rows"]
    changed, counts = [], Counter()
    for a, b in zip(p, s):
        if a["cells"] is None or b["cells"] is None:
            counts["not_comparable"] += 1
            continue
        lf, lt = _key(a["cells"][R.NANODA]), _key(b["cells"][R.NANODA_PATCHED])
        cf, ct = _key(a["closure"][R.NANODA]), _key(b["closure"][R.NANODA_PATCHED])
        if (lf, cf, a["class"]) == (lt, ct, b["class"]):
            counts["unchanged"] += 1
            continue
        counts[f"local {lf} -> {lt}; closure {cf} -> {ct}"] += 1
        changed.append({"export_path": a["export_path"], "export_sha256": a["export_sha256"], "record": a["record"],
                        "local": [lf, lt], "closure": [cf, ct], "class": [a["class"], b["class"]],
                        "diagnostic": [a["cells"][R.NANODA].get("diagnostic"), b["cells"][R.NANODA_PATCHED].get("diagnostic")]})
    return {"pinned_to_patched": changed, "counts": dict(sorted(counts.items()))}


def status_of(preflight_ok: bool, observations: dict, entries, matrices: dict, cases: list) -> tuple[str, list[str]]:
    reasons = []
    if not preflight_ok:
        return "INVALID", ["preflight refused"]
    invalid, incomplete = [], []
    for e in entries:
        for eng in R.ENGINES:
            o = observations.get((e.index, eng))
            if o is None:
                incomplete.append(f"{e.path}: no {eng} observation")
                continue
            if o.get("unavailable"):
                incomplete.append(f"{e.path}: {eng} unavailable ({o['unavailable']})")
                continue
            if o.get("harness_exception"):
                incomplete.append(f"{e.path}: {eng} harness exception")
            if o["export"].get("sha256_before") != e.sha256 or o["export"].get("sha256_after") != e.sha256:
                invalid.append(f"{e.path}: {eng} input digest before/after differs from the roster")
            if o.get("calls") != 1 and not o.get("harness_exception"):
                invalid.append(f"{e.path}: {eng} made {o.get('calls')} backend calls (expected 1)")
    for m in matrices.values():
        if m["incomplete_rows"]:
            incomplete.append(f"{m['matrix']}: {len(m['incomplete_rows'])} rows without cells")
    unexpected = [f"{c['case']}: {eng}" for c in cases for eng, j in c["engines"].items() if j["status"] != "AS_REGISTERED"]
    if invalid:
        return "INVALID", invalid
    if incomplete:
        return "INCOMPLETE", sorted(set(incomplete))
    if unexpected:
        return "UNEXPECTED", unexpected
    return "COMPLETE", reasons


def summarize(entries, observations: dict, matrices: dict, cases: list, preflight_ok: bool) -> dict:
    from rlt_rv.backends import engines
    registered_shas = {c["sha256"] for c in cases}
    status, reasons = status_of(preflight_ok, observations, entries, matrices, cases)
    complete = {k: [r for r in m["rows"] if r["cells"] is not None] for k, m in matrices.items()}
    out = {"format": R.SUMMARY_FORMAT, "status": status, "status_reasons": reasons,
           "outcome_spec": engines.spec().identity(),
           "counts": {"exports": len(entries), "records_per_matrix": {k: len(m["rows"]) for k, m in matrices.items()},
                      "observations": sum(1 for o in observations.values() if not o.get("unavailable")),
                      "local_cells": 3 * len(complete["primary"]) if len(complete["primary"]) == len(complete["sensitivity"]) else None,
                      "closure_cells": 3 * len(complete["primary"]) if len(complete["primary"]) == len(complete["sensitivity"]) else None},
           "engine_totals": engine_totals(matrices),
           "primary": {"engines": list(R.MATRICES["primary"]),
                       "classes": dict(sorted(Counter(r["class"] for r in complete["primary"]).items())),
                       "disagreements": [_disagreement(r, R.MATRICES["primary"]) for r in complete["primary"]
                                         if engines.spec().is_disagreement(r["class"])]},
           "sensitivity": {"engines": list(R.MATRICES["sensitivity"]),
                           "classes": dict(sorted(Counter(r["class"] for r in complete["sensitivity"]).items())),
                           "disagreements": [_disagreement(r, R.MATRICES["sensitivity"]) for r in complete["sensitivity"]
                                             if engines.spec().is_disagreement(r["class"])]},
           "transitions": transitions(matrices),
           "registered_cases": [{"case": c["case"], "sha256": c["sha256"],
                                 "engines": {eng: j["status"] for eng, j in c["engines"].items()}} for c in cases],
           "notes": [{"export_path": a["export_path"], "record": a["record"], "primary": a["class"], "sensitivity": b["class"]}
                     for a, b in zip(matrices["primary"]["rows"], matrices["sensitivity"]["rows"])
                     if a["export_sha256"] not in registered_shas and (a["class"] != "agree_pass" or b["class"] != "agree_pass")]}
    return out


TSV_HEADER = ["export_index", "export_sha256", "export_path", "record", "kind", "members"]


def matrix_tsv(m: dict) -> str:
    pair = [e["engine"] for e in m["engines"]]
    head = TSV_HEADER + [f"{eng}_{k}" for eng in pair for k in ("outcome", "subkind", "native_verdict", "closure", "closure_subkind")] \
        + ["class"]
    lines = ["\t".join(head)]
    for r in m["rows"]:
        vals = [str(r["export_index"]), r["export_sha256"], r["export_path"], r["record"], r["kind"], ",".join(r["members"])]
        for eng in pair:
            c = (r["cells"] or {}).get(eng) or {}
            cl = (r["closure"] or {}).get(eng) or {}
            vals += [c.get("outcome") or "", c.get("subkind") or "", "" if c.get("native_verdict") is None else str(c["native_verdict"]),
                     cl.get("outcome") or "", cl.get("subkind") or ""]
        vals.append(r["class"] or "")
        lines.append("\t".join(v.replace("\t", " ").replace("\n", " ") for v in vals))
    return "\n".join(lines) + "\n"
