"""One-page markdown summary of validated O2 evidence (registration 001 §4 item 5).

Rendered only from evidence the validator verified; every number comes from summary.json and the matrices.
"""

from __future__ import annotations

from pathlib import Path

from . import registration as R
from .util import read_json, sha256_file


def _counts(d: dict) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(d.items())) or "none"


def render(d, *, validation: dict, native=None, native_validation=None) -> str:
    """native is rendered only together with a VERIFIED native_validation (Correction 001 P06)."""
    if native is not None and (native_validation or {}).get("verdict") != "VERIFIED":
        raise ValueError("native records are rendered only after validate_native verified them")
    d = Path(d)
    run, s, pre = read_json(d / "run.json"), read_json(d / "summary.json"), read_json(d / "preflight.json")
    lines = [f"# RLT-OXI-001 O2 — same-export comparison summary ({run['mode']})", "",
             f"Status **{s['status']}**; validator {validation['verdict']} (exit {validation['exit']}). "
             f"Evidence manifest SHA-256 `{sha256_file(d / 'SHA256SUMS')}`. Registration `{R.REGISTRATION_COMMIT}`, "
             f"controls `{R.CONTROLS_COMMIT}`, roster `{R.ROSTER_SHA256}`, specification {R.SPEC['version']} `{R.SPEC['sha256']}`.", "",
             "## Engines and applicability", "", "| Engine | Basis | Executable SHA-256 | Applicability |", "|---|---|---|---|"]
    for eng in R.ENGINES:
        b = pre["backends"][eng]
        role = {"oxilean": "all 15 exports; one observation per export in both matrices",
                "nanoda": "all 15 exports; primary matrix", "nanoda-patched-candidate": "all 15 exports; sensitivity matrix only"}[eng]
        lines.append(f"| {eng} | export_replay | `{b.get('executable_sha256')}` | {role} |")
    lim = run["limits"]
    lines += ["", f"Serial; {lim['timeout_s']} s wall and {lim['memory_mib']} MiB address space per execution; Nanoda stack "
              f"{lim['stack_bytes'] // (1024 * 1024)} MiB, one thread, nat/string extensions, permissive axioms; OxiLean with no extra flags. "
              "Mapping: accepted adapter (O1 admission) under specification v1.0.0.", "",
              "## Per-engine local and closure outcomes (263 records each)", "", "| Engine | Local | Closure |", "|---|---|---|"]
    for eng, t in s["engine_totals"].items():
        lines.append(f"| {eng} | {_counts(t['local_subkind'])} | {_counts(t['closure_subkind'])} |")
    for k in ("primary", "sensitivity"):
        m = s[k]
        lines += ["", f"## {k.capitalize()} matrix: {' × '.join(m['engines'])}", "", f"Row classes: {_counts(m['classes'])}.", "",
                  f"Kernel disagreements ({len(m['disagreements'])}):" + ("" if m["disagreements"] else " none.")]
        for x in m["disagreements"]:
            cells = "; ".join(f"{e} {c['outcome']}{'/' + c['subkind'] if c.get('subkind') else ''} (native {c.get('native_verdict')!r}: "
                              f"{c.get('diagnostic')!r})" for e, c in x["cells"].items())  # verbatim (Correction 001 P06)
            clo = ", ".join(f"{e} {c['outcome']}{'/' + c['subkind'] if c.get('subkind') else ''}" for e, c in x["closure"].items())
            lines.append(f"- `{x['export_path']}` `{x['record']}`: local {cells}; closure {clo}")
    t = s["transitions"]
    lines += ["", "## Pinned → patched Nanoda (paired, not pooled)", "", f"Counts: {_counts(t['counts'])}."]
    for x in t["pinned_to_patched"][:40]:
        lines.append(f"- `{x['export_path']}` `{x['record']}`: local {x['local'][0]} → {x['local'][1]}, closure {x['closure'][0]} → "
                     f"{x['closure'][1]}, class {x['class'][0]} → {x['class'][1]}")
    if len(t["pinned_to_patched"]) > 40:
        lines.append(f"- … {len(t['pinned_to_patched']) - 40} more in summary.json")
    lines += ["", "## Registered Nanoda cases", "", "| Case | OxiLean | Pinned | Patched |", "|---|---|---|---|"]
    for c in s["registered_cases"]:
        e = c["engines"]
        lines.append(f"| {c['case']} | {e['oxilean']} | {e['nanoda']} | {e['nanoda-patched-candidate']} |")
    lines += ["", f"## Notes for review ({len(s['notes'])} exploratory rows outside agree_pass)", ""]
    for x in s["notes"][:40]:
        lines.append(f"- `{x['export_path']}` `{x['record']}`: primary {x['primary']}, sensitivity {x['sensitivity']}")
    if native:
        lines += ["", "## Native source companion (module-scoped, separate from the matrices)", "",
                  f"Validated against the approved supplement `{native_validation['supplement_sha256']}`: "
                  f"{native_validation['status']}, {native_validation['observations']} module observations. "
                  f"Resource qualification: {native.get('resource_qualification')}.", ""]
        for o in native["observations"]:
            lines.append(f"- {o['id']} (`{o['source']['path']}`, SHA-256 `{o['source']['registered_sha256']}`, before = after): "
                         f"{o.get('module_verdict')}; argv `{' '.join(o['argv'])}`; stdout `{o.get('stdout_sha256')}`")
    lines += ["", "## Qualifications", "",
              "Both matrices replay the same export bytes: agreement says nothing about export fidelity or the intended statement. "
              "Kernel proof rejection is a rejection of the proof as supplied, never a refutation of the theorem. Permitting axioms for "
              "kernel checking establishes no axiom policy; the byte-identical simple_add admitted/challenge exports count once. "
              "The patched Nanoda is an RLT-NANODA-001 research candidate, a sensitivity comparison only, never a third independent kernel. "
              "ERROR, TIMEOUT, UNSUPPORTED and NOT_RUN cells are neither PASS nor FAIL. Bounded corpus of 15 exports / 263 records; "
              "no Mathlib-scale or sampling claim.", ""]
    return "\n".join(lines)
