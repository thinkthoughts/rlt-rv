"""Render a declaration-level comparison under the outcome specification it was produced with.

    python -m rlt_rv.outcome_report DISAGREEMENTS.json [--out REPORT.md]

The input is a comparison document (rlt-oxi-001/comparative/2: ``summary`` fields plus a
``register``). Its recorded ``outcome_spec`` identity selects the specification version — the
historical file, never a later revision — whose digest must match. Every row class and cell
outcome in the document must be defined by that version; anything else is refused. Tables are
ordered and labelled from the specification; rows of kind *contradiction* (kernel
disagreements) are listed apart from coverage, export, execution, resource and incomplete rows.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .outcomes import SpecError, for_evidence
from .strictjson import loads as strict_loads_json


def render(doc: dict) -> str:
    sp = for_evidence(doc.get("outcome_spec"))
    counts = doc.get("row_classes", {})
    for k in counts:
        sp.check_row_class(k)
    for e, tally in doc.get("cell_outcomes", {}).items():
        for o in tally:
            sp.check_outcome(o)
    reg = doc.get("register", [])
    for r in reg:
        if r.get("record") is not None:
            sp.check_row_class(r["class"])
            for c in list(r.get("cells", {}).values()) + list(r.get("closure", {}).values()):
                sp.check_outcome(c["outcome"], c.get("subkind"))
    ident = sp.identity()
    out = [f"Outcome specification: `{ident['spec']}` {ident['version']} (SHA-256 `{ident['sha256']}`)", ""]
    out += ["| Row class | Kind | Records | Definition |", "|---|---|---|---|"]
    for c in sp.doc["row_classes"]:
        out.append(f"| {c['name']} | {c['kind']} | {counts.get(c['name'], 0):,} | {c['definition']} |")
    dis = [r for r in reg if r.get("record") is not None and sp.is_disagreement(r["class"])]
    out += ["", f"Kernel disagreements: **{sum(counts.get(c, 0) for c in sp.row_classes if sp.is_disagreement(c))}**", ""]
    for r in dis:
        out.append(f"- {r['entry']} `{r['record']}`: " + ", ".join(
            f"{e} {c['outcome']} ({c.get('native_verdict')}: {(c.get('diagnostic') or '')[:80]})" for e, c in r["cells"].items()))
    if doc.get("cell_outcomes"):
        outs = list(sp.outcomes)
        out += ["", "| Engine | " + " | ".join(outs) + " |", "|---" * (len(outs) + 1) + "|"]
        for e, tally in sorted(doc["cell_outcomes"].items()):
            out.append(f"| {e} | " + " | ".join(f"{tally.get(o, 0):,}" for o in outs) + " |")
    other = {}
    for r in reg:
        if r.get("record") is None or not sp.is_disagreement(r["class"]):
            other.setdefault((r["entry"], r["class"]), []).append(r)
    out += ["", "| Entry | Class | Kind | Rows | Example |", "|---|---|---|---|---|"]
    for (entry, cls), rows in other.items():
        kind = sp.kind_of(cls) if cls in sp.row_classes else "engine run"
        ex = rows[0]
        if ex.get("record") is None:
            sample = ex.get("detail", "")[:110]
        else:
            sample = f"`{ex['record']}`: " + ", ".join(f"{e} {c['outcome']}" + (f"/{c['subkind']}" if c.get("subkind") else "")
                                                       for e, c in ex["cells"].items())
        out.append(f"| {entry} | {cls} | {kind} | {len(rows)} | {sample.replace('|', '/')} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rlt_rv.outcome_report")
    ap.add_argument("document")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        md = render(strict_loads_json(Path(a.document).read_bytes()))
    except SpecError as exc:
        print(f"outcome_report: refused: {exc}", file=sys.stderr)
        return 2
    if a.out:
        Path(a.out).write_text(md)
    else:
        sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
