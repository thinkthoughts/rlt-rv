// From a plan that is shown, through consent given for it, to a job that is watched.
import { get, post } from "./api.js";
import { digest, formula, h, mark, note, put, state } from "./ui.js";

const activity = () => document.getElementById("activity");
export function say(text, kind, ...more) {
  activity().querySelectorAll("[data-said]").forEach((x) => x.remove()); // the latest word is enough
  const box = h("div", { "data-said": true }, h("span", {}, text), ...more, h("button", { type: "button", onclick: () => box.remove() }, "Dismiss"));
  activity().append(box);
  if (kind !== "bad") setTimeout(() => box.remove(), 8000);
}
export const problem = (e) => note("bad", h("strong", {}, e.code || "ERROR"), h("p", {}, e.message));

// Follow a job to its end. Returns its result; a failed or cancelled job is an error and no outcome.
export async function follow(job) {
  const text = h("span", { class: "working" }, "");
  const line = h("span", { class: "row" }, text, h("span", {}, job.title));
  const stop = h("button", { type: "button", onclick: async () => { stop.disabled = true; try { await post(`/api/jobs/${job.id}/cancel`); } catch (_) { /* it ended first */ } } }, "Cancel");
  const box = h("div", {}, line, stop);
  activity().append(box);
  try {
    let wait = 120;
    while (job.status === "WAITING" || job.status === "RUNNING") {
      await new Promise((r) => setTimeout(r, wait));
      wait = Math.min(1200, wait * 1.25);
      job = await get(`/api/jobs/${job.id}`);
      line.lastChild.textContent = job.title + (job.status === "WAITING" ? " (waiting)" : job.recorded ? ` (${job.recorded} recorded)` : "");
    }
  } finally { box.remove(); }
  if (job.status !== "DONE") throw Object.assign(new Error(job.error.message), { code: job.error.code });
  return job.result;
}

// Show what would run and ask. Boxes start empty every time; nothing is remembered or carried over.
export async function consentTo(action, params) {
  const { plan, plan_sha256 } = await post(`/api/plan/${action}`, params);
  const reviewer = plan.role === "reviewer";
  const box = (name, title, ...detail) => h("label", { class: "pick consent" }, h("input", { type: "checkbox", name }), h("span", {}, h("strong", {}, title), ...detail));
  const run = box("run", reviewer ? "As the independent reviewer, I consent to running these checkers now" : "I consent to running these checkers now",
    h("span", { class: "hint" }, "For this plan, once. It authorizes no subject code."));
  const trust = plan.subjects.map((s) => ({ s, el: box("trust", `I trust the subject code of ${s.obligation}`, h("span", { class: "hint" }, s.detail), h("span", { class: "code" }, s.sha256)) }));
  const go = h("button", { class: "main", type: "submit", disabled: true }, reviewer ? "Run the replay" : "Run");
  const dialog = h("dialog", { "aria-labelledby": "plan-title" }, h("form", { method: "dialog" },
    h("div", { class: "stack tight" }, h("h2", { id: "plan-title" }, plan.title),
      h("p", { class: "soft" }, reviewer ? `Evidence will be recorded in a separate workspace, role reviewer, operator ${plan.operator}.` : "Nothing has run yet. Evidence will be recorded with role developer.")),
    h("section", { class: "stack tight" }, h("h3", {}, "What will run"), h("ul", { class: "stack tight" }, plan.runs.map((r) => h("li", {},
      h("strong", {}, r.id), r.required === false ? " (optional)" : "", r.what ? [": ", action === "proof" ? formula(r.what) : r.what] : "",
      h("div", { class: "small soft" }, r.interface, ": ", r.detail, "."), r.will_stay_unresolved && h("div", { class: "small open" }, `Will stay unresolved: ${r.will_stay_unresolved}.`))))),
    h("section", { class: "stack tight" }, h("h3", {}, "On these executables"),
      plan.executables.length ? h("ul", { class: "stack tight" }, plan.executables.map((x) => h("li", {}, h("span", { class: "row" }, h("strong", {}, x.role), state(x.identity)),
        h("div", { class: "code" }, x.sha256 || ""), x.detail && h("div", { class: "small soft" }, x.detail)))) : h("p", {}, "None: this reads and compares recorded bytes."),
      h("p", { class: "small soft" }, plan.not_used)),
    h("section", { class: "stack tight" }, h("h3", {}, "What the result will and will not say"), h("ul", { class: "stack tight small" }, plan.notes.map((n) => h("li", {}, n)))),
    run, trust.map((t) => t.el),
    h("div", { class: "ends" }, go, h("button", { type: "button", onclick: () => dialog.close() }, "Cancel"), h("span", { class: "small soft" }, "Plan ", digest(plan_sha256)))));
  const first = run.querySelector("input");
  first.addEventListener("change", () => { go.disabled = !first.checked; });
  document.body.append(dialog);
  dialog.showModal();
  return new Promise((yes) => {
    let sent = false;
    dialog.addEventListener("close", () => { dialog.remove(); if (!sent) yes(null); });
    dialog.querySelector("form").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!first.checked || sent) return;
      sent = true;
      const consent = { plan_sha256, run_checkers: true, as_reviewer: reviewer, trusted_subjects: trust.filter((t) => t.el.querySelector("input").checked).map((t) => t.s.sha256) };
      dialog.close();
      yes({ start: () => post(`/api/execute/${action}`, { params, consent }) });
    });
  });
}

// plan, consent, run, result. Resolves to null when the person cancels.
export async function perform(action, params) {
  const c = await consentTo(action, params);
  return c && follow(await c.start());
}

// Wrap a button's work: one click at a time, refusals shown beside it.
export function acting(fn) {
  return async (ev) => {
    ev?.preventDefault?.();
    const b = ev?.submitter || ev?.currentTarget, where = b?.closest("form, section, .sheet") || document.getElementById("main");
    where.querySelector(":scope > .refusal")?.remove();
    if (b) b.disabled = true;
    try { await fn(ev); } catch (e) {
      const box = h("div", { class: "refusal" }, problem(e));
      where.append(box);
      box.scrollIntoView({ block: "nearest" });
    } finally { if (b) b.disabled = false; }
  };
}

// Choosing optional checkers: none by default, and only identified ones can be chosen.
export function backendPicker(list, { nanoda = true } = {}) {
  const by = Object.fromEntries(list.map((b) => [b.slot, b])), name = `n${Math.random().toString(36).slice(2)}`;
  const why = (b) => (b.selectable ? ["identity established, SHA-256 ", h("span", { class: "code" }, b.sha256.slice(0, 16), "…")] : [b.registered ? `identity ${b.identity}: ` : "", b.detail]);
  const line = (type, b, n) => h("label", { class: `pick${b.selectable ? "" : " off"}` }, h("input", { type, name: n, value: b.slot, disabled: !b.selectable }),
    h("span", {}, h("strong", {}, b.label), h("span", { class: "hint" }, ...why(b))));
  const none = h("label", { class: "pick" }, h("input", { type: "radio", name, value: "", checked: true }), h("span", {}, h("strong", {}, "No Nanoda")));
  const el = h("fieldset", {}, h("legend", {}, "Optional checkers for this run"), h("p", { class: "hint" }, "None is selected for you. Anything found on PATH stays unused."),
    line("checkbox", by.oxilean, "oxilean"), nanoda && [none, line("radio", by.nanoda, name), line("radio", by["nanoda-patched-candidate"], name)]);
  return { el, value: () => Object.fromEntries([...el.querySelectorAll("input:checked")].filter((i) => i.value).map((i) => [i.value, by[i.value].sha256])) };
}

