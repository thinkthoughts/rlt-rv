// Read a claim in its dimensions. Identity, replay and statement stay separate, and a digest alone proves nothing.
import { get, post, q, upload } from "../api.js";
import { digest, facts, field, formula, h, note, put, select, state, table } from "../ui.js";
import { acting, perform } from "../run.js";
import { dimensions, obligationRegisters } from "./workspaces.js";
import { list, record } from "./prove.js";

const TABS = [["registered", "A registered claim"], ["claim", "A claim file"], ["saved", "A saved result"]];
export async function render([tab = "registered", a, b]) {
  if (tab === "result") return record(a, ["#/audit/claim", "Audit"]);
  const body = { registered: () => registered(a, b), claim, saved }[tab] || (() => registered());
  return h("div", { class: "stack wide" }, h("div", { class: "stack tight" }, h("h1", {}, "Audit"), h("p", { class: "prose" }, "What was written, what was checked, what exactly was identified, and what is still open.")),
    h("nav", { class: "tabs", "aria-label": "Kinds of audit" }, TABS.map(([id, t]) => h("a", { href: `#/audit/${id}`, "aria-current": id === tab ? "page" : null }, t))), await body());
}

async function registered(name, id) {
  const all = (await get("/api/workspaces")).workspaces.filter((w) => !w.problem);
  if (!all.length) return h("p", {}, "There is no workspace yet. ", h("a", { href: "#/workspaces" }, "Register one"), " to audit its claims.");
  name = all.some((w) => w.name === name) ? name : all[0].name;
  const w = await get(`/api/workspace/${q(name)}`), obs = w.registration.obligations, o = obs.find((x) => x.id === id) || obs[0], r = w.reconciliation?.obligations.find((x) => x.id === o.id);
  const ws = select(all.map((x) => x.name)), ob = select(obs.map((x) => [x.id, `${x.id}: ${x.question}`]));
  ws.value = name; ob.value = o.id;
  ws.addEventListener("change", () => { location.hash = `#/audit/registered/${ws.value}`; });
  ob.addEventListener("change", () => { location.hash = `#/audit/registered/${name}/${ob.value}`; });
  const math = ["RLT-OP-001", "RLT-OP-002"].includes(o.workflow), s = r?.stable || {}, ids = Object.entries(s).filter(([, v]) => typeof v === "string" && /^[0-9a-f]{64}$/.test(v));
  return h("div", { class: "stack wide" }, h("div", { class: "two" }, field("Workspace", ws), field("Obligation", ob)), h("h2", {}, o.id), h("p", { class: "prose" }, o.question), math && obligationRegisters(o, r),
    w.problem && note("bad", h("strong", {}, w.problem.code), " ", w.problem.message), !r && !w.problem && note("open", "This workspace has no current reconciliation, so there is no observed outcome to show."),
    h("div", { class: "pair" }, h("div", {}, h("span", { class: "tag" }, "Registered expectation"), state(o.expect.native, "none")), h("div", {}, h("span", { class: "tag" }, "Observed outcome"), r ? state(r.native || r.execution.status) : state("not compared", "none"))),
    r && h("div", { class: "two" }, dimensions(r.dimensions), h("div", { class: "stack tight" }, h("h3", {}, "Identity of the result"), ids.length ? facts(ids.map(([k, v]) => [k, digest(v)])) : h("p", { class: "soft" }, "No digest is part of this result."), h("p", { class: "small soft" }, w.boundaries.artifact_identity, "."))),
    r && h("section", { class: "stack tight" }, h("h3", {}, "Open obligations"), r.open.length + r.test_obligation.reasons.length ? h("ul", {}, [...r.test_obligation.reasons, ...r.open].map((t) => h("li", {}, t))) : h("p", {}, "None reported for this claim."), h("p", { class: "small soft" }, `Source fidelity: ${w.boundaries.source_fidelity}.`)));
}

async function claim() {
  const past = (await get("/api/proofs")).records, text = h("textarea", { class: "code", rows: 14, spellcheck: "false", required: true }), file = h("input", { type: "file", accept: ".json" });
  file.addEventListener("change", async () => { if (file.files[0]) text.value = await file.files[0].text(); });
  const from = select([["", "choose a kept request"], ...past.map((r) => [r.id, `${r.id}: ${r.title}`])]);
  from.addEventListener("change", () => { const r = past.find((x) => x.id === from.value); if (r) text.value = JSON.stringify(r.request, null, 1); });
  return h("div", { class: "stack wide" }, h("form", { class: "sheet stack", onsubmit: acting(async () => { const r = await perform("proof", { claim: text.value }); if (r) location.hash = `#/audit/result/${r.record}`; }) },
    h("p", { class: "prose" }, "An rlt-claim/1 request goes to the kernel as it is. The kernel refuses one whose pins do not match its own."), field("Claim", text), h("div", { class: "two" }, field("or from a file", file), past.length > 0 && field("or from a kept result", from)), h("div", {}, h("button", { class: "main", type: "submit" }, "Review the request"))), list("Audited claims", past, "#/audit/result/"));
}

async function saved() {
  const text = h("textarea", { class: "code", rows: 12, spellcheck: "false" }), file = h("input", { type: "file", accept: ".json" }), out = h("div", {});
  return h("div", { class: "stack wide" }, h("form", { class: "sheet stack", onsubmit: acting(async () => { put(out, savedResult(await post("/api/saved-result", file.files[0] ? { upload: (await upload(file.files[0])).sha256 } : { text: text.value }))); out.scrollIntoView({ block: "start" }); }) },
    h("p", { class: "prose" }, "Reads an rlt-audit/1 result, a correspondence result or a comparison assessment, and recomputes its own digest. Nothing is executed."), field("Saved result", text), field("or from a file", file), h("div", {}, h("button", { class: "main", type: "submit" }, "Check its identity"))), out);
}
const savedResult = (d) => h("section", { class: "sheet stack", "aria-label": "Identity of the saved result" }, h("h2", {}, `A saved ${d.kind}`), facts([["Its own digest", state(d.digest)], ["Proof replay", state(d.proof_replay)], ["Recorded digest", digest(d.recorded_digest)], ["File", digest(d.file_sha256)]]), note("open", d.boundary),
  h("div", { class: "stack tight" }, h("h3", {}, "What the document says of itself"), facts([["Status", h("span", {}, `“${d.document_says.status}”`)], ["Written expression", d.document_says.written && formula(d.document_says.written)], ["Mathematical", d.document_says.evidence?.mathematical?.status && `“${d.document_says.evidence.mathematical.status}”`]]), h("p", { class: "small soft" }, "Quoted, not confirmed. Replay the certificate to check it.")));

