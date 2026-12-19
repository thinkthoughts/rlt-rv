"""One research workspace on disk: register -> acquire -> execute -> reconcile -> freeze -> report.

A registration/2 workspace (RLT-SDK-004C) is judged under registered comparison policies resolved in the operator's
own registries, and its reconciliation separates the current attempt of each obligation from the last definite
observation. A format-1 workspace keeps every format-1 rule (model.LEGACY_LIMITATIONS).

Files are added, never replaced. Each step appends one event to a hash chain (lifecycle/), and the state is
the last event's. `reconcile` is a pure function of the registration, the artifacts and the evidence, and is
recomputed before anything relies on it, so a stale or edited result is noticed rather than trusted.
"""

from __future__ import annotations

import datetime
import os
import platform
import re
import shutil
import tempfile
from pathlib import Path

from .. import _pins
from . import model, ops, semantic
from ._io import (HEX64, WorkspaceError, inventory, load, locked, parse, pretty, publish, read, read_bounded, regular, sha256)

REGISTRATION = "specification/registration.json"
TOP = ("specification", "inputs", "proofs", "checks", "evidence", "results", "reports", "lifecycle", "freeze")
_RUN = re.compile(r"run-\d{4}")
_EVENT = re.compile(r"(\d{4})-([a-z]+)\.json")


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rv() -> str:
    import rlt_rv
    return rlt_rv.__version__


def read_registration(source) -> tuple[dict, bytes]:
    """A validated registration and its exact bytes, from a path or a dict."""
    data = pretty(source) if isinstance(source, dict) else read_bounded(Path(source), 8 << 20, str(source))
    return model.validate_registration(parse(data, "registration")), data


def resolve_policies(reg: dict, registry: "semantic.Registry", refs=None) -> dict:
    """kind -> (Policy, registry name) for every workflow kind the registration uses; refusals are WorkspaceErrors.

    `refs` overrides the registration's references (re-evaluation); without it the registration's own are used."""
    kinds = sorted({model.kind(o) for o in reg["obligations"]})
    by: dict = {}
    for ref in (reg.get("policies", []) if refs is None else refs):
        pol, where = registry.resolve(ref)
        a = pol.doc["applies_to"]
        if a.get("document") != semantic.STABLE_DOCUMENT or a.get("kind") not in model.DEFINITE:
            raise WorkspaceError("POLICY_NOT_APPLICABLE", f"policy {pol.id}@{pol.version} applies to {a}, not to a stable reading of a workflow kind")
        if a["kind"] in by:
            raise WorkspaceError("POLICY_AMBIGUOUS", f"two policies are registered for {a['kind']}: {by[a['kind']][0].id} and {pol.id}")
        by[a["kind"]] = (pol, where)
    if refs is None:
        missing = [k for k in kinds if k not in by]
        if missing:
            raise WorkspaceError("POLICY_MISSING", f"no registered policy for {', '.join(missing)}")
        unused = sorted(set(by) - set(kinds))
        if unused:
            raise WorkspaceError("POLICY_NOT_APPLICABLE", f"a registered policy concerns a kind no obligation uses: {', '.join(unused)}")
    return by


def expectation(o: dict) -> dict:
    return {"native": o["expect"]["native"], **o["expect"].get("fields", {})}


def check_expectations(reg: dict, pols: dict) -> None:
    for o in reg["obligations"]:
        bad = semantic.validate_expectation(pols[model.kind(o)][0], expectation(o))
        if bad:
            raise WorkspaceError("INVALID_EXPECTATION", f"obligation {o['id']}.expect under {pols[model.kind(o)][0].id}: " +
                                 "; ".join(f"{f['pointer'] or '/'} {f['code']}" for f in bad[:6]))


class Workspace:
    """An existing workspace. Opening validates its identity, its registration and its event chain.

    `policy_registry` names the operator's own policy directory, beside the built-in registry; it is consulted only
    for a registration/2 workspace and must lie outside the workspace."""

    def __init__(self, path: str | os.PathLike, *, policy_registry=None):
        self.policy_registry = policy_registry
        self._policies = None
        self.root = Path(path).resolve()
        if not self.root.is_dir():
            raise WorkspaceError("NOT_A_WORKSPACE", f"{path} is not a directory")
        if regular(self.root, "workspace.json") is None:
            raise WorkspaceError("NOT_A_WORKSPACE", f"{path} holds no workspace.json")
        self.doc, self._doc_sha = load(self.root, "workspace.json")
        model.conform(self.doc, "workspace")
        data = read(self.root, REGISTRATION)
        if data is None or sha256(data) != self.doc["registration"]["sha256"]:
            raise WorkspaceError("REGISTRATION_ALTERED", f"{REGISTRATION} is missing or differs from the registered digest")
        self.registration = model.validate_registration(parse(data, REGISTRATION))
        self.registration_sha256 = sha256(data)
        if self.doc != self._identity(self.registration, data, self.doc["role"], self.doc["sdk"]):
            raise WorkspaceError("REGISTRATION_ALTERED", "workspace.json disagrees with the registration")
        self.events = self._chain()
        self.obligations = {o["id"]: o for o in self.registration["obligations"]}
        self.artifacts = {a["id"]: a for a in self.registration["artifacts"]}
        self.version = model.version(self.registration)

    def registry(self) -> "semantic.Registry":
        r = semantic.Registry(self.policy_registry)
        r.check_independent(self.root)
        return r

    def policies(self) -> dict:
        """kind -> (Policy, registry) under which this registration/2 workspace is judged (resolved once per object)."""
        if self.version == 1:
            raise WorkspaceError("NOT_APPLICABLE", "a format-1 workspace is judged by the format-1 rules; use reevaluate for a policy")
        if self._policies is None:
            pols = resolve_policies(self.registration, self.registry())
            check_expectations(self.registration, pols)
            self._policies = pols
        return self._policies

    # ------------------------------------------------------------------ identity and lifecycle
    @staticmethod
    def _identity(reg: dict, data: bytes, role: str, sdk: str) -> dict:
        from ._io import digest
        return {"format": "rlt-ws/workspace/1", "id": reg["id"], "title": reg["title"], "role": role,
                "registration": {"path": REGISTRATION, "sha256": sha256(data)}, "parent": reg["parent"], "pins": reg["pins"],
                "artifacts": [{k: a[k] for k in ("id", "role", "path", "sha256", "bytes", "required")} for a in reg["artifacts"]],
                "obligations": [{"id": o["id"], "workflow": o["workflow"], "required": o["required"], "sha256": digest(o)}
                                for o in reg["obligations"]], "sdk": sdk}

    @classmethod
    def register(cls, registration, path, *, role: str = "developer", operator: str | None = None, parent=None,
                 policy_registry=None) -> "Workspace":
        """Create a workspace from a registration. Nothing is executed and nothing is fetched.

        An amendment (registration.parent set) needs the parent workspace, whose registration digest must match."""
        reg, data = read_registration(registration)
        if reg["parent"]:
            if parent is None:
                raise WorkspaceError("PARENT_REQUIRED", "this registration amends another; give the parent workspace")
            p = cls(parent)
            if (p.doc["id"], p.registration_sha256) != (reg["parent"]["id"], reg["parent"]["registration_sha256"]):
                raise WorkspaceError("PARENT_MISMATCH", "the parent workspace is not the registration this one amends")
        elif parent is not None:
            raise WorkspaceError("PARENT_MISMATCH", "the registration names no parent")
        return cls._create(reg, data, path, role, operator, policy_registry=policy_registry)

    @classmethod
    def _create(cls, reg: dict, data: bytes, path, role: str, operator: str | None, *, policy_registry=None) -> "Workspace":
        if role not in ("developer", "reviewer"):
            raise WorkspaceError("INVALID_ROLE", "role: developer or reviewer")
        dest = Path(path)
        if model.version(reg) == 2:  # the policies resolve, independently of the new workspace, before anything is written
            registry = semantic.Registry(policy_registry)
            registry.check_independent(dest)
            check_expectations(reg, resolve_policies(reg, registry))
        if dest.is_symlink() or dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
            raise WorkspaceError("ALREADY_EXISTS", f"{path} exists and is not an empty directory")
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix=".partial-ws-", dir=dest.parent))
        try:
            publish(tmp / REGISTRATION, data)
            doc = pretty(model.conform(cls._identity(reg, data, role, _pins.SDK_VERSION), "workspace"))
            publish(tmp / "workspace.json", doc)
            procs = []
            for o in reg["obligations"]:
                interface, needs, consent, boundary = ops.PROCEDURES[model.kind(o)]
                procs.append({"obligation": o["id"], "workflow": o["workflow"], "interface": interface, "requires": needs,
                              "consent": ["execution"] + consent, "boundary": boundary})
            p = pretty(model.conform({"format": "rlt-ws/procedures/1", "sdk": _pins.SDK_VERSION, "rlt_rv": _rv(), "procedures": procs}, "procedures"))
            publish(tmp / "checks" / "procedures.json", p)
            cls._write_event(tmp, [], "register", role, operator, {"workspace.json": sha256(doc), REGISTRATION: sha256(data),
                                                                    "checks/procedures.json": sha256(p)})
            os.chmod(tmp, 0o755)
            os.rename(tmp, dest)  # replaces an empty directory only
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        return cls(dest, policy_registry=policy_registry)

    @staticmethod
    def _write_event(root: Path, events: list, name: str, role: str, operator: str | None, binds: dict) -> dict:
        state = events[-1]["to"] if events else None
        froms, to = model.TRANSITIONS[name]
        if state not in froms:
            raise WorkspaceError("INVALID_TRANSITION", f"{name} is not possible in state {state} (only from "
                                 f"{', '.join(map(str, froms))})")
        doc = {"format": "rlt-ws/event/1", "seq": len(events) + 1, "event": name, "from": state, "to": to, "at": _now(),
               "role": role, "operator": operator, "binds": dict(sorted(binds.items())),
               "previous": events[-1]["_sha256"] if events else None}
        sha = publish(root / "lifecycle" / f"{doc['seq']:04d}-{name}.json", pretty(model.conform(doc, "event")))
        events.append({**doc, "_sha256": sha})
        return doc

    def _event(self, name: str, operator: str | None, binds: dict) -> None:
        self._write_event(self.root, self.events, name, self.doc["role"], operator, binds)

    def _chain(self) -> list[dict]:
        d = self.root / "lifecycle"
        names = sorted(p.name for p in d.iterdir() if not p.name.startswith(".partial-")) if d.is_dir() and not d.is_symlink() else []
        events: list[dict] = []
        for i, n in enumerate(names, 1):
            m = _EVENT.fullmatch(n)
            e, sha = load(self.root, f"lifecycle/{n}") if m else ({}, "")
            if m:
                model.conform(e, "event")
            prev = events[-1] if events else None
            ok = m and int(m[1]) == i == e["seq"] and m[2] == e["event"] and e["previous"] == (prev and prev["_sha256"]) \
                and e["from"] == (prev and prev["to"]) and e["from"] in model.TRANSITIONS[e["event"]][0] \
                and e["to"] == model.TRANSITIONS[e["event"]][1] and e["role"] == self.doc["role"]
            if not ok:
                raise WorkspaceError("CHAIN_BROKEN", f"lifecycle/{n}: not the next event of this workspace")
            events.append({**e, "_sha256": sha})
        if not events or events[0]["binds"].get("workspace.json") != self._doc_sha \
                or events[0]["binds"].get(REGISTRATION) != self.registration_sha256:
            raise WorkspaceError("CHAIN_BROKEN", "the first event does not register this workspace")
        return events

    @property
    def state(self) -> str:
        return self.events[-1]["to"]

    @property
    def frozen(self) -> bool:
        return (self.root / "freeze").exists() or self.state in ("FROZEN", "REPORTED")

    def _mutable(self) -> None:
        self.events = self._chain()  # another process may have moved on since this object was opened
        if self.frozen:
            raise WorkspaceError("FROZEN", "this workspace is frozen; register an amendment or replay it elsewhere")

    # ------------------------------------------------------------------ artifacts
    def artifact_states(self) -> dict[str, dict]:
        """Every registered artifact as found now: MATCH, MISMATCH or MISSING."""
        out = {}
        for i, a in self.artifacts.items():
            try:
                data = read(self.root, a["path"], a["bytes"])
                seen = None if data is None else sha256(data)
                status = "MISSING" if seen is None else "MATCH" if seen == a["sha256"] else "MISMATCH"
            except WorkspaceError as exc:
                if exc.code != "TOO_LARGE":
                    raise
                seen, status = None, "MISMATCH"  # longer than registered; not read further
            out[i] = {"path": a["path"], "role": a["role"], "registered_sha256": a["sha256"], "observed_sha256": seen, "status": status}
        return out

    def acquire(self, source=None, *, files: dict | None = None, operator: str | None = None) -> dict:
        """Copy registered artifacts in from a local directory or archive, and/or from {artifact id: file}.

        A file is accepted only when its size and SHA-256 are the registered ones. Nothing is downloaded: a
        locator is information for people. Returns {"acquired": [...], "missing": [...]}."""
        limit = self.registration["budget"]["max_artifact_bytes"]
        with locked(self.root), tempfile.TemporaryDirectory(prefix="rlt-ws-acquire-") as td:
            self._mutable()
            unknown = set(files or {}) - set(self.artifacts)
            if unknown:
                raise WorkspaceError("UNKNOWN_REFERENCE", f"not a registered artifact: {', '.join(sorted(unknown))}")
            base = None
            if source is not None:
                base = Path(source)
                if not base.is_dir():
                    base = extract(base, Path(td) / "archive", limit)
                base = base.resolve()
            wanted: dict[str, bytes] = {}
            for i, a in self.artifacts.items():
                if read(self.root, a["path"], limit) is not None:
                    if i in (files or {}):
                        raise WorkspaceError("ALREADY_EXISTS", f"artifact {i} is already present")
                    continue
                if i in (files or {}):
                    data = read_bounded(Path(files[i]), limit, f"artifact {i}")
                else:
                    data = read(base, a["path"], limit) if base is not None else None
                if data is None:
                    continue
                if len(data) != a["bytes"] or sha256(data) != a["sha256"]:
                    raise WorkspaceError("DIGEST_MISMATCH", f"artifact {i}: the file given has SHA-256 {sha256(data)} and "
                                         f"{len(data)} bytes; registered {a['sha256']}, {a['bytes']} bytes. Nothing was acquired")
                wanted[i] = data
            binds = {self.artifacts[i]["path"]: publish(self.root / self.artifacts[i]["path"], data) for i, data in wanted.items()}
            self._event("acquire", operator, binds)
        states = self.artifact_states()
        return {"acquired": sorted(wanted), "missing": sorted(i for i, s in states.items() if s["status"] == "MISSING")}

    # ------------------------------------------------------------------ execution
    def _interrupted(self) -> None:
        """A run that never finished, or was never recorded, keeps its output under another name and carries no result."""
        d = self.root / "evidence"
        bound = {k.split("/")[1] for e in self.events if e["event"] == "execute" for k in e["binds"]}
        if d.is_dir():
            for p in sorted(p for p in d.iterdir() if p.name.startswith(".partial-") or _RUN.fullmatch(p.name) and p.name not in bound):
                n = 1 + sum(1 for q in d.iterdir() if q.name.startswith("interrupted-"))
                p.rename(d / f"interrupted-{n:04d}")

    def execute(self, *, allow_exec: bool = False, trust_subjects=(), only=None, operator: str | None = None,
                rlt_root=None, rlt_bin=None) -> str:
        """Run registered obligations and record one new evidence run; returns its name.

        `allow_exec=True` authorizes running the pinned checkers now; registering or importing never does.
        `trust_subjects` names, by SHA-256 of its experiment file, each RLT-OP-004 subject whose code may run
        (in RLT-RV's sandbox). An obligation whose input or tool is missing is recorded as such."""
        if allow_exec is not True:
            raise WorkspaceError("NOT_AUTHORIZED", "execution needs explicit consent: allow_exec=True (--allow-exec)")
        trusted = tuple(trust_subjects)
        if not all(isinstance(t, str) and HEX64.fullmatch(t) for t in trusted):
            raise WorkspaceError("INVALID_CONSENT", "a trusted subject is named by the 64-hex SHA-256 of its experiment file")
        chosen = list(self.obligations) if only is None else [i for i in self.obligations if i in set(only)]
        if only is not None and set(only) - set(self.obligations) or not chosen:
            raise WorkspaceError("UNKNOWN_REFERENCE", "only: not a registered obligation, or an empty selection")
        from rlt_rv.outcomes import load_spec
        pins, spec = self.registration["pins"], load_spec().identity()
        if pins["rlt_commit"] != _pins.RLT_COMMIT or pins["outcome_spec"] != {k: spec[k] for k in ("version", "sha256")}:
            raise WorkspaceError("PIN_MISMATCH", f"registered for RLT {pins['rlt_commit']} and outcome specification "
                                 f"{pins['outcome_spec']['version']}; this SDK drives {_pins.RLT_COMMIT} and {spec['version']}")
        with locked(self.root):
            self._mutable()
            if self.state not in model.TRANSITIONS["execute"][0]:
                raise WorkspaceError("INVALID_TRANSITION", f"execute is not possible in state {self.state}; acquire first")
            self._interrupted()
            ev = self.root / "evidence"
            ev.mkdir(exist_ok=True)
            name = f"run-{1 + sum(1 for p in ev.iterdir() if _RUN.fullmatch(p.name)):04d}"
            tmp = Path(tempfile.mkdtemp(prefix=".partial-", dir=ev))
            os.chmod(tmp, 0o755)
            if self.version == 2:  # before anything runs: an interruption then names the attempt it cut short
                publish(tmp / "attempt.json", pretty(model.conform({"format": "rlt-ws/attempt/1", "run": name, "selected": chosen,
                                                                    "started": _now()}, "attempt-1")))
            tools = ops.Tools(self.registration["budget"]["obligation_timeout_seconds"], rlt_root=rlt_root, rlt_bin=rlt_bin)
            started, records, states = _now(), {}, self.artifact_states()
            for i in chosen:
                records[i] = self._attempt(self.obligations[i], name, tmp, tools, trusted, states)
            run = {"format": "rlt-ws/run/1", "run": name, "role": self.doc["role"], "operator": operator,
                   "registration_sha256": self.registration_sha256,
                   "consent": {"allow_exec": True, "trusted_subjects": sorted(set(trusted))}, "selected": chosen, "executions": records,
                   "sdk": _pins.SDK_VERSION, "rlt_rv": _rv(), "tools": tools.found,
                   "host": {"platform": platform.platform(), "python": platform.python_version(), "started": started, "finished": _now()}}
            sha = publish(tmp / "run.json", pretty(model.conform(run, "run")))
            if self.version == 2:
                os.unlink(tmp / "attempt.json")  # run.json now names the attempt
            os.rename(tmp, ev / name)
            self._event("execute", operator, {f"evidence/{name}/run.json": sha})
        return name

    def _certificate(self, source: str, run: Path) -> bytes | None:
        """The certificate of an earlier obligation: from this run, else from the latest run that has one."""
        for d in [run, *sorted((p for p in run.parent.iterdir() if _RUN.fullmatch(p.name)), reverse=True)]:
            data = read(d, f"{source}/certificate.rlt", 1 << 20) if (d / source).is_dir() else None
            if data is not None:
                return data
        return None

    def _attempt(self, ob: dict, run: str, tmp: Path, tools: ops.Tools, trusted, states: dict) -> str:
        refs = model.artifact_refs(ob)
        inputs = [{"ref": f"artifact:{i}", "sha256": states[i]["observed_sha256"], "status": states[i]["status"]} for i in refs]
        out = tmp / ob["id"]
        with tempfile.TemporaryDirectory(prefix="rlt-ws-stage-") as td:
            at, cert = {}, None
            for i in refs:
                if states[i]["status"] == "MATCH":  # tools see a private copy of exactly the registered bytes
                    data = read(self.root, states[i]["path"], self.artifacts[i]["bytes"])
                    if data is None or sha256(data) != states[i]["registered_sha256"]:
                        raise WorkspaceError("DIGEST_MISMATCH", f"artifact {i} changed while it was being read")
                    at[i] = Path(td) / states[i]["path"]
                    at[i].parent.mkdir(parents=True, exist_ok=True)
                    at[i].write_bytes(data)
            c = ob["spec"].get("certificate")
            if c and "artifact" in c:
                cert = at.get(c["artifact"])
            elif c:
                data = self._certificate(c["obligation"], tmp)
                inputs.append({"ref": f"obligation:{c['obligation']}", "sha256": data and sha256(data), "status": "MATCH" if data else "MISSING"})
                if data:
                    cert = Path(td) / "certificate.rlt"
                    cert.write_bytes(data)
            bad = [f"{x['ref']} {x['status']}" for x in inputs if x["status"] != "MATCH"]
            if bad and ob["workflow"] != "RLT-OP-005":
                a = ops.Attempt(ops.NOT_RUN, "not attempted: " + ", ".join(bad))
            else:
                a = ops.execute(ob, tools, at, states, trusted, cert)
        if a.native is not None:
            a.files["native.json"] = pretty(a.native)
        files = [{"path": n, "sha256": publish(out / n, data), "bytes": len(data)} for n, data in sorted(a.files.items())]
        reading = ops.interpret(ob, a.native, _refs(inputs), a.status)
        rec = {"format": "rlt-ws/execution/1", "obligation": ob["id"], "workflow": ob["workflow"], "run": run, "role": self.doc["role"],
               "bindings": {"registration_sha256": self.registration_sha256, "obligation_sha256": self._obligation_sha(ob["id"]), "inputs": inputs},
               "execution": {"status": a.status, "detail": a.detail, "exit": a.exit}, "native": reading.native,
               "stable_sha256": ops.stable_digest(reading), "files": files, "host": a.host}
        return publish(out / "execution.json", pretty(model.conform(rec, "execution")))

    def _obligation_sha(self, i: str) -> str:
        return next(o["sha256"] for o in self.doc["obligations"] if o["id"] == i)

    # ------------------------------------------------------------------ evidence, read back
    def _evidence(self) -> tuple[dict, dict, list]:
        """(run -> run.json digest, obligation -> attempts, interrupted). Altered evidence is an error here."""
        runs, attempts, d = {}, {i: [] for i in self.obligations}, self.root / "evidence"
        bound = {k: v for e in self.events if e["event"] == "execute" for k, v in e["binds"].items()}
        names = sorted(p.name for p in d.iterdir()) if d.is_dir() else []
        interrupted = [n for n in names if n.startswith("interrupted-")]
        found = [n for n in names if _RUN.fullmatch(n)]
        if sorted(bound) != [f"evidence/{n}/run.json" for n in found] or set(names) - set(found) - set(interrupted) - \
                {n for n in names if n.startswith(".partial-")}:
            raise WorkspaceError("EVIDENCE_ALTERED", "the evidence directory does not hold exactly the recorded runs")
        for n in found:
            run, sha = load(self.root, f"evidence/{n}/run.json")
            if sha != bound[f"evidence/{n}/run.json"]:
                raise WorkspaceError("EVIDENCE_ALTERED", f"evidence/{n}/run.json is not the recorded run")
            model.conform(run, "run")
            if run["run"] != n or run["role"] != self.doc["role"] \
                    or run["registration_sha256"] != self.registration_sha256 or set(run["executions"]) - set(self.obligations):
                raise WorkspaceError("EVIDENCE_ALTERED", f"{n}: not the run that was recorded")
            runs[n] = sha
            expected = {"run.json"}
            for i, want in run["executions"].items():
                base = f"evidence/{n}/{i}"
                x, got = load(self.root, f"{base}/execution.json")
                if got != want:
                    raise WorkspaceError("EVIDENCE_ALTERED", f"{base}/execution.json is not the recorded execution")
                model.conform(x, "execution")
                if (x["obligation"], x["run"], x["role"]) != (i, n, run["role"]):
                    raise WorkspaceError("EVIDENCE_ALTERED", f"{base}/execution.json is not the recorded execution")
                expected |= {f"{i}/execution.json"} | {f"{i}/{f['path']}" for f in x["files"]}
                for f in x["files"]:
                    data = read(self.root, f"{base}/{f['path']}", f["bytes"])
                    if data is None or sha256(data) != f["sha256"]:
                        raise WorkspaceError("EVIDENCE_ALTERED", f"{base}/{f['path']} is missing or altered")
                attempts[i].append(x)
            if set(inventory(d / n)) != expected:
                raise WorkspaceError("EVIDENCE_ALTERED", f"{n}: holds files that were not recorded")
        return runs, attempts, interrupted

    def _read_attempt(self, ob: dict, x: dict) -> ops.Reading:
        native = None
        if any(f["path"] == "native.json" for f in x["files"]):
            native = load(self.root, f"evidence/{x['run']}/{x['obligation']}/native.json", floats=True)[0]
        r = ops.interpret(ob, native, _refs(x["bindings"]["inputs"]), x["execution"]["status"])
        if r.native != x["native"] or ops.stable_digest(r) != x["stable_sha256"]:
            r.problem = r.problem or "the execution record disagrees with its native document"
        return r

    # ------------------------------------------------------------------ reconciliation
    def compute(self) -> dict:
        """The reconciliation of what is on disk now. Pure: the same content gives the same document."""
        if self.version == 2:
            return self._compute_2(self.policies())
        return self._compute_1()

    def _compute_1(self) -> dict:
        """Format 1, unchanged (model.LEGACY_LIMITATIONS)."""
        from rlt_rv.outcomes import load_spec
        runs, attempts, interrupted = self._evidence()
        states = self.artifact_states()
        rows = {}
        for i, o in self.obligations.items():
            rows[i] = self._reconcile_one(o, attempts[i], states, rows)
        rows = list(rows.values())
        need = [r for r in rows if r["required"]]
        by = {s: [r["id"] for r in need if r["test_obligation"]["status"] == s] for s in ("SATISFIED", "CONTRADICTED", "UNRESOLVED")}
        status = ("OBLIGATIONS_CONTRADICTED" if by["CONTRADICTED"] else "OBLIGATIONS_UNRESOLVED" if by["UNRESOLVED"] else "OBLIGATIONS_SATISFIED")
        doc = {"format": "rlt-ws/reconciliation/1", "id": self.doc["id"], "registration_sha256": self.registration_sha256,
               "role": self.doc["role"], "runs": runs, "outcome_spec": load_spec().identity(),
               "artifacts": [{"id": a["id"], "path": a["path"], "sha256": a["sha256"], "required": a["required"],
                              "status": states[a["id"]]["status"], "locator": a.get("locator")} for a in self.artifacts.values()],
               "obligations": rows, "evidence": self._classes(rows), "interrupted_runs": interrupted,
               "overall": {"status": status, "exit": {"OBLIGATIONS_SATISFIED": 0, "OBLIGATIONS_CONTRADICTED": 1, "OBLIGATIONS_UNRESOLVED": 3}[status],
                           "required": len(need), "satisfied": len(by["SATISFIED"]), "contradicted": by["CONTRADICTED"], "unresolved": by["UNRESOLVED"],
                           "optional_not_satisfied": [r["id"] for r in rows if not r["required"] and r["test_obligation"]["status"] != "SATISFIED"],
                           "meaning": model.MEANING},
               "boundaries": model.BOUNDARIES}
        return model.conform(doc, "reconciliation")

    def _reconcile_one(self, o: dict, attempts: list, states: dict, earlier: dict) -> dict:
        k, e = model.kind(o), o["expect"]
        readings = [(x, self._read_attempt(o, x)) for x in attempts]
        definite = [(x, r) for x, r in readings if x["execution"]["status"] == ops.COMPLETED and r.native in model.DEFINITE[k]]
        x, r = definite[-1] if definite else readings[-1] if readings else (None, ops.interpret(o, None, {}))
        why: list[str] = []
        if x is None:
            why.append("not attempted")
        elif not definite:
            why.append(f"execution {x['execution']['status']}" + (f": {x['execution']['detail']}" if x["execution"]["detail"] else
                                                                  f": native status {r.native} is not a definite outcome"))
        else:
            if r.problem:
                why.append(r.problem)
            if len({y["stable_sha256"] for y, _ in definite}) > 1:
                why.append("completed attempts disagree: " + ", ".join(y["run"] for y, _ in definite))
            b = x["bindings"]
            if b["registration_sha256"] != self.registration_sha256 or b["obligation_sha256"] != self._obligation_sha(o["id"]):
                why.append("stale: recorded for another registration")
            for inp in b["inputs"]:
                sort, name = inp["ref"].split(":", 1)
                now = states[name]["observed_sha256"] if sort == "artifact" else earlier[name]["stable"].get("certificate_sha256")
                if now != inp["sha256"]:
                    why.append(f"stale: {inp['ref']} is no longer what this attempt used")
        status = "UNRESOLVED"
        if not why:
            seen = {"native": r.native, **r.stable}
            want = {"native": e["native"], **e.get("fields", {})}
            why = [f"{f}: registered {v!r}, observed {seen.get(f)!r}" for f, v in want.items()
                   if f not in seen or seen[f] != v or type(seen[f]) is not type(v)]
            status = "CONTRADICTED" if why else "SATISFIED"
        dims = r.dimensions
        refs = x["bindings"]["inputs"] if x else [{"status": states[i]["status"]} for i in model.artifact_refs(o)]
        if refs and o["workflow"] != "RLT-OP-005":
            worst = {y["status"] for y in refs}
            dims["artifact_identity"] = next(s for s in ("MISMATCH", "MISSING", "MATCH") if s in worst)
        return {"id": o["id"], "workflow": o["workflow"], "role": o["role"], "required": o["required"], "question": o["question"],
                "registered": {"native": e["native"], "fields": e.get("fields", {})}, "native": r.native, "normalized": r.normalized,
                "execution": x["execution"] if x else {"status": ops.NOT_RUN, "detail": "not attempted", "exit": None},
                "dimensions": dims, "stable": r.stable, "open": r.open, "measurements": r.measurements,
                "test_obligation": {"status": status, "reasons": why}, "run": x and x["run"], "executed_by": x and x["role"],
                "attempts": [{"run": y["run"], "execution": y["execution"]["status"], "native": y["native"],
                              "stable_sha256": y["stable_sha256"]} for y in attempts]}

    # ------------------------------------------------------------------ reconciliation/2: policies and the current attempt
    def _markers(self, interrupted: list) -> list[dict]:
        """Each interrupted run: the run it would have been and what it selected (rlt-ws/attempt/1 or an unrecorded run.json).

        A directory with neither never started an attempt: it is listed and affects no obligation."""
        out = []
        for n in interrupted:
            mark = None
            for f, schema in (("attempt.json", "attempt-1"), ("run.json", "run")):
                if read(self.root, f"evidence/{n}/{f}") is None:
                    continue
                d, _ = load(self.root, f"evidence/{n}/{f}")
                model.conform(d, schema)
                if schema == "run" and d["registration_sha256"] != self.registration_sha256 or not _RUN.fullmatch(d["run"]) \
                        or set(d["selected"]) - set(self.obligations):
                    raise WorkspaceError("EVIDENCE_ALTERED", f"evidence/{n}/{f} does not describe an attempt of this workspace")
                mark = {"name": n, "would_be_run": d["run"], "selected": list(d["selected"])}
                break
            out.append(mark or {"name": n, "would_be_run": None, "selected": None})
        return out

    def _compute_2(self, pols: dict, *, invalid: dict | None = None, check: bool = True) -> dict:
        """reconciliation/2 under `pols` (kind -> (Policy, registry)); `invalid` (re-evaluation) maps obligations whose
        expectation the policy refuses to its findings, or kinds without a policy to None."""
        from rlt_rv.outcomes import load_spec
        runs, attempts, interrupted = self._evidence()
        marks = self._markers(interrupted)
        states = self.artifact_states()
        rows: dict = {}
        for i, o in self.obligations.items():
            mine = [m for m in marks if m["would_be_run"] and i in m["selected"]]
            rows[i] = self._reconcile_two(o, attempts[i], mine, states, rows, pols.get(model.kind(o)), (invalid or {}).get(i, False))
        rows = list(rows.values())
        need = [r for r in rows if r["required"]]
        by = {s: [r["id"] for r in need if r["test_obligation"]["status"] in ((s, "NOT_EVALUATED") if s == "UNRESOLVED" else (s,))]
              for s in ("SATISFIED", "CONTRADICTED", "UNRESOLVED")}
        status = ("OBLIGATIONS_CONTRADICTED" if by["CONTRADICTED"] else "OBLIGATIONS_UNRESOLVED" if by["UNRESOLVED"] else "OBLIGATIONS_SATISFIED")
        cls = {r["id"]: r["test_obligation"]["class"] for r in need}

        def having(*c):
            return [i for i, k in cls.items() if k in c]
        coverage = {"required": len(need), "current_definite": having("CURRENT_DEFINITE_EQUIVALENT", "CURRENT_DEFINITE_DIFFERENT"),
                    "current_unsuccessful": having("CURRENT_ATTEMPT_UNSUCCESSFUL"), "not_attempted": having("NOT_ATTEMPTED"),
                    "attempts_disagree": having("ATTEMPTS_DISAGREE"), "stale": having("STALE"), "not_comparable": having("NOT_COMPARABLE"),
                    "observation_invalid": having("OBSERVATION_INVALID"), "observation_incomplete": having("OBSERVATION_INCOMPLETE"),
                    "retained_definite_not_current": [r["id"] for r in need if r["last_definite"] and r["current_attempt"]
                                                      and r["last_definite"]["run"] != r["current_attempt"]["run"]]}
        doc = {"format": "rlt-ws/reconciliation/2", "id": self.doc["id"], "registration_sha256": self.registration_sha256,
               "role": self.doc["role"], "runs": runs, "outcome_spec": load_spec().identity(),
               "policies": [{**p.identity, "kind": k} for k, (p, _) in sorted(pols.items())],
               "canonicalization": {"id": "rlt-sdk/json-canonical", "version": "1"},
               "artifacts": [{"id": a["id"], "path": a["path"], "sha256": a["sha256"], "required": a["required"],
                              "status": states[a["id"]]["status"], "locator": a.get("locator")} for a in self.artifacts.values()],
               "obligations": rows, "evidence": self._classes(rows), "interrupted_runs": interrupted, "interrupted": marks,
               "overall": {"status": status, "exit": {"OBLIGATIONS_SATISFIED": 0, "OBLIGATIONS_CONTRADICTED": 1, "OBLIGATIONS_UNRESOLVED": 3}[status],
                           "required": len(need), "satisfied": len(by["SATISFIED"]), "contradicted": by["CONTRADICTED"], "unresolved": by["UNRESOLVED"],
                           "optional_not_satisfied": [r["id"] for r in rows if not r["required"] and r["test_obligation"]["status"] != "SATISFIED"],
                           "meaning": model.MEANING, "coverage": coverage},
               "boundaries": model.BOUNDARIES}
        return model.conform(doc, "reconciliation-2") if check else doc

    @staticmethod
    def _projection(r: ops.Reading) -> dict:
        return {"native": r.native, **r.stable}

    def _observation(self, x: dict, r: ops.Reading, label: str) -> dict:
        native = next((f["sha256"] for f in x["files"] if f["path"] == "native.json"), None)
        return semantic.derived(self._projection(r), label, {"run": x["run"], "native_json_sha256": native, "stable_sha256": x["stable_sha256"]},
                                "FAILED" if r.problem else "MATCH", r.problem)

    def _reconcile_two(self, o: dict, attempts: list, marks: list, states: dict, earlier: dict, pol, invalid) -> dict:
        k, e = model.kind(o), o["expect"]
        policy = pol[0] if pol else None
        readings = [(x, self._read_attempt(o, x)) for x in attempts]

        def num(run: str) -> int:
            return int(run[4:])
        timeline = sorted([((num(x["run"]), 1, 0), "run", x, r) for x, r in readings] +
                          [((num(m["would_be_run"]), 0, int(m["name"].rsplit("-", 1)[1])), "interrupted", m, None) for m in marks],
                          key=lambda t: t[0])
        definite = [(x, r) for x, r in readings if x["execution"]["status"] == ops.COMPLETED and r.native in model.DEFINITE[k]]
        current = timeline[-1] if timeline else None
        cur_def = bool(current) and current[1] == "run" and any(current[2] is x for x, _ in definite)
        why: list[str] = []
        comparison = None
        reg_input = semantic.derived(expectation(o), "registered expectation",
                                     {"registration_sha256": self.registration_sha256, "obligation_sha256": self._obligation_sha(o["id"])})

        def expect_cmp(x, r):
            return semantic.compare(policy, reg_input, self._observation(x, r, f"observation {x['run']}"), mode="expectation")

        last = None
        if definite and policy is not None and invalid is False:
            ld = definite[-1]
            last = {"run": ld[0]["run"], "native": ld[1].native, "stable_sha256": ld[0]["stable_sha256"], "comparison_verdict": expect_cmp(*ld)["verdict"]}
        elif definite:
            ld = definite[-1]
            last = {"run": ld[0]["run"], "native": ld[1].native, "stable_sha256": ld[0]["stable_sha256"], "comparison_verdict": None}
        if invalid is not False:  # re-evaluation only: this policy cannot judge this obligation
            status, cls = "NOT_EVALUATED", "NO_POLICY" if invalid is None else "INVALID_EXPECTATION"
            why.append("no policy for this workflow kind" if invalid is None else
                       "the registered expectation does not conform to the policy: " + "; ".join(f"{f['pointer'] or '/'} {f['code']}" for f in invalid[:6]))
        elif current is None:
            ran = [x for x in self.events if x["event"] == "execute"]
            status, cls = "UNRESOLVED", "NOT_ATTEMPTED"
            why.append(f"not attempted: never selected in any run ({len(ran)} recorded)" if ran else "not attempted: no run recorded")
        elif current[1] == "interrupted":
            m = current[2]
            status, cls = "UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL"
            why.append(f"current attempt {m['name']} (would have been {m['would_be_run']}) was interrupted and recorded nothing")
        elif not cur_def:
            x, r = current[2], current[3]
            status, cls = "UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL"
            why.append(f"current attempt {x['run']}: execution {x['execution']['status']}" + (f": {x['execution']['detail']}" if x["execution"]["detail"] else
                                                                                             f": native status {r.native} is not a definite outcome"))
        else:
            x, r = current[2], current[3]
            status, cls = "UNRESOLVED", None
            if r.problem:
                cls = "NOT_COMPARABLE"
                why.append(r.problem)
            if cls is None:
                for y, ry in definite[:-1]:
                    c = semantic.compare(policy, self._observation(y, ry, f"observation {y['run']}"), self._observation(x, r, f"observation {x['run']}"))
                    if c["verdict"] != "EQUIVALENT":
                        cls = "ATTEMPTS_DISAGREE"
                        why.append(f"definite attempts disagree under {policy.id}@{policy.version}: {y['run']} and {x['run']} are {c['verdict']}")
            if cls is None:
                b = x["bindings"]
                if b["registration_sha256"] != self.registration_sha256 or b["obligation_sha256"] != self._obligation_sha(o["id"]):
                    why.append("stale: recorded for another registration")
                for inp in b["inputs"]:
                    sort, name = inp["ref"].split(":", 1)
                    now = states[name]["observed_sha256"] if sort == "artifact" else earlier[name]["stable"].get("certificate_sha256")
                    if now != inp["sha256"]:
                        why.append(f"stale: {inp['ref']} is no longer what this attempt used")
                cls = "STALE" if why else None
            if cls is None:
                comparison = expect_cmp(x, r)
                v = comparison["verdict"]
                cls, status = {"EQUIVALENT": ("CURRENT_DEFINITE_EQUIVALENT", "SATISFIED"), "DIFFERENT": ("CURRENT_DEFINITE_DIFFERENT", "CONTRADICTED"),
                               "INVALID": ("OBSERVATION_INVALID", "UNRESOLVED")}.get(v, ("OBSERVATION_INCOMPLETE", "UNRESOLVED"))
                if v != "EQUIVALENT":
                    why.append(f"under {policy.id}@{policy.version}: {v}: {comparison['reason']}")
        if last and not cur_def and current is not None:
            why.append(f"last definite observation {last['run']} ({last['native']}) is retained" +
                       (f"; under the policy it was {last['comparison_verdict']}" if last["comparison_verdict"] else "") + "; it does not decide the present result")
        # the reading shown: the current attempt's if definite, else the last definite one, else the current one
        if cur_def:
            sx, sr = current[2], current[3]
        elif definite:
            sx, sr = definite[-1]
        elif current is not None and current[1] == "run":
            sx, sr = current[2], current[3]
        else:
            sx, sr = None, ops.interpret(o, None, {})
        dims = sr.dimensions
        refs = sx["bindings"]["inputs"] if sx else [{"status": states[i]["status"]} for i in model.artifact_refs(o)]
        if refs and o["workflow"] != "RLT-OP-005":
            worst = {y["status"] for y in refs}
            dims["artifact_identity"] = next(s for s in ("MISMATCH", "MISSING", "MATCH") if s in worst)
        if current is None:
            execution = {"status": ops.NOT_RUN, "detail": "not attempted", "exit": None}
            cur = None
        elif current[1] == "interrupted":
            m = current[2]
            execution = {"status": "INTERRUPTED", "detail": f"{m['name']}: interrupted before it was recorded", "exit": None}
            cur = {"run": m["name"], "execution": "INTERRUPTED", "detail": execution["detail"], "native": None, "interrupted": True}
        else:
            x = current[2]
            execution = x["execution"]
            cur = {"run": x["run"], "execution": x["execution"]["status"], "detail": x["execution"]["detail"], "native": x["native"], "interrupted": False}
        hist = [{"run": t[2]["run"], "execution": t[2]["execution"]["status"], "native": t[2]["native"], "stable_sha256": t[2]["stable_sha256"], "interrupted": False}
                if t[1] == "run" else {"run": t[2]["name"], "execution": "INTERRUPTED", "native": None, "stable_sha256": None, "interrupted": True}
                for t in timeline]
        return {"id": o["id"], "workflow": o["workflow"], "role": o["role"], "required": o["required"], "question": o["question"],
                "registered": {"native": e["native"], "fields": e.get("fields", {})}, "native": sr.native, "normalized": sr.normalized,
                "execution": execution, "dimensions": dims, "stable": sr.stable, "open": sr.open, "measurements": sr.measurements,
                "test_obligation": {"status": status, "class": cls, "reasons": why}, "run": sx and sx["run"], "executed_by": sx and sx["role"],
                "attempts": hist, "policy": policy.identity if policy else {"id": "none", "version": "0.0.0", "sha256": "0" * 64},
                "comparison": comparison, "current_attempt": cur, "last_definite": last}

    def _classes(self, rows: list) -> dict:
        """Evidence by kind. Only satisfied claims are listed as evidence; a control supports the procedure, not a statement."""
        out: dict = {"mathematical": [], "lean_export_replay": [], "structural_correspondence": [], "computational": [], "physical": []}
        for r in rows:
            if r["role"] != "claim" or r["test_obligation"]["status"] != "SATISFIED":
                continue
            s, spec, k = r["stable"], self.obligations[r["id"]]["spec"], model.kind(self.obligations[r["id"]])
            if k in ("RLT-OP-001", "RLT-OP-002"):
                out["mathematical"].append({"obligation": r["id"], "written": spec["written"], "checked_goal": s["checked_goal"],
                                            "axiom_set": s["axiom_set"], "convention": spec["convention"], "assumptions": spec.get("assumptions", []),
                                            "status": s["mathematical"], "basis": "certificate replayed by the pinned RLT kernel",
                                            "source": spec.get("source"), "source_fidelity": "NOT_ESTABLISHED"})
            elif k in ("RLT-OP-003-verify", "RLT-OP-003-compare"):
                out["lean_export_replay"].append({"obligation": r["id"], "targets": spec["targets"], "native": r["native"],
                                                  "engines": spec.get("engines", ["oxilean"]), "basis": "replay of one serialized export"})
            elif k == "RLT-OP-003-correspond":
                out["structural_correspondence"].append({"obligation": r["id"], "status": r["native"], "profile": s["profile"]})
            else:
                out["computational"].append({"obligation": r["id"], "status": r["native"],
                                             "basis": "registered cases" if k == "RLT-OP-004" else "recorded bytes"})
        for x in self.registration.get("physical_records", []):
            out["physical"].append({"id": x["id"], "statement": x["statement"], "artifact": x.get("artifact"), "status": "RECORDED_NOT_ESTABLISHED"})
        return out

    def _results(self) -> list[str]:
        d = self.root / "results"
        return sorted(p.name for p in d.iterdir() if not p.name.startswith(".partial-")) if d.is_dir() else []

    def reconcile(self, *, operator: str | None = None) -> dict:
        """Compare registered expectations with observed outcomes and record the result beside earlier ones."""
        with locked(self.root):
            self._mutable()
            if self.state not in model.TRANSITIONS["reconcile"][0]:
                raise WorkspaceError("INVALID_TRANSITION", f"reconcile is not possible in state {self.state}")
            self._interrupted()
            doc = self.compute()
            rel = f"results/reconciliation-{len(self._results()) + 1:04d}.json"
            self._event("reconcile", operator, {rel: publish(self.root / rel, pretty(doc))})
        return doc

    def reconciliation(self) -> tuple[dict, str, str]:
        """The recorded reconciliation (document, path, digest), recomputed and compared first."""
        e = next((e for e in reversed(self.events) if e["event"] in ("acquire", "execute", "reconcile")), None)
        if e is None or e["event"] != "reconcile":
            raise WorkspaceError("STALE_RESULT", "there is no reconciliation of the current evidence; run reconcile")
        (rel, want), = e["binds"].items()
        data = read(self.root, rel)
        if data is None or sha256(data) != want:
            raise WorkspaceError("RESULT_ALTERED", f"{rel} is missing or is not the recorded result")
        doc = self.compute()
        if pretty(doc) != data:
            raise WorkspaceError("STALE_RESULT", f"{rel} is not what the evidence and artifacts now give")
        return doc, rel, want

    # ------------------------------------------------------------------ freeze
    def freeze(self, *, operator: str | None = None) -> str:
        """Freeze the workspace; returns the SHA-256 of its manifest, to be kept outside the workspace.

        Unresolved and contradicted obligations are frozen as they are. Frozen content is never changed."""
        with locked(self.root):
            self.events = self._chain()
            if (self.root / "freeze").exists() and self.state == "RECONCILED":  # stopped between manifest and event
                sha = self._check_freeze()[1]
                self._event("freeze", operator, {"freeze/manifest.json": sha})
                return sha
            self._mutable()
            if self.state != "RECONCILED":
                raise WorkspaceError("INVALID_TRANSITION", f"freeze is not possible in state {self.state}; reconcile first")
            self._interrupted()
            doc, rel, sha = self._recheck_before_freeze()
            files = []
            for p in inventory(self.root):
                if p == ".lock":
                    continue
                if p.split("/")[0] not in TOP + ("workspace.json",) or p.startswith("reports/") \
                        or "/.partial-" in p and not p.startswith("evidence/interrupted-"):
                    raise WorkspaceError("UNEXPECTED_FILE", f"{p} is not part of the workspace layout (a .partial- file is left by "
                                         "a write that was killed, and can be removed)")
                data = read_bounded(self.root / p, model.MAX_ARTIFACT, p)
                files.append({"path": p, "sha256": sha256(data), "bytes": len(data)})
            self._only_known({f["path"] for f in files})
            man = {"format": "rlt-ws/freeze/1", "id": self.doc["id"], "title": self.doc["title"], "role": self.doc["role"],
                   "registration_sha256": self.registration_sha256, "parent": self.doc["parent"], "pins": self.doc["pins"],
                   "reconciliation": {"path": rel, "sha256": sha}, "overall": doc["overall"]["status"], "files": files,
                   "missing_artifacts": [{k: a[k] for k in ("id", "path", "sha256", "required", "locator")}
                                         for a in doc["artifacts"] if a["status"] == "MISSING"],
                   "interrupted_runs": doc["interrupted_runs"], "host_dependent": list(model.HOST_DEPENDENT),
                   "boundary": "identifies bytes; it shows neither who wrote them nor that they are true, and replays no proof"}
            data = pretty(model.conform(man, "freeze"))
            tmp = Path(tempfile.mkdtemp(prefix=".partial-", dir=self.root))
            try:
                publish(tmp / "manifest.json", data)
                publish(tmp / "manifest.sha256", f"{sha256(data)}  manifest.json\n".encode())
                os.chmod(tmp, 0o755)
                os.rename(tmp, self.root / "freeze")
            except BaseException:
                shutil.rmtree(tmp, ignore_errors=True)
                raise
            for f in files:
                os.chmod(self.root / f["path"], 0o444)
            self._event("freeze", operator, {"freeze/manifest.json": sha256(data)})
        return sha256(data)

    def _recheck_before_freeze(self):
        """An interrupted run renamed since the last reconciliation belongs in the record first."""
        try:
            return self.reconciliation()
        except WorkspaceError as exc:
            raise WorkspaceError(exc.code, f"{exc} (freeze needs a current reconciliation)") from None

    def _only_known(self, paths: set) -> None:
        """Every file is accounted for by the registration, the event chain or the evidence records."""
        bound = {k for e in self.events for k in e["binds"]}
        known = {a["path"] for a in self.artifacts.values()} | bound | {f"lifecycle/{e['seq']:04d}-{e['event']}.json" for e in self.events}
        extra = sorted(p for p in paths - known if not p.startswith("evidence/"))  # evidence is checked by _evidence
        if extra:
            raise WorkspaceError("UNEXPECTED_FILE", f"{extra[0]} was not recorded by any step")

    def _check_freeze(self) -> tuple[dict, str]:
        man, sha = load(self.root, "freeze/manifest.json")
        model.conform(man, "freeze")
        side = read(self.root, "freeze/manifest.sha256", 4096)
        e = next((e for e in self.events if e["event"] == "freeze"), None)
        if side != f"{sha}  manifest.json\n".encode() or e and e["binds"] != {"freeze/manifest.json": sha}:
            raise WorkspaceError("FREEZE_ALTERED", "freeze/manifest.json is not the manifest that was frozen")
        if (man["id"], man["registration_sha256"], man["role"]) != (self.doc["id"], self.registration_sha256, self.doc["role"]):
            raise WorkspaceError("FREEZE_ALTERED", "the freeze manifest belongs to another workspace")
        listed = {f["path"]: f for f in man["files"]}
        if len(listed) != len(man["files"]):
            raise WorkspaceError("FREEZE_ALTERED", "the freeze manifest lists a path twice")
        later = {f"lifecycle/{e['seq']:04d}-{e['event']}.json" for e in self.events if e["event"] in ("freeze", "report")}
        here = {p for p in inventory(self.root) if p != ".lock" and not p.startswith(("freeze/", "reports/"))} - later
        for p in sorted(set(listed) - here):
            raise WorkspaceError("FROZEN_FILE_MISSING", f"{p} was frozen and is gone")
        for p in sorted(here - set(listed)):
            raise WorkspaceError("UNEXPECTED_FILE", f"{p} was added after the freeze")
        if set(inventory(self.root / "freeze")) != {"manifest.json", "manifest.sha256"}:
            raise WorkspaceError("UNEXPECTED_FILE", "freeze/ holds an additional file")
        for p, f in listed.items():
            if sha256(read_bounded(self.root / p, f["bytes"], p)) != f["sha256"]:
                raise WorkspaceError("FROZEN_FILE_ALTERED", f"{p} was changed after the freeze")
        return man, sha

    # ------------------------------------------------------------------ verification
    def verify(self, *, expect_manifest: str | None = None) -> dict:
        """Check the workspace against its own records. Raises on the first inconsistency.

        Integrity only: nothing is executed and no proof is replayed. `expect_manifest` is the freeze digest
        you kept or received separately; without it a wholly rewritten workspace would also be consistent."""
        inventory(self.root)
        self.events = self._chain()
        sha = None
        if self.frozen:
            man, sha = self._check_freeze()
            if expect_manifest is not None and sha != expect_manifest:
                raise WorkspaceError("MANIFEST_MISMATCH", f"the freeze manifest has SHA-256 {sha}, expected {expect_manifest}")
            doc, rel, rsha = self.reconciliation()
            if man["reconciliation"] != {"path": rel, "sha256": rsha} or man["overall"] != doc["overall"]["status"]:
                raise WorkspaceError("FREEZE_ALTERED", "the freeze manifest misreports the reconciliation")
            if (self.root / "reports").exists():
                from .render import check_reports
                check_reports(self)
        elif expect_manifest is not None:
            raise WorkspaceError("NOT_FROZEN", "this workspace has no freeze manifest")
        else:
            self._only_known({p for p in inventory(self.root) if p != ".lock"})
            self._evidence()
            if self.state == "RECONCILED":
                self.reconciliation()
        model.conform(load(self.root, "checks/procedures.json")[0], "procedures")
        states = self.artifact_states()
        altered = [i for i, s in states.items() if s["status"] == "MISMATCH"]
        if altered:
            raise WorkspaceError("ARTIFACT_ALTERED", f"artifact {altered[0]} no longer has its registered bytes")
        return {"id": self.doc["id"], "state": self.state, "frozen": self.frozen, "manifest_sha256": sha,
                "manifest_expected": expect_manifest is not None,
                "missing_artifacts": sorted(i for i, s in states.items() if s["status"] == "MISSING"),
                "scope": "integrity of the records; proofs not replayed, authorship not shown"}

    def report(self, *, operator: str | None = None) -> dict:
        """Write the derived assessment of a frozen workspace (reports/report.json, reports/report.md)."""
        from .render import write_reports
        return write_reports(self, operator)

    def status(self) -> dict:
        states = self.artifact_states()
        return {"id": self.doc["id"], "title": self.doc["title"], "state": self.state, "frozen": self.frozen, "role": self.doc["role"],
                "registration_sha256": self.registration_sha256, "artifacts": {i: s["status"] for i, s in states.items()},
                "obligations": list(self.obligations), "runs": sum(e["event"] == "execute" for e in self.events),
                "next": [n for n, (f, _) in model.TRANSITIONS.items() if self.state in f]}


def _refs(inputs: list) -> dict:
    return {"certificate": next((x["sha256"] for x in inputs), None)}


def extract(archive: Path, dest: Path, file_limit: int, *, zip_only: bool = False) -> Path:
    """Unpack an untrusted archive below dest with RLT-RV's checked extraction and tighter limits."""
    import zipfile

    from rlt_rv.archive import ArchiveError, Limits
    from rlt_rv.archive import extract as unpack
    if archive.is_symlink() or not archive.is_file():
        raise WorkspaceError("UNREADABLE", f"{archive} is not a regular file")
    if archive.stat().st_size > ARCHIVE_LIMITS["archive_bytes"]:
        raise WorkspaceError("TOO_LARGE", f"{archive.name}: archive larger than {ARCHIVE_LIMITS['archive_bytes']} bytes")
    if zip_only and not zipfile.is_zipfile(archive):
        raise WorkspaceError("ARCHIVE_REFUSED", f"{archive.name} is not a zip file")
    try:
        unpack(archive, dest, Limits(max_members=ARCHIVE_LIMITS["members"], max_file_bytes=min(file_limit, ARCHIVE_LIMITS["file_bytes"]),
                                     max_total_bytes=ARCHIVE_LIMITS["total_bytes"], max_ratio=ARCHIVE_LIMITS["ratio"]))
    except (ArchiveError, RuntimeError, NotImplementedError, EOFError, ValueError) as exc:
        raise WorkspaceError("ARCHIVE_REFUSED", str(exc)) from None
    return dest


ARCHIVE_LIMITS = {"archive_bytes": 1 << 30, "members": 20000, "file_bytes": 1 << 30, "total_bytes": 2 << 30, "ratio": 200}
