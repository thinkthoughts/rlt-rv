"""The derived assessment of a frozen workspace, as JSON and Markdown. Recomputable, so also checkable."""

from __future__ import annotations

from . import model
from ._io import WorkspaceError, inventory, locked, pretty, publish, read, sha256

LIMITATIONS = (
    "Digests identify bytes. They show neither authorship nor truth, and checking them replays no proof.",
    "Roles and operator names are stated by whoever ran the workspace and are not authenticated.",
    "Every kernel result is relative to the stated axiom set, convention and assumptions.",
    "Whether a formal statement says what its written source says is not established here.",
    "Comparative results cover the registered cases only, and the sandbox is meant for trusted fixtures, not hostile code.",
)


def trusted_subjects(reg: dict) -> list[dict]:
    sha = {a["id"]: a["sha256"] for a in reg["artifacts"]}
    return [{"obligation": o["id"], "sha256": sha[o["spec"]["experiment"]]} for o in reg["obligations"] if o["workflow"] == "RLT-OP-004"]


def replay_steps(reg: dict, manifest_sha256: str, name: str = "PACKAGE.zip") -> list[str]:
    trust = "".join(f" --trust-subject {t['sha256']}" for t in trusted_subjects(reg))
    return [f"rlt-sdk workspace inspect {name} --expect-manifest {manifest_sha256}",
            f"rlt-sdk workspace replay {name} --out NEW_DIRECTORY --expect-manifest {manifest_sha256} --allow-exec{trust}"]


def document(ws) -> dict:
    """The report of a frozen workspace, computed from it."""
    man, sha = ws._check_freeze()
    doc, _, _ = ws.reconciliation()
    reg = ws.registration
    keep = ("id", "workflow", "role", "required", "question", "registered", "native", "normalized", "execution", "dimensions",
            "test_obligation", "open", "measurements", "run", "executed_by", "attempts")
    if ws.version == 2:
        keep += ("policy", "comparison", "current_attempt", "last_definite")
    rep = {"format": "rlt-ws/report/1", "id": reg["id"], "title": reg["title"], "question": reg["question"], "role": ws.doc["role"],
           "freeze_manifest_sha256": sha, "registration_sha256": ws.registration_sha256, "parent": reg["parent"], "overall": doc["overall"],
           "obligations": [{k: r[k] for k in keep} for r in doc["obligations"]], "evidence": doc["evidence"],
           "missing_artifacts": man["missing_artifacts"],
           "unresolved": [{"id": r["id"], "required": r["required"], "reasons": r["test_obligation"]["reasons"]}
                          for r in doc["obligations"] if r["test_obligation"]["status"] == "UNRESOLVED"],
           "limitations": [*LIMITATIONS, *reg.get("limitations", [])], "replay": replay_steps(reg, sha)}
    if ws.version == 1:
        return model.conform(rep, "report")
    rep.update(format="rlt-ws/report/2", policies=doc["policies"],
               current_attempts=[{"id": r["id"], "required": r["required"], "class": r["test_obligation"]["class"],
                                  "current_attempt": r["current_attempt"], "last_definite": r["last_definite"]}
                                 for r in doc["obligations"] if r["test_obligation"]["class"] in ("CURRENT_ATTEMPT_UNSUCCESSFUL", "NOT_ATTEMPTED", "ATTEMPTS_DISAGREE")])
    return model.conform(rep, "report-2")


def _md(s) -> str:
    """Workspace text inside Markdown: one line, with active characters escaped."""
    out = " ".join(str(s).split())
    for c in "\\`*_[]<>|#":
        out = out.replace(c, "\\" + c)
    return out


def markdown(r: dict) -> str:
    o = r["overall"]
    L = [f"# {_md(r['title'])}", "", f"Workspace `{r['id']}`, executed as **{r['role']}**. Derived from freeze manifest "
         f"`{r['freeze_manifest_sha256']}`.", "", f"**Question.** {_md(r['question'])}", "",
         f"**Test obligations: {o['status']}** ({o['satisfied']} of {o['required']} required satisfied). This says {o['meaning']}.", ""]
    if r["parent"]:
        L += [f"Amends `{r['parent']['id']}` (registration `{r['parent']['registration_sha256']}`): {_md(r['parent']['reason'])}", ""]
    L += ["## Registered and observed", "", "| Obligation | Workflow | Role | Registered | Observed (native) | Execution | Test obligation |",
          "|---|---|---|---|---|---|---|"]
    for x in r["obligations"]:
        L.append(f"| {x['id']}{'' if x['required'] else ' (optional)'} | {x['workflow']} | {x['role']} | {x['registered']['native']} | "
                 f"{x['native'] or 'none'} | {x['execution']['status']} | {x['test_obligation']['status']} |")
    L += ["", "A satisfied control means the registered negative outcome was observed. It leaves a rejected proof rejected.", "",
          "## Separate dimensions", "", "| Obligation | Artifact identity | Proof replay | Statement | Axiom policy | Structure | Software comparison |",
          "|---|---|---|---|---|---|---|"]
    for x in r["obligations"]:
        d = x["dimensions"]
        L.append(f"| {x['id']} | " + " | ".join(d[k] for k in ("artifact_identity", "proof_replay", "statement", "axiom_policy",
                                                               "structural_correspondence", "software_comparison")) + " |")
    L += ["", "Source fidelity and physical observation are `NOT_ESTABLISHED` for every obligation.", "", "## Evidence by kind", ""]
    ev = r["evidence"]
    L.append("**Mathematical** (satisfied claims, kernel replay):")
    L += [f"- {m['obligation']}: {_md(m['checked_goal'])}, {m['status']} under {m['axiom_set']} ({m['convention']})"
          + (", assuming " + "; ".join(f"{_md(a['name'])}: {_md(a['written'])}" for a in m["assumptions"]) if m["assumptions"] else "")
          + (f". Written source {m['source']['artifact']}, {_md(m['source']['locator'])}: fidelity NOT_ESTABLISHED" if m["source"] else "")
          for m in ev["mathematical"]] or ["- none"]
    for key, label in (("lean_export_replay", "Lean export replay"), ("structural_correspondence", "Structural correspondence"),
                       ("computational", "Computational")):
        L += ["", f"**{label}**:"] + ([f"- {x['obligation']}: {x.get('status') or x.get('native')}" for x in ev[key]] or ["- none"])
    L += ["", "**Physical** (recorded as stated):"] + ([f"- {x['id']}: {_md(x['statement'])}, {x['status']}" for x in ev["physical"]] or ["- none"])
    for x in r["obligations"]:
        m = x["measurements"]
        if m:
            s = m["source"]
            L += ["", f"## Blast radius of the correction in {x['id']}", "",
                  f"- Source: {len(s['files_changed'])} file(s) changed, {s['files_unchanged']} unchanged; "
                  + ", ".join(f"`{f['path']}` +{f['lines_added']} −{f['lines_removed']}" for f in s["files_changed"]),
                  f"- Corrected cases: {', '.join(m['cases_corrected']) or 'none'}", f"- Regressed cases: {', '.join(m['cases_regressed']) or 'none'}",
                  f"- Unchanged controls: {', '.join(m['unchanged_controls']) or 'none'}",
                  f"- Controls whose observation changed: {', '.join(m['controls_with_changed_observation']) or 'none'}", f"- Scope: {m['scope']}"]
    if r["format"] == "rlt-ws/report/2":
        L += ["", "## Comparison policies", "", "Registered expectations and observations were compared under these policies, resolved in the "
              "registry of whoever computed this report:", ""]
        L += [f"- {p['kind']}: `{_md(p['id'])}` {p['version']}, SHA-256 `{p['sha256']}`" for p in r["policies"]]
        L += ["", "## Current attempts", ""]
        L += [f"- {x['id']}: {x['class']}" + (f"; current {x['current_attempt']['run']} {x['current_attempt']['execution']}" if x["current_attempt"] else "")
              + (f"; last definite observation {x['last_definite']['run']} ({x['last_definite']['native']}) retained, not deciding" if x["last_definite"]
                 and (not x["current_attempt"] or x["last_definite"]["run"] != x["current_attempt"]["run"]) else "")
              for x in r["current_attempts"]] or ["- every obligation's current attempt is definite"]
    L += ["", "## Open", ""]
    opened = [f"- {x['id']}: {_md('; '.join(x['test_obligation']['reasons']))}" for x in r["obligations"] if x["test_obligation"]["reasons"]]
    opened += [f"- missing artifact {a['id']} (`{a['path']}`, SHA-256 `{a['sha256']}`" + (f", locator {_md(a['locator'])}" if a["locator"] else "") + ")"
               for a in r["missing_artifacts"]]
    L += opened or ["- no unmet obligation and no missing artifact"]
    L += ["", "## Limitations", ""] + [f"- {_md(x)}" for x in r["limitations"]]
    L += ["", "## Independent replay", "", "Export a package, then, elsewhere:", "", "```sh", *r["replay"], "```", ""]
    return "\n".join(L)


def write_reports(ws, operator: str | None) -> dict:
    with locked(ws.root):
        ws.events = ws._chain()
        if ws.state not in ("FROZEN", "REPORTED"):
            raise WorkspaceError("NOT_FROZEN", f"a report is derived from a frozen workspace (state {ws.state})")
        doc = document(ws)
        want = {"report.json": pretty(doc), "report.md": markdown(doc).encode("utf-8")}
        for n, data in want.items():
            have = read(ws.root, f"reports/{n}")
            if have is None:
                publish(ws.root / "reports" / n, data)
            elif have != data:
                raise WorkspaceError("REPORT_ALTERED", f"reports/{n} is not the report of this workspace")
        if ws.state == "FROZEN":
            ws._event("report", operator, {f"reports/{n}": sha256(d) for n, d in want.items()})
    return doc


def check_reports(ws) -> None:
    """Reports lie outside the freeze manifest; they are held to what the frozen content gives."""
    doc = document(ws)
    want = {"report.json": pretty(doc), "report.md": markdown(doc).encode("utf-8")}
    if set(inventory(ws.root / "reports")) != set(want) or any(read(ws.root, f"reports/{n}") != d for n, d in want.items()):
        raise WorkspaceError("REPORT_ALTERED", "reports/ is not the report of the frozen content")
