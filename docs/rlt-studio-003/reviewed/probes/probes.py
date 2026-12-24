#!/usr/bin/env python3
"""Probes of the ACCEPTED SDK 0.1.0.dev5 (sdk/ tree b891b73), run before the Studio 003 design was fixed.

They ask what the accepted code already does with a written claim. Nothing in the SDK, RLT-RV or Studio is changed.
    RLT_SDK_RLT_ROOT=<rlt built at 06763c7> python -I probes.py OUT.json
"""
import copy, hashlib, json, shutil, sys, tempfile, zipfile
from pathlib import Path
import rlt_sdk
from rlt_sdk.workspace import Workspace, WorkspaceError, examples, export, inspect, replay

T = Path(tempfile.mkdtemp()); SRC = Path(examples.__file__).with_suffix("") / "arithmetic"; rows = []
sha = lambda b: hashlib.sha256(b).hexdigest()
def row(i, q, got, reading): rows.append({"id": i, "question": q, "observed": got, "reading": reading}); print(i, json.dumps(got)[:300])
CLAIM = json.dumps({"format": "rlt-studio/claim/1", "id": "CL-THIRTY", "text": "Thirty is the product of 2, 3 and 5."}, indent=1).encode() + b"\n"

def build(name, edit=None, claim=CLAIM, put=None):
    d = T / name; shutil.copytree(SRC, d); reg = json.loads((d / "registration.json").read_text()); reg["id"] = "WS-" + name.upper()
    if claim is not None:
        reg["artifacts"].append({"id": "CLAIM", "role": "other", "path": "inputs/claim.json", "sha256": sha(claim), "bytes": len(claim), "required": True})
        reg["obligations"].append({"id": "CLAIM-BYTES", "workflow": "RLT-OP-005", "role": "claim", "required": True, "question": "Is the claim record present as registered?",
                                   "spec": {"artifacts": ["CLAIM"]}, "expect": {"native": "INVENTORY_COMPLETE"}})
        p = d / "materials/inputs/claim.json"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(put if put is not None else claim)
    if edit: edit(reg)
    (d / "registration.json").write_text(json.dumps(reg, indent=1)); return d
def cycle(d):
    ws = Workspace.register(d / "registration.json", T / (d.name + "-ws")); ws.acquire(d / "materials"); ws.execute(allow_exec=True); ws.reconcile(); return ws
def refused(f):
    try: f(); return "ACCEPTED"
    except WorkspaceError as e: return f"{e.code}: {str(e).replace(str(T), '…')[:120]}"

ws = cycle(build("thirty")); rec = ws.reconciliation()[0]; m = ws.freeze(); ws.report(); pk = T / "thirty.zip"; export(ws, pk)
r = replay(pk, T / "review", allow_exec=True, expect_manifest=m)
row("S3-P01", "Can a claim record travel as an ordinary registered artifact?", {"overall": rec["overall"]["status"], "in_package": any(n.endswith("inputs/claim.json") for n in zipfile.ZipFile(pk).namelist()), "replay": r["status"]},
    "Yes. The accepted SDK pins, freezes, exports and replays it unchanged.")
row("S3-P02", "What does the accepted SDK say about source fidelity?", sorted({o["dimensions"]["source_fidelity"] for o in rec["obligations"]}),
    "One constant word. A correspondence verdict has no place in an SDK result today.")
def wrong(reg):
    o = next(o for o in reg["obligations"] if o["workflow"] == "RLT-OP-002" and o["role"] == "claim"); o["question"] = "Is thirty-one the product of 2, 3 and 5?"; wrong.id = o["id"]; wrong.written = o["spec"]["written"]
ws2 = cycle(build("mismatch", wrong)); rc = ws2.reconciliation()[0]; o = next(x for x in rc["obligations"] if x["id"] == wrong.id)
row("S3-P03", "A false written sentence is registered beside a true formal statement. Is it noticed?", {"question": o["question"], "formal": wrong.written, "native": o["native"], "obligation": o["test_obligation"]["status"], "overall": rc["overall"]["status"]},
    "No, and by design: the sentence and the formula are never compared. This is the gap that correspondence review fills.")
row("S3-P04", "Can a registration carry a correspondence field?", refused(lambda: Workspace.register(build("field", lambda g: g.update(correspondence={"verdict": "FAITHFUL"})) / "registration.json", T / "field-ws")),
    "Refused as unknown. The word cannot be smuggled into accepted formats.")
d = build("altered", put=CLAIM.replace(b"Thirty", b"Forty ")); w = Workspace.register(d / "registration.json", T / "altered-ws")
row("S3-P05", "The claim is edited after registration. Is it acquired?", refused(lambda: w.acquire(d / "materials")), "Refused. An edited claim needs an amendment, which is a new registration.")
(ws.root / "review.json").write_text("{}\n"); row("S3-P06", "Can a review be added to a frozen workspace?", refused(ws.verify), "No. Reviews arrive later, so they must live beside the workspace."); (ws.root / "review.json").unlink()
z = T / "added.zip"; shutil.copy(pk, z)
with zipfile.ZipFile(z, "a") as f: f.writestr("workspace/review.json", "{}\n")
row("S3-P07", "Can a review be added inside an exported SDK package?", refused(lambda: inspect(z)), "No. The portable record has to wrap the package, keeping its bytes.")
json.dump({"sdk": rlt_sdk.__version__, "probes": rows}, open(sys.argv[1], "w"), indent=1); shutil.copy(pk, Path(sys.argv[1]).parent / "thirty-package.zip"); (Path(sys.argv[1]).parent / "thirty-manifest.txt").write_text(m + "\n")
json.dump(rec, open(Path(sys.argv[1]).parent / "thirty-reconciliation.json", "w"), indent=1); json.dump(r, open(Path(sys.argv[1]).parent / "thirty-replay.json", "w"), indent=1, default=str)
