// Evidence by kind and by who produced it. Packages are inspected without running anything in them.
import { get, post, q, save, upload } from "../api.js";
import { digest, facts, field, formula, h, mark, note, put, select, size, state, table, when } from "../ui.js";
import { acting, backendPicker, follow, perform, say } from "../run.js";
import { detail } from "./workspaces.js";

export async function render([what, name, tab], ctx) {
  if (what === "workspace" && name) return byKind("workspace", name);
  if (what === "replay" && name) return tab ? detail("replay", name, tab, ctx) : replay(name);
  if (what === "package" && name) return packagePage({ package: name }, `Package ${name}`);
  if (what === "upload" && name) return packagePage({ upload: name }, "A package you were given");
  return index();
}

async function index() {
  const d = await get("/api/workspaces"), file = h("input", { type: "file", accept: ".zip", required: true });
  return h("div", { class: "stack wide" }, h("div", { class: "stack tight" }, h("h1", {}, "Evidence"), h("p", { class: "prose" }, "Mathematical, computational and physical records are kept apart, and so are the developer's evidence and an independent reviewer's.")),
    h("div", { class: "two" }, h("section", { class: "sheet stack" }, h("h2", {}, "Developer evidence"), d.workspaces.length ? h("ul", { class: "stack" }, d.workspaces.map((w) => h("li", {}, h("a", { href: `#/evidence/workspace/${w.name}` }, w.name), " ", w.problem ? state(w.problem.code, "bad") : h("span", { class: "small soft" }, w.state.toLowerCase())))) : h("p", { class: "soft" }, "No workspace yet.")),
      h("section", { class: "sheet stack" }, h("h2", {}, "Independent reviewer evidence"), d.replays.length ? h("ul", { class: "stack" }, d.replays.map((r) => h("li", {}, h("a", { href: `#/evidence/replay/${r.name}` }, r.name), " ", state(r.problem ? r.problem.code : r.status, r.problem ? "bad" : undefined)))) : h("p", { class: "soft" }, "No replay yet. Open a package below to replay it as reviewer."))),
    h("section", { class: "stack" }, h("h2", {}, "Packages"), d.packages.length ? table("Exported packages", ["Package", "Size", "Freeze manifest", "Exported"], d.packages.map((p) => [h("a", { href: `#/evidence/package/${p.id}` }, p.id), size(p.bytes), digest(p.freeze_manifest_sha256), when(p.at)])) : h("p", { class: "soft" }, "Freeze a workspace and export it to get a package.")),
    h("form", { class: "sheet stack", onsubmit: acting(async () => { const u = await upload(file.files[0]); location.hash = `#/evidence/upload/${u.sha256}`; }) }, h("h2", {}, "Open a package you were given"), h("p", { class: "prose" }, "The file is stored by its digest. It is neither unpacked nor run until you ask for its inspection, and inspection runs nothing."), field("Package", file), h("div", {}, h("button", { type: "submit" }, "Open"))));
}

const KINDS = [["mathematical", "Mathematical", "math", "Kernel-replayed proofs of the checked goals"], ["lean_export_replay", "Lean export replay", "math", "One serialized export, read by the selected checkers"], ["structural_correspondence", "Structural correspondence", "struct", "Exported terms compared; no proof checked"],
  ["computational", "Computational", "comp", "Registered cases and recorded bytes; no general correctness"], ["physical", "Physical", "phys", "Recorded as stated; established by no check here"]];
function item(k, x) {
  if (k === "mathematical") return [h("div", { class: "row between" }, h("strong", {}, x.obligation), state(x.status)), h("div", { class: "formula" }, x.checked_goal), h("div", { class: "small soft" }, `${x.convention}, axioms ${x.axiom_set}`, x.assumptions.length ? ", assuming " : "", x.assumptions.map((a) => formula(a.written))), x.source && h("div", { class: "small soft" }, `Written source ${x.source.artifact}: fidelity not established`)];
  if (k === "physical") return [h("strong", {}, x.id), h("div", {}, x.statement), state(x.status)];
  return [h("div", { class: "row between" }, h("strong", {}, x.obligation), state(x.status || x.native)), h("div", { class: "small soft" }, x.basis || (x.profile && `${x.profile} profile`), x.engines ? `, by ${x.engines.join(" and ")}` : "")];
}
function kinds(rec) {
  return h("div", { class: "kinds" }, KINDS.map(([k, t, m, about]) => h("section", { class: `kind k-${m}`, "data-kind": k }, h("h3", {}, mark(m), t), h("p", { class: "small soft" }, about), rec.evidence[k].length ? h("ul", {}, rec.evidence[k].map((x) => h("li", {}, item(k, x)))) : h("p", {}, "None in this workspace."))));
}

async function byKind(scope, name) {
  const w = await get(`/api/${scope}/${q(name)}`), want = h("input", { class: "code", autocomplete: "off", spellcheck: "false", placeholder: "64 hexadecimal digits" }), out = h("div", { role: "status" }), p = w.packages[0];
  return h("div", { class: "stack wide" }, h("div", { class: "stack" }, h("p", {}, h("a", { href: "#/evidence" }, "All evidence")), h("h1", {}, w.registration.title), provenance(w), h("p", {}, h("a", { href: `#/workspaces/${name}` }, "Open the workspace"))),
    w.problem && note("bad", h("strong", {}, w.problem.code), ` ${w.problem.message}`),
    w.reconciliation ? [kinds(w.reconciliation), h("p", { class: "small soft prose" }, "Only claims that were met are listed as evidence. Controls support the procedure and prove no statement.")] : note("open", "Evidence is listed by kind after reconciliation. Execute and reconcile the workspace first."),
    h("form", { class: "sheet stack", onsubmit: acting(async () => { const v = await post(`/api/workspace/${q(name)}/verify`, { expect_manifest: want.value.trim() || null }); put(out, note("good", h("strong", {}, v.manifest_expected ? "The manifest is the one you kept, and every file matches it." : "The records are consistent with themselves."), h("p", { class: "small" }, v.scope, "."))); }) },
      h("h2", {}, "Check integrity"), h("p", { class: "prose" }, "Compares every file with the recorded digests. It replays no proof."), w.freeze && field("Manifest digest you kept elsewhere", want, "Optional. Without it, a wholly rewritten workspace would look consistent too."), h("div", {}, h("button", { type: "submit" }, "Check integrity")), out),
    w.freeze && h("section", { class: "stack" }, h("h2", {}, "Frozen evidence"), facts([["Freeze manifest", digest(w.freeze.manifest_sha256, true)], ["Package", p ? h("a", { href: `#/evidence/package/${p.id}` }, p.id) : "not exported yet"], ["Missing artifacts", w.freeze.missing_artifacts.join(", ") || "none"]])));
}
const provenance = (w) => note(w.status.role === "reviewer" ? "good" : "open", h("strong", {}, w.status.role === "reviewer" ? "Independent reviewer evidence" : "Developer evidence"), h("p", { class: "small" }, w.status.role === "reviewer" ? "From a separate workspace, the reviewer's own run and consent." : "Produced by whoever wrote the registration. It is not independent acceptance."), h("p", { class: "small" }, "Roles and names are recorded as stated and not authenticated."));

async function packagePage(ref, title) {
  const want = h("input", { class: "code", autocomplete: "off", spellcheck: "false", placeholder: "64 hexadecimal digits" }), out = h("div", { class: "stack wide" });
  const look = async () => { const r = await follow(await post("/api/packages/inspect", { ...ref, expect_manifest: want.value.trim() || null })); put(out, await inspected(ref, r, want.value.trim())); };
  return h("div", { class: "stack wide" }, h("div", { class: "stack" }, h("p", {}, h("a", { href: "#/evidence" }, "All evidence")), h("h1", {}, title), ref.upload && h("p", {}, "File ", digest(ref.upload)), ref.package && h("div", {}, h("button", { type: "button", onclick: acting(() => save(`/api/download/package/${ref.package}`, `${ref.package}.zip`)) }, "Save the package"))),
    h("form", { class: "sheet stack", onsubmit: acting(look) }, h("h2", {}, "Inspect"), h("p", { class: "prose" }, "Unpacks within limits, holds every file to its digest and describes the contents. Nothing in the package is executed."), field("Manifest digest you received separately", want, "Optional here. Type or paste it from outside the package."), h("div", {}, h("button", { class: "main", type: "submit" }, "Inspect without running"))), out);
}

async function inspected(ref, r, kept) {
  const i = r.inspection, sys = await get("/api/system"), picker = backendPicker(sys.backends), lean = i.obligations.some((o) => o.workflow === "RLT-OP-003");
  const name = h("input", { required: true, pattern: "[a-z0-9][a-z0-9\\-]{0,47}", value: `${i.id.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^ws-example-/, "").slice(0, 38)}-review` }), operator = h("input", { required: true, maxlength: 200, autocomplete: "off" });
  const digestField = h("input", { class: "code", value: kept, autocomplete: "off", spellcheck: "false", placeholder: "64 hexadecimal digits" }), extra = h("input", { type: "file", accept: ".zip" });
  return [h("section", { class: "stack" }, h("h2", {}, i.title), facts([["Freeze manifest", [digest(i.freeze_manifest_sha256), " ", i.manifest_expected ? state("MATCH") : h("span", { class: "open small" }, "not compared with a digest from outside")]], ["Developer's overall result", [state(i.overall), h("div", { class: "small soft" }, "A value to compare with. It is no result of your review.")]], ["Needs", i.requires.join(", ") || "nothing beyond the SDK"], ["Missing artifacts", i.missing_artifacts.join(", ") || "none"], ["Scope", i.scope]]),
    table("Registered obligations", ["Obligation", "Workflow", "Role", "Registered"], i.obligations.map((o) => [o.id + (o.required ? "" : " (optional)"), o.workflow, o.role, state(o.registered, "none")]))),
  h("form", { class: "sheet stack", onsubmit: acting(async () => {
    const res = await perform("package", { ...ref, name: name.value.trim(), operator: operator.value.trim(), expect_manifest: digestField.value.trim() || null, backends: lean ? picker.value() : {}, artifacts: extra.files[0] ? (await upload(extra.files[0])).sha256 : null });
    if (res) { say(`Replay ${res.status}`); location.hash = `#/evidence/replay/${res.replay}`; }
  }) }, h("h2", {}, "Replay independently, as reviewer"), h("p", { class: "prose" }, "Runs the registered workflows again in a separate directory, on this installation, with your own consent. The developer's results are read only afterwards, to compare."),
    h("div", { class: "two" }, field("Replay name", name, "Its own directory"), field("Reviewer", operator, "Recorded as stated")), field("Manifest digest you received separately", digestField, "Never filled in from the package."), i.missing_artifacts.length > 0 && field("Missing artifacts, as a zip", extra, "Optional. Accepted only with their registered digests."), lean && picker.el, h("div", {}, h("button", { class: "main", type: "submit" }, "Review the replay")))];
}

async function replay(name) {
  const [d, w] = await Promise.all([get(`/api/replay/${q(name)}/comparison`), get(`/api/replay/${q(name)}`)]), side = (x) => [h("div", {}, state(x.native || x.execution)), h("div", { class: "small soft" }, `test obligation ${x.test_obligation.toLowerCase()}`)];
  return h("div", { class: "stack wide" }, h("div", { class: "stack" }, h("p", {}, h("a", { href: "#/evidence" }, "All evidence")), h("h1", {}, `Replay ${name}`), h("p", {}, w.registration.title), provenance(w),
    !d.host_differences.length && note("open", "Developer and reviewer used the same installation and host. The run is separate; the toolchain is shared.")),
    h("section", { class: "sheet stack" }, h("div", { class: "row between" }, h("h2", {}, "Comparison of stable fields"), state(d.status)), h("div", { class: "pair" }, h("div", {}, h("span", { class: "tag" }, "Developer evidence"), state(d.developer.overall)), h("div", {}, h("span", { class: "tag" }, `Reviewer evidence, ${d.reviewer.operator}`), state(d.reviewer.overall))), h("p", { class: "small soft prose" }, d.boundary, ".")),
    d.package.expected_manifest_sha256 ? null : note("open", "No manifest digest from outside the package was given for this replay."),
    table("Obligation by obligation", ["Obligation", "Comparison", "Developer", "Reviewer", "Reason or difference"], d.rows.map((r) => [r.id + (r.required ? "" : " (optional)"), state(r.status), side(r.developer), side(r.reviewer), r.differences.length ? h("ul", {}, r.differences.map((x) => h("li", {}, `${x.field}: ${JSON.stringify(x.developer)} and ${JSON.stringify(x.reviewer)}`))) : r.reason || ""])),
    w.reconciliation && h("section", { class: "stack" }, h("h2", {}, "The reviewer's evidence by kind"), kinds(w.reconciliation)),
    h("section", { class: "stack" }, h("h2", {}, "Provenance"), facts([["Package", digest(d.package.sha256)], ["Developer's freeze manifest", digest(d.package.freeze_manifest_sha256)], ["Reviewer's freeze manifest", digest(d.reviewer.freeze_manifest_sha256)], ["Host differences", d.host_differences.length ? d.host_differences.map((x) => x.field).join(", ") : "none: same installation and host"]]), h("p", {}, h("a", { href: `#/evidence/replay/${name}/obligations` }, "Open the reviewer's workspace"))));
}

