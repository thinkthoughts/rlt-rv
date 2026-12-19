"""`rlt-sdk workspace ...`: research workspaces on the command line (RLT-SDK-002).

Exit status: 0 done (for reconcile, report and replay: every required obligation satisfied, replay reproduced);
1 a required obligation contradicted, or a replay differs; 2 refused (the message starts with a stable code);
3 unresolved or incomplete; 64 usage.
"""

from __future__ import annotations

import json
import sys

from ._io import WorkspaceError


def add_parser(sub) -> None:
    w = sub.add_parser("workspace", help="research workspaces: register, acquire, execute, reconcile, freeze, report, replay")
    s = w.add_subparsers(dest="ws_cmd", required=True)

    def add(name, help_, *args):
        p = s.add_parser(name, help=help_)
        for a in args:
            p.add_argument(a)
        p.add_argument("--policy-registry", metavar="DIR", help="your own comparison-policy directory, beside the built-in registry "
                       "(registration/2 workspaces; must lie outside what it judges)")
        return p

    def operator(p):
        p.add_argument("--operator", help="free-text label of who ran this (recorded, not authenticated)")

    def execution(p):
        p.add_argument("--allow-exec", action="store_true", help="authorize running the pinned checkers now (required)")
        p.add_argument("--trust-subject", action="append", default=[], metavar="SHA256",
                       help="authorize the code of the RLT-OP-004 subject whose experiment file has this SHA-256 (repeatable)")
        p.add_argument("--only", action="append", metavar="OBLIGATION", help="run only this obligation (repeatable)")
        operator(p)

    p = add("example", "write a synthetic example: registration.json and materials/", "name", "dir")
    add("validate", "validate a registration file or a workspace; executes nothing", "path")
    p = add("register", "create a workspace from a registration; executes and fetches nothing", "registration", "dir")
    p.add_argument("--parent", help="the workspace this registration amends")
    operator(p)
    p = add("acquire", "copy registered artifacts in, each held to its SHA-256; nothing is downloaded", "dir")
    p.add_argument("--from", dest="source", help="local directory, zip or tar holding the registered paths")
    p.add_argument("--artifact", action="append", default=[], metavar="ID=FILE")
    operator(p)
    add("status", "state, artifacts and possible next steps", "dir")
    execution(add("execute", "run registered obligations; records one new evidence run", "dir"))
    operator(add("reconcile", "compare registered expectations with observed outcomes", "dir"))
    operator(add("freeze", "make the workspace immutable; prints the manifest digest to keep elsewhere", "dir"))
    p = add("verify", "check a workspace against its own records (integrity; replays no proof)", "dir")
    p.add_argument("--expect-manifest", metavar="SHA256")
    operator(add("report", "derived report of a frozen workspace", "dir"))
    p = add("export", "write a frozen workspace as an independent replay package (zip)", "dir", "package")
    p.add_argument("--scope", action="append", metavar="OBLIGATION", help="review scope (repeatable; default: the registered one, else all)")
    p = add("inspect", "verify and describe a package; executes nothing", "package")
    p.add_argument("--expect-manifest", metavar="SHA256")
    p = add("replay", "replay a package or frozen workspace as an independent reviewer, in a new directory", "package")
    p.add_argument("--out", required=True)
    p.add_argument("--artifacts", help="local directory or archive supplying inputs the package lists as missing")
    p.add_argument("--expect-manifest", metavar="SHA256", help="the freeze manifest digest you received separately")
    execution(p)
    add("impact", "measure what changed between two reconciled workspaces, and which controls did not", "before", "after")
    p = add("reevaluate", "apply comparison policies to a workspace's evidence and write a new record outside it; changes nothing", "dir")
    p.add_argument("--policy", action="append", required=True, metavar="ID@VERSION=SHA256", help="a policy to apply (repeatable, one per workflow kind)")
    p.add_argument("--out", required=True, help="the re-evaluation record to write (never overwritten)")


def _rows(doc: dict) -> list[str]:
    out = []
    for r in doc["obligations"]:
        t = r["test_obligation"]
        out.append(f"  {t['status']:<12} {r['id']}{'' if r['required'] else ' (optional)'}: {r['role']}, registered {r['registered']['native']}, "
                   f"observed {r['native'] or 'none'} (execution {r['execution']['status']})")
        out += [f"               {x[:400]}" for x in t["reasons"]]
    return out


def main(a) -> int:
    try:
        return _main(a)
    except WorkspaceError as exc:
        if a.json:
            print(json.dumps({"refused": exc.code, "message": str(exc)}, ensure_ascii=False))
        print(f"rlt-sdk workspace: {exc.code}: {exc}", file=sys.stderr)
        return 2


def _main(a) -> int:
    from pathlib import Path

    from . import Workspace, example, export, impact, inspect, reevaluate, replay
    from .core import read_registration

    reg_dir = getattr(a, "policy_registry", None)  # every workspace opened here uses the operator's own registry

    def show(doc, *lines) -> None:
        print(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) if a.json else "\n".join(lines))

    c = a.ws_cmd
    if c == "example":
        r = example(a.name, a.dir)
        show(r, f"registration {r['registration']}", f"materials    {r['materials']}")
    elif c == "validate" and not Path(a.path).is_dir():
        reg, data = read_registration(a.path)
        from ._io import sha256
        show({"id": reg["id"], "registration_sha256": sha256(data), "valid": True},
             f"valid registration {reg['id']}: {len(reg['obligations'])} obligation(s), {len(reg['artifacts'])} artifact(s)", f"  sha256 {sha256(data)}")
    elif c == "register":
        ws = Workspace.register(a.registration, a.dir, operator=a.operator, parent=a.parent, policy_registry=reg_dir)
        show(ws.status(), f"registered {ws.doc['id']} in {a.dir}", f"  registration sha256 {ws.registration_sha256}", "  nothing was executed or fetched")
    elif c in ("validate", "verify"):
        v = Workspace(a.path if c == "validate" else a.dir, policy_registry=reg_dir).verify(expect_manifest=getattr(a, "expect_manifest", None))
        show(v, f"consistent: {v['id']}, state {v['state']}", *([f"  freeze manifest sha256 {v['manifest_sha256']}" + (
            " (as expected)" if v["manifest_expected"] else " (compare it with the digest you keep elsewhere)")] if v["frozen"] else []),
             *[f"  missing artifact {m}" for m in v["missing_artifacts"]], f"  {v['scope']}")
    elif c == "acquire":
        files = {}
        for x in a.artifact:
            if "=" not in x:
                raise WorkspaceError("INVALID_ARGUMENT", f"--artifact expects ID=FILE, got {x!r}")
            i, f = x.split("=", 1)
            files[i] = f
        r = Workspace(a.dir, policy_registry=reg_dir).acquire(a.source, files=files, operator=a.operator)
        show(r, f"acquired {', '.join(r['acquired']) or 'nothing new'}", *[f"  missing: {m}" for m in r["missing"]])
    elif c == "status":
        s = Workspace(a.dir, policy_registry=reg_dir).status()
        show(s, f"{s['id']}: {s['state']} ({s['role']}); {s['runs']} run(s); next: {', '.join(s['next']) or 'export'}",
             *[f"  artifact {i}: {x}" for i, x in s["artifacts"].items()])
    elif c == "execute":
        ws = Workspace(a.dir, policy_registry=reg_dir)
        run = ws.execute(allow_exec=a.allow_exec, trust_subjects=a.trust_subject, only=a.only, operator=a.operator, rlt_root=a.rlt_root, rlt_bin=a.rlt_bin)
        from ._io import load
        done = {i: load(ws.root, f"evidence/{run}/{i}/execution.json")[0] for i in load(ws.root, f"evidence/{run}/run.json")[0]["executions"]}
        show({"run": run, "executions": {i: {"execution": x["execution"], "native": x["native"]} for i, x in done.items()}},
             f"recorded {run}", *[f"  {i}: execution {x['execution']['status']}, native {x['native'] or 'none'}"
                                  + (f" ({x['execution']['detail'][:300]})" if x["execution"]["detail"] else "") for i, x in done.items()],
             "  reconcile compares these with the registered expectations")
    elif c == "reconcile":
        d = Workspace(a.dir, policy_registry=reg_dir).reconcile(operator=a.operator)
        show(d, d["overall"]["status"], *_rows(d), f"  {d['overall']['meaning']}")
        return d["overall"]["exit"]
    elif c == "freeze":
        sha = Workspace(a.dir, policy_registry=reg_dir).freeze(operator=a.operator)
        show({"freeze_manifest_sha256": sha}, f"frozen; manifest sha256 {sha}", "  keep this digest outside the workspace")
    elif c == "report":
        d = Workspace(a.dir, policy_registry=reg_dir).report(operator=a.operator)
        show(d, f"{d['overall']['status']}; wrote {a.dir}/reports/report.md and report.json")
        return d["overall"]["exit"]
    elif c == "export":
        r = export(a.dir, a.package, scope=a.scope, policy_registry=reg_dir)
        show(r, f"wrote {r['package']}", f"  package sha256         {r['package_sha256']}", f"  freeze manifest sha256 {r['freeze_manifest_sha256']}")
    elif c == "inspect":
        r = inspect(a.package, expect_manifest=a.expect_manifest, policy_registry=reg_dir)
        show(r, f"{r['id']}: {r['title']}", f"  freeze manifest sha256 {r['freeze_manifest_sha256']}" + (" (as expected)" if r["manifest_expected"] else ""),
             f"  developer overall: {r['overall']} (a value to compare with, not a result of your review)",
             *[f"  {o['workflow']} {o['id']}: {o['role']}, registered {o['registered']}" for o in r["obligations"]],
             *[f"  missing artifact {m}" for m in r["missing_artifacts"]], f"  needs: {', '.join(r['requires']) or 'nothing beyond the SDK'}",
             *[f"  runs subject code only if you name {t['sha256']}" for t in r["trusted_subjects_needed"]], f"  {r['scope']}")
    elif c == "replay":
        d = replay(a.package, a.out, allow_exec=a.allow_exec, trust_subjects=a.trust_subject, only=a.only, artifacts=a.artifacts,
                   expect_manifest=a.expect_manifest, operator=a.operator, rlt_root=a.rlt_root, rlt_bin=a.rlt_bin, policy_registry=reg_dir)
        show(d, f"{d['status']}; reviewer's own obligations: {d['reviewer']['overall']}",
             *[f"  {r['status']:<14} {r['id']}{'' if r['required'] else ' (optional)'}: developer {r['developer']['native'] or 'none'}, reviewer "
               f"{r['reviewer']['native'] or 'none'}" + (f" — {r['reason'][:300]}" if r["reason"] else "") for r in d["rows"]],
             f"  {len(d['host_differences'])} host-dependent field(s) differ; record: {a.out}/replay.json")
        return d["exit"]
    elif c == "impact":
        d = impact(a.before, a.after, policy_registry=reg_dir)
        o = d["outcomes"]
        show(d, f"{d['before']['id']} -> {d['after']['id']}" + (" (registered amendment)" if d["declared_amendment"] else " (no registered link)"),
             *[f"  {k}: " + "; ".join(f"{n} {', '.join(v)}" for n, v in d[k].items() if v and n != "unchanged") + f"; {len(d[k]['unchanged'])} unchanged" for k in ("artifacts", "obligations")],
             *[f"  outcome changed: {x['id']} ({', '.join(f['field'] for f in x['fields'])})" for x in o["changed"]],
             f"  outcomes unchanged: {', '.join(o['unchanged']) or 'none'}", f"  unchanged controls: {', '.join(d['unchanged_controls']) or 'none'}",
             *([f"  not comparable: {', '.join(o['not_comparable'])}"] if o["not_comparable"] else []), f"  scope: {d['scope']}")
    elif c == "reevaluate":
        from .semantic import parse_ref
        d = reevaluate(a.dir, a.out, policies=[parse_ref(x) for x in a.policy], policy_registry=reg_dir)
        show(d, f"wrote {a.out}: re-evaluated {d['overall']['status']} (recorded: {d['recorded'].get('overall', d['recorded'].get('unavailable'))})",
             *[f"  {r['status']:<13} {r['id']}: {r['class']}" + (f" (recorded {r['recorded_status']})" if r["recorded_status"] else "") for r in d["obligations"]],
             "  nothing in the workspace changed; the recorded result stays the verdict of record")
    return 0
