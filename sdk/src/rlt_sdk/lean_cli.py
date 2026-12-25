"""`rlt-sdk lean ...`: the optional independent Lean-export verification commands (RLT-OXI-001).

Exit status of `rlt-sdk lean verify`: 0 VERIFIED_PASS; 1 PROOF_REJECTED or NOT_ESTABLISHED;
3 UNRESOLVED; 2 INVALID; 69 backend unavailable. `rlt-sdk lean nanoda-regression`: 0 the named
build behaves as registered; 1 it does not; 2 the build is not the named variant; 69 none given. `status` exits 0 whether or not the optional
backend is installed (it is optional).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import _pins
from .discovery import MissingDependency

EXIT = {"VERIFIED_PASS": 0, "PROOF_REJECTED": 1, "NOT_ESTABLISHED": 1, "UNRESOLVED": 3, "INVALID": 2}
EXIT_UNAVAILABLE = 69


def _status(a) -> int:
    from .lean_backends import nanoda_status, oxilean_status
    o, n = oxilean_status(), nanoda_status()
    doc = {"oxilean": o.to_dict(), "nanoda": n.to_dict(), "optional": True,
           "pins": {"source_commit": _pins.OXILEAN_SOURCE_COMMIT, "version": _pins.OXILEAN_VERSION,
                    "lean4export_commit": _pins.OXILEAN_LEAN4EXPORT_COMMIT,
                    "cargo_lock_sha256": _pins.OXILEAN_CARGO_LOCK_SHA256, "rust_toolchain": _pins.OXILEAN_RUST_TOOLCHAIN}}
    if a.json:
        print(json.dumps(doc, indent=2))
    else:
        print(f"OxiLean backend : {'available' if o.available else 'not available'} — {o.detail}")
        print(f"Nanoda (compare): {'available' if n.available else 'not available'} — {n.detail}")
        print("Both are optional; every other rlt-sdk command works without them.")
    return 0


def _verify(a) -> int:
    from .lean_backends import OxiLean
    try:
        ox = OxiLean(a.oxilean, a.provenance)
    except MissingDependency as exc:
        print(f"rlt-sdk: {exc}", file=sys.stderr)
        return EXIT_UNAVAILABLE
    digests = {}
    for s in a.statement_digest:
        if "=" not in s:
            raise SystemExit(f"--statement-digest expects NAME=SHA256, got {s!r}")
        k, v = s.split("=", 1)
        digests[k] = v
    limits = {k: v for k, v in (("decl_fuel", a.decl_fuel), ("decl_timeout_s", a.decl_timeout),
                                ("wall_timeout_s", a.wall_timeout)) if v is not None}
    r = ox.verify(a.export, a.target, challenge=a.challenge, statement_digests=digests or None,
                  permitted_axioms=a.axiom if a.axiom is not None else _pins.LEAN_STANDARD_AXIOMS,
                  kinds=a.kind, limits=limits or None)
    if a.out:
        Path(a.out).write_text(json.dumps(r.to_dict(), indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(json.dumps(r.to_dict(), indent=1, sort_keys=True, ensure_ascii=False) if a.json else r.summary())
    return EXIT[r.assessment]


def _compare(a) -> int:
    from .lean_backends import compare_engines
    try:
        m = compare_engines(a.export, nanoda_variant=a.nanoda_variant)
    except MissingDependency as exc:
        print(f"rlt-sdk: {exc}", file=sys.stderr)
        return EXIT_UNAVAILABLE
    if a.out:
        Path(a.out).write_text(json.dumps(m, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    if a.json:
        print(json.dumps(m, indent=1, sort_keys=True, ensure_ascii=False))
    else:
        print(render_matrix(m))
    return verdict_exit(m) if a.verdict_exit else 0


def verdict_exit(m: dict) -> int:
    """`lean compare --verdict-exit` (RLT-OXI-003, G4 and G5): inability to verify is never 0."""
    replay = [e for e in m["engines"] if e["evidence_basis"] == "export_replay" and e["status"] != "not_run"]
    if any(r["closure"][e["engine"]]["outcome"] == "FAIL" for r in m["rows"] for e in replay) or any(r["record"] == "sorryAx" for r in m["rows"]):
        return 1
    known = all((e.get("identity") or {}).get("variant") != "unidentified" for e in replay)
    whole = bool(m["rows"]) and all(r["export_replay_class"] == "agree_pass" for r in m["rows"])
    return 0 if len(replay) >= 2 and known and whole else 3


def render_matrix(m: dict) -> str:
    engines = [e["engine"] for e in m["engines"]]
    lines = [f"{Path(m['export']['path']).name}: {m['export']['records']} records; engines "
             + ", ".join(f"{e['engine']} ({e['status']})" for e in m["engines"]),
             "classes: " + ", ".join(f"{k} {v}" for k, v in m["classes"].items())]
    if "evidence_scope" in m:
        s = m["evidence_scope"]
        lines.append(f"scope: export replay by {', '.join(s['export_replay']) or 'none'} (the same bytes, sha256 "
                     f"{s['shared_export_sha256'][:16]}…); native source check by {', '.join(s['native_source']) or 'none'}")
    lines.append("cells: engine=OUTCOME/CLOSURE-OUTCOME (registered vocabulary; native verdicts in --json)")
    for row in m["rows"]:
        if row["class"] == "agree_pass":
            continue
        cells = "  ".join(f"{e}={row['cells'][e]['outcome']}/{row['closure'][e]['outcome']}" for e in engines)
        lines.append(f"  {row['class']:24} {row['record']:36} {cells}")
    return "\n".join(lines)


def _regression(a) -> int:
    from .lean_backends import nanoda_regression
    try:
        d = nanoda_regression(a.nanoda, variant=a.variant, provenance=a.provenance, oxilean=a.oxilean)
    except MissingDependency as exc:
        print(f"rlt-sdk: {exc}", file=sys.stderr)
        return EXIT_UNAVAILABLE
    if a.out:
        Path(a.out).write_text(json.dumps(d, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    if a.json:
        print(json.dumps(d, indent=1, sort_keys=True, ensure_ascii=False))
        return d["exit"]
    print(f"{d['status']}  Nanoda {d['variant']}: {d['reason']}")
    for c in d["cases"]:
        n = c["nanoda"]
        what = "; ".join(f"{k} {v['outcome']}" for k, v in n["not_pass"].items()) or "every record PASS"
        ref = "reference NOT_RUN" if c["reference"] is None else f"OxiLean {c['reference']['status']}"
        print(f"  {n['status']:<14} {c['case']:<32} {c['role']:<20} {what} ({n['pass']}/{n['records']} PASS); {ref}")
    print(f"  scope: {d['scope']}\n  result_sha256 {d['result_sha256']}")
    return d["exit"]


def main(a) -> int:
    if a.lean_cmd == "status":
        return _status(a)
    if a.lean_cmd == "verify":
        return _verify(a)
    if a.lean_cmd == "digest":
        from .lean_backends import statement_digest
        print(statement_digest(a.export, a.target))
        return 0
    if a.lean_cmd == "compare":
        return _compare(a)
    if a.lean_cmd == "nanoda-regression":
        return _regression(a)
    if a.lean_cmd == "demo":
        from .demos import lean_demo
        return lean_demo.main(a)
    return 64
