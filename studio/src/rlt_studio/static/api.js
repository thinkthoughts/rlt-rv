// Requests to this server only. The session key comes from the address and stays in this tab.
let key = "";
export function takeKey() {
  const m = /^#key=([A-Za-z0-9_-]+)$/.exec(location.hash);
  try {
    if (m) sessionStorage.setItem("rlt-studio-key", m[1]);
    key = m ? m[1] : sessionStorage.getItem("rlt-studio-key") || "";
  } catch (_) { if (m) key = m[1]; }
  if (m) history.replaceState(null, "", "#/workspaces");
}
export class Refused extends Error {
  constructor(code, message, status) { super(message); this.code = code; this.status = status; }
}
async function ask(method, path, body, headers = {}) {
  let r;
  try { r = await fetch(path, { method, body, headers: { "X-Studio-Key": key, ...headers }, credentials: "omit", cache: "no-store" }); } catch (_) {
    throw new Refused("NOT_REACHABLE", "Studio does not answer. Start it again with rlt-studio start, then open the address it prints.", 0);
  }
  if (r.ok) return r;
  let e = {};
  try { e = (await r.json()).error; } catch (_) { /* keep the status */ }
  throw new Refused(e.code || `HTTP_${r.status}`, e.message || r.statusText, r.status);
}
export const get = async (path) => (await ask("GET", path)).json();
export const post = async (path, doc = {}) => (await ask("POST", path, JSON.stringify(doc), { "Content-Type": "application/json" })).json();
export const upload = async (file) => (await ask("POST", "/api/uploads", file, { "Content-Type": "application/octet-stream", "X-File-Name": encodeURIComponent(file.name) })).json();
export async function save(path, name) {
  const url = URL.createObjectURL(await (await ask("GET", path)).blob());
  const a = document.createElement("a");
  a.href = url; a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
let kept;
export const options = () => (kept ||= get("/api/options").catch((e) => { kept = null; throw e; }));
export const q = encodeURIComponent;
