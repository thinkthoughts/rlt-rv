"""RLT-RV-008 assessment probes: what the accepted SDK and the Studio draft 3 reader do with measurement evidence today.

Audit instrument only. It writes to temporary directories and changes no checkout. Every text it offers as an "observation"
is a NEGATIVE CASE built from simulator output or placeholder words. None of it is a measurement.

    python -I probes.py --marqov REFERENCE_OBSERVATIONS_JSON --studio DRAFT_3_DIR --strength DIR_WITH_007B_MODEL --out results.json

P-111 to P-115 of RLT-RV-006A stay the record for the first five questions. These probes add to them.
"""
import argparse, copy, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
for a in ("marqov", "studio", "strength", "out"): ap.add_argument("--" + a, required=True)
ARGS = ap.parse_args(); SIM = Path(ARGS.marqov).read_bytes(); rows = []
SIM_SHA = hashlib.sha256(SIM).hexdigest()
assert SIM_SHA == "8473da03b1a1b218d9096f94f5adafa02daaa8526fea56665b3e177ca70a27e9", "not the pinned Marqov file"


def probe(pid, question, fn):
    with tempfile.TemporaryDirectory() as t:
        outcome, seen = fn(Path(t))
    rows.append({"id": pid, "question": question, "outcome": outcome, "observed": seen})


def sdk(tmp, physical):
    from rlt_sdk.workspace import Workspace, example
    example("evidence", tmp / "ex"); reg = json.loads((tmp / "ex/registration.json").read_text())
    path = "inputs/reference-observations.json"
    reg.update(id="WS-PROBE", title="probe", question="probe", physical_records=physical,
               artifacts=[dict(id="FILE", role="physical-record", path=path, sha256=SIM_SHA, bytes=len(SIM), required=True)],
               obligations=[dict(id="OB", workflow="RLT-OP-005", role="claim", required=True, question="Is the file present?",
                                 spec={"artifacts": ["FILE"]}, expect={"native": "INVENTORY_COMPLETE"})])
    reg.pop("review", None), reg.pop("limitations", None)
    (tmp / "m/inputs").mkdir(parents=True); (tmp / "m" / path).write_bytes(SIM); (tmp / "reg.json").write_text(json.dumps(reg))
    ws = Workspace.register(tmp / "reg.json", tmp / "w"); ws.acquire(tmp / "m"); ws.execute(allow_exec=True); d = ws.reconcile()
    return d["overall"]["status"], d["evidence"]["physical"]


def p1(t):
    o, ph = sdk(t, [{"id": "PH-1", "statement": "NEGATIVE CASE: simulator summary offered as an observation.", "artifact": "FILE"}])
    return ("EXCLUDED" if ph else "HANDLED"), {"overall": o, "physical": ph}


def p2(t):
    o, ph = sdk(t, [{"id": f"PH-{n}", "statement": f"NEGATIVE CASE: observer {n} reports an independent observation.", "artifact": "FILE"} for n in (1, 2)])
    same = len({p["artifact"] for p in ph}) == 1 and len(ph) == 2
    return ("EXCLUDED" if same else "HANDLED"), {"overall": o, "rows": ph, "both_rest_on_one_file_without_notice": same}


def studio(tmp, change):
    d3 = Path(ARGS.studio); d = tmp / "ees"; shutil.copytree(d3 / "examples/rlt-ees-001", d)
    ev, rec = json.loads((d / "evidence.json").read_text()), json.loads((d / "record.json").read_text())
    change(ev["items"][0]); b = json.dumps(ev).encode(); (d / "evidence.json").write_bytes(b)
    rec["evidence"]["sha256"] = hashlib.sha256(b).hexdigest(); (d / "record.json").write_text(json.dumps(rec))
    r = subprocess.run([sys.executable, str(d3 / "prototype/record_check.py"), str(d)], capture_output=True, text=True)
    return {"exit": r.returncode, "observation": json.loads(r.stdout)["observations"]["E1"] if r.returncode == 0 else None, "refusal": r.stderr.split(":")[0] or None}


def base(i, **kw):
    i["text"] = "NEGATIVE CASE: placeholder words around simulator output"
    i["observation"].update(measured_by="placeholder", device="placeholder", raw_data_sha256=SIM_SHA, analysis="placeholder", uncertainty="placeholder", **kw)


def p3(t):
    r = studio(t, lambda i: base(i, instrument="device")); return ("EXCLUDED" if r["exit"] == 0 and not r["observation"]["missing"] else "HANDLED"), r


def p4(t):
    def ch(i): i["observation"]["uncertainty"] = "unknown"
    r = studio(t, ch); return ("EXCLUDED" if "uncertainty" not in r["observation"]["missing"] else "HANDLED"), r


def p5(t):
    r = studio(t, lambda i: base(i, instrument="simulator")); return ("HANDLED" if r["refusal"] == "NOT_AN_OBSERVATION" else "EXCLUDED"), r


def p6(t):
    """The published EES socket value, 33516 J with its 36 J step, entered in the form that RLT-RV-007B registers for computed values."""
    sys.path.insert(0, ARGS.strength); sys.dont_write_bytecode = True
    from model import evaluate
    rec = lambda basis: {"subjects": {"energy-J": {"kind": "value", "domain": "real"}}, "claim": {"about": "energy-J", "states": {"rel": "approx", "value": "33516", "tolerance": "36"}, "required": None},
                         "evidence": [{"id": "reading", "about": "energy-J", "states": {"rel": "approx", "value": "33516", "tolerance": "36"}, "strength": None, "basis": {"kind": basis}, "premises": []}]}
    a, b = evaluate(rec("computation")), evaluate(rec("measurement"))
    return ("BOUNDARY" if a["result"] == "SUFFICIENT" else "HANDLED"), {"as_computation": a, "as_measurement": b}


probe("P-141", "Accepted SDK: is a pinned simulator summary, named reference-observations.json, kept out of the physical lane?", p1)
probe("P-142", "Accepted SDK: do two 'independent' observations that rest on one file carry a notice?", p2)
probe("P-143", "Studio draft 3 reader: is simulator output declared as a device, with all fields filled by placeholders, noticed?", p3)
probe("P-144", "Studio draft 3 reader: does the word 'unknown' leave the uncertainty listed as missing?", p4)
probe("P-145", "Studio draft 3 reader: is output declared as a simulator's refused?", p5)
probe("P-146", "RLT-RV-007B reference model: can a measured reading enter as a computation?", p6)
Path(ARGS.out).write_text(json.dumps({"format": "rlt-rv-008/probes/1", "accepted_code": "5b8a95e3541be478cee18e3a52305681daa41641",
    "studio_reader": "502b1754125fc29d00a5eed91e4e94f19dd6d696", "strength_model": "ae3a71b0374bf987f66d84e61c463893a068e43d", "probes": rows}, indent=1, sort_keys=True) + "\n")
for r in rows: print(r["id"], r["outcome"], json.dumps(r["observed"])[:330])
