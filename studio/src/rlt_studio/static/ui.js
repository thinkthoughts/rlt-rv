// Building blocks. Everything shown is set as text: evidence, names and statements never become markup.
export function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "value" || k === "checked" || k === "disabled") e[k] = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...kids.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false));
  return e;
}
export const put = (node, ...kids) => { node.replaceChildren(...kids.flat(Infinity).filter(Boolean)); return node; };

const SVG = "http://www.w3.org/2000/svg";
function svg(paths, filled) {
  const s = document.createElementNS(SVG, "svg");
  s.setAttribute("viewBox", "0 0 16 16");
  s.setAttribute("aria-hidden", "true");
  for (const d of [paths].flat()) {
    const p = document.createElementNS(SVG, "path");
    for (const [k, v] of Object.entries({ d, fill: filled ? "currentColor" : "none", stroke: "currentColor", "stroke-width": 2.2 })) p.setAttribute(k, v);
    s.append(p);
  }
  return s;
}
const MARK = {
  conv: () => svg("M6 2H2.5v12H6M10 2h3.5v12H10"), expr: () => svg(["M3 13h10", "M4 9.5 10.5 3l2 2L6 11.500H4z"]),
  math: () => svg("M2.500 2.500h11v11h-11z", true), phys: () => svg("M8 2 14.500 13.500H1.500z"),
  mathopen: () => svg("M2.500 2.500h11v11h-11z"),
  comp: () => svg(["M2.500 2.500h11v11h-11z", "M2.500 8h11M8 2.500v11"]), struct: () => svg(["M2 5h12", "M2 11h12"]),
};
export const mark = (k) => MARK[k]();
const SHAPE = { good: () => svg("M2.500 2.500h11v11h-11z", true), bad: () => svg("M3 3l10 10M13 3L3 13"), open: () => svg("M2.500 2.500h11v11h-11z"), none: () => svg("M2 8h12") };

const TONE = {
  good: `VERIFIED VERIFIED_PASS SATISFIED ESTABLISHED REPRODUCED MATCH ACCEPTED ACCEPT PASS CORRESPONDS SUPPORTED PINNED OK CONSISTENT INVENTORY_COMPLETE
    OBLIGATIONS_SATISFIED ESTABLISHED_UNDER_ASSUMPTIONS PROVED IDENTICAL agree_pass`,
  bad: `CONTRADICTED OBLIGATIONS_CONTRADICTED MISMATCH DIFFERS REJECTED REJECT FAIL FAILED INCONSISTENT CHANGED STATEMENT_MISMATCH PROOF_REJECTED INVENTORY_ALTERED
    NOT_SUPPORTED DIFFERENT ABSENT REFUSED INVALID_REQUEST MALFORMED UNPINNED kernel_disagreement`,
  open: `UNRESOLVED OBLIGATIONS_UNRESOLVED NOT_VERIFIED NOT_ESTABLISHED MISSING UNAVAILABLE TIMEOUT ERROR INCOMPLETE NOT_COMPARABLE UNESTABLISHED INCONCLUSIVE
    INVENTORY_INCOMPLETE UNSUPPORTED NOT_FOUND_WITHIN_BOUNDS RECORDED_NOT_ESTABLISHED WARN EXECUTION_ERROR execution_error`,
};
const tones = Object.fromEntries(Object.entries(TONE).flatMap(([t, s]) => s.trim().split(/\s+/).map((x) => [x, t])));
export const tone = (s) => tones[s] || "none";
// A tool's status is shown as the tool writes it, with a shape beside it.
export const state = (s, as) => { const t = as || tone(s); return h("span", { class: `state ${t}` }, SHAPE[t](), h("span", {}, String(s || "none").split("_").flatMap((x, i) => (i ? ["_", h("wbr"), x] : [x])))); };

export const note = (t, ...kids) => h("div", { class: `note ${t}`, role: t === "bad" ? "alert" : null }, ...kids);
export const formula = (t) => h("span", { class: "formula" }, t);
export const facts = (rows) => h("dl", { class: "facts" }, rows.filter((r) => r && r[1] !== null && r[1] !== undefined).map(([k, v]) => [h("dt", {}, k), h("dd", {}, v)]));
export function digest(sha, full) {
  if (!sha) return h("span", { class: "soft" }, "none");
  const b = h("button", { type: "button", class: "digest", title: `SHA-256 ${sha}. Select to copy`, "aria-label": `Copy SHA-256 ${sha}`,
    onclick: async () => { await copy(sha); b.textContent = "copied"; setTimeout(() => { b.textContent = text; }, 1200); } });
  const text = full ? sha : `${sha.slice(0, 16)}…`;
  b.textContent = text;
  return b;
}
export async function copy(t) {
  try { await navigator.clipboard.writeText(t); } catch (_) {
    const a = h("textarea", { class: "hide", value: t });
    document.body.append(a); a.select(); document.execCommand("copy"); a.remove();
  }
}
export function table(caption, heads, rows, cls = "cards") {
  return h("div", { class: "scroll", role: "region", "aria-label": caption, tabindex: "0" }, h("table", { class: cls },
    h("caption", { class: "hide" }, caption), h("thead", {}, h("tr", {}, heads.map((x) => h("th", { scope: "col" }, x)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c, i) => h(i ? "td" : "th", { scope: i ? null : "row", "data-label": heads[i] }, h("div", {}, c))))))));
}
let ids = 0;
export function field(label, control, hint) {
  const id = control.id || `f${++ids}`;
  control.id = id;
  if (hint) control.setAttribute("aria-describedby", `${id}-h`);
  return h("div", { class: "field" }, h("label", { for: id }, label), hint && h("span", { class: "hint", id: `${id}-h` }, hint), control);
}
export const select = (options, attrs) => h("select", attrs, options.map((o) => (Array.isArray(o) ? h("option", { value: o[0], disabled: !!o[2] }, o[1]) : h("option", { value: o }, o))));
export const pick = (type, name, value, title, detail, attrs = {}) => h("label", { class: `pick${attrs.disabled ? " off" : ""}` },
  h("input", { type, name, value, ...attrs }), h("span", {}, h("strong", {}, title), detail && h("span", { class: "hint" }, detail)));
export const when = (t) => h("time", { datetime: t }, new Date(t).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }));
export const size = (n) => (n < 1024 ? `${n} bytes` : n < 1 << 20 ? `${(n / 1024).toFixed(1)} KiB` : n < 1 << 30 ? `${(n / (1 << 20)).toFixed(1)} MiB` : `${(n / (1 << 30)).toFixed(1)} GiB`);

// One statement on four lines. A line that nothing fills stays visibly open.
const blank = (t) => h("span", { class: "blank" }, t);
export function registers(r, { compact } = {}) {
  const c = r.convention || {}, rel = r.relationship || {}, ph = r.physical || {};
  const line = (k, name, ...body) => [h("dt", {}, h("span", { class: `k-${k}`, "aria-hidden": "true" }, mark(k === "math" && !rel.goal ? "mathopen" : k)), name), h("dd", { "data-register": k }, ...body)];
  return h("dl", { class: `registers${compact ? " compact" : ""}` },
    line("conv", "Convention", c.id ? [h("span", {}, c.id, c.axiom_set ? `, axioms ${c.axiom_set}` : "", c.mode === "conditional" ? ", conditional" : ""),
      (c.assumptions || []).map((a) => h("span", { class: "small" }, `assuming ${a.name}: `, formula(a.written)))] : blank("none stated")),
    line("expr", "Written expression", r.expression ? h("span", { class: "said" }, r.expression) : blank("none written")),
    line("math", "Proved relationship", rel.goal ? [h("span", { class: "goal" }, rel.goal), h("span", { class: "row small" }, state(rel.status), h("span", { class: "soft" }, rel.scope || rel.detail || ""))]
      : [blank(rel.blank || "none established"), rel.kernel_accepted_other_goal && h("span", { class: "small" }, "The kernel accepts this certificate as a proof of ", formula(rel.kernel_accepted_other_goal), ", which is another statement."),
        rel.detail && h("span", { class: "small soft" }, rel.detail)]),
    line("phys", "Physical record", (ph.claims || []).length ? [ph.claims.map((x) => h("span", {}, x)), h("span", { class: "small soft" }, "Recorded as stated. No kernel result establishes it.")] : blank("none recorded")));
}
