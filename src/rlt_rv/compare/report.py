"""RLT-RV-004 consolidated JSON and Markdown assessment."""

from __future__ import annotations

import json
from pathlib import Path

from ..util import atomic_write_text


def _val(v) -> str:
    s = json.dumps(v, sort_keys=True, ensure_ascii=False)
    return s if len(s) <= 60 else s[:57] + "…"


def markdown(a: dict) -> str:
    o = a["overall"]
    L = [f"# Comparative assessment — {a['experiment'].get('id', '(invalid)')}", ""]
    if "title" in a["experiment"]:
        L += [a["experiment"]["title"], ""]
    L += [f"**Overall: {o['status']}** (exit {o['exit']})", ""]
    L += [f"- {r}" for r in o["reasons"]] + ["", f"_Scope:_ {o['scope']}", ""]
    if o["status"] == "INVALID":
        return "\n".join(L) + "\n"
    L += ["## Identity", "", f"- experiment registration sha256 `{a['experiment']['sha256']}`",
          f"- assessment sha256 `{a['assessment_sha256']}` (excludes environment and timing)", ""]
    L += ["| version | label | commit | tree | git archive sha256 |", "|---|---|---|---|---|"]
    for side in ("baseline", "candidate"):
        s = a["subject"][side]
        L.append(f"| {side} | {s.get('label') or ''} | `{s['commit']}` | `{s['tree']}` | `{s['archive_sha256']}` |")
    L += ["", "| pinned input | sha256 |", "|---|---|"]
    L += [f"| {i['role']} | `{i['sha256']}` |" for i in a["inputs"]]
    L += ["", "## Requirements", ""]
    for r in a["requirements"]:
        m = r["mathematical"]
        L += [f"### {r['id']}", "", r["statement"], "",
              f"- defect on baseline: **{r['defect']}**",
              f"- correction on candidate: **{r['correction']}**",
              f"- regression cases: **{r['regression']}**",
              f"- universal correctness: **{r['universal_correctness']}**",
              f"- mathematical (RLT): **{m['status']}**"]
        for c in m["claims"]:
            L.append(f"  - `{c['claim']}`: {c['status']}; {c.get('written') or ''} ⟶ checked `{c.get('checked_goal')}` "
                     f"under {c.get('axiom_set')}; {c.get('mathematical')}; certificate {c.get('certificate_origin')}, "
                     f"replay {c.get('replay')}; result `{c.get('result_sha256')}`"
                     + (f"; {c['detail']}" if c.get("detail") else ""))
        L.append("")
    L += ["## Cases (identical inputs on both versions)", "",
          "| case | kind | req | baseline exp→obs | candidate exp→obs | observed (baseline / candidate) |",
          "|---|---|---|---|---|---|"]
    for c in a["cases"]:
        def cell(s):
            mark = "" if s["matched"] else " ✗"
            why = f" ({s['reason']})" if s["reason"] else ""
            return f"{s['expected']}→{s['observed']}{why}{mark}"
        L.append(f"| {c['id']} | {c['kind']} | {c['requirement']} | {cell(c['baseline'])} | {cell(c['candidate'])} | "
                 f"{_val(c['baseline']['observed_value'])} / {_val(c['candidate']['observed_value'])} |")
    L += ["", "## Controls", ""]
    L += [f"- {k}: **{v['status']}**" for k, v in sorted(a["controls"].items())]
    env = a.get("environment") or {}
    iso = env.get("isolation") or {}
    lim = a["execution_limits"]
    L += ["", "## Execution environment (excluded from the assessment digest)", "",
          f"- isolation: {iso.get('backend')} namespaces {', '.join(iso.get('namespaces', []))}; network {iso.get('network')}; "
          f"hidden {', '.join(iso.get('hidden', []))}",
          f"- residual exposure: {iso.get('residual_exposure')}",
          f"- limits: timeout {lim['timeout_seconds']} s, memory {lim['memory_mb']} MiB, output {lim['max_output_bytes']} bytes",
          f"- python {env.get('python')} ({env.get('python_implementation')}), {env.get('git')}, rlt-rv {env.get('rlt_rv')}",
          f"- platform {env.get('platform')}"]
    if env.get("rlt"):
        r = env["rlt"]
        L.append(f"- RLT commit `{r.get('commit')}` (tracked files clean: {r.get('tracked_files_clean')}), "
                 f"binary sha256 `{r.get('binary_sha256')}`")
    L.append("- no AI model or network service is used by this assessment")
    return "\n".join(L) + "\n"


def write(a: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    atomic_write_text(out / "assessment.json", json.dumps(a, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    atomic_write_text(out / "assessment.md", markdown(a))
