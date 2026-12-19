"""RLT-SDK-004B preservation helpers (gate B6-PRESERVE), run with the interpreter of the target they describe.

    PYTHON -I preserve.py make-workspaces OUT_DIR --rlt-root ROOT          (baseline) format-1 workspaces + packages
    PYTHON -I preserve.py verify-workspaces OUT_DIR --rlt-root ROOT        (candidate) verify, recompute, inspect them
    PYTHON -I preserve.py legacy OUT.json                                  legacy rlt-rv CLI on three synthetic workspaces
    PYTHON -I preserve.py interfaces OUT.json                              public names, dataclass fields, CLI options

Every subcommand writes a JSON record; `verify-workspaces` exits 1 when anything fails to verify or recompute.
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib
import inspect
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BIN = Path(sys.executable).parent
EXAMPLES = ("arithmetic", "evidence", "lean", "comparison")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def make_workspaces(out: Path, rlt_root: str) -> dict:
    from rlt_sdk import _pins
    from rlt_sdk.workspace import examples, package
    from rlt_sdk.workspace.core import Workspace
    from rlt_sdk.workspace.render import trusted_subjects
    rec = {"sdk": _pins.SDK_VERSION, "workspaces": []}
    for name in EXAMPLES:
        m = examples.materialize(name, out / "materials" / name)
        reg = examples.registration(name)
        ws = Workspace.register(m["registration"], out / "ws" / name, operator="baseline")
        ws.acquire(m["materials"], operator="baseline")
        ws.execute(allow_exec=True, trust_subjects=[t["sha256"] for t in trusted_subjects(reg)], rlt_root=rlt_root, operator="baseline")
        doc = ws.reconcile(operator="baseline")
        man = ws.freeze(operator="baseline")
        ws.report(operator="baseline")
        pkg = out / "packages" / f"{name}.zip"
        exp = package.export(ws, pkg)
        _, rel, rsha = ws.reconciliation()
        rec["workspaces"].append({"name": name, "path": str(ws.root), "package": str(pkg), "package_sha256": exp["package_sha256"],
                                  "freeze_manifest_sha256": man, "reconciliation": rel, "reconciliation_sha256": rsha,
                                  "overall": doc["overall"]["status"]})
    return rec


def verify_workspaces(out: Path, rlt_root: str) -> tuple[dict, bool]:
    from rlt_sdk import _pins
    from rlt_sdk.workspace import package
    from rlt_sdk.workspace._io import pretty, read
    from rlt_sdk.workspace.core import Workspace
    made = json.loads((out / "made.json").read_text())
    rows, ok = [], True
    for w in made["workspaces"]:
        row = {"name": w["name"]}
        try:
            ws = Workspace(w["path"])
            v = ws.verify(expect_manifest=w["freeze_manifest_sha256"])
            doc, rel, rsha = ws.reconciliation()  # recomputes and compares byte for byte (STALE_RESULT otherwise)
            recomputed = sha(pretty(ws.compute()))
            on_disk = sha(read(ws.root, w["reconciliation"]))
            ins = package.inspect(w["package"], expect_manifest=w["freeze_manifest_sha256"])
            row.update(verify_state=v["state"], recorded_sha256=w["reconciliation_sha256"], on_disk_sha256=on_disk, recomputed_sha256=recomputed,
                       inspect_overall=ins["overall"], identical=(recomputed == on_disk == w["reconciliation_sha256"] == rsha))
        except Exception as exc:
            row.update(error=f"{type(exc).__name__}: {getattr(exc, 'code', '')} {exc}", identical=False)
        ok &= row["identical"]
        rows.append(row)
    return {"made_by_sdk": made["sdk"], "verified_by_sdk": _pins.SDK_VERSION, "workspaces": rows,
            "status": "RECOMPUTE_IDENTICAL" if ok else "DIFFERS"}, ok


def legacy(out_json: Path) -> dict:
    """The legacy (no new option) rlt-rv CLI on three synthetic workspaces: exit codes and normalised output digests."""
    rv = str(BIN / "rlt-rv")
    res = {}
    with tempfile.TemporaryDirectory() as td:
        for name, argv, claim in (("verified", ["{python}", "-c", "print('RESULT PASS')"], "PASS"),
                                  ("fail", ["{python}", "-c", "raise SystemExit(1)"], "FAIL"), ("incomplete", ["/nonexistent/tool"], "PASS")):
            t = Path(td) / name
            t.mkdir()
            ws = t / "ws"

            def run(*a):
                cp = subprocess.run([rv, *map(str, a)], capture_output=True, text=True, timeout=300)
                return cp.returncode, cp.stdout.replace(str(t), "<T>"), cp.stderr.replace(str(t), "<T>")
            steps = [run("init", ws, "--title", "legacy")]
            (t / "r.json").write_text(json.dumps({"requirements": [{"id": "R-1", "mandatory": True}, {"id": "R-2", "mandatory": False}]}))
            steps.append(run("-w", ws, "import", "requirements", t / "r.json"))
            (t / "c.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": {"R-1": [{"engine": "command", "argv": argv}]}, "assets": []}))
            steps.append(run("-w", ws, "import", "checks", t / "c.json"))
            sub = t / "sub"
            (sub / "evidence").mkdir(parents=True)
            (sub / "evidence" / "e.txt").write_text("x\n")
            (sub / "compliance.json").write_text(json.dumps({"claims": [{"requirement": "R-1", "status": claim, "evidence": "evidence/e.txt"}]}))
            steps.append(run("-w", ws, "import", "submission", sub, "--reviewer", "rev-a"))
            steps.append(run("-w", ws, "validate"))
            steps.append(run("-w", ws, "reconcile", "--allow-exec"))
            steps.append(run("-w", ws, "reconcile", "--allow-exec", "--strict"))
            steps.append(run("-w", ws, "reconcile", "--cached"))
            steps.append(run("-w", ws, "report"))
            files = {p.name: sha(p.read_bytes().replace(str(t).encode(), b"<T>")) for p in sorted((ws / "reports").iterdir())}
            res[name] = {"exits": [s[0] for s in steps], "stdout_sha256": sha("".join(s[1] for s in steps).encode()), "reports": files}
    doc = {"format": "rlt-sdk-004b/legacy-cli/1", "workspaces": res}
    out_json.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return doc


MODULES = ("rlt_rv", "rlt_rv.cli", "rlt_rv.reconcile", "rlt_rv.report", "rlt_rv.workspace", "rlt_rv.util", "rlt_rv.adapters", "rlt_rv.engines",
           "rlt_rv.engines.builtin", "rlt_rv.semantics", "rlt_rv.outcomes", "rlt_rv.correspondence", "rlt_rv.compare",
           "rlt_sdk", "rlt_sdk.client", "rlt_sdk.results", "rlt_sdk.lean_backends", "rlt_sdk.workspace", "rlt_sdk.workspace.core",
           "rlt_sdk.workspace.package", "rlt_studio")


def _cli_options(argv: list[str], depth=0) -> dict:
    cp = subprocess.run([*argv, "--help"], capture_output=True, text=True, timeout=60)
    text = cp.stdout + cp.stderr
    opts = sorted(set(re.findall(r"(?<![\w-])(--[a-z][a-z0-9-]*)", text)))
    out = {"options": opts}
    m = re.search(r"\{([a-z0-9_,-]+)\}", text)
    if m and depth < 2:
        out["subcommands"] = {s: _cli_options([*argv, s], depth + 1) for s in m.group(1).split(",")}
    return out


def interfaces(out_json: Path) -> dict:
    mods = {}
    for name in MODULES:
        try:
            m = importlib.import_module(name)
        except Exception as exc:
            mods[name] = {"import_error": repr(exc)}
            continue
        names = sorted(n for n in dir(m) if not n.startswith("_"))
        fields = {n: [f.name for f in dataclasses.fields(getattr(m, n))] for n in names
                  if inspect.isclass(getattr(m, n)) and dataclasses.is_dataclass(getattr(m, n)) and getattr(getattr(m, n), "__module__", "") == name}
        sigs = {}
        for n in names:
            obj = getattr(m, n)
            if (inspect.isfunction(obj) or inspect.isclass(obj)) and getattr(obj, "__module__", "") == name:
                for meth in ([obj] if inspect.isfunction(obj) else [getattr(obj, k) for k in dir(obj) if not k.startswith("_") and inspect.isfunction(getattr(obj, k))]):
                    try:
                        sigs[f"{n}.{meth.__name__}" if meth is not obj else n] = list(inspect.signature(meth).parameters)
                    except (TypeError, ValueError):
                        pass
        mods[name] = {"names": names, "dataclass_fields": fields, "parameters": sigs}
    clis = {c: _cli_options([str(BIN / c)]) for c in ("rlt-rv", "rlt-sdk", "rlt-studio")}
    doc = {"format": "rlt-sdk-004b/interfaces/1", "modules": mods, "cli": clis}
    out_json.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return doc


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("make-workspaces", "verify-workspaces", "legacy", "interfaces"))
    ap.add_argument("out")
    ap.add_argument("--rlt-root")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.action == "make-workspaces":
        out.mkdir(parents=True, exist_ok=False)
        rec = make_workspaces(out, a.rlt_root)
        (out / "made.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
        print(json.dumps([(w["name"], w["overall"]) for w in rec["workspaces"]]))
        return 0
    if a.action == "verify-workspaces":
        rec, ok = verify_workspaces(out, a.rlt_root)
        (out / "verified.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
        print(json.dumps([(w["name"], w["identical"]) for w in rec["workspaces"]]))
        return 0 if ok else 1
    (legacy if a.action == "legacy" else interfaces)(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
