// Two questions that are often mistaken for one: do the exported terms correspond, and does a proof replay?
import { get, options, post, q, upload } from "../api.js";
import { digest, facts, field, h, mark, note, select, state, table, when } from "../ui.js";
import { acting, backendPicker, follow, perform } from "../run.js";
import { opener } from "./workspaces.js";

const KIND = { structure: "Structural correspondence", replay: "Proof replay on checkers", export: "Proof held to its statement" };
export async function render([id]) { return id ? record(id) : form(); }

async function form() {
  const [o, up, past, sys] = await Promise.all([options(), get("/api/uploads"), get("/api/comparisons"), get("/api/system")]);
  const list = () => [...o.fixtures.map((f) => [`fixture:${f.name}`, f.name]), ...up.uploads.map((u) => [`upload:${u.sha256}`, `${u.name} (${u.sha256.slice(0, 8)})`])];
  const left = select(list()), right = select(list()), profile = select([["kernel", "kernel: the terms a checker reads"], ["strict", "strict: also names and presentation"]]), target = h("input", { value: "simple_add", class: "code", autocomplete: "off" });
  left.value = "fixture:simple_add.solution.ndjson"; right.value = "fixture:simple_add.challenge-redefined.ndjson";
  const add = h("input", { type: "file" });
  add.addEventListener("change", acting(async () => { if (!add.files[0]) return; const u = await upload(add.files[0]); [left, right].forEach((s) => s.append(h("option", { value: `upload:${u.sha256}` }, `${u.name} (${u.sha256.slice(0, 8)})`))); left.value = `upload:${u.sha256}`; }));
  const src = (s) => { const i = s.value.indexOf(":"); return { [s.value.slice(0, i)]: s.value.slice(i + 1) }; };
  const picker = backendPicker(sys.backends), ox = backendPicker(sys.backends, { nanoda: false });
  const open = (r) => { if (r) location.hash = `#/compare/${r.record || r.id}`; };
  const targets = () => target.value.split(/[\s,]+/).filter(Boolean);
  return h("div", { class: "stack wide" }, h("div", { class: "stack tight" }, h("h1", {}, "Compare"), h("p", { class: "prose" }, "Structural correspondence compares exported terms. Proof replay runs checkers on one export. Neither answers the other.")),
    h("section", { class: "sheet stack" }, h("h2", {}, "Exports"), h("div", { class: "two" }, field("First export", left), field("Second export", right)), h("div", { class: "two" }, field("Declarations", target, "Names, separated by spaces. For structure, empty means all."), field("Add an export file", add, "lean4export NDJSON. It is stored, not run."))),
    h("div", { class: "two" },
      h("form", { class: "sheet stack", onsubmit: acting(async () => open(await follow(await post("/api/structure", { left: src(left), right: src(right), profile: profile.value, targets: targets().length ? targets() : null })))) },
        h("h2", { class: "row" }, h("span", { class: "k-struct" }, mark("struct")), "Structural correspondence"), h("p", {}, "Are the two exports the same terms, declaration by declaration? An invalid proof corresponds to itself perfectly."), field("Profile", profile), h("p", { class: "small soft" }, "Runs no checker, so it asks for no consent."), h("div", {}, h("button", { class: "main", type: "submit" }, "Compare the structure"))),
      h("form", { class: "sheet stack", onsubmit: acting(async () => open(await perform("engines", { export: src(left), backends: picker.value() }))) },
        h("h2", { class: "row" }, h("span", { class: "k-math" }, mark("math")), "Proof replay"), h("p", {}, "Do the selected checkers accept each declaration of the first export?"), picker.el, h("div", {}, h("button", { class: "main", type: "submit" }, "Review what will run"))),
      h("form", { class: "sheet stack", onsubmit: acting(async () => open(await perform("lean-verify", { export: src(left), challenge: src(right), targets: targets(), backends: ox.value() }))) },
        h("h2", { class: "row" }, h("span", { class: "k-expr" }, mark("expr")), "Proof held to its statement"), h("p", {}, "Does the first export prove the named declarations as the second one states them, within the standard axioms?"), ox.el, h("div", {}, h("button", { class: "main", type: "submit" }, "Review what will run")))),
    h("section", { class: "stack" }, h("h2", {}, "Kept comparisons"), past.records.length ? table("Kept comparisons", ["Exports", "Question", "Answer", "When"], past.records.map((r) => [h("a", { href: `#/compare/${r.id}` }, r.title), KIND[r.kind], answer(r), when(r.at)])) : h("p", { class: "soft" }, "Nothing has been compared yet.")));
}
const answer = (r) => (r.kind === "replay" ? Object.entries(r.result.export_replay_classes).map(([k, n]) => h("div", {}, `${n} `, state(k))) : state(r.kind === "export" ? r.result.assessment : r.result.status));

async function record(id) {
  const r = await get(`/api/comparisons/${q(id)}`);
  return h("div", { class: "stack wide" }, h("div", { class: "stack" }, h("p", {}, h("a", { href: "#/compare" }, "Back to Compare")), h("h1", {}, KIND[r.kind]), h("p", {}, r.title)),
    { structure, replay, export: verified }[r.kind](r), h("section", { class: "stack tight" }, h("h2", {}, "Raw evidence"), opener("record", id, "record.json", "record.json")));
}

function structure(r) {
  const d = r.result, LEVELS = [...new Set(d.declarations.flatMap((x) => Object.keys(x.levels)))];
  const off = d.declarations.filter((x) => Object.values(x.levels).some((v) => !["IDENTICAL", "NOT_APPLICABLE"].includes(v)));
  return h("div", { class: "stack wide" }, h("div", { class: "pair" }, h("div", {}, h("span", { class: "tag" }, "Structural correspondence"), state(d.status)), h("div", {}, h("span", { class: "tag" }, "Proof replay"), state("NOT_RUN"), h("div", { class: "small soft" }, "This comparison checks no proof."))),
    h("p", {}, d.reason), d.error && note("bad", h("strong", {}, d.error.code), ` ${d.error.message}`),
    facts([["Profile", r.profile], ["First export", [r.left.label, " ", digest(r.left.sha256)]], ["Second export", [r.right.label, " ", digest(r.right.sha256)]], ["Same bytes", r.left.sha256 === r.right.sha256 ? "yes" : "no"], ["Declarations compared", d.scope?.compared], ["Result", digest(d.result_sha256)]]),
    h("section", { class: "stack" }, h("h2", {}, "Declarations that do not correspond"), off.length ? table("Differences", ["Declaration", ...LEVELS.map((l) => l.replaceAll("_", " "))], off.slice(0, 300).map((x) => [h("span", { class: "code" }, x.name), ...LEVELS.map((l) => state(x.levels[l], x.levels[l] === "IDENTICAL" ? "none" : undefined))])) : h("p", {}, d.status === "REFUSED" ? "An input was refused, so nothing was compared." : "None among those compared.")),
    h("section", { class: "stack tight" }, h("h2", {}, "Left open by this comparison"), facts(Object.entries(d.boundaries).map(([k, v]) => [k.replaceAll("_", " "), v]))));
}

const checkers = (list) => table("Checkers that were selected", ["Checker", "Identity", "Executable SHA-256"], list.map((x) => [x.role, state(x.identity), digest(x.sha256)]));
function replay(r) {
  const d = r.result, names = d.engines.filter((e) => d.evidence_scope.export_replay.includes(e.engine)).map((e) => e.engine), agree = (x) => x.export_replay_class === "agree_pass", off = d.rows.filter((x) => !agree(x));
  const cell = (x, e) => { const c = x.cells[e], k = x.closure[e]; return h("div", { class: "stack tight" }, h("span", {}, h("span", { class: "small soft" }, "native "), c.native_verdict || "none"), h("span", {}, h("span", { class: "small soft" }, "normalized "), state(c.outcome)), k.outcome !== c.outcome && h("span", {}, h("span", { class: "small soft" }, "with dependencies "), state(k.outcome)), c.diagnostic && h("span", { class: "small" }, c.diagnostic)); };
  const rows = (list) => table("Outcomes by declaration", ["Declaration", "Class", ...names], list.slice(0, 500).map((x) => [h("span", { class: "code" }, x.record), state(x.export_replay_class), ...names.map((e) => cell(x, e))]));
  return h("div", { class: "stack wide" }, h("div", { class: "pair" }, h("div", {}, h("span", { class: "tag" }, "Proof replay"), Object.entries(d.export_replay_classes).map(([k, n]) => h("div", {}, `${n} `, state(k)))), h("div", {}, h("span", { class: "tag" }, "Structural correspondence"), state("NOT_ASSESSED"), h("div", { class: "small soft" }, "Only one export was read."))),
    names.length < 2 && note("open", "Only one checker ran. One checker is no comparison: there is no agreement to report."),
    h("section", { class: "stack" }, h("h2", {}, `Disagreements and failures (${off.length})`), h("p", { class: "prose small" }, "An execution error is no verdict on a proof. Only a class named kernel_disagreement means that two checkers decided differently."), off.length ? rows(off) : h("p", {}, names.length < 2 ? "Nothing failed on the one checker that ran." : "None: every selected checker accepts every declaration.")),
    d.rows.length > off.length > 0 && h("details", {}, h("summary", {}, `Declarations accepted by every checker that ran (${d.rows.length - off.length})`), rows(d.rows.filter(agree))),
    h("section", { class: "stack" }, h("h2", {}, "Checkers"), checkers(r.executables), h("ul", { class: "small" }, d.engines.map((e) => h("li", {}, `${e.engine}: ${e.status}, ${e.detail}${e.identity?.variant ? `, ${e.identity.variant} build` : ""}`)))), note("open", d.evidence_scope.trust_boundary), facts([["Export", [r.concerns.export.label, " ", digest(d.export.sha256)]], ["Outcome specification", d.outcome_spec.version]]));
}

function verified(r) {
  const d = r.result, reqs = [...Object.entries(d.requirements), ...Object.entries(d.targets).flatMap(([t, m]) => Object.entries(m).map(([k, v]) => [`${t}: ${k}`, v]))];
  return h("div", { class: "stack wide" }, h("div", { class: "row" }, state(d.assessment)), d.assessment === "PROOF_REJECTED" && note("open", "The proof as written was rejected. The statement is not refuted by that."),
    table("Requirements", ["Requirement", "Status", "Detail"], reqs.map(([k, v]) => [k.replaceAll("_", " "), state(v.status), v.detail])), checkers(r.executables),
    facts([["Export", [r.concerns.export.label, " ", digest(r.concerns.export.sha256)]], ["Statement from", r.concerns.challenge ? [r.concerns.challenge.label, " ", digest(r.concerns.challenge.sha256)] : "not given"], ["Permitted axioms", r.concerns.permitted_axioms.join(", ")], ["Report", digest(d.report_sha256)]]));
}
