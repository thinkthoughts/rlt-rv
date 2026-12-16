// Ask the kernel about one written expression: search within bounds, or replay a certificate.
import { get, options, post, q, save, upload } from "../api.js";
import { digest, facts, field, formula, h, note, pick, put, registers, select, state, table, when } from "../ui.js";
import { acting, perform } from "../run.js";
import { opener } from "./workspaces.js";

const G = "30 = 2 × 3 × 5";
const CASES = [["A statement that has a proof", { written: G }], ["The same, from its certificate", { written: G, cert: "thirty" }], ["A certificate with one altered step", { written: G, cert: "thirty-altered" }],
  ["A valid proof of another statement", { written: "30 = 3 × 2 × 5", cert: "thirty" }], ["A search that ends without a proof", { written: "30 = 2 × 3 × 7", depth: 4 }],
  ["A conditional statement", { written: "∀x. 1 + x = x + 1", convention: "NAT-LOGIC", axioms: "ROBINSON-Q", assume: [["comm", "∀x. ∀y. x + y = y + x"]] }]];

export async function render([id]) { return id ? record(id) : form(); }

async function form() {
  const [o, past] = await Promise.all([options(), get("/api/proofs")]);
  const written = h("textarea", { class: "written", required: true, spellcheck: "false", value: G }), convention = select(o.conventions, { value: "NAT-DEC" }), axioms = select(Object.keys(o.axiom_sets));
  const keys = h("div", { class: "row", "aria-label": "Symbols" }, ["×", "∀", "∃", "→", "∧", "∨", "¬", "≠"].map((c) => h("button", { type: "button", "aria-label": `Insert ${c}`, onclick: () => { written.setRangeText(c, written.selectionStart, written.selectionEnd, "end"); written.focus(); } }, formula(c))));
  const assume = h("div", { class: "stack tight" }), physical = h("textarea", { rows: 2 });
  const addAssumption = (n = "", t = "") => {
    const row = h("div", { class: "row", "data-assume": true }, h("input", { "aria-label": "Assumption name", placeholder: "name", value: n }), h("input", { "aria-label": "Assumption, written", class: "formula", placeholder: "written expression", value: t }), h("button", { type: "button", onclick: () => row.remove() }, "Remove"));
    assume.append(row);
  };
  const cert = h("textarea", { class: "code", rows: 8, spellcheck: "false" }), certFile = h("input", { type: "file" });
  certFile.addEventListener("change", async () => { if (certFile.files[0]) cert.value = await certFile.files[0].text(); });
  const bounds = Object.keys(o.ceilings).map((k) => [k, h("input", { type: "number", min: 0, max: o.ceilings[k], inputmode: "numeric", placeholder: "default" })]);
  const search = h("div", { class: "stack" }, h("details", {}, h("summary", {}, "Search bounds"), h("p", { class: "hint" }, "Empty fields use the kernel's defaults."), h("div", { class: "two" }, bounds.map(([k, i]) => field(k, i, `0 to ${o.ceilings[k].toLocaleString()}`)))));
  const replay = h("div", { class: "stack" }, field("Certificate", cert, "The kernel checks it for exactly the expression above. There is no search."), field("or from a file", certFile));
  const part = h("div", {}), how = h("fieldset", {}, h("legend", {}, "How"), pick("radio", "how", "search", "Search for a proof within bounds", "A proof that is found is replayed by the kernel. Finding none refutes nothing.", { checked: true, onchange: swap }), pick("radio", "how", "replay", "Replay a certificate", "Check a proof you already have.", { onchange: swap }));
  function swap() { put(part, how.querySelector("input:checked").value === "search" ? search : replay); }
  const start = select([["", "choose a synthetic case"], ...CASES.map(([t], i) => [String(i), t])]);
  start.addEventListener("change", () => {
    const c = CASES[start.value]?.[1];
    if (!c) return;
    written.value = c.written; convention.value = c.convention || "NAT-DEC"; axioms.value = c.axioms || "PEANO-ARITH";
    put(assume); (c.assume || []).forEach((a) => addAssumption(...a));
    bounds.forEach(([k, i]) => { i.value = k === "depth" && c.depth ? c.depth : ""; });
    how.querySelector(`[value=${c.cert ? "replay" : "search"}]`).checked = true;
    cert.value = c.cert ? o.certificates[c.cert] : ""; swap();
  });
  convention.value = "NAT-DEC"; axioms.value = "PEANO-ARITH"; swap();
  const main = h("form", { class: "sheet stack", onsubmit: acting(async () => {
    const asm = [...assume.querySelectorAll("[data-assume]")].map((r) => { const [a, b] = r.querySelectorAll("input"); return { name: a.value.trim(), written: b.value.trim() }; });
    const p = { written: written.value.trim(), convention: convention.value, axiom_set: axioms.value, mode: asm.length ? "conditional" : "unconditional", assumptions: asm, physical: physical.value.trim() ? physical.value.trim().split("\n").filter(Boolean) : null };
    if (how.querySelector("input:checked").value === "search") p.bounds = Object.fromEntries(bounds.filter(([, i]) => i.value !== "").map(([k, i]) => [k, Number(i.value)]));
    else p.certificate = { text: cert.value };
    const r = await perform("proof", p);
    if (r) location.hash = `#/prove/${r.record}`;
  }) }, field("Start from", start), field("Written expression", written), keys,
  h("div", { class: "two" }, field("Convention", convention, "Which term the written signs denote"), field("Axiom set", axioms, "What the proof may rest on")),
  h("fieldset", {}, h("legend", {}, "Assumptions"), h("p", { class: "hint" }, "With an assumption the statement is conditional, and the assumption stays open."), assume, h("button", { type: "button", onclick: () => addAssumption() }, "Add an assumption")),
  how, part, h("details", {}, h("summary", {}, "Physical record"), field("Statements, one per line", physical, "Kept beside the proof. No kernel result establishes them.")), h("div", {}, h("button", { class: "main", type: "submit" }, "Review the request")));
  return h("div", { class: "stack wide" }, h("div", { class: "stack tight" }, h("h1", {}, "Prove"), h("p", { class: "prose" }, "The pinned RLT kernel decides. Studio builds the request, shows it, and keeps the kernel's own answer.")),
    !o.kernel && note("bad", h("strong", {}, "No pinned RLT kernel"), h("p", {}, o.kernel_problem)), main, list("Kept results", past.records));
}

export const list = (title, records, base = "#/prove/") => h("section", { class: "stack" }, h("h2", {}, title), records.length ? table(title, ["Written expression", "Status", "Certificate", "When"], records.map((r) => [h("a", { href: base + r.id }, formula(r.title)), state(r.result.status),
  r.files.some((f) => f.path === "certificate.rlt") ? (r.result.audit?.kernel?.certificate?.origin === "discovered" ? "discovered" : "supplied") : "none", when(r.at)])) : h("p", { class: "soft" }, "Nothing has been asked yet."));

export async function record(id, back = ["#/prove", "Prove"]) {
  const r = await get(`/api/proofs/${q(id)}`), x = r.result, a = x.audit || {}, k = a.kernel || {}, cert = r.files.find((f) => f.path === "certificate.rlt");
  const st = r.request.statement || {}, found = k.certificate?.origin === "discovered";
  const why = x.status === "NOT_VERIFIED" && x.discovery === "NOT_FOUND_WITHIN_BOUNDS" ? "The search ended within its bounds without a proof. That says nothing about whether the statement is true." : k.status === "REJECT" ? "The kernel rejected this certificate. A rejected proof is no refutation of the statement."
    : x.status === "STATEMENT_MISMATCH" ? "The certificate is a valid proof, of another statement than the one written here." : null;
  const again = h("form", { onsubmit: acting(async () => {
    const res = await perform("proof", { written: st.written, convention: st.convention, axiom_set: r.request.axiom_set.id, mode: st.mode, assumptions: st.assumptions || [], certificate: { record: id } });
    if (res) location.hash = `#/prove/${res.record}`;
  }) }, h("button", { class: found ? "main" : null, type: "submit" }, "Replay this certificate"));
  return h("div", { class: "stack wide" }, h("div", { class: "stack" }, h("p", {}, h("a", { href: back[0] }, `Back to ${back[1]}`)), h("div", { class: "row between" }, h("h1", {}, found ? "Search result" : cert ? "Certificate replay" : "Kernel result"), state(x.status))),
    registers(r.registers), why && note("open", why), x.detail && note("bad", x.detail), x.errors?.length > 0 && note("bad", x.errors.join("; ")), a.errors?.length > 0 && note("bad", h("ul", {}, a.errors.map((e) => h("li", {}, typeof e === "string" ? e : JSON.stringify(e))))),
    h("div", { class: "row" }, cert && again, cert && h("button", { type: "button", onclick: acting(() => save(`/api/download/record/${id}?path=certificate.rlt`, `${id}.rlt`)) }, "Save the certificate"), h("a", { class: "button", href: `#/readings/new/${id}` }, "Use in a reading point")),
    h("div", { class: "two" }, h("section", { class: "stack tight" }, h("h2", {}, "What the kernel says"), facts([["Kernel verdict", state(k.status)], ["Discovery", state(x.discovery)], ["Replay of the certificate", state(a.replay?.status)], ["Checked goal", k.checked_goal && formula(k.checked_goal)], ["Proved", k.proved && formula(k.proved)],
      ["Axioms used", k.axioms_used && (k.axioms_used.join(", ") || "none")], ["Steps", k.steps], ["Seconds", r.seconds]])),
    h("section", { class: "stack tight" }, h("h2", {}, "Identity"), facts([["Result", [digest(x.result_sha256), " ", state(x.digest_verified ? "CONSISTENT" : "INCONSISTENT")]], ["Certificate", cert ? digest(cert.sha256) : "none"], ["Axiom set", digest(r.request.axiom_set?.sha256)], ["Kernel", [digest(x.identity.binary_sha256), " ", state(x.identity.status)]], ["Asked", when(r.at)]]), h("p", { class: "small soft" }, "A digest identifies bytes. It replays no proof."))),
    h("section", { class: "stack tight" }, h("h2", {}, "Open"), x.obligations.length ? h("ul", { class: "stack tight" }, x.obligations.map((o) => h("li", {}, h("strong", {}, o.kind), ": ", o.detail || JSON.stringify(o)))) : h("p", {}, "The kernel reports no open obligation for this statement.")),
    h("section", { class: "stack tight" }, h("h2", {}, "Raw evidence"), h("ul", {}, [...r.files.map((f) => f.path), "record.json"].map((f) => h("li", {}, opener("record", id, f, f))))));
}

