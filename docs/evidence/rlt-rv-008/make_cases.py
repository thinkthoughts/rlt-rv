"""Write the contrasting case records, the test fixture and the list of known nonphysical files.

The EES records restate what Raphael Fischer published. Every item that his repository leaves open stays null. The
fixture is invented, says so, and stands for no measurement.
"""
import hashlib, json
from pathlib import Path

H = Path(__file__).parent
REC = {"id": "rlt-developer", "name": "RLT developer session (Claude, directed by Dan Hawkley)"}
RF = {"id": "raphael-fischer", "name": "Raphael Fischer", "relation_to_claim": "claim-author"}
EES = "https://github.com/thinkthoughts/ai-energy-validation at 5223aad770e96b9978106be13d013786f9ea3d61: "
MQ = "https://github.com/thinkthoughts/marqov-sdk at aaea56b0882a7d6db9d8e6ebf776ee9e3b590c55: research/marqov-001/"
SDK = "https://github.com/thinkthoughts/rlt-rv at 5b8a95e3541be478cee18e3a52305681daa41641: sdk/src/rlt_sdk/workspace/examples/evidence/materials/inputs/record/"


def put(path, doc):
    b = (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode(); (H / path).write_bytes(b); return hashlib.sha256(b).hexdigest()


def record(id, **kw):
    r = dict(format="rlt-rv/observation/1-draft", id=id, purpose="research", statement=None, recorded_by=REC, recorded_on="2026-12-24", measurer=None, measurand=None,
             event=dict(started=None, ended=None, place=None), instrument=dict(model=None, specimen=None, firmware=None, resolution=None, notes=None), calibration=None, conditions=[],
             artifacts=[], transformations=[], values=[], uncertainty=None, uncertainty_contributions=[], fixture_stands_for=None, attribution=None)
    r.update(kw); return r


def field(f, q, u, o, b): return dict(field=f, quantity=q, unit=u, origin=o, origin_basis=b)


put("cases/ees-socket-run.json", record("EES-SOCKET-RUN",
    statement="During one ConvNeXtTiny run on 2026-05-12, the smart socket recorded 33516 J.", measurer=RF,
    measurand=dict(quantity="energy", unit="J", subject="the computer that ran the workload, at its mains socket", definition="electrical energy drawn between the tracker's start and stop calls"),
    event=dict(started="2026-05-12T19:41:00.225000Z", ended="2026-05-12T19:43:44.049000Z", place=None),
    instrument=dict(model="Nous A1T smart socket", specimen=None, firmware=None, resolution=dict(value="36", unit="J", basis="inferred by RLT: all 480 published socket totals are multiples of 36 J, which is 0.01 Wh"), notes="named in the upstream README"),
    conditions=[dict(name="processor", value="13th Gen Intel(R) Core(TM) i9-13900K", unit=None), dict(name="software", value="Tensorflow 2.21.0", unit=None), dict(name="batch size", value="16", unit=None), dict(name="room temperature", value=None, unit=None)],
    artifacts=[dict(id="SOCKET-LOG", holds="raw", sha256=None, bytes=None, locator="the socket's own log; not published", storage="not-available", fields=[field("energy counter", "energy", "kWh", "MEASURED", "described in the upstream README")]),
               dict(id="RUN-TABLE", holds="table", sha256="c078114510d089a6bc300329882ae80145f06a56ef9d2bdf32da14bfb1017e4e", bytes=92677, locator=EES + "results/imagenet_2026-05-12_14-37-36.csv", storage="by-reference",
                    fields=[field("metrics.power_draw_total_gt", "energy", "J", "MEASURED", "experiments/imagenet/main.py multiplies the tracker's kWh by 3.6e6; the column name says power, the quantity is energy"),
                            field("metrics.power_draw_total", "energy", "J", "MODELLED", "CodeCarbon's estimate for the same run")])],
    transformations=[dict(id="T1", kind="calculation", inputs=[{"from": "SOCKET-LOG", "field": "energy counter"}], output=dict(quantity="energy", unit="kWh"), procedure=None, parameters="difference of counter readings, inside lamarr-energy-tracker 0.1.2; its source is not pinned here"),
                     dict(id="T2", kind="unit-conversion", inputs=[{"from": "T1", "field": None}], output=dict(quantity="energy", unit="J"), procedure=dict(locator="experiments/imagenet/main.py at 7e69f4af5b9b5ce6bd77fca6978f53af9fd3773f", sha256="af3a479baa081a67da0f6cddf5d2234c89285090e83cfd57aacaf1ba8620bdc4"), parameters="times 3.6e6")],
    values=[{"id": "V1", "from": "T2", "field": None, "value": "33516", "unit": "J", "summary": "single", "n": 1, "tolerance": "0"}],
    uncertainty_contributions=[dict(source="step of the recorded value", value="36", unit="J", basis="inferred by RLT from the published totals; one contribution, not the uncertainty", evaluated_by=REC)],
    attribution="Measurement by Raphael Fischer, doi:10.1515/itit-2025-0031. RLT recorded it and took no measurement."))

photo = EES + "results/old_logs/imagenet_120_2025-09-12_09-25-19/391091c3c18e42678d17d9be50215474_capture_"
put("cases/ees-photo-run.json", record("EES-PHOTO-RUN",
    statement="During one ConvNeXtTiny run on 2025-09-12, the energy meter's display advanced by 0.012 kWh.", measurer=RF,
    measurand=dict(quantity="energy", unit="kWh", subject="the computer that ran the workload, at its mains socket", definition="difference between the displays photographed before and after the run"),
    event=dict(started="2025-09-12T15:07:05.714000Z", ended="2025-09-12T15:10:03.037000Z", place=None),
    instrument=dict(model=None, specimen=None, firmware=None, resolution=dict(value="0.001", unit="kWh", basis="RLT-EES-001C: display step below 10 kWh"), notes="RLT-EES-001 infers the model EM0003; the author has not confirmed it"),
    conditions=[dict(name="processor", value="13th Gen Intel(R) Core(TM) i9-13900K", unit=None), dict(name="software", value="Tensorflow 2.20.0", unit=None), dict(name="batch size", value="16", unit=None), dict(name="room temperature", value=None, unit=None)],
    artifacts=[dict(id="PHOTO-START", holds="raw", sha256="189473a382d31883092081e32f427cbeda0bc2350e40a5168efe7ad556749cc7", bytes=54029, locator=photo + "start.jpg", storage="by-reference", fields=[field("display", "energy", "kWh", "MEASURED", "photograph of the meter, as described upstream")]),
               dict(id="PHOTO-STOP", holds="raw", sha256="e4fac089c98ea3a2225742a426c56ecbcea2175f7b273a951a9dd7af7bf9f704", bytes=57793, locator=photo + "stop.jpg", storage="by-reference", fields=[field("display", "energy", "kWh", "MEASURED", "photograph of the meter, as described upstream")])],
    transformations=[dict(id="R1", kind="transcription", inputs=[{"from": "PHOTO-START", "field": "display"}], output=dict(quantity="energy", unit="kWh"), procedure=dict(locator="util/image_analysis.py", sha256="5e2a83964236ded4329436e40da5614fad69b26c1195c4c58af872592ecc1172"), parameters="marked manual by the author: 7.978"),
                     dict(id="R2", kind="transcription", inputs=[{"from": "PHOTO-STOP", "field": "display"}], output=dict(quantity="energy", unit="kWh"), procedure=dict(locator="util/image_analysis.py", sha256="5e2a83964236ded4329436e40da5614fad69b26c1195c4c58af872592ecc1172"), parameters="marked manual by the author: 7.990"),
                     dict(id="D1", kind="calculation", inputs=[{"from": "R1", "field": None}, {"from": "R2", "field": None}], output=dict(quantity="energy", unit="kWh"), procedure=dict(locator="util/image_analysis.py", sha256="5e2a83964236ded4329436e40da5614fad69b26c1195c4c58af872592ecc1172"), parameters="stop minus start")],
    values=[{"id": "V1", "from": "D1", "field": None, "value": "0.012", "unit": "kWh", "summary": "single", "n": 1, "tolerance": "0"}],
    uncertainty_contributions=[dict(source="step of the display", value="0.001", unit="kWh", basis="RLT-EES-001C, conditional bound for a truncating display; one contribution, not the uncertainty", evaluated_by=REC)],
    attribution="Measurement by Raphael Fischer, doi:10.1515/itit-2025-0031. The photographs stay in his repository; RLT found no licence there and copies none."))

put("cases/marqov-simulator.json", record("MARQOV-SIMULATOR",
    statement="NEGATIVE CASE: a simulator comparison offered as an observation.", measurand=dict(quantity="count", unit="1", subject=None, definition="agreements between simulators"),
    artifacts=[dict(id="FILE", holds="raw", sha256="8473da03b1a1b218d9096f94f5adafa02daaa8526fea56665b3e177ca70a27e9", bytes=3127, locator=MQ + "001A/reference-observations.json", storage="by-reference", fields=[field("0.widen_executed", "count", "1", "SIMULATED", "RLT-MARQOV-001A compares simulators; the file's name contains the word observations")])],
    values=[{"id": "V1", "from": "FILE", "field": "0.widen_executed", "value": "205", "unit": "1", "summary": "count", "n": 1, "tolerance": "0"}],
    attribution="RLT-MARQOV-001A, simulator runs. No quantum device was used."))

put("cases/sdk-spoke-count.json", record("SDK-SPOKE-COUNT",
    statement="NEGATIVE CASE: Thirty spokes were counted once each (synthetic).", measurand=dict(quantity="count", unit="1", subject=None, definition="spokes of a wheel that does not exist"),
    artifacts=[dict(id="OBSERVATIONS", holds="raw", sha256="7584bbebde24818622878f8b6f30dd496b3cc0e1c40299df34c836c3e7ed7204", bytes=23, locator=SDK + "observations.csv", storage="by-reference", fields=[field("spoke", "count", "1", "SYNTHETIC", "the SDK's example calls it synthetic")])],
    values=[{"id": "V1", "from": "OBSERVATIONS", "field": "spoke", "value": "30", "unit": "1", "summary": "count", "n": 1, "tolerance": "0"}],
    attribution="RLT SDK example data."))

# ---- fixture: invented data that test the software
raw = b"SYNTHETIC TEST FIXTURE - NOT A MEASUREMENT\nreading,mm\nstart,10.0\nstop,22.5\n"
(H / "fixtures/fixture-raw.csv").write_bytes(raw); proc = b"SYNTHETIC TEST FIXTURE\nstop minus start\n"; (H / "fixtures/fixture-procedure.txt").write_bytes(proc)
sha = lambda b: hashlib.sha256(b).hexdigest()
INV = {"id": "invented-person-a", "name": "Invented person A (test fixture)"}; INB = {"id": "invented-person-b", "name": "Invented person B (test fixture)"}
fx = put("fixtures/fixture-complete.json", record("FIXTURE-COMPLETE", purpose="fixture", fixture_stands_for="MEASURED", statement="TEST FIXTURE: an invented length, to exercise every field.", measurer={**INV, "relation_to_claim": "other"},
    measurand=dict(quantity="length", unit="m", subject="an invented rod", definition="stop reading minus start reading"), event=dict(started="2000-01-01", ended="2000-01-01", place="nowhere"),
    instrument=dict(model="invented ruler", specimen="FIXTURE-0", firmware=None, resolution=dict(value="0.5", unit="mm", basis="invented"), notes=None), calibration=dict(state="CALIBRATED", reference="invented certificate", date="2000-01-01", basis="invented"),
    conditions=[dict(name="temperature", value="20", unit="degC")], artifacts=[dict(id="RAW", holds="raw", sha256=sha(raw), bytes=len(raw), locator="fixture-raw.csv", storage="embedded", fields=[field("mm", "length", "mm", "SYNTHETIC", "written by make_cases.py")])],
    transformations=[dict(id="T1", kind="calculation", inputs=[{"from": "RAW", "field": "mm"}], output=dict(quantity="length", unit="m"), procedure=dict(locator="fixture-procedure.txt", sha256=sha(proc)), parameters="stop minus start, divided by 1000")],
    values=[{"id": "V1", "from": "T1", "field": None, "value": "0.0125", "unit": "m", "summary": "single", "n": 1, "tolerance": "0"}],
    uncertainty=dict(value="0.0005", unit="m", kind="standard", coverage_factor=None, basis="invented", evaluated_by=INV), attribution="Invented for tests by RLT."))
n = dict(format="rlt-rv/observation-note/1-draft", record_sha256=fx, by=INB, date="2000-01-02")
put("fixtures/note-inspection.json", dict(n, id="N1", kind="inspection", relation="independent", relation_basis="invented", artifact="RAW", sha256_seen=sha(raw), origin_basis="invented", markers_explained=[dict(marker="SYNTHETIC", explanation="test fixture")]))
put("fixtures/note-recomputation.json", dict(n, id="N2", kind="recomputation", relation="independent", relation_basis="invented", value="V1", started_from="raw", inputs=[dict(artifact="RAW", sha256=sha(raw))], program_sha256=sha(proc), environment="invented", output="0.0125", unit="m", log_sha256=sha(b"invented")))
put("fixtures/note-comparison.json", dict(n, id="N3", kind="comparison", second_record_sha256=sha(b"invented"), value="V1", second_value="V1", independence=dict(independent=True, basis="invented", shares=[]), criterion=dict(multiple="2", registered_on="1999-12-31", registration="invented", standard_uncertainty_of_difference=None), result="NOT_COUNTED"))
put("fixtures/note-decision.json", dict(n, id="N4", kind="decision", decision="DECLINED", scope="invented", grade="FIXTURE_ONLY", notes_sha256=[]))

e = lambda i, s, b, o, l, c, w: dict(id=i, sha256=s, bytes=b, origin=o, locator=l, commit=c, basis=w)
R, M, Q = "5b8a95e3541be478cee18e3a52305681daa41641", "aaea56b0882a7d6db9d8e6ebf776ee9e3b590c55", "6514e29a59e2805b7feded176763318afe05b1d5"
put("cases/nonphysical.json", dict(format="rlt-rv/nonphysical/1-draft", about="Files known to hold no measurement. A match by digest settles the origin, whatever a record declares. Absence from this list shows nothing.", entries=[
    e("SDK-OBSERVATIONS", "7584bbebde24818622878f8b6f30dd496b3cc0e1c40299df34c836c3e7ed7204", 23, "SYNTHETIC", SDK + "observations.csv", R, "called synthetic by the SDK example"),
    e("SDK-RAW-LOG", "985a1cdf1e2af4272d24897f4f9530a2d112390c45375d48c6650c7b382e8b3f", 46, "SYNTHETIC", SDK + "raw.log (registered there, never supplied)", R, "called synthetic by the SDK example"),
    e("MARQOV-REFERENCE", "8473da03b1a1b218d9096f94f5adafa02daaa8526fea56665b3e177ca70a27e9", 3127, "SIMULATED", MQ + "001A/reference-observations.json", M, "RLT-MARQOV-001A: simulators only"),
    e("MARQOV-SEED0", "10824278d5f080638401eab086ae40140d2d05a9fea970b58b63bfe40a363190", 4031, "SIMULATED", MQ + "001A/evidence-seed0.json", M, "RLT-MARQOV-001A: simulators only"),
    e("MARQOV-SEED1", "7c4565eed341bf3225b35c3b3cbd29766547e20baa53576c54722f4f85365139", 4021, "SIMULATED", MQ + "001A/evidence-seed1.json", M, "RLT-MARQOV-001A: simulators only"),
    e("MARQOV-SEED2", "6fef8f4cb044d42763a6ff76f875dcb7f06147347189f2cbb08973f57cb5a776", 4027, "SIMULATED", MQ + "001A/evidence-seed2.json", M, "RLT-MARQOV-001A: simulators only"),
    e("QEC-CENSUS", "e2f8e4b6435f5b34c7044885c2d3fb9be5a89ccfb5dbaed0bf5f7d1522dfff2e", 1125, "EXECUTION", "https://github.com/thinkthoughts/rlt at 6514e29a59e2805b7feded176763318afe05b1d5: research/qec-002a/Z7.txt", Q, "cycles listed by a search program")]))
