"""Rewrite the registered cases in the revised formats, and add examples of a fit, a set and the 007B boundary. Adds no measurement."""
import copy, hashlib, json
from pathlib import Path

H = Path(__file__).resolve().parent; OLD = H.parent
for d in ("cases", "fixtures", "boundary"): (H / d).mkdir(exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest(); load = lambda p: json.loads((OLD / p).read_text(encoding="utf-8"))


def put(path, doc):
    b = (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode(); (H / path).write_bytes(b); return sha(b)


def step(c, role, ver=None, proc=None): return dict(component=c, role=role, version=ver, processing=proc)


LIVE = "the upstream README describes readings taken during the runs"
SOCKET = [step("Nous A1T smart socket", "sensor"), step("lamarr-energy-tracker", "acquisition-software", "0.1.2"), step("experiments/imagenet/main.py", "acquisition-software", "7e69f4af5b9b5ce6bd77fca6978f53af9fd3773f", "scaling: kWh to J")]
PHOTO = [step("energy meter with a display, model not confirmed", "sensor"), step("webcam", "converter"), step("save_webcam_image in experiments/imagenet/util.py", "acquisition-software", None, "one frame saved")]
ACQ = {"SOCKET-LOG": ("live", LIVE, SOCKET[:1]), "RUN-TABLE": ("live", LIVE, SOCKET), "PHOTO-START": ("live", LIVE, PHOTO), "PHOTO-STOP": ("live", LIVE, PHOTO),
       "FILE": ("simulation", "RLT-MARQOV-001A runs simulators only", [step("state-vector simulators", "simulator"), step("diff_harness.py", "program")]),
       "OBSERVATIONS": ("simulation", "the SDK example calls it synthetic", [step("make-workspace-examples.py", "program")]), "RAW": ("simulation", "written by make_cases.py", [step("make_cases.py", "program")])}


def revise(d, env):
    d = copy.deepcopy(d); d["format"] = "rlt-rv/observation/2-draft"; d["supersedes"] = None; d["manufacturer_accuracy"] = None
    for a in d["artifacts"]:
        m, b, path = ACQ[a["id"]]; a["acquisition"] = dict(mode=m, mode_basis=b, path=path)
    for t in d["transformations"]: t["environment"] = env
    for v in d["values"]: v["covers"] = "recorded-trials"
    if d["uncertainty"]: d["uncertainty"]["distribution"] = "normal"
    for c in d["uncertainty_contributions"]: c.update({"from": "resolution", "effect": "unknown", "kind": "limits"})
    return d


put("cases/ees-socket-run.json", revise(load("cases/ees-socket-run.json"), None))
ph = revise(load("cases/ees-photo-run.json"), None); ph["instrument"]["notes"] += ". A datasheet accuracy of 1 percent belongs to that inferred model, so it is not entered"; put("cases/ees-photo-run.json", ph)
for n in ("marqov-simulator", "sdk-spoke-count"): put(f"cases/{n}.json", revise(load(f"cases/{n}.json"), None))

for n in ("fixture-raw.csv", "fixture-procedure.txt"): (H / "fixtures" / n).write_bytes((OLD / "fixtures" / n).read_bytes())
raw, proc = ((H / "fixtures" / n).read_bytes() for n in ("fixture-raw.csv", "fixture-procedure.txt"))
f = revise(load("fixtures/fixture-complete.json"), "invented")
f["manufacturer_accuracy"] = dict(form="absolute", value="0.2", unit="mm", stated_conditions="invented", source="invented datasheet"); fx = put("fixtures/fixture-complete.json", f)
A, B = f["measurer"], {"id": "invented-person-b", "name": "Invented person B (test fixture)"}
n = dict(format="rlt-rv/observation-note/2-draft", record_sha256=fx, by=B, date="2000-01-02"); r = dict(relation="independent", relation_basis="invented"); notes = []
ADD = lambda name, **kw: notes.append(put(f"fixtures/note-{name}.json", dict(n, **kw))) or notes[-1]
ADD("inspection", id="N1", kind="inspection", **r, artifact="RAW", sha256_seen=sha(raw), origin_basis="invented", acquisition_agrees=True, markers_explained=[dict(marker="SYNTHETIC", explanation="test fixture")])
run = dict(kind="recomputation", **r, value="V1", started_from="raw", inputs=[dict(artifact="RAW", sha256=sha(raw))], program_sha256=sha(proc), environment="invented", unit="m", log_sha256=sha(b"invented"))
ADD("recomputation", id="N2", output="0.0125", **run); bad = ADD("recomputation-differs", id="N3", output="0.0135", **run); ADD("recomputation-no-value", id="N4", output=None, **run)
ADD("resolution", id="N5", kind="resolution", **r, of_note_sha256=bad, cause="invented: the run used another file", evidence_sha256=sha(b"invented"))
ADD("comparison", id="N6", kind="comparison", second_record_sha256=sha(b"invented"), value="V1", second_value="V1", independence=dict(independent=True, basis="invented"),
    shared_causes=[dict(cause="the same invented reference rod", effect="systematic", first="0.0003", second="0.0003", correlation="1")], shared_causes_basis="invented", criterion=dict(multiple="2", registered_on="1999-12-31", registration="invented"), result="NOT_COUNTED")
fit = put("fixtures/fitted-parameter.json", dict(format="rlt-rv/fitted-parameter/1-draft", id="FIXTURE-FIT", purpose="fixture", lane="execution", statement="TEST FIXTURE: an invented slope fitted to invented readings.", recorded_by=f["recorded_by"], recorded_on="2026-12-24",
    parameter=dict(quantity="slope", unit="1", value="1.5", uncertainty=None), model=dict(description="invented straight line", assumptions=["invented"], goodness_of_fit=None), procedure=dict(locator="fixture-procedure.txt", sha256=sha(proc), environment="invented"), observations=[dict(record_sha256=fx, values=["V1"])], other_inputs=[]))
one = put("fixtures/set-1.json", dict(format="rlt-rv/observation-set/1-draft", id="FIXTURE-SET", purpose="fixture", records=[fx], notes=notes[:3], fitted_parameters=[], previous_set_sha256=None))
two = put("fixtures/set-2.json", dict(format="rlt-rv/observation-set/1-draft", id="FIXTURE-SET", purpose="fixture", records=[fx], notes=notes, fitted_parameters=[fit], previous_set_sha256=one))
n["date"] = "2000-01-03"; put("fixtures/note-decision.json", dict(n, id="N7", kind="decision", decision="DECLINED", scope="invented", grade="FIXTURE_ONLY", set_sha256=two))

# ---- the boundary with 007B: five complete 007B records, each with its boundary statement
ME = f["recorded_by"]; EES = sha((H / "cases/ees-socket-run.json").read_bytes())
ev = lambda i, about, st, basis: dict(id=i, about=about, states=st, strength={"argument": "REVIEWED_ARGUMENT", "computation": None}[basis["kind"]], basis=basis, premises=[])
rec = lambda q, st, req, e: dict(subjects={q: dict(kind="value", domain="rational" if st["rel"] == "eq" else "real")}, claim=dict(about=q, states=st, required=req), evidence=[e])
arg = dict(kind="argument", reviewed_by="unit arithmetic, reviewed for this example"); eq = lambda v: dict(rel="eq", value=v); near = lambda v, t: dict(rel="approx", value=v, tolerance=t)
CASES = [
 ("load-times-time", rec("joules used by a 100 W load in one hour", eq("360000"), "REVIEWED_ARGUMENT", ev("e", "joules used by a 100 W load in one hour", eq("360000"), arg)), "MATHEMATICAL", "SPECIFIC", "STIPULATED", None, "100 W and one hour are assumed, and nothing was measured"),
 ("reading-converted", rec("33516 J in Wh", eq("931/100"), "REVIEWED_ARGUMENT", ev("e", "33516 J in Wh", eq("931/100"), arg)), "MATHEMATICAL", "SPECIFIC", "MEASURED", EES, "if the reading is 33516 J, then it is 9.31 Wh"),
 ("reading-as-fact", rec("joules used in the EES run", near("33516", "36"), None, ev("e", "joules used in the EES run", near("33516", "36"), dict(kind="computation"))), "PHYSICAL", "SPECIFIC", "MEASURED", EES, "says what a real computer used"),
 ("reading-unlinked", rec("33516 J in Wh", eq("931/100"), "REVIEWED_ARGUMENT", ev("e", "33516 J in Wh", eq("931/100"), arg)), "MATHEMATICAL", "SPECIFIC", "MEASURED", None, "a measured number whose observation is not named"),
 ("largest-of-many", rec("largest deviation of any run, percent", dict(rel="le", value="40"), "REVIEWED_ARGUMENT", ev("e", "largest deviation of any run, percent", dict(rel="le", value="40"), dict(kind="argument", reviewed_by="NEGATIVE CASE: read off a finite set of runs"))), "PHYSICAL", "UNIVERSAL", "MEASURED", EES, "a claim about every run, from a finite number of runs")]
for name, record, kind, form, origin, link, why in CASES:
    s = put(f"boundary/{name}.record.json", record)
    put(f"boundary/{name}.boundary.json", dict(format="rlt-rv/evidence-boundary/1-draft", strength_record_sha256=s, stated_by=ME, claim_kind=kind, claim_form=form, claim_basis=why, numbers=[{"evidence": "e", "from": origin, "observation_sha256": link, "basis": why}]))
