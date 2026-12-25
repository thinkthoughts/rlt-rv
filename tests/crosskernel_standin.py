"""Stand-in engines for RLT-OXI-003: small programs that speak the accepted report formats, driven by a plan.

They carry a build record with the registered pins and their own digest. That is enough to be identified, which is
the known limit of build records (SDK-004A probe P-028); the digest pinned by the requester is the outside anchor.
"""
import json
import sys
from pathlib import Path

from rlt_rv.backends import nanoda, oxilean
from rlt_rv.crosskernel.core import load_profiles

SRC = str(Path(oxilean.__file__).resolve().parents[2])
PROGRAM = '''#!%(python)s
import hashlib, json, os, sys, time
sys.path.insert(0, %(src)r); sys.dont_write_bytecode = True
PLAN = json.loads(%(plan)r)
NAME = %(name)r
if "mark" in PLAN: open(PLAN["mark"], "a").write("ran\\n")
if sys.argv[1:] == ["--version"]:
    print("oxilean-verify 0.1.7\\nlean4export commit: 0b77e12952ad39077d80d8bd6b66d601f225c321"); sys.exit(0)
export = json.load(open(sys.argv[1]))["export_file_path"] if NAME.startswith("nanoda") or NAME == "lines" else sys.argv[-1]
from rlt_rv.backends import lean_export
exp, raw = lean_export.read(export), open(export, "rb").read()
v = PLAN.get("verdicts", {})
if PLAN.get("alter") == "self": open(__file__, "a").write("# changed\\n")
if PLAN.get("alter") == "export": open(export, "a").write("\\n")
if "sleep" in PLAN: time.sleep(PLAN["sleep"])
if "exit" in PLAN:
    print(PLAN.get("print", ""), end=""); print("stand-in stops", file=sys.stderr); sys.exit(PLAN["exit"])
code = 0
if NAME.startswith("nanoda") or NAME == "lines":
    for n in exp.declarations:
        x = v.get(n, "verified")
        if x == "absent": continue
        code = code or int(x != "verified")
        print(json.dumps({"name": n, "kind": "x", "verdict": x, "detail": None if x == "verified" else "stand-in", "at": None}))
else:
    decls = []
    for n, k in exp.records:
        x = v.get(n, "verified")
        if x == "absent": continue
        word, _, why = x.partition(":")
        decls.append({"name": n, "kind": k, "verdict": word, "micros": 1, "detail": why or None})
    count = lambda w: sum(d["verdict"] == w for d in decls)
    un = [d["name"] for d in decls if d["verdict"] == "unsupported"]
    print(json.dumps({"tool": {"name": "oxilean-verify", "version": "0.1.7"},
        "pins": {"lean4export_commit": "0b77e12952ad39077d80d8bd6b66d601f225c321", "lean_toolchain": "x", "reader_format_version": "3.1.0",
                 "file_format_version": None, "file_lean_version": None, "file_lean_githash": None},
        "input": {"path": export, "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw), "format_version": None},
        "totals": {"verified": count("verified"), "unsupported": len(un), "rejected": count("rejected"), "wall_ms": 1},
        "unsupported_features": [{"feature": "stand-in", "count": len(un), "decls_capped": False, "decls": un}] if un else [],
        "rejected": [{"name": d["name"], "reason": d["detail"] or ""} for d in decls if d["verdict"] == "rejected"], "decls": decls}))
    code = int(count("rejected") > 0)
sys.exit(code)
'''


def build(folder: Path, name: str, plan: dict | None = None, *, record: dict | None = None, variant: str | None = None,
          keep_record: bool = True) -> Path:
    """An executable stand-in for engine `name`; `record` overrides fields of its build record."""
    folder.mkdir(parents=True)
    exe = folder / "engine"
    exe.write_text(PROGRAM % {"python": sys.executable, "src": SRC, "plan": json.dumps(plan or {}), "name": name})
    exe.chmod(0o755)
    p = load_profiles()[0]["engines"].get(variant or name)
    if p and keep_record:
        doc = dict(nanoda.expected_provenance(p["pins"]["variant"])) if name.startswith("nanoda") else {}
        doc |= {**p["pins"], "executable_sha256": oxilean.sha256_file(exe), **(record or {})}
        (folder / p["build_record"]).write_text(json.dumps(doc))
    return exe
