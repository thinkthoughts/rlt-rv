// Registered questions and their life: register, acquire, execute, reconcile, freeze, report, export.
import { get, options, post, q, save, upload } from "../api.js";
import { digest, facts, field, formula, h, note, pick, put, registers, select, size, state, table, when } from "../ui.js";
import { acting, backendPicker, perform, problem, say } from "../run.js";

const DONE = ["register", "acquire", "execute", "reconcile", "freeze", "report"];
const PAST = { acquire: "Artifacts acquired", reconcile: "Reconciled", freeze: "Frozen", report: "Report written", export: "Package exported" };

export async function render([name, tab], ctx) {
  return name ? detail("workspace", name, tab || "obligations", ctx) : list(ctx);
}

async function list() {
  const [d, o] = await Promise.all([get("/api/workspaces"), options()]);
  const rows = d.workspaces.map((w) => (w.problem ? [h("a", { href: `#/workspaces/${w.name}` }, w.name), state(w.problem.code, "bad"), w.problem.message, ""]
    : [h("a", { href: `#/workspaces/${w.name}` }, w.name), [w.title, h("div", { class: "small soft" }, w.id)], w.state, w.overall_recorded ? state(w.overall_recorded) : state("not compared yet", "none")]));
  const name = h("input", { name: "name", required: true, pattern: "[a-z0-9][a-z0-9\\-]{0,47}", maxlength: 48, autocomplete: "off" });
  const source = h("div", { class: "stack" });
  const examples = h("fieldset", {}, h("legend", {}, "Synthetic example"), o.examples.map((x, i) => pick("radio", "example", x.name, x.title, `${x.question} ${x.obligations} obligation${x.obligations === 1 ? "" : "s"}.`, { checked: i === 0, onchange: suggest })));
  const file = h("input", { type: "file", accept: ".json,application/json" }), text = h("textarea", { class: "code", spellcheck: "false" });
  const parent = select([["", "none"], ...d.workspaces.filter((w) => !w.problem).map((w) => [w.name, `${w.name} (${w.id})`])]);
  const own = h("div", { class: "stack" }, field("Registration file", file, "rlt-ws/registration/1, written before anything runs"), field("or its text", text), field("Parent workspace", parent, "Only for a registration that amends another"));
  const mode = h("fieldset", { class: "row" }, h("legend", { class: "hide" }, "Where the registration comes from"), pick("radio", "from", "example", "A synthetic example", null, { checked: true, onchange: swap }), pick("radio", "from", "own", "My registration", null, { onchange: swap }));
  function swap() { put(source, mode.querySelector("input:checked").value === "example" ? examples : own); }
  function suggest() {
    const base = examples.querySelector("input:checked").value, taken = new Set(d.workspaces.map((w) => w.name));
    let n = base;
    for (let i = 2; taken.has(n); i++) n = `${base}-${i}`;
    name.value = n;
  }
  swap(); suggest();
  const operator = h("input", { name: "operator", maxlength: 200, autocomplete: "off" });
  const form = h("form", { class: "sheet stack", onsubmit: acting(async () => {
    const body = { name: name.value.trim(), operator: operator.value.trim() || null };
    if (mode.querySelector("input:checked").value === "example") body.example = examples.querySelector("input:checked").value;
    else {
      if (file.files[0]) body.upload = (await upload(file.files[0])).sha256; else body.registration = text.value;
      if (parent.value) body.parent = parent.value;
    }
    await post("/api/workspaces", body);
    location.hash = `#/workspaces/${body.name}`;
  }) }, h("h2", {}, "Register a workspace"), h("p", { class: "soft" }, "Registering fixes the question, the statements and the expected outcomes. It runs and downloads nothing."),
  mode, source, h("div", { class: "two" }, field("Workspace name", name, "Lower-case letters, digits and hyphens"), field("Operator", operator, "Optional, recorded as stated")), h("div", {}, h("button", { class: "main", type: "submit" }, "Register")));
  return h("div", { class: "stack wide" }, h("h1", {}, "Workspaces"),
    d.workspaces.length ? table("Workspaces", ["Name", "Question", "State", "Recorded result"], rows) : h("p", { class: "prose" }, "There is no workspace yet. Register a synthetic example below to walk through a complete study."),
    d.replays.length > 0 && h("section", { class: "stack" }, h("h2", {}, "Independent replays"), table("Replays", ["Name", "Package", "Comparison", "Reviewer's own result"],
      d.replays.map((r) => [h("a", { href: `#/evidence/replay/${r.name}` }, r.name), r.id || "", r.problem ? state(r.problem.code, "bad") : state(r.status), r.problem ? r.problem.message : state(r.reviewer.overall)]))),
    form);
}

export async function detail(scope, name, tab, ctx) {
  const w = await get(`/api/${scope}/${q(name)}`), reg = w.registration, at = w.status.state, mine = scope === "workspace";
  const base = mine ? `#/workspaces/${name}` : `#/evidence/replay/${name}`;
  const last = Math.max(...w.events.map((e) => DONE.indexOf(e.event)), 0);
  const reached = { REGISTERED: 0, ACQUIRED: 1, EXECUTED: 2, RECONCILED: 3, FROZEN: 4, REPORTED: 5 }[at] ?? last;
  const steps = h("ol", { class: "steps", "aria-label": `Lifecycle, now ${at}` }, [...DONE, "export"].map((s, i) => {
    const done = s === "export" ? w.packages.length > 0 : i <= reached, next = !done && (i === reached + 1);
    return h("li", { class: done ? "done" : next ? "next" : null }, s[0].toUpperCase() + s.slice(1), done && h("span", { class: "hide" }, " (done)"));
  }));
  const tabs = [["obligations", "Obligations"], ["runs", `Runs (${w.runs.length})`], ["artifacts", "Artifacts"], ["files", "Files"], ["history", "History"], ...(mine ? [["amend", "Amend"]] : [])];
  const all = { obligations: () => obligations(w), runs: () => runs(w), artifacts: () => artifacts(w), files: () => files(w), history: () => history(w), amend: () => amend(w) };
  return h("div", { class: "stack wide" },
    h("div", { class: "stack" }, h("p", {}, h("a", { href: mine ? "#/workspaces" : "#/evidence" }, mine ? "All workspaces" : "All evidence")), h("h1", {}, reg.title), h("p", { class: "prose" }, reg.question),
      h("div", { class: "row small soft" }, h("span", {}, reg.id), h("span", {}, `Role ${w.status.role}`), h("span", {}, "Registration ", digest(w.registration_sha256))), steps),
    w.problem && note("bad", h("strong", {}, w.problem.code), h("p", {}, w.problem.message), h("p", { class: "small" }, "Nothing that depends on this is shown as a result.")),
    mine && next(w, ctx),
    overall(w),
    h("nav", { class: "tabs", "aria-label": "Parts of this workspace" }, tabs.map(([id, label]) => h("a", { href: `${base}/${id}`, "aria-current": id === tab ? "page" : null }, label))),
    h("section", {}, await (all[tab] || all.obligations)()));
}

function overall(w) {
  const r = w.reconciliation;
  if (!r) return null;
  const o = r.overall;
  return h("section", { class: "sheet stack tight" }, h("div", { class: "row between" }, h("h2", {}, "Test obligations"), state(o.status)),
    h("p", {}, `${o.satisfied} of ${o.required} required obligations met.`, o.contradicted.length ? ` Contradicted: ${o.contradicted.join(", ")}.` : "", o.unresolved.length ? ` Unresolved: ${o.unresolved.join(", ")}.` : "",
      o.optional_not_satisfied.length ? ` Optional and not met: ${o.optional_not_satisfied.join(", ")}.` : ""),
    h("p", { class: "small soft prose" }, `This says ${o.meaning}.`));
}

// What can be done from this state, and only that.
function next(w, ctx) {
  const name = w.name, can = new Set(w.status.next), box = h("section", { class: "sheet stack" });
  const step = (s, body = {}) => acting(async () => { await post(`/api/workspace/${q(name)}/${s}`, body); say(PAST[s]); ctx.refresh(); });
  const missing = Object.entries(w.artifacts).filter(([, a]) => a.status === "MISSING");
  const parts = [];
  if (can.has("acquire") && missing.length) {
    const zip = h("input", { type: "file", accept: ".zip" }), one = h("input", { type: "file" }), which = select(missing.map(([i]) => [i, i]));
    parts.push(h("div", { class: "stack" }, h("h2", {}, "Acquire the registered artifacts"), h("p", { class: "prose" }, `${missing.length} missing. A file is accepted only with its registered size and SHA-256. Nothing is downloaded.`),
      w.materials && h("div", {}, h("button", { class: w.status.state === "REGISTERED" ? "main" : null, type: "button", onclick: step("acquire", { source: "example" }) }, "Acquire the example materials")),
      h("details", {}, h("summary", {}, "Give files"), h("div", { class: "two" },
        h("form", { class: "stack tight", onsubmit: acting(async () => { if (!zip.files[0]) throw Object.assign(new Error("Choose a zip file holding the registered paths."), { code: "MISSING_FIELD" }); await post(`/api/workspace/${q(name)}/acquire`, { source: (await upload(zip.files[0])).sha256 }); say(PAST.acquire); ctx.refresh(); }) }, field("Zip of registered paths", zip), h("div", {}, h("button", { type: "submit" }, "Acquire from zip"))),
        h("form", { class: "stack tight", onsubmit: acting(async () => { if (!one.files[0]) throw Object.assign(new Error("Choose a file."), { code: "MISSING_FIELD" }); await post(`/api/workspace/${q(name)}/acquire`, { files: { [which.value]: (await upload(one.files[0])).sha256 } }); say(PAST.acquire); ctx.refresh(); }) }, field("Artifact", which), field("Its file", one), h("div", {}, h("button", { type: "submit" }, "Acquire this file")))))));
  }
  if (can.has("execute")) parts.push(execution(w, ctx));
  if (can.has("reconcile")) parts.push(h("div", { class: "stack tight" }, h("h2", {}, w.status.state === "RECONCILED" ? "Reconcile again" : "Reconcile"), h("p", { class: "prose" }, "Compare the registered expectations with what was observed. This reads the evidence and runs nothing."),
    h("div", {}, h("button", { class: w.status.state === "EXECUTED" ? "main" : null, type: "button", onclick: step("reconcile") }, "Reconcile"))));
  if (can.has("freeze")) parts.push(h("div", { class: "stack tight" }, h("h2", {}, "Freeze"), h("p", { class: "prose" }, "Inventory every file and make the workspace immutable. Unresolved and contradicted obligations are frozen as they are."),
    h("div", {}, h("button", { class: "main", type: "button", onclick: step("freeze") }, "Freeze"))));
  if (w.freeze) {
    const p = w.packages[0];
    parts.push(h("div", { class: "stack" }, h("h2", {}, "Frozen"), h("p", { class: "prose" }, "Keep this manifest digest outside the workspace. Whoever can rewrite a whole workspace can make it consistent again; a digest kept elsewhere shows the change."), h("div", {}, digest(w.freeze.manifest_sha256, true)),
      h("div", { class: "row" }, w.status.state === "FROZEN" && h("button", { class: "main", type: "button", onclick: step("report") }, "Write the report"),
        !p && h("button", { class: w.status.state === "REPORTED" ? "main" : null, type: "button", onclick: step("export") }, "Export a package"),
        p && h("button", { type: "button", onclick: acting(() => save(`/api/download/package/${p.id}`, `${p.id}.zip`)) }, `Save the package (${size(p.bytes)})`),
        p && h("a", { class: "button", href: `#/evidence/package/${p.id}` }, "Inspect and replay"), h("a", { class: "button", href: `#/evidence/workspace/${name}` }, "Evidence by kind")),
      w.replays.length > 0 && h("p", {}, "Replayed as: ", w.replays.map((r, i) => [i ? ", " : "", h("a", { href: `#/evidence/replay/${r.name}` }, r.name), " ", state(r.status)]))));
  }
  if (!parts.length) return null;
  return put(box, parts.map((p, i) => (i ? h("div", { class: "rule" }, p) : p)));
}

function execution(w, ctx) {
  const obs = w.registration.obligations, lean = obs.some((o) => ["RLT-OP-003-verify", "RLT-OP-003-compare"].includes(w.kinds[o.id]));
  const first = w.status.state === "ACQUIRED", operator = h("input", { maxlength: 200, autocomplete: "off" }), slot = h("div", {});
  let picker = null;
  if (lean) get("/api/system").then((s) => { picker = backendPicker(s.backends); put(slot, picker.el); }).catch((e) => put(slot, problem(e)));
  const boxes = obs.map((o) => pick("checkbox", "only", o.id, o.id, `${o.question} ${w.procedures[o.id].interface}.`, { checked: true }));
  return h("form", { class: "stack", onsubmit: acting(async () => {
    const only = boxes.map((b) => b.querySelector("input")).filter((i) => i.checked).map((i) => i.value);
    const r = await perform("workspace", { workspace: w.name, only: only.length === obs.length ? null : only, backends: picker ? picker.value() : {}, operator: operator.value.trim() || null });
    if (r) { say(`Recorded ${r.run}`); ctx.refresh(); }
  }) }, h("h2", {}, first ? "Execute" : "Execute again"), h("p", { class: "prose" }, "Runs the registered checkers and records one new run. You see exactly what will run, and consent, before it starts."), slot,
  h("details", {}, h("summary", {}, `Obligations (${obs.length})`), h("fieldset", {}, h("legend", { class: "hide" }, "Obligations to run"), boxes)), field("Operator", operator, "Optional, recorded as stated"),
  h("div", {}, h("button", { class: first ? "main" : null, type: "submit" }, "Review what will run")));
}

const DIMS = { artifact_identity: "Artifact identity", proof_replay: "Proof replay", statement: "Statement", axiom_policy: "Axiom policy", structural_correspondence: "Structural correspondence", software_comparison: "Software comparison", source_fidelity: "Source fidelity", physical_observation: "Physical observation" };
export const dimensions = (d) => h("div", { class: "stack tight" }, h("h3", {}, "Separate dimensions"), facts(Object.entries(DIMS).map(([k, label]) => [label, state(d[k])])), h("p", { class: "small soft" }, "None of these follows from another."));
const val = (v) => (v === null || v === undefined ? h("span", { class: "soft" }, "none") : Array.isArray(v) && v.every((x) => typeof x === "string") ? v.join(", ") || "none" : typeof v === "object" ? h("span", { class: "code" }, JSON.stringify(v)) : typeof v === "string" && /^[0-9a-f]{64}$/.test(v) ? digest(v) : String(v));
export const obligationRegisters = (o, row) => {
  const m = row && row.stable.mathematical, ok = row && row.native === "VERIFIED" && /^ESTABLISHED/.test(m || "");
  return registers({ convention: { id: o.spec.convention, axiom_set: o.spec.axiom_set, mode: o.spec.mode, assumptions: o.spec.assumptions }, expression: o.spec.written,
    relationship: { goal: ok ? row.stable.proved : null, status: m, blank: row ? "none established" : "not compared yet", kernel_accepted_other_goal: row && !ok && row.stable.kernel_verdict === "ACCEPT" ? row.stable.proved : null,
      detail: row && !ok && row.stable.discovery === "NOT_FOUND_WITHIN_BOUNDS" ? "No proof was found within the bounds. That says nothing about the statement's truth." : row && !ok && row.stable.kernel_verdict === "REJECT" ? "The certificate was rejected. A rejected proof is no refutation." : null } }, { compact: true });
};

function obligations(w) {
  const rows = Object.fromEntries((w.reconciliation?.obligations || []).map((r) => [r.id, r])), latest = w.runs.at(-1)?.executions || {};
  return h("div", {}, h("h2", { class: "hide" }, "Obligations"), w.registration.obligations.map((o) => {
    const r = rows[o.id], x = latest[o.id], math = ["RLT-OP-001", "RLT-OP-002"].includes(o.workflow);
    const seen = r ? (r.native ? state(r.native) : state(r.execution.status)) : x ? (x.native ? state(x.native) : state(x.execution.status)) : state("not run", "none");
    return h("details", { class: "ob", id: `ob-${o.id}` }, h("summary", {}, h("span", {}, h("strong", {}, o.id), h("span", { class: "small soft" }, ` ${o.role}${o.required ? "" : ", optional"}`), h("span", { class: "small" }, h("br"), o.question)),
      h("span", { class: "pair" }, h("span", {}, h("span", { class: "tag" }, "Registered"), state(o.expect.native, "none")), h("span", {}, h("span", { class: "tag" }, "Observed"), seen)),
      h("span", {}, h("span", { class: "hide" }, "Test obligation: "), r ? state(r.test_obligation.status) : state("not compared", "none"))),
    h("div", { class: "inside" }, math && obligationRegisters(o, r),
      o.role === "control" && h("p", { class: "small soft" }, "A control is met by the outcome registered for it. A met control leaves a rejected proof rejected."),
      r && r.test_obligation.reasons.length > 0 && note(r.test_obligation.status === "CONTRADICTED" ? "bad" : "open", h("ul", {}, r.test_obligation.reasons.map((t) => h("li", {}, t)))),
      h("div", { class: "two" }, r && dimensions(r.dimensions), h("div", { class: "stack tight" }, h("h3", {}, "Registered fields"),
        Object.keys(o.expect.fields || {}).length ? table(`Registered fields of ${o.id}`, ["Field", "Registered", "Observed"], Object.entries(o.expect.fields).map(([k, v]) => [k, val(v), r ? val(r.stable[k]) : ""])) : h("p", { class: "soft" }, "Only the outcome is registered."))),
      r?.normalized && normalized(r.normalized), r?.measurements && radius(r.measurements),
      r?.open.length > 0 && h("div", { class: "stack tight" }, h("h3", {}, "Open"), h("ul", {}, r.open.map((t) => h("li", {}, t)))),
      h("p", { class: "small soft" }, `${o.workflow}, ${w.procedures[o.id].interface}: ${w.procedures[o.id].boundary}.`)));
  }));
}

function normalized(n) {
  const rows = [];
  for (const [t, c] of Object.entries(n.declarations)) for (const [e, x] of c.declaration ? [["checker", c]] : Object.entries(c)) rows.push([t, e, state(x.declaration.outcome), state(x.closure.outcome), x.closure.subkind || x.declaration.subkind || ""]);
  return h("div", { class: "stack tight" }, h("h3", {}, `Normalized outcomes, specification ${n.spec.version}`), h("p", { class: "small soft" }, "The native status above is the checker's own. These use one vocabulary for all checkers."), table("Normalized outcomes", ["Declaration", "Checker", "Itself", "With its dependencies", "Detail"], rows));
}
const radius = (m) => h("div", { class: "stack tight" }, h("h3", {}, "Blast radius of the correction"), facts([["Source", `${m.source.files_changed.length} file changed, ${m.source.files_unchanged} unchanged: ${m.source.files_changed.map((f) => `${f.path} +${f.lines_added} −${f.lines_removed}`).join(", ")}`],
  ["Corrected cases", m.cases_corrected.join(", ") || "none"], ["Regressed cases", m.cases_regressed.join(", ") || "none"], ["Unchanged controls", m.unchanged_controls.join(", ") || "none"], ["Controls whose observation changed", m.controls_with_changed_observation.join(", ") || "none"]]), h("p", { class: "small soft" }, m.scope));

function runs(w) {
  if (!w.runs.length) return h("p", {}, "Nothing has run yet.");
  return h("div", { class: "stack wide" }, [...w.runs].reverse().map((r) => h("section", { class: "stack" }, h("div", { class: "row between" }, h("h2", {}, r.run), h("span", { class: "small soft" }, when(r.host.started))),
    facts([["Role", r.role], ["Operator", r.operator || "not stated"], ["Consent", `checkers: ${r.consent.allow_exec ? "given" : "no"}; subject code: ${r.consent.trusted_subjects.length ? `${r.consent.trusted_subjects.length} trusted by digest` : "none trusted"}`], ["Trusted subject", r.consent.trusted_subjects.length ? r.consent.trusted_subjects.map((s) => digest(s)) : null],
      ["Checkers found", h("ul", {}, Object.entries(r.tools).map(([k, v]) => h("li", {}, `${k} `, state(v.status), v.binary_sha256 ? [" ", digest(v.binary_sha256)] : "")))], ["Record", digest(r.sha256)]]),
    table(`Executions of ${r.run}`, ["Obligation", "Execution", "Native status", "Raw evidence"], Object.entries(r.executions).map(([i, x]) => [i, [state(x.execution.status), x.execution.detail && h("div", { class: "small soft" }, x.execution.detail)], state(x.native),
      h("ul", {}, x.files.map((f) => h("li", {}, opener(w.scope, w.name, `evidence/${r.run}/${i}/${f.path}`, f.path)))) ])))));
}
function artifacts(w) {
  return table("Registered artifacts", ["Artifact", "Role", "Path", "Bytes on disk", "Registered SHA-256"], w.registration.artifacts.map((a) => [a.id, a.role, opener(w.scope, w.name, a.path, a.path), [state(w.artifacts[a.id].status), a.locator && h("div", { class: "small soft" }, a.locator)], digest(a.sha256)]));
}
async function files(w) {
  const d = await get(`/api/${w.scope}/${q(w.name)}/files`);
  return table("Files of this workspace", ["File", "Size"], d.files.map((f) => [opener(w.scope, w.name, f.path, f.path), size(f.bytes)]), "");
}
// Evidence opens as text in a dialog.
export function opener(scope, name, path, label) {
  return h("button", { type: "button", class: "link", onclick: acting(async () => {
    const rec = scope === "record", base = rec ? `/api/records/${q(name)}/file` : `/api/${scope}/${q(name)}/file`;
    const d = await get(`${base}?path=${q(path)}`), dl = `/api/download/${scope}/${q(name)}?path=${q(path)}`;
    const box = h("dialog", { "aria-label": path }, h("form", { method: "dialog" }, h("h2", {}, path), h("div", { class: "row small" }, size(d.bytes), digest(d.sha256)),
      d.binary ? h("p", {}, "Not text; the first bytes in hexadecimal:") : d.truncated && note("open", "Only the beginning is shown. Save the file to read all of it."), h("pre", { tabindex: "0" }, d.text),
      h("div", { class: "ends" }, h("button", { class: "main" }, "Close"), h("button", { type: "button", onclick: () => save(dl, path.split("/").pop()) }, "Save"))));
    document.body.append(box); box.addEventListener("close", () => box.remove()); box.showModal();
  }) }, label);
}
const history = (w) => h("div", { class: "stack" }, h("p", { class: "prose" }, "Each event holds the digest of the one before it."), table("Lifecycle events", ["Event", "State after", "When", "Role and operator", "Event SHA-256"], w.events.map((e) => [`${e.seq} ${e.event}`, e.to, when(e.at), [e.role, e.operator && `, ${e.operator}`], digest(e.sha256)])));

async function amend(w) {
  const [a, all] = await Promise.all([get(`/api/workspace/${q(w.name)}/amendment`), get("/api/workspaces")]);
  const text = h("textarea", { class: "code", rows: 18, spellcheck: "false", value: a.registration }), name = h("input", { value: `${w.name}-a1`.slice(0, 48), pattern: "[a-z0-9][a-z0-9\\-]{0,47}", required: true });
  const other = select(all.workspaces.filter((x) => !x.problem && x.name !== w.name && x.overall_recorded).map((x) => [x.name, x.name])), out = h("div", {});
  return h("div", { class: "stack wide" },
    h("form", { class: "stack", onsubmit: acting(async () => { await post("/api/workspaces", { name: name.value.trim(), registration: text.value, parent: w.name }); location.hash = `#/workspaces/${name.value.trim()}`; }) },
      h("h2", {}, "Amend the registration"), h("p", { class: "prose" }, "A registration is never changed. An amendment is a new one that names this one by digest. Edit the text, state the reason, and register it as a new workspace."), field("New workspace name", name), field("Amended registration", text), h("div", {}, h("button", { class: "main", type: "submit" }, "Register the amendment"))),
    h("form", { class: "stack rule", onsubmit: acting(async () => { put(out, impactOf(await post("/api/impact", { before: w.name, after: other.value }))); }) }, h("h2", {}, "Measure the impact"), h("p", { class: "prose" }, "Compare this workspace with a later one: what changed, and which controls did not."),
      other.options.length ? [field("Later workspace", other), h("div", {}, h("button", { type: "submit" }, "Measure"))] : h("p", { class: "soft" }, "This needs another reconciled workspace."), out));
}
const impactOf = (d) => h("div", { class: "stack" }, facts([["Link", d.declared_amendment ? "a registered amendment" : "no registered link"], ["Obligations", Object.entries(d.obligations).map(([k, v]) => `${v.length} ${k}`).join(", ")], ["Artifacts", Object.entries(d.artifacts).map(([k, v]) => `${v.length} ${k}`).join(", ")],
  ["Outcomes changed", d.outcomes.changed.map((x) => x.id).join(", ") || "none"], ["Not comparable", d.outcomes.not_comparable.join(", ") || "none"], ["Unchanged controls", d.unchanged_controls.join(", ") || "none"], ["Changed controls", d.changed_controls.join(", ") || "none"]]),
  d.outcomes.changed.length > 0 && table("Changed fields", ["Obligation and field", "Before", "After"], d.outcomes.changed.flatMap((x) => x.fields.map((f) => [`${x.id} ${f.field}`, val(f.before), val(f.after)]))), h("p", { class: "small soft" }, d.scope));

