"""RLT-OXI-001 O1: registered report-admission controls for the declaration-comparison adapter.

Registered before the O1 correction (docs/RLT-OXI-001-O1-CONTROLS.md). Each control replaces the backend
process result (``engines.run_backend``) with a synthetic one, runs ``engines.run_oxilean`` or
``engines.run_nanoda`` on the demo export ``simple_add.solution.ndjson``, and states the registered
outcome: run status, cells and closure outcomes (outcome, subkind), and where registered the native
verdict kept in a cell and a diagnostic fragment.

These are tests of RLT-RV's adapter. They say nothing about OxiLean's or Nanoda's kernels.

    evaluate(engines_module, control) -> {"id", "result": PASS|FAIL|ERROR, "observed", "mismatches"}
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
EXPORT = REPO / "sdk" / "src" / "rlt_sdk" / "demos" / "data" / "lean" / "simple_add.solution.ndjson"
INVALID_EXPORT = EXPORT.with_name("simple_add.invalid-term.ndjson")
DATA = REPO / "tests" / "data" / "oxilean"
T = "simple_add"
BASE = {"started": True, "timed_out": False, "exit_code": 0, "stderr": b"", "stdout": b"",
        "wall_s": 0.1, "max_rss_kib_children": 1}
ADMIT = "report not admitted"  # registered diagnostic prefix of an inadmissible report


def _doc(name="pass.plain.json"):
    return json.loads((DATA / name).read_text())


def _retotal(d):
    for v in ("verified", "unsupported", "rejected"):
        d["totals"][v] = sum(1 for x in d["decls"] if x.get("verdict") == v)


# ---------------------------------------------------------------- OxiLean report builders
def ox_pass(d):
    return d


def ox_wrong_sha(d):
    d["input"]["sha256"] = "0" * 64
    return d


def ox_null_sha(d):
    d["input"]["sha256"] = None
    return d


def ox_wrong_size(d):
    d["input"]["size_bytes"] += 1
    return d


def ox_conflict(d):  # O1-N02, exactly as in o1-diagnostic.py
    d["decls"].insert(0, {**next(r for r in d["decls"] if r["name"] == T), "verdict": "rejected", "detail": "injected rejection"})
    return d


def ox_dup_identical(d):
    rec = next(r for r in d["decls"] if r["name"] == T)
    d["decls"].append(dict(rec))
    _retotal(d)
    return d


def ox_unknown_verdict(d):
    next(r for r in d["decls"] if r["name"] == T)["verdict"] = "maybe"
    _retotal(d)
    return d


def ox_no_verdict_key(d):
    del next(r for r in d["decls"] if r["name"] == T)["verdict"]
    _retotal(d)
    return d


def ox_bad_totals(d):
    d["totals"]["verified"] -= 1
    return d


def ox_unknown_record(d):
    d["decls"].append({"name": "bogus", "kind": "thm", "verdict": "verified", "micros": 1, "detail": None})
    _retotal(d)
    return d


def ox_out_of_order(d):
    d["decls"][0], d["decls"][1] = d["decls"][1], d["decls"][0]
    return d


def ox_compare_in_plain(d):
    d["compare"] = _doc("pass.compare.json")["compare"]
    return d


def ox_wrong_tool(d):
    d["tool"]["name"] = "some-other-checker"
    return d


def ox_rejected_list_empty(d):
    d["rejected"] = []
    return d


def ox_missing_record(d):  # tests/test_oxilean_backend.py test_missing_evidence_is_never_pass
    d["decls"] = [x for x in d["decls"] if x["name"] != "instAddNat"]
    d["totals"]["verified"] -= 1
    return d


def ox_unsupported(d):
    r = next(r for r in d["decls"] if r["name"] == T)
    r["verdict"], r["detail"] = "unsupported", "unsupported feature: synthetic"
    d["unsupported_features"] = [{"feature": "synthetic", "count": 1, "decls_capped": False, "decls": [T]}]
    _retotal(d)
    return d


def ox_extra_top_key(d):
    d["extra"] = 1
    return d


# ---------------------------------------------------------------- Nanoda line builders
def _decls():
    from rlt_rv.backends import lean_export
    return list(lean_export.read(EXPORT).declarations)


def _line(name, verdict="verified", detail=None, at=None, **over):
    x = {"name": name, "kind": "thm" if name == T else "defn", "verdict": verdict, "detail": detail, "at": at}
    x.update(over)
    return json.dumps(x) + "\n"


def na_lines(verdict_of=None, *, names=None, extra=(), replace=None):
    names = _decls() if names is None else names
    verdict_of = verdict_of or {}
    out = []
    for n in names:
        if replace and n in replace:
            out.append(replace[n])
            continue
        v = verdict_of.get(n, "verified")
        out.append(_line(n, v, None if v == "verified" else f"synthetic {v}", None if v == "verified" else "src/synthetic.rs:1"))
    for pos, text in extra:
        out.insert(pos if pos >= 0 else len(out), text)
    return "".join(out)


def _first_record_names():
    from rlt_rv.backends import lean_export
    exp = lean_export.read(EXPORT)
    rec0 = exp.records[0][0]
    return [n for n in exp.declarations if exp.record_of(n) == rec0]


# ---------------------------------------------------------------- the registered roster
# expect: status, cells {record: [outcome, subkind]}, closure {record: [outcome, subkind]},
#         native {record: native verdict}, diagnostic {record: fragment}. Records not named are not checked
#         unless "others" gives an outcome every remaining record must have.
_INADMISSIBLE = lambda native=None, frag=ADMIT, closure=True: {
    "status": "failed", "cells": {T: ["ERROR", "execution_failure"]},
    **({"closure": {T: ["ERROR", "execution_failure"]}} if closure else {}),
    "others": ["ERROR", "execution_failure"], "diagnostic": {T: frag},
    **({"native": {T: native}} if native is not None else {})}

ROSTER = [
    # -- registered in RLT-OXI-001-O1-REGISTRATION.md (unchanged expectations)
    {"id": "O1-P01", "engine": "oxilean", "build": "ox_pass", "exit": 0, "role": "positive",
     "expect": {"status": "completed", "cells": {T: ["PASS", None]}, "closure": {T: ["PASS", None]},
                "native": {T: "verified"}, "others": ["PASS", None]}},
    {"id": "O1-P02", "engine": "nanoda", "lines": "all_verified", "exit": 0, "role": "positive",
     "expect": {"status": "completed", "cells": {T: ["PASS", None]}, "closure": {T: ["PASS", None]},
                "native": {T: "verified"}, "others": ["PASS", None]}},
    {"id": "O1-N01", "engine": "oxilean", "build": "ox_wrong_sha", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "input.sha256")},
    {"id": "O1-N02", "engine": "oxilean", "build": "ox_conflict", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("rejected | verified", "more than once")},
    {"id": "O1-N03", "engine": "oxilean", "build": "ox_pass", "exit": 99, "role": "negative",
     "expect": _INADMISSIBLE("verified", "exit status 99")},
    {"id": "O1-N04", "engine": "nanoda", "lines": "all_nonsense", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("nonsense", "unknown native verdict 'nonsense'")},

    # -- additional OxiLean controls (O1-A..)
    {"id": "O1-A01", "engine": "oxilean", "build": "ox_null_sha", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "input.sha256")},
    {"id": "O1-A02", "engine": "oxilean", "build": "ox_wrong_size", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "input.size_bytes")},
    {"id": "O1-A03", "engine": "oxilean", "build": "ox_dup_identical", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified | verified", "more than once")},
    {"id": "O1-A04", "engine": "oxilean", "build": "ox_unknown_verdict", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("maybe", "decls[")},
    {"id": "O1-A05", "engine": "oxilean", "build": "ox_no_verdict_key", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE(None, "decls[")},
    {"id": "O1-A06", "engine": "oxilean", "build": "ox_bad_totals", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "totals")},
    {"id": "O1-A07", "engine": "oxilean", "build": "ox_pass", "exit": 1, "role": "negative",
     "expect": _INADMISSIBLE("verified", "exit status 1")},
    {"id": "O1-A08", "engine": "oxilean", "build": "ox_pass", "report": "invalid.plain.json", "export": "invalid",
     "exit": 0, "role": "negative", "expect": _INADMISSIBLE("rejected", "exit status 0")},
    {"id": "O1-A09", "engine": "oxilean", "build": "ox_unknown_record", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "bogus")},
    {"id": "O1-A10", "engine": "oxilean", "build": "ox_out_of_order", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "file order")},
    {"id": "O1-A11", "engine": "oxilean", "build": "ox_compare_in_plain", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "compare section unexpected")},
    {"id": "O1-A12", "engine": "oxilean", "build": "ox_wrong_tool", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "not oxilean-verify")},
    {"id": "O1-A13", "engine": "oxilean", "build": "ox_rejected_list_empty", "report": "invalid.plain.json",
     "export": "invalid", "exit": 1, "role": "negative", "expect": _INADMISSIBLE("rejected", "rejected list")},
    {"id": "O1-A14", "engine": "oxilean", "build": "ox_extra_top_key", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "extra")},
    {"id": "O1-A15", "engine": "oxilean", "raw": "[]", "exit": 0, "role": "preserved",
     "expect": {"status": "failed", "cells": {T: ["ERROR", "execution_failure"]}, "others": ["ERROR", "execution_failure"]}},
    # preserved OxiLean behaviour
    {"id": "O1-A20", "engine": "oxilean", "build": "ox_pass", "report": "invalid.plain.json", "export": "invalid",
     "exit": 1, "role": "preserved",
     "expect": {"status": "completed", "cells": {T: ["FAIL", None], "instAddNat": ["PASS", None]},
                "closure": {T: ["FAIL", None]}, "native": {T: "rejected"}}},
    {"id": "O1-A21", "engine": "oxilean", "build": "ox_missing_record", "exit": 0, "role": "preserved",
     "expect": {"status": "completed", "cells": {T: ["PASS", None], "instAddNat": ["ERROR", "missing_evidence"]},
                "closure": {T: ["ERROR", "missing_evidence"]}}},
    {"id": "O1-A22", "engine": "oxilean", "build": "ox_unsupported", "exit": 0, "role": "preserved",
     "expect": {"status": "completed", "cells": {T: ["UNSUPPORTED", "feature"]}, "closure": {T: ["UNSUPPORTED", "feature"]},
                "native": {T: "unsupported"}}},
    {"id": "O1-A23", "engine": "oxilean", "process": {"timed_out": True, "exit_code": -9}, "raw": "", "role": "preserved",
     "expect": {"status": "timeout", "cells": {T: ["TIMEOUT", None]}, "others": ["TIMEOUT", None]}},
    {"id": "O1-A24", "engine": "oxilean", "raw": "", "exit": 2, "stderr": "error: malformed export", "role": "preserved",
     "expect": {"status": "refused", "cells": {T: ["ERROR", "export_incompatibility"]}, "others": ["ERROR", "export_incompatibility"]}},
    {"id": "O1-A25", "engine": "oxilean", "raw": "", "exit": 134, "stderr": "memory allocation of 1048576 bytes failed",
     "role": "preserved", "expect": {"status": "aborted", "cells": {T: ["UNSUPPORTED", "resource_limit"]},
                                     "others": ["UNSUPPORTED", "resource_limit"]}},
    {"id": "O1-A26", "engine": "oxilean", "raw": "", "process": {"started": False, "error": "No such file or directory"}, "role": "preserved",
     "expect": {"status": "failed", "cells": {T: ["ERROR", "execution_failure"]}, "others": ["ERROR", "execution_failure"]}},

    # -- additional Nanoda controls (O1-B..)
    {"id": "O1-B01", "engine": "nanoda", "lines": "target_unknown_verdict", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("nonsense", "unknown native verdict 'nonsense'")},
    {"id": "O1-B02", "engine": "nanoda", "lines": "target_conflict", "exit": 1, "role": "negative",
     "expect": _INADMISSIBLE("rejected | verified", "more than once")},
    {"id": "O1-B03", "engine": "nanoda", "lines": "target_duplicate", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified | verified", "more than once")},
    {"id": "O1-B04", "engine": "nanoda", "lines": "garbage_mid", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "line 3")},
    {"id": "O1-B05", "engine": "nanoda", "lines": "target_extra_key", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE(None, "line")},
    {"id": "O1-B06", "engine": "nanoda", "lines": "target_no_verdict", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE(None, "line")},
    {"id": "O1-B07", "engine": "nanoda", "lines": "target_rejected", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("rejected", "exit status 0")},
    {"id": "O1-B08", "engine": "nanoda", "lines": "all_verified", "exit": 1, "role": "negative",
     "expect": _INADMISSIBLE("verified", "exit status 1")},
    {"id": "O1-B09", "engine": "nanoda", "lines": "torn_tail", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE("verified", "line")},
    {"id": "O1-B10", "engine": "nanoda", "lines": "target_verdict_not_string", "exit": 0, "role": "negative",
     "expect": _INADMISSIBLE(None, "line")},
    {"id": "O1-B11", "engine": "nanoda", "lines": "prefix_garbage_mid", "exit": 134, "stderr": "fatal runtime error",
     "role": "negative", "expect": _INADMISSIBLE(None, "line 2", closure=True)},
    # preserved Nanoda behaviour
    {"id": "O1-B20", "engine": "nanoda", "lines": "target_rejected", "exit": 1, "role": "preserved",
     "expect": {"status": "completed", "cells": {T: ["FAIL", None]}, "closure": {T: ["FAIL", None]}, "native": {T: "rejected"}}},
    {"id": "O1-B21", "engine": "nanoda", "lines": "target_error", "exit": 1, "role": "preserved",
     "expect": {"status": "completed", "cells": {T: ["ERROR", "execution_failure"]}, "native": {T: "error"},
                "diagnostic": {T: "internal panic"}}},
    {"id": "O1-B22", "engine": "nanoda", "lines": "prefix_first_record", "exit": 134,
     "stderr": "thread '<unknown>' has overflowed its stack\nfatal runtime error: stack overflow, aborting", "role": "preserved",
     "expect": {"status": "aborted", "cells": {"Eq": ["PASS", None], "Nat": ["UNSUPPORTED", "resource_limit"],
                                                "outParam": ["NOT_RUN", "after_abort"], T: ["NOT_RUN", "after_abort"]}}},
    {"id": "O1-B23", "engine": "nanoda", "lines": "prefix_first_record_torn", "exit": 139, "stderr": "Segmentation fault",
     "role": "preserved",
     "expect": {"status": "aborted", "cells": {"Eq": ["PASS", None], "Nat": ["ERROR", "execution_failure"],
                                                "outParam": ["NOT_RUN", "after_abort"]}}},
    {"id": "O1-B24", "engine": "nanoda", "lines": "prefix_first_record_torn", "process": {"timed_out": True, "exit_code": -9},
     "role": "preserved", "expect": {"status": "timeout", "cells": {"Eq": ["PASS", None], "Nat": ["TIMEOUT", None], T: ["TIMEOUT", None]}}},
    {"id": "O1-B25", "engine": "nanoda", "lines": "none", "exit": 2, "stderr": "rlt-oxi-nanoda-perdecl: refused input: x",
     "role": "preserved", "expect": {"status": "refused", "cells": {T: ["ERROR", "export_incompatibility"]},
                                     "others": ["ERROR", "export_incompatibility"]}},
    {"id": "O1-B26", "engine": "nanoda", "lines": "target_missing", "exit": 1, "role": "preserved",
     "expect": {"status": "completed", "cells": {T: ["ERROR", "missing_evidence"], "Eq": ["PASS", None]},
                "closure": {T: ["ERROR", "missing_evidence"]}}},
]


def _nanoda_stdout(kind: str) -> str:
    names = _decls()
    first = _first_record_names()
    torn = '{"name":"Nat","kind":"induct'
    return {
        "all_verified": lambda: na_lines(),
        "all_nonsense": lambda: na_lines({n: "nonsense" for n in names}),
        "target_unknown_verdict": lambda: na_lines({T: "nonsense"}),
        "target_conflict": lambda: na_lines(extra=[(0, _line(T, "rejected", "injected rejection", "src/x.rs:1"))]),
        "target_duplicate": lambda: na_lines(extra=[(-1, _line(T))]),
        "garbage_mid": lambda: na_lines(extra=[(2, "this is not a verdict record\n")]),
        "target_extra_key": lambda: na_lines(replace={T: _line(T, extra_field=1)}),
        "target_no_verdict": lambda: na_lines(replace={T: json.dumps({"name": T, "kind": "thm", "detail": None, "at": None}) + "\n"}),
        "target_rejected": lambda: na_lines({T: "rejected"}),
        "target_error": lambda: na_lines(replace={T: _line(T, "error", "called `Option::unwrap()` on a `None` value", "src/tc.rs:499")}),
        "torn_tail": lambda: na_lines() + torn,
        "target_verdict_not_string": lambda: na_lines(replace={T: _line(T, verdict=True)}),
        "prefix_garbage_mid": lambda: na_lines(names=first + ["Nat", "Nat.zero"], extra=[(1, "garbage\n")]),
        "prefix_first_record": lambda: na_lines(names=first),
        "prefix_first_record_torn": lambda: na_lines(names=first) + torn,
        "target_missing": lambda: na_lines(names=[n for n in names if n != T]),
        "none": lambda: "",
    }[kind]()


def build(control: dict) -> tuple[dict, Path]:
    """The synthetic process result and the export path of a control."""
    export = INVALID_EXPORT if control.get("export") == "invalid" else EXPORT
    proc = {**BASE, "exit_code": control.get("exit", 0), "stderr": control.get("stderr", "").encode()}
    if control["engine"] == "oxilean":
        if "raw" in control:
            out = control["raw"]
        else:
            out = json.dumps(globals()[control["build"]](copy.deepcopy(_doc(control.get("report", "pass.plain.json")))))
    else:
        out = _nanoda_stdout(control["lines"])
    proc["stdout"] = out.encode()
    proc.update(control.get("process", {}))
    if proc.get("started") is False:
        proc = {"started": False, "error": proc["error"]}
    return proc, export


def observe(engines, control: dict) -> dict:
    from rlt_rv.backends import lean_export
    proc, export = build(control)
    exp = lean_export.read(export)
    with patch.object(engines, "run_backend", return_value=proc):
        if control["engine"] == "oxilean":
            run = engines.run_oxilean("stub", str(export), exp)
        else:
            run = engines.run_nanoda("stub", str(export), exp)
    closure = engines.closure_outcomes(exp, run)
    return {"status": run.status, "detail": run.detail, "records": run.records, "closure": closure}


def evaluate(engines, control: dict) -> dict:
    try:
        obs = observe(engines, control)
    except Exception as exc:  # noqa: BLE001 - a crash is a control result, recorded
        return {"id": control["id"], "result": "ERROR", "observed": {"exception": f"{type(exc).__name__}: {exc}"},
                "mismatches": [f"raised {type(exc).__name__}"]}
    want, bad = control["expect"], []
    if obs["status"] != want["status"]:
        bad.append(f"status {obs['status']} != {want['status']}")
    for rec, (o, s) in want.get("cells", {}).items():
        c = obs["records"].get(rec, {})
        if (c.get("outcome"), c.get("subkind")) != (o, s):
            bad.append(f"cell {rec} {(c.get('outcome'), c.get('subkind'))} != {(o, s)}")
    for rec, (o, s) in want.get("closure", {}).items():
        c = obs["closure"].get(rec, {})
        if (c.get("outcome"), c.get("subkind")) != (o, s):
            bad.append(f"closure {rec} {(c.get('outcome'), c.get('subkind'))} != {(o, s)}")
    if "others" in want:
        named = set(want.get("cells", {}))
        o, s = want["others"]
        off = [r for r, c in obs["records"].items() if r not in named and (c.get("outcome"), c.get("subkind")) != (o, s)]
        if off:
            bad.append(f"{len(off)} other records not {(o, s)}, e.g. {off[0]}")
    for rec, v in want.get("native", {}).items():
        if obs["records"].get(rec, {}).get("native_verdict") != v:
            bad.append(f"native {rec} {obs['records'].get(rec, {}).get('native_verdict')!r} != {v!r}")
    for rec, frag in want.get("diagnostic", {}).items():
        if frag not in (obs["records"].get(rec, {}).get("diagnostic") or ""):
            bad.append(f"diagnostic {rec} lacks {frag!r}")
    t = obs["records"].get(T, {})
    return {"id": control["id"], "result": "FAIL" if bad else "PASS", "mismatches": bad,
            "observed": {"status": obs["status"], "cell": {k: t.get(k) for k in ("outcome", "subkind", "native_verdict", "diagnostic")},
                         "closure": obs["closure"].get(T)}}


def roster_document() -> dict:
    return {"format": "rlt-rv/oxi-001-o1-controls/1", "export": EXPORT.name, "target": T, "admission_prefix": ADMIT,
            "controls": ROSTER}
