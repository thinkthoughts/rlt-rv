"""What the views need, on the accepted interfaces of rlt_sdk and rlt_rv.

Reading never executes a checker. Executing is two requests: `plan` describes exactly what would run, on which
executables, and what it would not; `execute` carries the digest of that plan and the person's consent, and is refused
when the plan is no longer the same.
"""

from __future__ import annotations

import base64
import os
import shutil
import tempfile
import threading
import zipfile
from pathlib import Path

from rlt_sdk import _pins
from rlt_sdk.workspace import BOUNDARIES, TRANSITIONS, Workspace, WorkspaceError, export, impact, validate_registration
from rlt_sdk.workspace import examples as ex
from rlt_sdk.workspace import model, ops
from rlt_sdk.workspace._io import HEX64, digest, inventory, load, parse, pretty, publish, read, read_bounded, safe_path, sha256

from . import __version__, backends
from .jobs import Jobs
from .store import MAX_UPLOAD, NAME, PACKAGE, RECORD, Store, StudioError, now

MAX_TEXT = 256 << 10          # shown in the browser; the rest is said to be cut and can be saved
MAX_CERTIFICATE = 1 << 20     # the inline limit of rlt-claim/1
MAX_UNPACKED = 512 << 20
MAX_MEMBERS = 5000
LIMIT = {"audit": 900, "engines": 3600, "lean-verify": 3600, "doctor": 3600, "execute": 6 * 3600, "replay": 6 * 3600, "read": 300}
LEAN = ex.DEMOS / "lean"
READING_LABELS = {"Pi": "expand", "π": "extend", "Π": "resist"}


def fixtures() -> dict[str, Path]:
    """The synthetic Lean exports that the SDK and RLT-RV carry, by file name."""
    import rlt_rv
    nanoda = Path(rlt_rv.__file__).resolve().parent / "data" / "nanoda"
    return {p.name: p for d in (LEAN, nanoda) for p in sorted(d.glob("*.ndjson"))}


def need(params: dict, allowed: tuple, required: tuple = ()) -> dict:
    """Exactly the fields a request may have: an unknown one is refused, never ignored."""
    if not isinstance(params, dict):
        raise StudioError(422, "INVALID_REQUEST", "expected an object")
    if extra := set(params) - set(allowed):
        raise StudioError(422, "UNKNOWN_FIELD", f"not a field of this request: {', '.join(sorted(map(str, extra)))}")
    if missing := [k for k in required if params.get(k) in (None, "")]:
        raise StudioError(422, "MISSING_FIELD", f"needed: {', '.join(missing)}")
    return params


def text(v, what: str, limit: int = 4000, *, empty: bool = False):
    if v is None and empty:
        return None
    if not isinstance(v, str) or len(v) > limit or any(ord(c) < 32 and c not in "\n\t" for c in v):
        raise StudioError(422, "INVALID_TEXT", f"{what}: plain text of at most {limit} characters")
    v = v.strip()
    if not v and not empty:
        raise StudioError(422, "MISSING_FIELD", f"needed: {what}")
    return v or None


def strings(v, what: str, limit: int = 200) -> list[str] | None:
    if v is None:
        return None
    if not isinstance(v, list) or not v or len(v) > limit or not all(isinstance(x, str) and 0 < len(x) <= 300 for x in v):
        raise StudioError(422, "INVALID_REQUEST", f"{what}: a list of 1 to {limit} names")
    return list(dict.fromkeys(v))


def optional_digest(v, what: str) -> str | None:
    if v in (None, ""):
        return None
    if not isinstance(v, str) or not HEX64.fullmatch(v):
        raise StudioError(422, "INVALID_DIGEST", f"{what}: 64 lower-case hexadecimal digits")
    return v


def bounded_zip(path: Path) -> None:
    """Refuse an archive whose declared contents are too many or too large, before the SDK's own checks unpack it."""
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
    except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError) as exc:
        raise StudioError(422, "ARCHIVE_REFUSED", f"not a readable zip file ({exc})") from None
    if len(infos) > MAX_MEMBERS or sum(i.file_size for i in infos) > MAX_UNPACKED:
        raise StudioError(422, "ARCHIVE_REFUSED", f"larger than {MAX_MEMBERS} members or {MAX_UNPACKED >> 20} MiB unpacked")


# ---------------------------------------------------------------- the four registers
def registers(claim: dict, result: dict) -> dict:
    """Convention, written expression, proved relationship and physical record of one audit, read off the SDK's result.

    The relationship is filled only from evidence.mathematical of a digest-checked result, with the kernel's own goal."""
    st, doc = claim.get("statement") or {}, result.get("audit") or {}
    k, ev = doc.get("kernel") or {}, result.get("evidence") or {}
    math = (ev.get("mathematical") or {}).get("status")
    proved = result.get("verified") is True and math in ("ESTABLISHED", "ESTABLISHED_UNDER_ASSUMPTIONS")
    phys = ev.get("physical") or {}
    return {"convention": {"id": st.get("convention"), "axiom_set": (claim.get("axiom_set") or {}).get("id"), "mode": st.get("mode"),
                           "assumptions": st.get("assumptions") or []},
            "expression": st.get("written"),
            "relationship": {"status": math if proved else "NOT_ESTABLISHED", "goal": k.get("proved") if proved else None,
                             "kernel_accepted_other_goal": k.get("proved") if not proved and k.get("status") == "ACCEPT" else None,
                             "scope": (ev.get("mathematical") or {}).get("scope") if proved else None},
            "physical": {"status": phys.get("status") or "NOT_ASSESSED", "claims": phys.get("claims") or []}}


class Service:
    def __init__(self, store: Store):
        self.store, self.jobs, self.write = store, Jobs(store), threading.Lock()
        self._shown: set[str] = set()  # plans that were shown and not yet used
        backends.link_tools(store)

    # ------------------------------------------------------------------ system
    def kernel(self) -> dict:
        """The located RLT kernel and its identity, by the SDK's own rules. Reads files and git metadata; runs no checker."""
        from rlt_sdk.discovery import SDKError, identify, locate
        try:
            i = identify(*locate())
        except SDKError as exc:
            return {"status": "UNAVAILABLE", "detail": str(exc)}
        return i.to_dict()

    def system(self) -> dict:
        import rlt_rv
        from rlt_rv.backends import nanoda
        from rlt_rv.outcomes import load_spec
        from rlt_sdk.discovery import read_manifest, sdk_home
        manifest = read_manifest()
        counts = {"workspaces": len(self.store.names("workspaces")), "replays": len(self.store.names("replays")),
                  "packages": len(self.packages()), "records": len(self.store.names("records", RECORD)), "uploads": len(self.store.uploads())}
        return {"studio": __version__, "sdk": _pins.SDK_VERSION, "rlt_rv": rlt_rv.__version__, "kernel": self.kernel(),
                "pins": {"rlt_commit": _pins.RLT_COMMIT, "rlt_toolchain": _pins.RLT_TOOLCHAIN, "outcome_spec": load_spec().identity(),
                         "oxilean_source_commit": _pins.OXILEAN_SOURCE_COMMIT, "oxilean_version": _pins.OXILEAN_VERSION,
                         "nanoda_commit": nanoda.COMMIT, "nanoda_patch_sha256": nanoda.PATCH_SHA256},
                "installation": {"home": str(sdk_home()), "manifest": manifest is not None,
                                 "source_commit": ((manifest or {}).get("rlt_rv") or {}).get("source_commit")},
                "backends": list(backends.status(self.store).values()), "ambient": backends.ambient(self.store),
                "storage": {**self.store.storage(), **counts}, "boundaries": BOUNDARIES,
                "limitations": [
                    "Studio listens on this machine's loopback address only. That is a network setting and no sandbox.",
                    "The session key keeps other pages and other local accounts from using this server by accident. It identifies nobody.",
                    "Checkers run with your account's rights. Subject code of a software comparison runs in RLT-RV's sandbox, which is meant for trusted fixtures.",
                    "Roles and operator names are stated by whoever runs a workspace and are not authenticated.",
                    "Equal digests mean equal bytes. They replay no proof and show no author."],
                "limits": {"upload_bytes": MAX_UPLOAD, "unpacked_bytes": MAX_UNPACKED, "archive_members": MAX_MEMBERS, "shown_text_bytes": MAX_TEXT}}

    def options(self) -> dict:
        """Conventions and axiom sets registered in the identified kernel checkout, and the synthetic examples."""
        from rlt_sdk import RLT
        from rlt_sdk.discovery import SDKError
        out = {"conventions": [], "axiom_sets": {}, "kernel": None, "ceilings": _pins.DISCOVERY_CEILINGS, "standard_axioms": list(_pins.LEAN_STANDARD_AXIOMS),
               "fixtures": [{"name": n, "bytes": p.stat().st_size} for n, p in fixtures().items()], "reading_labels": READING_LABELS,
               "examples": [{"name": n, "id": r["id"], "title": r["title"], "question": r["question"], "obligations": len(r["obligations"]),
                             "workflows": sorted({o["workflow"] for o in r["obligations"]})} for n in ex.NAMES for r in [ex.registration(n)]],
               "certificates": {n: ex.material("arithmetic", f"proofs/{n}.rlt").decode() for n in ("thirty", "thirty-altered")}}
        try:
            rlt = RLT()
            out["conventions"], out["axiom_sets"], out["kernel"] = rlt.conventions(), rlt.axiom_sets(), "PINNED"
        except SDKError as exc:
            out["kernel_problem"] = str(exc)
        return out

    # ------------------------------------------------------------------ workspaces
    def _path(self, name: str, scope: str = "workspace") -> Path:
        if scope == "workspace":
            return self.store.entry("workspaces", name)
        if scope == "replay":
            p = self.store.entry("replays", name) / "workspace"
            if p.is_dir() and not p.is_symlink():
                return p
            raise StudioError(404, "NOT_FOUND", f"replay {name} has no reviewer workspace")
        raise StudioError(422, "INVALID_REQUEST", "scope: workspace or replay")

    def _summary(self, name: str, scope: str) -> dict:
        row = {"name": name, "scope": scope}
        try:
            ws = Workspace(self._path(name, scope))
            s = ws.status()
            last = next((e for e in reversed(ws.events) if e["event"] == "reconcile"), None)
            overall = None
            if last and s["state"] in ("RECONCILED", "FROZEN", "REPORTED"):
                overall = load(ws.root, next(iter(last["binds"])))[0]["overall"]["status"]
            return {**row, **{k: s[k] for k in ("id", "title", "state", "role", "runs", "frozen")}, "overall_recorded": overall,
                    "obligations": len(s["obligations"]), "updated": ws.events[-1]["at"], "problem": None}
        except (WorkspaceError, OSError, KeyError, TypeError, ValueError) as exc:
            return {**row, "problem": {"code": getattr(exc, "code", "UNREADABLE"), "message": str(exc)}}

    def workspaces(self) -> dict:
        return {"workspaces": [self._summary(n, "workspace") for n in self.store.names("workspaces")], "replays": self.replays(), "packages": self.packages()}

    def replays(self) -> list[dict]:
        reps = []
        for n in self.store.names("replays"):
            try:
                d = self.replay_document(n)
                reps.append({"name": n, "id": d["id"], "status": d["status"], "reviewer": d["reviewer"], "developer": d["developer"],
                             "freeze_manifest_sha256": d["package"]["freeze_manifest_sha256"], "problem": None})
            except (WorkspaceError, StudioError) as exc:
                reps.append({"name": n, "problem": {"code": exc.code, "message": str(exc)}})
        return reps

    def create(self, p: dict) -> dict:
        """Register a workspace from a synthetic example, an uploaded registration or its text. Nothing runs or is fetched."""
        need(p, ("name", "example", "upload", "registration", "parent", "operator"), ("name",))
        if sum(p.get(k) is not None for k in ("example", "upload", "registration")) != 1:
            raise StudioError(422, "INVALID_REQUEST", "give one of: example, upload, registration")
        name, operator = p["name"], text(p.get("operator"), "operator", 200, empty=True)
        dest = self.store.entry("workspaces", name, exists=False)
        src = self.store.entry("sources", name, exists=None)
        if src.exists():  # left by a registration that was refused
            shutil.rmtree(src)
        self.store.need()
        with self.write:
            src.mkdir()
            try:
                if p.get("example") is not None:
                    ex.materialize(p["example"], src)
                else:
                    data = read_bounded(self.store.upload(p["upload"]), 8 << 20, "registration") if p.get("upload") is not None \
                        else text(p["registration"], "registration", 8 << 20).encode()
                    validate_registration(parse(data, "registration"))
                    publish(src / "registration.json", data)
                parent = self._path(p["parent"]) if p.get("parent") else None
                Workspace.register(src / "registration.json", dest, operator=operator, parent=parent)
            except BaseException:
                shutil.rmtree(src, ignore_errors=True)
                raise
        return self.workspace(name)

    def amendment(self, name: str) -> dict:
        """The registration of a workspace as the starting text of an amendment: its parent link filled, the rest unchanged."""
        ws = Workspace(self._path(name))
        reg = dict(ws.registration)
        reg["parent"] = {"id": ws.doc["id"], "registration_sha256": ws.registration_sha256, "reason": "State what changes and why."}
        reg["id"] = (ws.doc["id"] + "-A1")[:64]
        return {"registration": pretty(reg).decode(), "parent": name}

    def workspace(self, name: str, scope: str = "workspace") -> dict:
        ws = Workspace(self._path(name, scope))
        reg, st = ws.registration, ws.status()
        out = {"name": name, "scope": scope, "status": st, "registration": reg, "registration_sha256": ws.registration_sha256,
               "artifacts": ws.artifact_states(), "events": [{k: e[k] for k in ("seq", "event", "to", "at", "role", "operator", "binds")} | {"sha256": e["_sha256"]}
                                                             for e in ws.events],
               "transitions": {k: {"from": [x for x in f if x], "to": t} for k, (f, t) in TRANSITIONS.items()},
               "kinds": {o["id"]: model.kind(o) for o in reg["obligations"]}, "boundaries": BOUNDARIES, "meaning": model.MEANING,
               "procedures": {o["id"]: dict(zip(("interface", "needs", "consent", "boundary"), ops.PROCEDURES[model.kind(o)])) for o in reg["obligations"]},
               "reconciliation": None, "recorded_result": None, "problem": None, "runs": [], "freeze": None, "packages": [], "replays": [],
               "materials": scope == "workspace" and (self.store.root / "sources" / name / "materials").is_dir()}
        try:
            for e in ws.events:
                if e["event"] == "execute":
                    rel = next(iter(e["binds"]))
                    run = load(ws.root, rel)[0]
                    xs = {i: load(ws.root, f"evidence/{run['run']}/{i}/execution.json")[0] for i in run["executions"]}
                    out["runs"].append({**{k: run[k] for k in ("run", "role", "operator", "consent", "selected", "tools", "host")}, "sha256": e["binds"][rel],
                                        "executions": {i: {"execution": x["execution"], "native": x["native"], "files": x["files"]} for i, x in xs.items()}})
            if st["state"] in ("RECONCILED", "FROZEN", "REPORTED"):
                doc, rel, sha = ws.reconciliation()  # recomputed from the evidence and compared, by the SDK
                out["reconciliation"], out["recorded_result"] = doc, {"path": rel, "sha256": sha}
            if ws.frozen:
                v = ws.verify()
                out["freeze"] = {"manifest_sha256": v["manifest_sha256"], "scope": v["scope"], "missing_artifacts": v["missing_artifacts"],
                                 "reported": st["state"] == "REPORTED"}
                out["packages"] = [x for x in self.packages() if x["freeze_manifest_sha256"] == v["manifest_sha256"]]
                out["replays"] = [r for r in self.replays() if r.get("freeze_manifest_sha256") == v["manifest_sha256"]] if scope == "workspace" else []
        except WorkspaceError as exc:
            out["problem"], out["reconciliation"], out["freeze"] = {"code": exc.code, "message": str(exc)}, None, None
        return out

    def step(self, name: str, what: str, p: dict) -> dict:
        """One lifecycle step that runs no checker."""
        ws = Workspace(self._path(name))
        if what not in ("acquire", "reconcile", "freeze", "report", "export", "verify"):
            raise StudioError(404, "NOT_FOUND", "no such step")
        fields = {"acquire": ("source", "files", "operator"), "verify": ("expect_manifest",), "export": ("scope",)}.get(what, ("operator",))
        need(p, fields)
        if what == "verify":
            return ws.verify(expect_manifest=optional_digest(p.get("expect_manifest"), "expect_manifest"))
        operator = text(p.get("operator"), "operator", 200, empty=True)
        self.store.need()
        with self.write:
            if what == "acquire":
                return self._acquire(ws, name, p, operator)
            if what == "reconcile":
                ws.reconcile(operator=operator)
            elif what == "freeze":
                return {"freeze_manifest_sha256": ws.freeze(operator=operator)}
            elif what == "report":
                ws.report(operator=operator)
            elif what == "export":
                return self._export(ws, name, strings(p.get("scope"), "scope"))
        return {"state": Workspace(ws.root).state}

    def _acquire(self, ws: Workspace, name: str, p: dict, operator) -> dict:
        files = p.get("files") or {}
        if not isinstance(files, dict):
            raise StudioError(422, "INVALID_REQUEST", "files: an object of artifact id to uploaded SHA-256")
        files = {str(i): self.store.upload(s) for i, s in files.items()}
        source = p.get("source")
        if source == "example":
            source = self.store.entry("sources", name) / "materials"
            if source.is_symlink() or not source.is_dir():
                raise StudioError(409, "NO_MATERIALS", "this workspace came without example materials; give files instead")
        elif source is not None:
            source = self.store.upload(source)
            bounded_zip(source)
        if source is None and not files:
            raise StudioError(422, "MISSING_FIELD", "needed: source or files")
        return ws.acquire(source, files=files, operator=operator)

    def _export(self, ws: Workspace, name: str, scope) -> dict:
        if not ws.frozen:
            raise WorkspaceError("NOT_FROZEN", "only a frozen workspace is exported")
        manifest = ws.verify()["manifest_sha256"]
        pid = f"{name}-{manifest[:12]}"
        out = self.store.root / "packages" / f"{pid}.zip"
        if not out.exists():
            r = export(ws, out, scope=scope)
            publish(self.store.root / "packages" / f"{pid}.json", pretty({"id": pid, "workspace": name, "at": now(), "bytes": out.stat().st_size,
                    **{k: r[k] for k in ("package_sha256", "freeze_manifest_sha256", "review_scope", "instructions")}}))
        elif scope is not None:
            raise StudioError(409, "ALREADY_EXISTS", f"{pid} was exported before; a package is never replaced")
        return load(self.store.root, f"packages/{pid}.json")[0]

    def packages(self) -> list[dict]:
        out = [load(self.store.root, f"packages/{p.name}")[0] for p in (self.store.root / "packages").glob("*.json") if PACKAGE.fullmatch(p.stem)]
        return sorted(out, key=lambda d: (d["at"], d["id"]), reverse=True)

    # ------------------------------------------------------------------ files, read only
    def files(self, name: str, scope: str) -> dict:
        root = self._path(name, scope)
        return {"files": [{"path": f, "bytes": (root / f).stat().st_size} for f in inventory(root) if f != ".lock" and ".partial-" not in f]}

    def file(self, name: str, scope: str, rel: str, *, whole: bool = False):
        root = self._path(name, scope)
        data = read(root, safe_path(rel, "path"), model.MAX_ARTIFACT)
        if data is None:
            raise StudioError(404, "NOT_FOUND", f"there is no {rel}")
        return data if whole else shown(rel, data)

    def record_file(self, rid: str, rel: str, *, whole: bool = False):
        d = self.store.entry("records", rid, pattern=RECORD)
        data = read(d, safe_path(rel, "path"), MAX_UPLOAD)
        if data is None:
            raise StudioError(404, "NOT_FOUND", f"there is no {rel}")
        return data if whole else shown(rel, data)

    def package_bytes(self, pid: str) -> bytes:
        return read_bounded(self.store.entry("packages", pid, pattern=PACKAGE, suffix=".zip"), 1 << 30, "package")

    # ------------------------------------------------------------------ packages and replays
    def _package(self, p: dict) -> tuple[Path, str]:
        if (p.get("package") is None) == (p.get("upload") is None):
            raise StudioError(422, "INVALID_REQUEST", "give a package or an upload")
        f = self.store.entry("packages", p["package"], pattern=PACKAGE, suffix=".zip") if p.get("package") is not None else self.store.upload(p["upload"])
        bounded_zip(f)
        return f, sha256(read_bounded(f, 1 << 30, "package"))

    def inspect(self, p: dict) -> dict:
        """Check a package's digests and describe it, in a reading job. Nothing in it is executed."""
        need(p, ("package", "upload", "expect_manifest"))
        f, sha = self._package(p)
        want = optional_digest(p.get("expect_manifest"), "expect_manifest")
        self.store.need()

        def done(v):
            doc = {"package_sha256": sha, "at": now(), "inspection": v}
            tmp = self.store.root / "inspections" / f".{sha}.{threading.get_ident()}"
            tmp.write_bytes(pretty(doc))
            os.replace(tmp, self.store.root / "inspections" / f"{sha}.json")
            return doc
        return self.jobs.submit("inspect", {"package": str(f), "expect_manifest": want}, title="Inspect a package", subject={"package_sha256": sha},
                                limit=LIMIT["read"], done=done).view()

    def replay_document(self, name: str) -> dict:
        return load(self.store.entry("replays", name), "replay.json")[0]

    def impact(self, p: dict) -> dict:
        need(p, ("before", "after"), ("before", "after"))
        return impact(self._path(p["before"]), self._path(p["after"]))

    # ------------------------------------------------------------------ saved results: identity only
    def inspect_saved(self, p: dict) -> dict:
        """What a saved result document says, and whether its own digest fits. No proof is replayed and nothing is inferred."""
        from rlt_rv.compare.assess import assessment_digest
        from rlt_rv.compare.rltbridge import audit_digest
        from rlt_rv.correspondence.result import ResultError, check_result
        need(p, ("text", "upload"))
        data = read_bounded(self.store.upload(p["upload"]), 16 << 20, "saved result") if p.get("upload") else text(p.get("text"), "text", 16 << 20).encode()
        d = parse(data, "saved result", floats=True)
        if not isinstance(d, dict):
            raise StudioError(422, "UNKNOWN_FORMAT", "expected one JSON object")
        if d.get("format") == _pins.SDK_RESULT_FORMAT:  # saved `rlt-sdk --json` output holds the document
            d = d.get("audit") or d.get("correspondence") or {}
        if d.get("format") == _pins.AUDIT_FORMAT:
            kind, key, good = "audit", "result_sha256", audit_digest(d) == d.get("result_sha256")
            said = {"status": d.get("status"), "written": (d.get("kernel") or {}).get("written_goal"), "claim": d.get("claim"),
                    "evidence": d.get("evidence"), "obligations": d.get("obligations")}
        elif d.get("format") == _pins.CORRESPONDENCE_FORMAT:
            kind, key, said = "correspondence", "result_sha256", {"status": d.get("status"), "profile": d.get("profile")}
            try:
                check_result(d)
                good = True
            except (ResultError, KeyError, TypeError):
                good = False
        elif "assessment_sha256" in d:
            kind, key, good = "assessment", "assessment_sha256", assessment_digest(d) == d["assessment_sha256"]
            said = {"status": (d.get("overall") or {}).get("status")}
        else:
            raise StudioError(422, "UNKNOWN_FORMAT", "expected an rlt-audit/1, a correspondence result or an RLT-RV-004 assessment")
        return {"kind": kind, "file_sha256": sha256(data), "recorded_digest": d.get(key), "digest": "CONSISTENT" if good else "INCONSISTENT",
                "proof_replay": "NOT_RUN", "document_says": said,
                "boundary": "A fitting digest shows that the document is internally consistent. It replays no proof, establishes no statement and shows no author."}

    # ------------------------------------------------------------------ structure: runs no checker
    def export_source(self, s, what: str) -> tuple[Path, dict]:
        """A Lean export named by fixture, upload or workspace artifact."""
        need(s, ("fixture", "upload", "workspace", "artifact"))
        if s.get("fixture") is not None:
            if s["fixture"] not in (f := fixtures()):
                raise StudioError(404, "NOT_FOUND", f"{what}: no such synthetic export")
            path, label = f[s["fixture"]], s["fixture"]
        elif s.get("upload") is not None:
            path = self.store.upload(s["upload"])
            label = load(self.store.root, f"uploads/{s['upload']}.json")[0]["name"]
        else:
            need(s, ("workspace", "artifact"), ("workspace", "artifact"))
            ws = Workspace(self._path(s["workspace"]))
            if s["artifact"] not in ws.artifacts or ws.artifact_states()[s["artifact"]]["status"] != "MATCH":
                raise StudioError(409, "ARTIFACT_MISSING", f"{what}: that artifact is not present with its registered bytes")
            path, label = ws.root / ws.artifacts[s["artifact"]]["path"], f"{s['workspace']}: {s['artifact']}"
        return path, {"label": label, "sha256": sha256(read_bounded(path, MAX_UPLOAD, what))}

    def structure(self, p: dict) -> dict:
        need(p, ("left", "right", "profile", "targets"), ("left", "right", "profile"))
        if p["profile"] not in ("strict", "kernel"):
            raise StudioError(422, "INVALID_REQUEST", "profile: strict or kernel")
        (left, a), (right, b) = self.export_source(p["left"], "left"), self.export_source(p["right"], "right")
        targets = strings(p.get("targets"), "targets")
        self.store.need()

        def done(doc):
            return self.store.add_record("structure", {"title": f"{a['label']} and {b['label']}", "left": a, "right": b, "profile": p["profile"],
                                                       "targets": targets, "result": doc, "proof_replay": "NOT_RUN"})
        return self.jobs.submit("correspond", {"left": str(left), "right": str(right), "profile": p["profile"], "targets": targets},
                                title="Compare the structure of two exports", subject={"left": a, "right": b}, limit=LIMIT["read"], done=done).view()

    # ------------------------------------------------------------------ reading points
    def add_reading(self, p: dict) -> dict:
        """Keep what someone read and wrote. A link to a kernel result is a link: the reading itself proves nothing."""
        need(p, ("title", "label", "observation", "convention", "written", "link", "physical", "amends", "operator"), ("title", "observation"))
        if p.get("label") not in (None, *READING_LABELS):
            raise StudioError(422, "INVALID_REQUEST", "label: Pi, π or Π")
        link = p.get("link")
        if link is not None:
            need(link, ("record", "workspace", "obligation"))
            if link.get("record") is not None:
                need(link, ("record",))
                self.store.record(link["record"], kind="proof")
            else:
                need(link, ("workspace", "obligation"), ("workspace", "obligation"))
                if link["obligation"] not in Workspace(self._path(link["workspace"])).obligations:
                    raise StudioError(404, "NOT_FOUND", f"{link['workspace']} has no obligation {link['obligation']}")
        phys = p.get("physical")
        if phys is not None:
            need(phys, ("statement", "observed_by", "upload"), ("statement",))
            phys = {"statement": text(phys["statement"], "physical statement"), "observed_by": text(phys.get("observed_by"), "observed by", 200, empty=True),
                    "upload": phys.get("upload") and self.store.upload(phys["upload"]).name}
        if p.get("amends") is not None:
            self.store.record(p["amends"], kind="reading")
        doc = {"title": text(p["title"], "title", 200), "label": p.get("label"), "observation": text(p["observation"], "observation", 8000),
               "convention": text(p.get("convention"), "convention", 200, empty=True), "written": text(p.get("written"), "written expression", empty=True),
               "link": link, "physical": phys, "amends": p.get("amends"), "operator": text(p.get("operator"), "operator", 200, empty=True)}
        return self.reading(self.store.add_record("reading", doc)["id"])

    def reading(self, rid: str) -> dict:
        r = self.store.record(rid, kind="reading")
        return {**r, "proof_status": "NONE", "relationship": self._linked(r),
                "boundary": "A reading records what was seen and written. It has no proof status, also when a proved result is linked."}

    def readings(self) -> list[dict]:
        return [self.reading(r["id"]) for r in self.store.records("reading")]

    def _linked(self, r: dict) -> dict:
        """The linked result as it stands now, beside whether it concerns the same expression under the same convention."""
        link = r["link"]
        if link is None:
            return {"state": "NONE", "detail": "no proved relationship is linked"}
        try:
            if "record" in link:
                regs = self.proof(link["record"])["registers"]
                where = link["record"]
            else:
                ws = Workspace(self._path(link["workspace"]))
                spec, where = ws.obligations[link["obligation"]]["spec"], f"{link['workspace']}, {link['obligation']}"
                row = next(x for x in ws.reconciliation()[0]["obligations"] if x["id"] == link["obligation"])
                math = row["stable"].get("mathematical")
                ok = row["native"] == "VERIFIED" and row["test_obligation"]["status"] == "SATISFIED" and math in ("ESTABLISHED", "ESTABLISHED_UNDER_ASSUMPTIONS")
                regs = {"convention": {"id": spec.get("convention"), "axiom_set": spec.get("axiom_set")}, "expression": spec.get("written"),
                        "relationship": {"status": math if ok else "NOT_ESTABLISHED", "goal": row["stable"].get("proved") if ok else None}}
        except (WorkspaceError, StudioError, KeyError, StopIteration) as exc:
            return {"state": "LINK_UNAVAILABLE", "detail": f"the linked result cannot be relied on now: {exc}"}
        rel = {"where": where, "expression": regs["expression"], "convention": regs["convention"]["id"], "axiom_set": regs["convention"].get("axiom_set"),
               "status": regs["relationship"]["status"], "goal": regs["relationship"]["goal"]}
        if rel["goal"] is None:
            return {"state": "LINKED_NOT_ESTABLISHED", "detail": "the linked result proves nothing", **rel}
        if (rel["expression"], rel["convention"]) != (r["written"], r["convention"]):
            return {"state": "LINKED_OTHER_EXPRESSION", "detail": "the linked result is for another expression or convention than this reading", **rel}
        return {"state": "LINKED_ESTABLISHED", "detail": "the linked kernel result is for this expression and convention", **rel}

    def proof(self, rid: str) -> dict:
        """A kept kernel result, with its digest recomputed on every read."""
        from rlt_rv.compare.rltbridge import audit_digest
        r = self.store.record(rid, kind="proof")
        doc = (r["result"] or {}).get("audit")
        if doc is not None and r["result"]["digest_verified"] and (audit_digest(doc) != doc.get("result_sha256") or doc.get("status") != r["result"]["status"]):
            raise StudioError(409, "RECORD_ALTERED", f"{rid}: the kept result no longer matches its own digest")
        return {**r, "registers": registers(r["request"], r["result"])}

    # ------------------------------------------------------------------ plan, consent, execution
    def _claim(self, p: dict) -> tuple[dict, dict]:
        """An rlt-claim/1 request, built by RLT.claim or given as it is."""
        from rlt_sdk import RLT
        if "claim" in p:
            c = p["claim"]
            c = parse(text(c, "claim", 2 << 20).encode(), "claim") if isinstance(c, str) else c
            if not isinstance(c, dict):
                raise StudioError(422, "INVALID_REQUEST", "claim: an rlt-claim/1 object")
            parse(pretty(c), "claim")
            return c, {"certificate": "as given in the claim" if "certificate" in c else None}
        cert, origin = p.get("certificate"), None
        if cert is not None:
            need(cert, ("text", "upload", "record"))
            if cert.get("record") is not None:
                data = read(self.store.entry("records", cert["record"], pattern=RECORD), "certificate.rlt", MAX_CERTIFICATE)
                origin = f"{cert['record']}"
                if data is None:
                    raise StudioError(404, "NOT_FOUND", f"{cert['record']} holds no certificate")
            elif cert.get("upload") is not None:
                data, origin = read_bounded(self.store.upload(cert["upload"]), MAX_CERTIFICATE, "certificate"), "an uploaded file"
            else:
                t = cert.get("text")
                if not isinstance(t, str) or not t.strip() or len(t.encode("utf-8", "replace")) > MAX_CERTIFICATE:
                    raise StudioError(422, "INVALID_TEXT", "certificate: text of at most 1 MiB")
                data, origin = t.encode(), "the text given"
        bounds = p.get("bounds") or None
        if bounds is not None and (not isinstance(bounds, dict) or not all(type(v) is int for v in bounds.values())):
            raise StudioError(422, "INVALID_REQUEST", "bounds: whole numbers")
        asm = p.get("assumptions") or None
        if asm is not None:
            if not isinstance(asm, list) or len(asm) > 50:
                raise StudioError(422, "INVALID_REQUEST", "assumptions: a list of at most 50")
            asm = [{"name": text(need(a, ("name", "written"))["name"], "assumption name", 100), "written": text(a["written"], "assumption")} for a in asm]
        phys = strings(p.get("physical"), "physical")
        kw = {"convention": text(p.get("convention"), "convention", 64), "axiom_set": text(p.get("axiom_set"), "axiom set", 64), "mode": p.get("mode") or None,
              "assumptions": asm, "evidence": {"physical": {"applicability": "claimed", "claims": phys}} if phys else None}
        written = text(p.get("written"), "written expression")
        with tempfile.NamedTemporaryFile(dir=self.store.root / "runtime", suffix=".rlt") as f:
            if cert is not None:
                f.write(data)
                f.flush()
            base = {"written": written, "cert": sha256(data) if cert is not None else None, "bounds": bounds, **kw}
            try:
                c = RLT().claim(written, id=f"STUDIO-{digest(base)[:12]}", certificate=f.name if cert is not None else None, discover=cert is None, bounds=bounds, **kw)
            except ValueError as exc:
                raise StudioError(422, "INVALID_CLAIM", str(exc)) from None
        return c, {"certificate": origin}

    def _kernel_row(self) -> dict:
        k = self.kernel()
        return {"role": "RLT kernel", "identity": k["status"], "sha256": k.get("binary_sha256"), "source_commit": k.get("commit"), "executable": k.get("binary"),
                "detail": k.get("detail") or "; ".join(k.get("problems", []))}

    def plan(self, action: str, p: dict) -> tuple[dict, dict]:
        """(what the person is shown and consents to, what the worker would be given)."""
        chosen: dict = {}
        subjects: list = []
        notes: list[str] = []
        runs: list[dict] = []
        kernel, role, where, title = False, "developer", None, ""
        work: dict = {}
        if action == "proof":
            need(p, ("written", "convention", "axiom_set", "mode", "assumptions", "bounds", "certificate", "physical", "claim", "operator", "timeout"))
            if "claim" in p:
                need(p, ("claim", "operator", "timeout"))
            claim, info = self._claim(p)
            cert = "certificate" in claim
            st = claim.get("statement") if isinstance(claim.get("statement"), dict) else {}
            title = "Replay a certificate" if cert else "Search for a proof within bounds"
            runs = [{"id": claim.get("id"), "what": st.get("written"), "interface": "RLT.audit (rlt audit)", "detail":
                     f"certificate: {info['certificate']}" if cert else "a proof that is found is replayed by the kernel"}]
            notes = [BOUNDARIES["mathematical_proof"], BOUNDARIES["rejected_proof"] if cert else BOUNDARIES["search_exhaustion"]]
            work, kernel, where = {"claim": claim, "timeout": self._timeout(p, 300)}, True, {"request": claim}
        elif action == "engines":
            need(p, ("export", "backends", "timeout"), ("export",))
            path, src = self.export_source(p["export"], "export")
            chosen = backends.select(self.store, p.get("backends"))
            if not chosen:
                raise StudioError(422, "NO_BACKEND", "select at least one registered checker; nothing on PATH is used in its place")
            title = "Replay one Lean export on the selected checkers"
            runs = [{"id": s, "what": src["label"], "interface": "lean_backends.compare_engines", "detail": b["label"]} for s, b in chosen.items()]
            notes = ["All selected checkers read the same export: agreement says nothing about how the export was made.", BOUNDARIES["structural_correspondence"]]
            work, where = {"export": str(path), "timeout": self._timeout(p, 600)}, {"export": src}
        elif action == "lean-verify":
            need(p, ("export", "challenge", "targets", "permitted_axioms", "backends", "timeout"), ("export", "targets"))
            path, src = self.export_source(p["export"], "export")
            cpath, csrc = self.export_source(p["challenge"], "challenge") if p.get("challenge") else (None, None)
            chosen = backends.select(self.store, p.get("backends"))
            if set(chosen) != {"oxilean"}:
                raise StudioError(422, "NO_BACKEND", "select exactly OxiLean for this check")
            targets, axioms = strings(p["targets"], "targets"), strings(p.get("permitted_axioms") or list(_pins.LEAN_STANDARD_AXIOMS), "permitted axioms")
            if "sorryAx" in axioms:
                raise StudioError(422, "INVALID_REQUEST", "sorryAx cannot be a permitted axiom")
            title = "Hold a Lean proof to its statement and axiom policy"
            runs = [{"id": t, "what": src["label"], "interface": "OxiLean.verify", "detail": f"statement from {csrc['label']}" if csrc else "no statement given"} for t in targets]
            notes = [BOUNDARIES["rejected_proof"], BOUNDARIES["source_fidelity"]]
            work = {"export": str(path), "challenge": cpath and str(cpath), "targets": targets, "permitted_axioms": axioms, "timeout": self._timeout(p, 600)}
            where = {"export": src, "challenge": csrc, "permitted_axioms": axioms}
        elif action == "doctor":
            need(p, ("verify_lib",))
            title, kernel = "Diagnose the installation", True
            runs = [{"id": "doctor", "what": "rlt-sdk doctor, with its small offline proof" + (" and the theorem library" if p.get("verify_lib") else ""),
                     "interface": "rlt_sdk.doctor.run_checks", "detail": "changes nothing in the installation"}]
            work, where = {"verify_lib": p.get("verify_lib") is True}, {}
        elif action == "workspace":
            need(p, ("workspace", "only", "backends", "operator"), ("workspace",))
            ws = Workspace(self._path(p["workspace"]))
            if ws.state not in TRANSITIONS["execute"][0] or ws.frozen:
                raise WorkspaceError("INVALID_TRANSITION", f"execute is not possible in state {ws.state}")
            chosen = backends.select(self.store, p.get("backends"))
            only = strings(p.get("only"), "only", 2000)
            runs, notes, subjects, kernel = self._obligations(ws.registration, only, chosen, {i: a["status"] for i, a in ws.artifact_states().items()})
            title = f"Run {len(runs)} registered obligation{'' if len(runs) == 1 else 's'} of {ws.doc['id']}"
            work = {"path": str(ws.root), "only": only}
            where = {"workspace": p["workspace"], "registration_sha256": ws.registration_sha256, "state": ws.state, "runs_before": ws.status()["runs"]}
        elif action == "package":
            need(p, ("package", "upload", "name", "expect_manifest", "only", "backends", "artifacts", "operator"), ("name", "operator"))
            f, sha = self._package(p)
            want = optional_digest(p.get("expect_manifest"), "expect_manifest")
            self.store.entry("replays", p["name"], exists=False)
            seen = read(self.store.root, f"inspections/{sha}.json")
            if seen is None:
                raise StudioError(409, "NOT_INSPECTED", "inspect this package first; inspection executes nothing")
            info = parse(seen, "inspection", floats=True)["inspection"]
            if want is not None and want != info["freeze_manifest_sha256"]:
                raise WorkspaceError("MANIFEST_MISMATCH", f"the package holds manifest {info['freeze_manifest_sha256']}, you expect {want}")
            chosen = backends.select(self.store, p.get("backends"))
            only = strings(p.get("only"), "only", 2000)
            with zipfile.ZipFile(f) as z:  # bytes that inspection held to the manifest; replay() verifies them again before use
                reg = validate_registration(parse(z.read("workspace/specification/registration.json"), "registration"))
            scope = only or info["review_scope"]
            runs, notes, subjects, kernel = self._obligations(reg, scope, chosen,
                                                                {} if p.get("artifacts") else {i: "MISSING" for i in info["missing_artifacts"]})
            extra = None
            if p.get("artifacts") is not None:
                extra = self.store.upload(p["artifacts"])
                bounded_zip(extra)
            if want is None:
                notes.insert(0, "No manifest digest from outside the package was given: a wholly rewritten package would look consistent too.")
            role, title = "reviewer", f"Replay {info['id']} independently, as reviewer"
            work = {"package": str(f), "only": only, "expect_manifest": want, "artifacts": extra and str(extra)}
            where = {"replay": p["name"], "package_sha256": sha, "freeze_manifest_sha256": info["freeze_manifest_sha256"], "expected_manifest_sha256": want,
                     "developer_overall": info["overall"]}
        else:
            raise StudioError(404, "NOT_FOUND", "no such action")
        tools = ([self._kernel_row()] if kernel else []) + [
            {"role": b["label"], "slot": s, "identity": b["identity"], "sha256": b["sha256"], "executable": b["executable"], "detail": None} for s, b in chosen.items()]
        doc = {"format": "rlt-studio/plan/1", "action": action, "title": title, "role": role, "operator": text(p.get("operator"), "operator", 200, empty=True),
               "runs": runs, "executables": tools, "subjects": subjects, "concerns": where, "notes": notes,
               "not_used": "Checkers found on PATH or in variables take no part; only the executables listed here can run."}
        return doc, {**work, "backends": chosen, "operator": doc["operator"]}

    @staticmethod
    def _timeout(p: dict, default: int) -> int:
        t = p.get("timeout") or default
        if type(t) is not int or not 1 <= t <= 3600:
            raise StudioError(422, "INVALID_REQUEST", "timeout: 1 to 3600 seconds")
        return t

    @staticmethod
    def _obligations(reg: dict, only, chosen: dict, states: dict) -> tuple[list, list, list, bool]:
        obs = [o for o in reg["obligations"] if only is None or o["id"] in only]
        if not obs or only is not None and len(obs) != len(only):
            raise WorkspaceError("UNKNOWN_REFERENCE", "not a registered obligation, or an empty selection")
        runs, subjects, notes, kernel, arts = [], [], [], False, {a["id"]: a["sha256"] for a in reg["artifacts"]}
        for o in obs:
            k = model.kind(o)
            interface, needs, _, boundary = ops.PROCEDURES[k]
            want = ["oxilean"] if k == "RLT-OP-003-verify" else o["spec"]["engines"] if k == "RLT-OP-003-compare" else []
            absent = [w for w in want if w not in chosen]
            lost = [a for a in model.artifact_refs(o) if states.get(a, "MATCH") != "MATCH"] if o["workflow"] != "RLT-OP-005" else []
            why = ([f"not selected: {', '.join(absent)}"] if absent else []) + ([f"artifact not present: {', '.join(lost)}"] if lost else [])
            runs.append({"id": o["id"], "what": o["question"], "interface": interface, "detail": boundary, "role": o["role"], "required": o["required"],
                         "registered": o["expect"]["native"], "will_stay_unresolved": "; ".join(why) or None})
            kernel |= "RLT kernel" in needs
            if o["workflow"] == "RLT-OP-004":
                subjects.append({"obligation": o["id"], "sha256": arts[o["spec"]["experiment"]],
                                 "detail": "runs the subject's own code, in RLT-RV's sandbox; trust covers exactly this experiment file and what it pins"})
        notes.append("Running records one new run. Earlier runs stay, and registered expectations are not changed.")
        if any(r["will_stay_unresolved"] for r in runs):
            notes.append("An obligation whose checker is not selected is recorded as unavailable and stays unresolved.")
        return runs, notes, subjects, kernel

    def planned(self, action: str, p: dict) -> dict:
        doc = self.plan(action, p)[0]
        sha = digest(doc)
        with self.write:
            if len(self._shown) > 1000:
                self._shown.clear()
            self._shown.add(sha)
        return {"plan": doc, "plan_sha256": sha}

    def execute(self, action: str, p: dict, consent) -> dict:
        """Run a plan that was shown. Consent is explicit, names the plan's digest and each trusted subject, and is used once."""
        need(consent, ("plan_sha256", "run_checkers", "as_reviewer", "trusted_subjects"))
        if consent.get("run_checkers") is not True:
            raise WorkspaceError("NOT_AUTHORIZED", "execution needs explicit consent to run the listed checkers")
        doc, work = self.plan(action, p)
        if consent.get("plan_sha256") != digest(doc):
            raise StudioError(409, "PLAN_CHANGED", "what would run is no longer what was shown; read the plan again")
        if (doc["role"] == "reviewer") != (consent.get("as_reviewer") is True):
            raise WorkspaceError("NOT_AUTHORIZED", "a replay needs the reviewer's own consent; consent given as developer does not carry over"
                                 if doc["role"] == "reviewer" else "this is not a reviewer's replay")
        trusted = consent.get("trusted_subjects") or []
        if not isinstance(trusted, list) or not all(isinstance(t, str) and HEX64.fullmatch(t) for t in trusted) or \
                set(trusted) - {s["sha256"] for s in doc["subjects"]}:
            raise WorkspaceError("INVALID_CONSENT", "a trusted subject is named by the SHA-256 shown in the plan")
        bad = [x["role"] for x in doc["executables"] if x["identity"] not in ("PINNED", "ESTABLISHED")]
        if bad and action in ("proof", "engines", "lean-verify"):
            raise StudioError(409, "IDENTITY", f"identity not established: {', '.join(bad)}")
        self.store.need(64 << 20)
        with self.write:
            if digest(doc) not in self._shown:
                raise StudioError(409, "PLAN_USED", "consent is used once, for a plan that was shown; read the plan again")
            self._shown.discard(digest(doc))
        given = {"plan_sha256": digest(doc), "run_checkers": True, "as_reviewer": doc["role"] == "reviewer", "trusted_subjects": sorted(set(trusted)), "at": now()}
        kind = {"proof": "audit", "workspace": "execute", "package": "replay"}.get(action, action)
        failed, title = None, doc["title"]
        if action in ("workspace", "package"):
            work["trusted_subjects"] = given["trusted_subjects"]
        if action == "package":
            out = self.store.entry("replays", p["name"], exists=False)
            work["out"] = str(out)

            def failed():
                if out.is_dir() and not (out / "replay.json").exists():
                    self._set_aside(out)
        subject = {k: v for k, v in (doc["concerns"] or {}).items() if k in ("workspace", "replay", "export")}
        return self.jobs.submit(kind, work, title=title, subject=subject, limit=LIMIT[kind], done=lambda v: self._finish(action, doc, given, work, v), failed=failed).view()

    def _set_aside(self, out: Path) -> None:
        """An unfinished replay: kept, without a result, if it executed anything; otherwise removed."""
        if not (out / "workspace" / "evidence").is_dir():
            shutil.rmtree(out, ignore_errors=True)
            return
        n = 1 + len(list((self.store.root / "incomplete").iterdir()))
        out.rename(self.store.root / "incomplete" / f"{out.name}-{n:04d}")

    def _finish(self, action: str, plan: dict, consent: dict, work: dict, v: dict) -> dict:
        if action == "workspace":
            return {"workspace": plan["concerns"]["workspace"], "run": v["run"]}
        if action == "package":
            return {"replay": plan["concerns"]["replay"], "status": v["status"], "reviewer_overall": v["reviewer"]["overall"]}
        if action == "doctor":
            return v
        base = {"title": plan["title"], "role": "developer", "operator": plan["operator"], "consent": consent, "executables": plan["executables"]}
        if action == "proof":
            claim, files = work["claim"], {}
            if v["certificate"] is not None:
                files["certificate.rlt"] = v["certificate"].encode()
            elif isinstance(claim.get("certificate"), dict) and isinstance(claim["certificate"].get("inline"), str):
                files["certificate.rlt"] = claim["certificate"]["inline"].encode()
            files["claim.json"] = pretty(claim)
            r = self.store.add_record("proof", {**base, "title": str((claim.get("statement") or {}).get("written") or claim.get("id") or "claim")[:200],
                                                "request": claim, "result": v["result"], "environment": v["environment"],
                                                "seconds": v["seconds"], "stderr": v["stderr"]}, files)
        else:
            src = plan["concerns"]
            r = self.store.add_record("replay" if action == "engines" else "export", {**base, "title": src["export"]["label"], "concerns": src, "result": v})
        return {"record": r["id"]}

    def progress(self, job) -> dict:
        """The job's view, with how many obligations have a record so far (counted on disk)."""
        v = job.view()
        root = {"execute": job.params.get("path"), "replay": job.params.get("out") and os.path.join(job.params["out"], "workspace")}.get(job.kind)
        if v["status"] == "RUNNING" and root:
            parts = list(Path(root, "evidence").glob(".partial-*")) if Path(root, "evidence").is_dir() else []
            v["recorded"] = sum(1 for p in parts for x in p.iterdir() if (x / "execution.json").exists()) if parts else 0
        return v


def shown(rel: str, data: bytes) -> dict:
    """Evidence as text for the browser; never as markup, and bounded."""
    cut = data[:MAX_TEXT]
    try:
        body, binary = cut.decode("utf-8", "strict" if len(cut) == len(data) else "ignore"), False
        binary = "\0" in body
    except UnicodeDecodeError:
        body, binary = "", True
    return {"path": rel, "bytes": len(data), "sha256": sha256(data), "truncated": len(data) > MAX_TEXT, "binary": binary,
            "text": base64.b16encode(cut[:512]).decode() if binary else body}
