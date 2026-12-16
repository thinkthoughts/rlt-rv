import { get, options, takeKey } from "./api.js";
import { h, put, state } from "./ui.js";
import { problem } from "./run.js";
import * as workspaces from "./views/workspaces.js";
import * as prove from "./views/prove.js";
import * as audit from "./views/audit.js";
import * as compare from "./views/compare.js";
import * as evidence from "./views/evidence.js";
import * as readings from "./views/readings.js";
import * as system from "./views/system.js";

const VIEWS = [["workspaces", "Workspaces", workspaces], ["prove", "Prove", prove], ["audit", "Audit", audit], ["compare", "Compare", compare],
  ["evidence", "Evidence", evidence], ["readings", "Reading points", readings], ["system", "System", system]];
const main = document.getElementById("main"), nav = document.getElementById("nav"), menu = document.querySelector(".menu"), body = document.getElementById("views");

let turn = 0;
async function show(focus = true) {
  if (/^#key=/.test(location.hash)) { takeKey(); return show(focus); }
  const [, name, ...rest] = location.hash.split("/").map(decodeURIComponent);
  const view = VIEWS.find((v) => v[0] === name) || VIEWS[0], mine = ++turn;
  put(nav, VIEWS.map(([id, label]) => h("li", {}, h("a", { href: `#/${id}`, "aria-current": id === view[0] ? "page" : null }, label))));
  menu.setAttribute("aria-expanded", "false");
  body.classList.remove("shown");
  main.setAttribute("aria-busy", "true");
  let page;
  try { page = await view[2].render(rest, { refresh: () => show(false) }); } catch (e) {
    page = h("div", { class: "stack" }, h("h1", {}, e.status === 401 ? "Open Studio with its own address" : view[1]), problem(e),
      e.status === 401 && h("p", {}, "Run ", h("code", { class: "code" }, "rlt-studio url"), " and open the address it prints."));
  }
  if (mine !== turn) return; // another view was chosen meanwhile
  put(main, page);
  main.removeAttribute("aria-busy");
  document.title = `${page.querySelector("h1")?.textContent || view[1]}, RLT Studio`;
  if (focus) { main.focus({ preventScroll: true }); scrollTo(0, 0); }
}

document.querySelector(".skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
menu.addEventListener("click", () => { menu.setAttribute("aria-expanded", String(body.classList.toggle("shown"))); });
const theme = document.getElementById("theme"), root = document.documentElement;
const dark = () => (root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
const label = () => { theme.textContent = dark() ? "Use light mode" : "Use dark mode"; };
theme.addEventListener("click", () => {
  root.dataset.theme = dark() ? "light" : "dark";
  try { localStorage.setItem("rlt-studio-theme", root.dataset.theme); } catch (_) { /* for this page only */ }
  label();
});
label();
addEventListener("hashchange", () => show());
takeKey();
show(false);
options().then((o) => put(document.getElementById("kernel"), "RLT kernel ", o.kernel ? state(o.kernel) : state("UNAVAILABLE"))).catch(() => {});
