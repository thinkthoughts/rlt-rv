"""Labelled synthetic engines for controls and developer tests (registration 002 §4). Never live evidence.

Each synthetic engine is a small stdlib-only program. It locates its input (OxiLean: last argument; Nanoda:
``export_file_path`` of its configuration), hashes it, and replays the plan entry for that digest: stdout,
stderr, exit status, an optional delay and an optional append to its input. The plan is generated here from
the roster with the accepted reader, emulating the accepted report contracts.
"""

from __future__ import annotations

import copy
import json
import os
import stat
import sys
from pathlib import Path

from . import registration as R
from .util import sha256_file, write_json

_SCRIPT = r'''#!{python} -I
# RLT-OXI-001 O2 synthetic engine ({engine}); labelled synthetic, never live evidence.
import hashlib, json, os, sys, time
ENGINE = {engine!r}
plan = json.load(open(os.environ["RLT_O2_SYNTH_PLAN"]))
if ENGINE == "oxilean":
    path = sys.argv[-1]
else:
    path = json.load(open(sys.argv[1]))["export_file_path"]
sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
p = plan[ENGINE][sha]
if p.get("sleep"):
    time.sleep(p["sleep"])
if p.get("append_input"):
    with open(path, "ab") as f:
        f.write(b"\n")
sys.stdout.write(p["stdout"])
sys.stderr.write(p["stderr"])
sys.exit(p["exit"])
'''

_PANIC = "called `Option::unwrap()` on a `None` value"


def write_engines(d) -> dict:
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    ids = {}
    for eng in R.ENGINES:
        p = d / f"synthetic-{eng}"
        p.write_text(_SCRIPT.format(python=sys.executable, engine=eng))
        p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        ids[eng] = {"executable": str(p), "executable_sha256": sha256_file(p)}
    return ids


def _ox_template() -> dict:
    root = Path(__file__).resolve().parents[5]
    return json.loads((root / "tests" / "data" / "oxilean" / "pass.plain.json").read_text())


def oxilean_report(exp, overrides: dict | None = None) -> tuple[str, int]:
    """A consistent plain --json-full report: every record verified unless overridden {record: (verdict, detail)}."""
    overrides = overrides or {}
    d = _ox_template()
    d["input"] = {"path": Path(exp.path).name, "sha256": exp.sha256, "size_bytes": exp.size_bytes,
                  "format_version": exp.format_version}
    d["pins"]["file_lean_version"] = exp.lean_version
    d["pins"]["file_lean_githash"] = exp.lean_githash
    decls = []
    for rec, kind in exp.records:
        v, det = overrides.get(rec, ("verified", None))
        decls.append({"name": rec, "kind": kind, "verdict": v, "micros": 1, "detail": det})
    d["decls"] = decls
    d["rejected"] = [{"name": x["name"], "reason": x["detail"] or ""} for x in decls if x["verdict"] == "rejected"]
    feats: dict = {}
    for x in decls:
        if x["verdict"] == "unsupported":
            feats.setdefault(x["detail"] or "", []).append(x["name"])
    d["unsupported_features"] = [{"feature": k, "count": len(v), "decls_capped": False, "decls": v} for k, v in feats.items()]
    d["totals"] = {"verified": sum(x["verdict"] == "verified" for x in decls),
                   "unsupported": sum(x["verdict"] == "unsupported" for x in decls),
                   "rejected": len(d["rejected"]), "wall_ms": 1}
    return json.dumps(d) + "\n", 1 if d["rejected"] else 0


def nanoda_lines(exp, overrides: dict | None = None) -> tuple[str, int]:
    """One line per declaration: verified unless overridden {declaration: (verdict, detail, at)}."""
    overrides = overrides or {}
    lines, bad = [], False
    for name, d in exp.declarations.items():
        v, det, at = overrides.get(name, ("verified", None, None))
        bad |= v in ("rejected", "error")
        lines.append(json.dumps({"name": name, "kind": d.kind, "verdict": v, "detail": det, "at": at}))
    return "".join(x + "\n" for x in lines), 1 if bad else 0


def _registered_overrides() -> dict:
    """Engine -> export sha256 -> declaration/record overrides reproducing nanoda.CASES."""
    from rlt_rv.backends import nanoda
    ox_det = {"IndexedProj-N1-two-constructors.ndjson": "invalid projection: Nat has 2 constructors",
              "IndexedProj-N2-field-out-of-range.ndjson": "field index 2 out of range",
              "IndexedProj-N3-not-an-inductive.ndjson": "invalid projection: expected an element of Idx"}
    pat_det = {"IndexedProj-N1-two-constructors.ndjson": "Invalid projection: Nat is not an inductive type with exactly one constructor",
               "IndexedProj-N2-field-out-of-range.ndjson": "Ran out of constructor telescope getting field 2",
               "IndexedProj-N3-not-an-inductive.ndjson": "Invalid projection: the type of the projected value is not an inductive type"}
    out = {R.OXILEAN: {}, R.NANODA: {}, R.NANODA_PATCHED: {}}
    for c in nanoda.CASES:
        pin = {}
        for rec, (o, sub, pat) in c["expected"]["pinned"].items():
            line = 496 if "496" in pat else 499
            pin[rec] = ("error", _PANIC, f"/build/nanoda_lib/src/tc.rs:{line}")
        out[R.NANODA][c["sha256"]] = pin
        out[R.NANODA_PATCHED][c["sha256"]] = {rec: ("rejected", pat_det[c["file"]], "Idx.get")
                                              for rec in c["expected"]["patched-candidate"]}
        out[R.OXILEAN][c["sha256"]] = {rec: ("rejected", ox_det[c["file"]]) for rec in c["expected"]["oxilean"]}
    return out


def plan(entries, *, scenario: str = "clean") -> dict:
    """scenario: clean | faults (O2-P02) | deviation (O2-P05) | mutate_input (O2-R01)."""
    reg = _registered_overrides()
    by_path = {e.path: e for e in entries}
    p = {eng: {} for eng in R.ENGINES}
    for e in entries:
        exp = e.export
        ox = dict(reg[R.OXILEAN].get(e.sha256, {}))
        nan = {eng: dict(reg[eng].get(e.sha256, {})) for eng in (R.NANODA, R.NANODA_PATCHED)}
        s, c = oxilean_report(exp, ox)
        p[R.OXILEAN][e.sha256] = {"stdout": s, "stderr": "", "exit": c}
        for eng in (R.NANODA, R.NANODA_PATCHED):
            s, c = nanoda_lines(exp, nan[eng])
            p[eng][e.sha256] = {"stdout": s, "stderr": "", "exit": c}
    sdk = "sdk/src/rlt_sdk/demos/data/lean/"
    if scenario == "faults":
        rr = by_path[sdk + "upstream.RecRuleJunk.ndjson"]
        p[R.OXILEAN][rr.sha256] = {"stdout": "", "stderr": "oxilean-verify: refused input: synthetic refusal\n", "exit": 2}
        kg = by_path[sdk + "upstream.KGuardCollision.ndjson"]
        p[R.NANODA][kg.sha256] = dict(p[R.NANODA][kg.sha256], sleep=4)
        sol = by_path[sdk + "simple_add.solution.ndjson"]
        s, c = nanoda_lines(sol.export, {"instAddNat": ("error", "synthetic panic", "/build/nanoda_lib/src/tc.rs:1")})
        p[R.NANODA_PATCHED][sol.sha256] = {"stdout": s, "stderr": "", "exit": c}
        wrong = by_path[sdk + "simple_add.challenge-wrong.ndjson"]
        s, c = oxilean_report(wrong.export, {"Nat.add": ("rejected", "synthetic rejection")})
        p[R.OXILEAN][wrong.sha256] = {"stdout": s, "stderr": "", "exit": c}
    elif scenario == "deviation":
        ip = by_path["src/rlt_rv/data/nanoda/IndexedProj.ndjson"]
        s, c = nanoda_lines(ip.export, {})
        p[R.NANODA][ip.sha256] = {"stdout": s, "stderr": "", "exit": c}
    elif scenario == "mutate_input":
        rr = by_path[sdk + "upstream.RecRuleJunk.ndjson"]
        p[R.OXILEAN][rr.sha256] = dict(p[R.OXILEAN][rr.sha256], append_input=True)
    elif scenario != "clean":
        raise ValueError(scenario)
    return p


def prepare(d, entries, *, scenario="clean", engines=R.ENGINES) -> Path:
    """Write synthetic engines, identities.json and plan.json into d; omit engines not in `engines`."""
    d = Path(d)
    ids = write_engines(d / "bin")
    write_json(d / "identities.json", {k: v for k, v in ids.items() if k in engines})
    write_json(d / "plan.json", plan(entries, scenario=scenario))
    return d


__all__ = ["prepare", "plan", "oxilean_report", "nanoda_lines", "write_engines", "copy", "os"]
