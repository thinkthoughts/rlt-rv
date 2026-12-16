// What someone read and wrote. A reading has no proof status; a proved result can only be linked to it.
import { get, options, post, upload } from "../api.js";
import { field, h, note, pick, registers, select, state, when } from "../ui.js";
import { acting, say } from "../run.js";

const LABELS = [["Pi", "expand"], ["π", "extend"], ["Π", "resist"]];
const STATE = { NONE: "none linked", LINKED_ESTABLISHED: null, LINKED_OTHER_EXPRESSION: "none for this expression", LINKED_NOT_ESTABLISHED: "none established", LINK_UNAVAILABLE: "link unavailable" };
const SAMPLE = { title: "Thirty spokes", label: "Pi", written: "30 = 2 × 3 × 5", convention: "NAT-DEC", observation: "The note writes thirty as a product of three primes. I read the signs as decimal numerals and multiplication (synthetic).", physical: "A wheel with thirty spokes was counted (synthetic statement)." };

export async function render([sub, id], ctx) {
  const [d, o, proofs] = await Promise.all([get("/api/readings"), options(), get("/api/proofs")]), from = proofs.records.find((r) => r.id === id), old = sub === "amend" ? d.readings.find((r) => r.id === id) : null;
  const title = h("input", { required: true, maxlength: 200 }), observation = h("textarea", { required: true }), written = h("input", { class: "written", autocomplete: "off", spellcheck: "false" }), convention = h("input", { list: "conventions", autocomplete: "off" });
  const statement = h("textarea", { rows: 2 }), by = h("input", { maxlength: 200 }), file = h("input", { type: "file" }), link = select([["", "none"], ...proofs.records.map((r) => [r.id, `${r.id}: ${r.title} (${r.result.status})`])]);
  const label = h("fieldset", {}, h("legend", {}, "Reading"), h("div", { class: "row" }, pick("radio", "label", "", "unmarked", null, { checked: true }), LABELS.map(([g, v]) => pick("radio", "label", g, `${g} ${v}`))), h("p", { class: "hint" }, "A mark for how you read, with no formal meaning: RLT's conventions leave these three signs undefined."));
  const fill = (v) => { title.value = v.title || ""; observation.value = v.observation || ""; written.value = v.written || ""; convention.value = v.convention || ""; statement.value = v.physical || ""; label.querySelector(`[value="${v.label || ""}"]`).checked = true; };
  if (old) { fill({ ...old, physical: old.physical?.statement }); by.value = old.physical?.observed_by || ""; link.value = old.link?.record || ""; }
  if (from) { fill({ written: from.request.statement?.written, convention: from.request.statement?.convention }); link.value = from.id; }
  const form = h("form", { class: "sheet stack", onsubmit: acting(async () => {
    const phys = statement.value.trim() ? { statement: statement.value.trim(), observed_by: by.value.trim() || null, upload: file.files[0] ? (await upload(file.files[0])).sha256 : null } : null;
    await post("/api/readings", { title: title.value, observation: observation.value, written: written.value || null, convention: convention.value || null, label: label.querySelector("input:checked").value || null, link: link.value ? { record: link.value } : null, physical: phys, amends: old?.id || null });
    say("Reading kept");
    if (sub) location.hash = "#/readings"; else ctx.refresh();
  }) }, h("div", { class: "row between" }, h("h2", {}, old ? `Amend ${old.id}` : "Record a reading"), !old && h("button", { type: "button", onclick: () => fill(SAMPLE) }, "Fill in a synthetic example")),
  field("Title", title), label, field("What you observed", observation, "In your own words: what the text says, and how you read it"), h("div", { class: "two" }, field("Written expression", written), field("Convention", convention, "Under which the expression is read")), h("datalist", { id: "conventions" }, o.conventions.map((c) => h("option", { value: c }))),
  field("Proved relationship", link, "Only a kept kernel result can stand here. Linking one does not make the reading a proof."), h("div", { class: "two" }, field("Physical record", statement, "Kept as stated"), h("div", { class: "stack" }, field("Observed by", by), field("Its file", file, "Optional. Stored by digest, never opened."))), h("div", {}, h("button", { class: "main", type: "submit" }, old ? "Keep the amended reading" : "Keep the reading")));
  return h("div", { class: "stack wide" }, h("div", { class: "stack tight" }, h("h1", {}, "Reading points"), h("p", { class: "prose" }, "Record what a text says and how you read it. Convention, expression, proved relationship and physical record stay on separate lines.")),
    !sub && d.readings.map((r) => reading(r, d.readings)), !sub && !d.readings.length && h("p", { class: "soft" }, "No reading has been kept yet."), form);
}

function reading(r, all) {
  const l = r.relationship, meaning = LABELS.find((x) => x[0] === r.label), later = all.find((x) => x.amends === r.id);
  return h("article", { class: "stack", "aria-labelledby": r.id, "data-reading": r.id }, h("div", { class: "row between" }, h("div", { class: "row" }, meaning && h("span", { class: "glyph", title: meaning[1] }, r.label), h("div", {}, h("h2", { id: r.id }, r.title), h("p", { class: "small soft" }, r.id, meaning ? `, ${meaning[1]}` : "", ", ", when(r.at)))), h("span", { class: "small" }, "Proof status of this reading: ", state(r.proof_status.toLowerCase(), "none"))),
    later && note("open", `A later reading, ${later.id}, amends this one.`), r.amends && h("p", { class: "small soft" }, `Amends ${r.amends}.`), h("p", { class: "prose" }, r.observation),
    registers({ convention: { id: r.convention }, expression: r.written, relationship: l.state === "LINKED_ESTABLISHED" ? { goal: l.goal, status: l.status, scope: `by ${l.where}, under ${l.axiom_set}` } : { blank: STATE[l.state], detail: l.state === "NONE" ? null : `${l.detail}${l.expression ? `: ${l.where} concerns ${l.expression} (${l.convention}), ${l.status}` : ""}.` },
      physical: { claims: r.physical ? [r.physical.statement + (r.physical.observed_by ? ` Observed by ${r.physical.observed_by}.` : "")] : [] } }), h("p", {}, h("a", { href: `#/readings/amend/${r.id}` }, "Amend this reading")));
}
