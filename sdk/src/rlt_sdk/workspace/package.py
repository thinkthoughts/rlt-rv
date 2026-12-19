"""RLT-OP-006: export of a frozen workspace, independent replay elsewhere, and measured impact of an amendment.

A package is untrusted input. It is unpacked under limits, checked against its own manifest (and against the
digest the reviewer received separately, when given), and then used only as a registration and a set of input
artifacts. The reviewer's outcomes come from the reviewer's own run, on the reviewer's own tools and consent;
earlier outcomes are read afterwards, to compare the registered stable fields. Commands in a package are text.
"""

from __future__ import annotations

import os
import tempfile
import zipfile
from pathlib import Path

from .. import _pins
from . import model, semantic
from ._io import WorkspaceError, digest, inventory, load, pretty, publish, read_bounded, sha256
from .core import REGISTRATION, Workspace, extract, read_registration
from .render import LIMITATIONS, replay_steps, trusted_subjects

_DATE = (1980, 1, 1, 0, 0, 0)


def _stable(row: dict) -> str:
    return digest({"native": row["native"], **row["stable"]})


def _needs(reg: dict) -> list[str]:
    from .ops import PROCEDURES
    return sorted({n for o in reg["obligations"] for n in PROCEDURES[model.kind(o)][1]})


def package_document(ws: Workspace, scope=None) -> dict:
    reg = ws.registration
    chosen = list(scope) if scope is not None else reg.get("review", {}).get("scope") or list(ws.obligations)
    if not chosen or len(set(chosen)) != len(chosen) or set(chosen) - set(ws.obligations):
        raise WorkspaceError("UNKNOWN_REFERENCE", "review scope: distinct registered obligations expected")
    sha = ws._check_freeze()[1]
    doc, _, _ = ws.reconciliation()
    return model.conform({
        "format": "rlt-ws/package/1", "id": ws.doc["id"], "freeze_manifest_sha256": sha, "registration_sha256": ws.registration_sha256,
        "sdk": _pins.SDK_VERSION, "review_scope": [i for i in ws.obligations if i in chosen],
        "expected": [{"id": r["id"], "required": r["required"], "registered_native": r["registered"]["native"], "stable_sha256": _stable(r)}
                     for r in doc["obligations"]],
        "requires": _needs(reg), "trusted_subjects_needed": trusted_subjects(reg), "host_dependent": list(model.HOST_DEPENDENT),
        "limitations": [*LIMITATIONS, *reg.get("limitations", [])], "instructions": replay_steps(reg, sha), "inherited_verdicts": "NONE"}, "package")


def export(workspace, out, *, scope=None, policy_registry=None) -> dict:
    """Write a frozen, verified workspace as one deterministic zip file. Returns its digests."""
    ws = workspace if isinstance(workspace, Workspace) else Workspace(workspace, policy_registry=policy_registry)
    if not ws.frozen:
        raise WorkspaceError("NOT_FROZEN", "only a frozen workspace is exported")
    ws.verify()
    out = Path(out)
    if out.resolve().is_relative_to(ws.root):
        raise WorkspaceError("UNSAFE_PATH", "write the package outside the workspace")
    pkg = package_document(ws, scope)
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".partial-", dir=out.parent)
    try:
        with os.fdopen(fd, "wb") as f, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in [("package.json", pretty(pkg))] + [(f"workspace/{p}", None) for p in inventory(ws.root) if p != ".lock"]:
                if data is None:
                    data = read_bounded(ws.root / name[len("workspace/"):], model.MAX_ARTIFACT, name)
                info = zipfile.ZipInfo(name, _DATE)
                info.external_attr = 0o100644 << 16
                # highly repetitive content would exceed the ratio limit on import: store it instead
                info.compress_type = zipfile.ZIP_STORED if len(data) > 1 << 20 else zipfile.ZIP_DEFLATED
                z.writestr(info, data)
        os.chmod(tmp, 0o644)
        try:
            os.link(tmp, out)
        except FileExistsError:
            raise WorkspaceError("ALREADY_EXISTS", f"{out} already exists and is never overwritten") from None
    finally:
        os.unlink(tmp)
    return {"package": str(out), "package_sha256": sha256(read_bounded(out, 4 << 30, str(out))), "freeze_manifest_sha256": pkg["freeze_manifest_sha256"],
            "review_scope": pkg["review_scope"], "instructions": pkg["instructions"]}


def open_package(package, dest, *, expect_manifest: str | None = None, policy_registry=None) -> tuple[Workspace, dict]:
    """Unpack below `dest` (which must not exist) and verify. Nothing is executed. Policies (registration/2) resolve
    in the caller's registries only; policy bytes carried by the package are never consulted."""
    if policy_registry is not None:
        semantic.Registry(policy_registry).check_independent(Path(package).resolve(), Path(dest).resolve())
    root = extract(Path(package), Path(dest), model.MAX_ARTIFACT, zip_only=True)
    names = {p.name for p in root.iterdir()}
    if names != {"package.json", "workspace"} or (root / "workspace" / ".lock").exists():
        raise WorkspaceError("PACKAGE_MALFORMED", "a package holds exactly package.json and the recorded files of workspace/")
    pkg, _ = load(root, "package.json")
    model.conform(pkg, "package")
    ws = Workspace(root / "workspace", policy_registry=policy_registry)
    if not ws.frozen:
        raise WorkspaceError("NOT_FROZEN", "the packaged workspace is not frozen")
    ws.verify(expect_manifest=expect_manifest)
    if pkg != {**package_document(ws, pkg["review_scope"]), "sdk": pkg["sdk"]}:
        raise WorkspaceError("PACKAGE_MALFORMED", "package.json disagrees with the packaged workspace")
    return ws, pkg


def inspect(package, *, expect_manifest: str | None = None, policy_registry=None) -> dict:
    """Verify a package in a temporary directory and describe it. Nothing is executed."""
    with tempfile.TemporaryDirectory(prefix="rlt-ws-inspect-") as td:
        ws, pkg = open_package(package, Path(td) / "package", expect_manifest=expect_manifest, policy_registry=policy_registry)
        man, _ = ws._check_freeze()
        extra = {} if ws.version == 1 else {
            "policies": [{**p.identity, "kind": k} for k, (p, _) in sorted(ws.policies().items())],
            "policy_note": "named by the registration; resolved and verified in your own registries, never taken from the package"}
        return {**extra, "id": pkg["id"], "title": ws.doc["title"], "role": ws.doc["role"], "overall": man["overall"], "parent": ws.doc["parent"],
                "freeze_manifest_sha256": pkg["freeze_manifest_sha256"], "manifest_expected": expect_manifest is not None,
                "pins": ws.doc["pins"], "requires": pkg["requires"], "trusted_subjects_needed": pkg["trusted_subjects_needed"],
                "review_scope": pkg["review_scope"], "missing_artifacts": [a["id"] for a in man["missing_artifacts"]],
                "obligations": [{"id": o["id"], "workflow": o["workflow"], "role": o["role"], "required": o["required"],
                                 "registered": o["expect"]["native"]} for o in ws.registration["obligations"]],
                "instructions": pkg["instructions"], "scope": "integrity only; nothing was executed and no proof replayed"}


def _fields(a: dict, b: dict) -> list[tuple]:
    x, y = {"native": a["native"], **a["stable"]}, {"native": b["native"], **b["stable"]}
    none = "(absent)"
    return [(f, x.get(f, none), y.get(f, none)) for f in sorted(set(x) | set(y)) if x.get(f, none) != y.get(f, none)]


def _definite(r: dict) -> bool:
    """A completed, definite, undisputed observation, whether or not it was the registered one."""
    return r["test_obligation"]["status"] in ("SATISFIED", "CONTRADICTED")


def _side(r: dict) -> dict:
    return {"execution": r["execution"]["status"], "native": r["native"], "test_obligation": r["test_obligation"]["status"], "stable_sha256": _stable(r)}


def replay(package, out, *, allow_exec: bool = False, trust_subjects=(), only=None, artifacts=None, expect_manifest: str | None = None,
           operator: str | None = None, rlt_root=None, rlt_bin=None, policy_registry=None) -> dict:
    """Replay a package (or a frozen workspace directory) independently, in a new directory.

    out/package    the unpacked package (absent when a directory was given)
    out/workspace  the reviewer's own workspace, registered, executed, frozen and reported in the role `reviewer`
    out/replay.json  the comparison of registered stable fields

    `artifacts` is a local directory or archive supplying inputs the package lists as missing."""
    if allow_exec is not True:
        raise WorkspaceError("NOT_AUTHORIZED", "a replay executes the registered workflows: it needs allow_exec=True (--allow-exec)")
    src, out = Path(package).resolve(), Path(out).resolve()
    if src.is_dir() and (out.is_relative_to(src) or src.is_relative_to(out)):
        raise WorkspaceError("NOT_INDEPENDENT", "replay outside the workspace under review")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise WorkspaceError("ALREADY_EXISTS", f"{out} exists and is not an empty directory")
    if policy_registry is not None:  # the reviewer's registry judges the package; it lies outside both
        semantic.Registry(policy_registry).check_independent(src, out)
    out.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        dev, package_sha = Workspace(src, policy_registry=policy_registry), None
        if not dev.frozen:
            raise WorkspaceError("NOT_FROZEN", "only a frozen workspace can be replayed")
        dev.verify(expect_manifest=expect_manifest)
        scope = package_document(dev)["review_scope"]
    else:
        package_sha = sha256(read_bounded(src, 1 << 30, str(src)))
        dev, pkg = open_package(src, out / "package", expect_manifest=expect_manifest, policy_registry=policy_registry)
        scope = pkg["review_scope"]
    manifest = dev._check_freeze()[1]
    chosen = scope if only is None else [i for i in dev.obligations if i in set(only)]
    if only is not None and set(only) - set(dev.obligations):
        raise WorkspaceError("UNKNOWN_REFERENCE", "only: not a registered obligation")

    # The reviewer's workspace gets the registration bytes and the input artifacts, and nothing else.
    reg = dev.registration
    # (An amendment's link to its parent was checked at registration and is carried by digest.)
    rws = Workspace._create(*read_registration(dev.root / REGISTRATION), out / "workspace", "reviewer", operator, policy_registry=policy_registry)
    present = {i: dev.root / a["path"] for i, a in dev.artifacts.items() if dev.artifact_states()[i]["status"] == "MATCH"}
    rws.acquire(artifacts, files=present, operator=operator)
    rws.execute(allow_exec=True, trust_subjects=trust_subjects, only=chosen, operator=operator, rlt_root=rlt_root, rlt_bin=rlt_bin)
    rdoc = rws.reconcile(operator=operator)
    rsha = rws.freeze(operator=operator)
    rws.report(operator=operator)

    ddoc = dev.reconciliation()[0]
    if dev.version == 2:
        return _replay_2(dev, rws, ddoc, rdoc, rsha, chosen, package_sha, manifest, expect_manifest, operator, out, policy_registry)
    rows = []
    for d, r in zip(ddoc["obligations"], rdoc["obligations"]):
        diff = []
        if d["id"] not in chosen:
            status, why = "OUT_OF_SCOPE", "not selected for this review"
        elif not _definite(r):
            status, why = "NOT_COMPARABLE", "no definite reviewer outcome: " + "; ".join(r["test_obligation"]["reasons"])
        elif not _definite(d):
            status, why = "NOT_COMPARABLE", "no definite developer outcome: " + "; ".join(d["test_obligation"]["reasons"])
        else:
            diff = [{"field": f, "developer": a, "reviewer": b} for f, a, b in _fields(d, r)]
            status, why = ("DIFFERS", f"{len(diff)} stable field(s) differ") if diff else ("REPRODUCED", None)
        rows.append({"id": d["id"], "required": d["required"], "status": status, "reason": why, "developer": _side(d), "reviewer": _side(r), "differences": diff})
    need = [x["status"] for x in rows if x["required"]]
    status = "DIFFERS" if any(x["status"] == "DIFFERS" for x in rows) else "REPRODUCED" if set(need) == {"REPRODUCED"} else "INCOMPLETE"
    overall = rdoc["overall"]
    code = {"DIFFERS": 1, "INCOMPLETE": 3, "REPRODUCED": overall["exit"]}[status]
    if overall["contradicted"]:
        code = 1
    missing = [i for i in dev.obligations if i not in chosen]
    doc = {"format": "rlt-ws/replay/1", "id": reg["id"],
           "package": {"sha256": package_sha, "freeze_manifest_sha256": manifest, "expected_manifest_sha256": expect_manifest},
           "scope": {"selected": chosen, "not_selected": missing, "complete": not missing},
           "developer": {"role": dev.doc["role"], "overall": ddoc["overall"]["status"]},
           "reviewer": {"role": "reviewer", "operator": operator, "overall": overall["status"], "freeze_manifest_sha256": rsha},
           "rows": rows, "host_differences": _hosts(dev, rws), "status": status, "exit": code,
           "boundary": "REPRODUCED means that the reviewer's own run gave the same stable fields. It repeats a contradicted or negative outcome as "
                       "readily as a positive one, and shares the toolchain's and the registration's assumptions"}
    publish(out / "replay.json", pretty(model.conform(doc, "replay")))
    return doc


# ------------------------------------------------------------------ registration/2: comparison under registered policies
REPLAY_STATUS = {"EQUIVALENT": "REPRODUCED", "DIFFERENT": "DIFFERS", "INVALID": "INVALID", "INCOMPLETE": "INCOMPLETE", "NOT_COMPARABLE": "NOT_COMPARABLE"}


def _reading(ws: Workspace, r: dict, label: str) -> dict:
    """A reconciliation row's reading as a derived input: {native, stable fields}, with its source named."""
    return semantic.derived({"native": r["native"], **r["stable"]}, label, {"workspace": ws.doc["id"], "role": ws.doc["role"], "run": r["run"],
                                                                         "stable_sha256": _stable(r)})


def _differences(rec: dict, a: str, b: str) -> list[dict]:
    out = []
    for f in rec["findings"]:
        if f["status"] in ("DIFFERENT", "TYPE_MISMATCH", "MISSING_LEFT", "MISSING_RIGHT"):
            out.append({"field": f["pointer"], a: f.get("left", {"kind": "missing"}), b: f.get("right", {"kind": "missing"}), "status": f["status"]})
    for s, who in (("left", a), ("right", b)):
        out += [{"field": v["pointer"], a: {"kind": "validation", "code": v["code"]} if who == a else None,
                 b: {"kind": "validation", "code": v["code"]} if who == b else None, "status": v["code"]} for v in rec["validation"][s]]
    return out


def _replay_2(dev, rws, ddoc, rdoc, rsha, chosen, package_sha, manifest, expect_manifest, operator, out, policy_registry) -> dict:
    pols = rws.policies()  # the reviewer's registries; the developer's workspace resolved the same references in them
    rows = []
    for d, r in zip(ddoc["obligations"], rdoc["obligations"]):
        pol = pols[model.kind(dev.obligations[d["id"]])][0]
        rec, diff = None, []
        if d["id"] not in chosen:
            status, why = "OUT_OF_SCOPE", "not selected for this review"
        elif not _definite(r):
            status, why = "NOT_COMPARABLE", "no definite reviewer outcome: " + "; ".join(r["test_obligation"]["reasons"])
        elif not _definite(d):
            status, why = "NOT_COMPARABLE", "no definite developer outcome: " + "; ".join(d["test_obligation"]["reasons"])
        else:
            rec = semantic.compare(pol, _reading(dev, d, "developer reading"), _reading(rws, r, "reviewer reading"))
            model.conform(rec, "comparison-1")
            status = REPLAY_STATUS[rec["verdict"]]
            diff = _differences(rec, "developer", "reviewer")
            why = None if status == "REPRODUCED" else f"under {pol.id}@{pol.version}: {rec['verdict']}: {rec['reason']}"
        rows.append({"id": d["id"], "required": d["required"], "status": status, "reason": why, "developer": _side(d), "reviewer": _side(r),
                     "differences": diff, "policy": pol.identity, "comparison": rec})
    need = [x["status"] for x in rows if x["required"]]
    st = {x["status"] for x in rows}
    status = ("DIFFERS" if "DIFFERS" in st else "INVALID" if "INVALID" in st else "REPRODUCED" if set(need) == {"REPRODUCED"} else "INCOMPLETE")
    missing = [i for i in dev.obligations if i not in chosen]
    if missing and status == "REPRODUCED":
        status = "INCOMPLETE"
    overall = rdoc["overall"]
    code = {"DIFFERS": 1, "INVALID": 1, "INCOMPLETE": 3, "REPRODUCED": overall["exit"]}[status]
    if overall["contradicted"]:
        code = 1
    doc = {"format": "rlt-ws/replay/2", "id": dev.registration["id"],
           "package": {"sha256": package_sha, "freeze_manifest_sha256": manifest, "expected_manifest_sha256": expect_manifest},
           "scope": {"selected": chosen, "not_selected": missing, "complete": not missing},
           "developer": {"role": dev.doc["role"], "overall": ddoc["overall"]["status"]},
           "reviewer": {"role": "reviewer", "operator": operator, "overall": overall["status"], "freeze_manifest_sha256": rsha},
           "rows": rows, "host_differences": _hosts(dev, rws), "status": status, "exit": code,
           "policies": [{**p.identity, "kind": k} for k, (p, _) in sorted(pols.items())],
           "registry": {"builtin": True, "operator": None if policy_registry is None else str(Path(policy_registry).resolve())},
           "boundary": "REPRODUCED means that the reviewer's own run gave stable fields equivalent under the registered policy, resolved in the "
                       "reviewer's own registry. It repeats a contradicted or negative outcome as readily as a positive one, and shares the "
                       "toolchain's, the registration's and the policy's assumptions"}
    publish(out / "replay.json", pretty(model.conform(doc, "replay-2")))
    return doc


def _impact_2(a: Workspace, b: Workspace, da: dict, db: dict) -> dict:
    pa, pb = a.policies(), b.policies()
    ra, rb = ({r["id"]: r for r in d["obligations"]} for d in (da, db))
    out = {"changed": [], "unchanged": [], "not_comparable": [], "invalid": [], "incomplete": []}
    for i in sorted(set(ra) & set(rb)):
        kind = model.kind(b.obligations[i])
        if model.kind(a.obligations[i]) != kind or pa[kind][0].identity != pb[kind][0].identity:
            out["not_comparable"].append(i)
            continue
        if not (_definite(ra[i]) and _definite(rb[i])):
            out["not_comparable"].append(i)
            continue
        rec = model.conform(semantic.compare(pb[kind][0], _reading(a, ra[i], "before"), _reading(b, rb[i], "after")), "comparison-1")
        v = rec["verdict"]
        if v == "EQUIVALENT":
            out["unchanged"].append(i)
        elif v == "DIFFERENT":
            out["changed"].append({"id": i, "fields": [{"field": x["field"], "before": x["before"], "after": x["after"]} for x in _differences(rec, "before", "after")],
                                   "comparison": rec})
        elif v == "NOT_COMPARABLE":
            out["not_comparable"].append(i)
        else:
            out[v.lower()].append({"id": i, "comparison": rec})
    return out


def _hosts(a: Workspace, b: Workspace) -> list[dict]:
    """Host-dependent fields that differ, reported and never judged."""
    def last(ws):
        e = [e for e in ws.events if e["event"] == "execute"][-1]
        d, _ = load(ws.root, next(iter(e["binds"])))
        flat = {"sdk": d["sdk"], "rlt_rv": d["rlt_rv"], "platform": d["host"]["platform"], "python": d["host"]["python"]}
        for t, v in d["tools"].items():
            flat.update({f"{t}.{k}": x for k, x in v.items()})
        return flat
    x, y = last(a), last(b)
    return [{"field": k, "developer": x.get(k), "reviewer": y.get(k)} for k in sorted(set(x) | set(y)) if x.get(k) != y.get(k)]


def impact(before, after, *, policy_registry=None) -> dict:
    """Measure what an amendment or correction changed between two reconciled workspaces, and what it left alone."""
    a, b = (w if isinstance(w, Workspace) else Workspace(w, policy_registry=policy_registry) for w in (before, after))
    if a.version != b.version:
        raise WorkspaceError("FORMAT_MIXED", "impact compares two workspaces of one registration format; re-evaluate the format-1 one "
                             "under a policy instead (rlt-sdk workspace reevaluate)")
    for w in (a, b):
        w.verify()
    da, db = a.reconciliation()[0], b.reconciliation()[0]
    if a.version == 2:
        outcomes = _impact_2(a, b, da, db)
        moved = {c["id"] for c in outcomes["changed"]}
        rb = {r["id"]: r for r in db["obligations"]}
        p = b.registration["parent"]
        return model.conform({
            "format": "rlt-ws/impact/2", "before": {"id": a.doc["id"], "registration_sha256": a.registration_sha256},
            "after": {"id": b.doc["id"], "registration_sha256": b.registration_sha256},
            "declared_amendment": bool(p) and (p["id"], p["registration_sha256"]) == (a.doc["id"], a.registration_sha256),
            "artifacts": _change({i: {**v, "required": 0} for i, v in a.artifacts.items()}, {i: {**v, "required": 0} for i, v in b.artifacts.items()}),
            "obligations": _change(a.obligations, b.obligations), "outcomes": outcomes,
            "unchanged_controls": [i for i in outcomes["unchanged"] if rb[i]["role"] == "control"],
            "changed_controls": sorted(i for i in moved if rb[i]["role"] == "control"),
            "policies": db["policies"],
            "scope": "registered obligations of these two workspaces, compared under the after workspace's registered policies; nothing beyond them was measured"}, "impact-2")

    def change(x: dict, y: dict) -> dict:
        both = [i for i in x if i in y]
        return {"added": sorted(set(y) - set(x)), "removed": sorted(set(x) - set(y)), "changed": sorted(i for i in both if x[i] != y[i]),
                "unchanged": sorted(i for i in both if x[i] == y[i])}

    arts = change({i: {**v, "required": 0} for i, v in a.artifacts.items()}, {i: {**v, "required": 0} for i, v in b.artifacts.items()})
    ra, rb = ({r["id"]: r for r in d["obligations"]} for d in (da, db))
    changed, same, other = [], [], []
    for i in sorted(set(ra) & set(rb)):
        if not (_definite(ra[i]) and _definite(rb[i])):
            other.append(i)
        elif f := _fields(ra[i], rb[i]):
            changed.append({"id": i, "fields": [{"field": n, "before": x, "after": y} for n, x, y in f]})
        else:
            same.append(i)
    moved = {c["id"] for c in changed}
    p = b.registration["parent"]
    return model.conform({
        "format": "rlt-ws/impact/1", "before": {"id": a.doc["id"], "registration_sha256": a.registration_sha256},
        "after": {"id": b.doc["id"], "registration_sha256": b.registration_sha256},
        "declared_amendment": bool(p) and (p["id"], p["registration_sha256"]) == (a.doc["id"], a.registration_sha256),
        "artifacts": arts, "obligations": change(a.obligations, b.obligations),
        "outcomes": {"changed": changed, "unchanged": same, "not_comparable": other},
        "unchanged_controls": [i for i in same if rb[i]["role"] == "control"], "changed_controls": sorted(i for i in moved if rb[i]["role"] == "control"),
        "scope": "registered obligations of these two workspaces; nothing beyond them was measured"}, "impact")


def _change(x: dict, y: dict) -> dict:
    both = [i for i in x if i in y]
    return {"added": sorted(set(y) - set(x)), "removed": sorted(set(x) - set(y)), "changed": sorted(i for i in both if x[i] != y[i]),
            "unchanged": sorted(i for i in both if x[i] == y[i])}


def reevaluate(workspace, out, *, policies, policy_registry=None) -> dict:
    """Apply the registration/2 rules under the named policies to a workspace's evidence and write a new record to `out`.

    Nothing in the workspace changes. The recorded reconciliation, whatever its format, stays the verdict of record;
    this is the only bridge from old evidence to a new policy."""
    ws = workspace if isinstance(workspace, Workspace) else Workspace(workspace, policy_registry=policy_registry)
    dest = Path(out).resolve()
    if dest.is_relative_to(ws.root):
        raise WorkspaceError("UNSAFE_PATH", "write the re-evaluation outside the workspace it concerns")
    if not policies:
        raise WorkspaceError("INVALID_ARGUMENT", "name at least one policy (ID@VERSION=SHA256)")
    ws.verify()
    registry = ws.registry()
    pols = core_resolve(ws.registration, registry, policies)
    try:
        rdoc, rel, rsha = ws.reconciliation()
        recorded = {"path": rel, "sha256": rsha, "format": rdoc["format"], "overall": rdoc["overall"]["status"],
                    "statuses": {r["id"]: r["test_obligation"]["status"] for r in rdoc["obligations"]}}
    except WorkspaceError as exc:
        recorded = {"unavailable": exc.code, "detail": str(exc)}
    invalid: dict = {}
    for i, o in ws.obligations.items():
        k = model.kind(o)
        if k not in pols:
            invalid[i] = None
        else:
            bad = semantic.validate_expectation(pols[k][0], _expectation(o))
            if bad:
                invalid[i] = bad
    doc = ws._compute_2(pols, invalid=invalid, check=False)
    rec = {"format": "rlt-ws/reevaluation/1",
           "workspace": {"id": ws.doc["id"], "registration_sha256": ws.registration_sha256, "registration_format": ws.registration["format"],
                         "role": ws.doc["role"], "state": ws.state, "frozen": ws.frozen},
           "recorded": recorded, "policies": doc["policies"], "canonicalization": doc["canonicalization"],
           "obligations": [{"id": r["id"], "workflow": r["workflow"], "required": r["required"], "policy": r["policy"],
                            "status": r["test_obligation"]["status"], "class": r["test_obligation"]["class"], "reasons": r["test_obligation"]["reasons"],
                            "recorded_status": recorded.get("statuses", {}).get(r["id"]), "comparison": r["comparison"],
                            "current_attempt": r["current_attempt"], "last_definite": r["last_definite"]} for r in doc["obligations"]],
           "overall": doc["overall"], "legacy_limitations": list(model.LEGACY_LIMITATIONS) if ws.version == 1 else [],
           "boundary": "a re-evaluation is a new record: it changes nothing in the workspace and replaces no recorded verdict"}
    publish(dest, pretty(model.conform(rec, "reevaluation-1")))
    return rec


def core_resolve(reg, registry, refs):
    from .core import resolve_policies
    return resolve_policies(reg, registry, refs)


def _expectation(o):
    from .core import expectation
    return expectation(o)
