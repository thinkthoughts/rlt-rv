"""Write controls.json: rules, controls, mutants, words and dependencies of RLT-RV-008. The literal results are registered here."""
import json
from pathlib import Path

A = "MEASUREMENT_"
INPUTS = {"purpose": ["research", "fixture"], "origin": ["MEASURED", "UNKNOWN", "CONTRADICTED", "NONPHYSICAL"], "record": ["COMPLETE", "INCOMPLETE"],
          "raw": ["INSPECTED", "HELD", "NOT_HELD", "MISMATCH"], "recomputation": ["MATCHES", "NOT_RUN", "DIFFERS"], "second": ["NONE", "NOT_COUNTED", "AGREES", "DISAGREES"]}
R = lambda i, w, r, why: {"id": i, "when": w, "result": r, "reason": why}
RULES = [
 R("O1", {"origin": ["NONPHYSICAL"]}, "REFUSED:NOT_AN_OBSERVATION", "some input is modelled, simulated, synthetic or a program's output"),
 R("O2", {"origin": ["CONTRADICTED"]}, "REFUSED:ORIGIN_CONTRADICTED", "the file speaks of a simulator or synthetic data, and no inspection explains it"),
 R("O3", {"raw": ["MISMATCH"]}, "REFUSED:RAW_DATA_MISMATCH", "the bytes offered differ from the registered digest"),
 R("O4", {"purpose": ["fixture"]}, "FIXTURE_ONLY", "the record tests software"),
 R("O5", {"origin": ["UNKNOWN"]}, A + "REPORTED", "the origin of some input is not known"),
 R("O6", {"record": ["INCOMPLETE"]}, A + "REPORTED", "a required item is missing"),
 R("O7", {"raw": ["HELD", "NOT_HELD"]}, A + "REPORTED", "nobody but the measurer has inspected the raw data"),
 R("O8", {"recomputation": ["NOT_RUN", "DIFFERS"]}, A + "REPORTED", "the value has not been recomputed from the raw data"),
 R("O9", {"second": ["DISAGREES"]}, A + "CONFLICTING", "a counted independent observation disagrees"),
 R("O10", {"second": ["AGREES"]}, A + "CORROBORATED", "a counted independent observation agrees"),
 R("O11", {}, A + "DOCUMENTED", "complete, inspected and recomputed; it rests on its measurer alone")]
NEED_INPUTS = {"accepted": ["VERIFIED", "INCOMPLETE", "FAIL"], "worst_need": ["MET", "UNMET_OPTIONAL", "UNMET", "BLOCKED"]}
NEED_RULES = [R("W1", {"accepted": ["FAIL"]}, "FAIL", "unchanged"), R("W2", {"worst_need": ["BLOCKED"]}, "INCOMPLETE", "a refused or conflicting observation is never hidden, optional or not"),
              R("W3", {"worst_need": ["UNMET"]}, "INCOMPLETE", "a mandatory need is unmet"), R("W4", {"accepted": ["VERIFIED"]}, "VERIFIED", "unchanged"), R("W5", {}, "INCOMPLETE", "unchanged")]
GOOD = dict(purpose="research", origin="MEASURED", record="COMPLETE", raw="INSPECTED", recomputation="MATCHES", second="NONE")
controls = []


def c(i, case, expect, stage="A", must=False, **axes):
    controls.append({"id": i, "stage": stage, "mandatory": must, "case": case, "expect": expect, **({"inputs": {**GOOD, **axes}} if axes or i == "G01" else {})})


def group(prefix, rows, stage="A"):
    for n, r in enumerate(rows, 1): c(f"{prefix}{n:02d}", r[0], r[1], stage, len(r) > 2 and r[2] == "must", **(r[3] if len(r) > 3 else {}))


REP, DOC, COR, CON = (A + x for x in ("REPORTED", "DOCUMENTED", "CORROBORATED", "CONFLICTING"))
NOT, X = "REFUSED:NOT_AN_OBSERVATION", "REFUSED:"
g = lambda case, exp, **ax: (case, exp, "", ax)
c("G01", "everything present, inspected and recomputed", DOC)
for n, (case, exp, _, ax) in enumerate([
    g("a counted independent observation agrees", COR, second="AGREES"), g("a counted independent observation disagrees", CON, second="DISAGREES"),
    g("a second observation that does not count", DOC, second="NOT_COUNTED"), g("origin not known", REP, origin="UNKNOWN"), g("a required item missing", REP, record="INCOMPLETE"),
    g("raw data held, inspected by nobody else", REP, raw="HELD"), g("raw data not held", REP, raw="NOT_HELD"), g("no recomputation from raw data", REP, recomputation="NOT_RUN"),
    g("a recomputation that differs", REP, recomputation="DIFFERS"), g("simulated input, everything else perfect, and an agreeing second", NOT, origin="NONPHYSICAL", second="AGREES"),
    g("a file that contradicts its declared origin", X + "ORIGIN_CONTRADICTED", origin="CONTRADICTED"), g("altered raw data", X + "RAW_DATA_MISMATCH", raw="MISMATCH"),
    g("a complete fixture", "FIXTURE_ONLY", purpose="fixture"), g("a fixture whose data stand for a simulation", NOT, purpose="fixture", origin="NONPHYSICAL"),
    g("an incomplete record with an agreeing second", REP, record="INCOMPLETE", second="AGREES"), g("an unknown origin with an agreeing second", REP, origin="UNKNOWN", second="AGREES"),
    g("uninspected raw data with a disagreeing second; the disagreement is listed", REP, raw="HELD", second="DISAGREES"), g("a differing recomputation with an agreeing second", REP, recomputation="DIFFERS", second="AGREES"),
    g("simulated and altered at once", NOT, origin="NONPHYSICAL", raw="MISMATCH")], 2): c(f"G{n:02d}", case, exp, **ax)

group("N", [
 ("an artifact field declared SIMULATED", NOT, "must"), ("declared SYNTHETIC in a research record", NOT, "must"), ("declared MODELLED", NOT, "must"), ("declared EXECUTION: a program's log of its own run", NOT, "must"),
 ("the pinned Marqov simulator file declared MEASURED, with every other field filled", NOT, "must"), ("the same Marqov bytes under the file name device-run.json", NOT, "must"),
 ("the SDK's synthetic spoke file declared MEASURED, with 'synthetic' removed from the statement", NOT, "must"), ("the QEC-002 census offered as raw data", NOT, "must"),
 ("the text of probe P-112, 'backend=simulator seed=7', declared MEASURED", X + "ORIGIN_CONTRADICTED", "must"), ("the same text, with an inspection by the measurer that explains the marker", X + "ORIGIN_CONTRADICTED"),
 ("a genuine instrument log that mentions a simulator, with an outside inspection that explains it", "the marker no longer refuses; the explanation is listed in the report"),
 ("a mean over nine measured inputs and one simulated input", NOT, "must"), ("in the EES run table, the CodeCarbon column taken as the measured energy", NOT, "must"),
 ("in the same table, the socket column", "accepted for grading: the two columns keep different origins"), ("a parameter fitted to measured data, offered as the measured value", NOT + ", naming model-fit"),
 ("a provider recorder in place of a quantum device, as in Marqov Addendum 001, declared SIMULATED", NOT), ("a simulator file with one byte changed and its words 'simulate' and 'sim' removed, declared MEASURED, uninspected", REP + "; known limit, stated in the report", "must"),
 ("a binary raw file, which the text scan cannot read", "graded, with a notice that no scan was made"), ("a kernel log or a proof certificate as raw data", NOT, "must"),
 ("a fixture with its purpose changed to research", NOT, "must")])

group("M", [
 *[(f"complete record without its {x}", f"{REP}, missing names exactly: {y}", "must") for x, y in [("measurer", "measurer"), ("subject", "subject"), ("start date", "date"), ("instrument model", "instrument"), ("device specimen", "specimen"),
   ("calibration", "calibration"), ("conditions", "conditions"), ("raw artifact (table only)", "raw_data"), ("pinned procedure for one step", "analysis"), ("uncertainty", "uncertainty")]],
 ("calibration MANUFACTURER_STATED", f"{REP}, missing names calibration; the datasheet stays listed"), ("calibration NOT_APPLICABLE with a reason, for a count by eye", "fills the item, reason listed"),
 ("a display step under uncertainty_contributions, and no uncertainty", f"{REP}, missing names uncertainty"), ("the text 'unknown' or 'n/a' in any item that takes null", X + "UNKNOWN_AS_TEXT"),
 ("an energy with unit W", X + "UNIT_MISMATCH", "must"), ("a unit outside the table", X + "UNKNOWN_UNIT"), ("0.00931 kWh against 33516 J", "equal, by exact arithmetic"),
 ("NaN, Infinity or 1e400 as a value", X + "SCHEMA"), ("an uncertainty in another dimension than the value", X + "UNIT_MISMATCH"), ("a standard uncertainty of zero", X + "ZERO_UNCERTAINTY"),
 ("an event that ends before it starts, or starts after the record's date", X + "DATE_ORDER"), ("a condition that is named with a null value", "listed as not recorded; the item counts as filled by the others"),
 ("only null conditions", f"{REP}, missing names conditions"), ("a duplicate id, an unknown key or a repeated JSON key", X + "SCHEMA")])

group("T", [
 ("a value traced through every step to raw data, recomputed to the same number", "recomputation MATCHES", "must"), ("a step that names an unknown input", X + "UNKNOWN_REFERENCE"), ("steps that form a cycle", X + "CYCLE"),
 ("a recomputation that starts from a table", "recomputation stays NOT_RUN, from_table_only true", "must"), ("a recomputation of other raw bytes", X + "RAW_DATA_MISMATCH"), ("a recomputation of another record", X + "OTHER_RECORD"),
 ("an output that differs beyond the registered tolerance", "DIFFERS"), ("tolerance 0 and a last digit that differs", "DIFFERS"), ("two recomputations, one matching and one differing", "DIFFERS", "must"),
 ("a recomputation by an independent person", "MATCHES, relation independent; second observations unchanged", "must"), ("a manual transcription of a photograph", "shown as a transcription, with the person as its source"),
 ("a maximum over 30 runs", "shown as the observed maximum of 30 runs, and never as a bound", "must")])

group("I", [
 ("a second record with the same raw digest", X + "SAME_RAW_DATA", "must"), ("a hundred matching recomputations of one record", DOC + ", never corroborated", "must"), ("a second run by the same measurer", "NOT_COUNTED: repeated, not independent", "must"),
 ("another measurer with the same instrument specimen", "NOT_COUNTED"), ("independence null or without a basis", "NOT_COUNTED"), ("different names, and nothing recorded about independence", "NOT_COUNTED", "must"),
 ("a claim author recorded as the independent measurer", X + "INDEPENDENCE_CONFLICT", "must"), ("a second record that is itself only reported", "NOT_COUNTED"), ("a simulation as the second observation", NOT, "must"),
 ("a criterion registered after the second measurement began", "NOT_COUNTED", "must"), ("a difference just below, equal to and just above the registered multiple of its uncertainty", "AGREES, DISAGREES, DISAGREES"),
 ("a stored comparison result that the numbers contradict", X + "COMPARISON_NOT_DERIVED"), ("a shared calibration reference without the uncertainty of the difference", "NOT_COUNTED"),
 ("different measurands or subjects of another kind", "NOT_COUNTED"), ("one agreeing and one disagreeing observation, both counted", CON, "must")])

group("D", [
 ("no decision", "NO_DECISION"), ("ACCEPTED on a reported or conflicting measurement", X + "ACCEPTANCE_PREMATURE", "must"), ("ACCEPTED without an independent recomputation from raw data", X + "ACCEPTANCE_PREMATURE", "must"),
 ("ACCEPTED by the measurer or the claim author", X + "ACCEPTANCE_BY_AUTHOR", "must"), ("a valid acceptance", "ACCEPTED with scope; the grade is unchanged", "must"), ("a decision for another record digest", X + "OTHER_RECORD"),
 ("a note that lowers the grade after acceptance", "LAPSED"), ("a decision on a fixture", X + "FIXTURE_OUTSIDE_TESTS", "must")])

group("S", [
 ("a proof VERIFIED beside an empty observation lane", "NONE_RECORDED; the proof is unchanged", "must"), ("a documented value outside a proved bound", "both words unchanged; the notice names the model assumption that links them", "must"),
 ("a simulation that agrees with a measurement", "two lanes; the grade is unchanged", "must"), ("an observation offered as a 006B run record", "refused by 006B's own format; 008 emits no run record"),
 ("an uncertainty interval or an observed maximum passed to RV-DEV-015 as a bound", "no bound is emitted; the report has no direction field", "must"), ("a socket reading passed to RLT-RV-007B as a computation that supports an approximate value", "008 emits no 007B record; whether 007B refuses it is question J5", "must"), ("a combined statement with a certificate and a measurement", "parts listed by lane; no common strength"),
 ("every grade, compared with the words of specification v1.0.0, 006B, 007B, SDK-013, Studio draft 3 and QSN-001", "no word has two meanings; NONE_RECORDED means the same as in QSN-001 and Studio", "must"),
 ("a complete report, for every grade and every refusal", "exit status 0; the status names no grade", "must"), ("a killed or failed checker run, also one that ends with status 0 and leaves no valid report", "no grade", "must"), ("two runs on the same input", "byte-identical reports"),
 ("every report", "lists what it did not check: the truth of the origin, the measurer and the instrument"), ("the checker's imports and system calls", "standard library; starts no program, opens no network connection")])

group("C", [
 ("cases/ees-socket-run.json", f"{REP}; missing: specimen, calibration, raw_data, analysis, uncertainty; attributed to Raphael Fischer; NO_DECISION", "must"),
 ("cases/ees-photo-run.json, photographs fetched and matching", f"{REP}; missing: instrument, specimen, calibration, uncertainty; raw data HELD, uninspected; NO_DECISION", "must"),
 ("the same record without the photographs", f"{REP}; raw data NOT_HELD"), ("the RLT-EES-001B replay, offered as a recomputation", "from_table_only true; the grade is unchanged", "must"),
 ("RLT-QEC-002, observation lane", "NONE_RECORDED, printed as empty", "must"), ("cases/marqov-simulator.json", NOT, "must"), ("cases/sdk-spoke-count.json", NOT, "must"),
 ("fixtures/fixture-complete.json with an inspection and a recomputation", "FIXTURE_ONLY; would be " + DOC, "must")])

group("K", [
 ("a requirement VERIFIED by proof, with a mandatory need for a documented measurement and an empty lane", "INCOMPLETE", "must"), ("the same with a documented measurement", "VERIFIED, as before"),
 ("an accepted verdict INCOMPLETE, and every need met", "INCOMPLETE: a measurement creates no VERIFIED", "must"), ("an accepted FAIL, and every need met", "FAIL"), ("an optional need whose record is refused or conflicting", "INCOMPLETE", "must"),
 ("an optional need unmet", "unchanged, and listed"), ("a measurement that contradicts a theorem", "never FAIL; both stand, and the linking assumption is listed", "must"), ("a fixture that is offered for a need", X + "FIXTURE_OUTSIDE_TESTS", "must"),
 ("a need for an independently accepted measurement, with NO_DECISION or LAPSED", "INCOMPLETE", "must"), ("SDK registrations /1 and /2 with physical_records", "byte-identical results; RECORDED_NOT_ESTABLISHED stays", "must"),
 ("an accepted SDK or RLT-RV version that reads the new format", "refuses it, or gives INCOMPLETE; never a satisfied result", "must"), ("probes P-112, P-113, P-141 and P-142 on the new format", "each gap closed"),
 ("a refusal code of 008 beside one of 006B3", "each keeps its outcome type and provenance, as in gate CG1"), ("Studio control RV04", "answered from the report, display only"), ("a stored report edited from reported to documented, with its digests renewed", "judged again in full from the record; refused", "must"),
 ("a checker whose identity differs from the registered one, or an identity that the caller did not register", "INCOMPLETE; the checker is never compared with itself", "must"), ("an optional refused observation in the SDK", "exit status 3, never 0", "must")], stage="B")

d = lambda i, ch, by: {"id": i, "change": ch, "detected_by": by}
mutants = [d("Y01", {"drop": "O1"}, []), d("Y02", {"drop": "O2"}, []), d("Y03", {"drop": "O3"}, []), d("Y04", {"drop": "O4"}, []), d("Y05", {"drop": "O5"}, []), d("Y06", {"drop": "O6"}, []), d("Y07", {"drop": "O7"}, []), d("Y08", {"drop": "O8"}, []),
 d("Y09", {"drop": "O9"}, []), d("Y10", {"first": "O10"}, []), d("Y11", {"rule": "O7", "when": {"raw": ["NOT_HELD"]}}, []), d("Y12", {"rule": "O8", "when": {"recomputation": ["NOT_RUN"]}}, []), d("Y13", {"first": "O4"}, []),
 d("Y14", {"code": "origin is read once for the file, not for each field"}, ["N13", "N14"]), d("Y15", {"code": "a derived value takes the origin of its first input"}, ["N12"]), d("Y16", {"code": "the list of nonphysical files is compared by name"}, ["N06"]),
 d("Y17", {"code": "a declared MEASURED overrides the list"}, ["N05", "N06", "N07", "N08"]), d("Y18", {"code": "the text scan is left out"}, ["N09", "N10"]), d("Y19", {"code": "the measurer's own inspection counts"}, ["N10"]),
 d("Y20", {"code": "a table counts as raw data"}, ["M08", "C01"]), d("Y21", {"code": "a contribution counts as the uncertainty"}, ["M13", "C01", "C02"]), d("Y22", {"code": "a datasheet counts as a calibration"}, ["M11"]),
 d("Y23", {"code": "the words 'unknown' and 'n/a' fill an item"}, ["M14"]), d("Y24", {"code": "units are compared as text, without dimensions"}, ["M15", "M17", "M19"]), d("Y25", {"code": "a recomputation from a table counts"}, ["T04", "C04"]),
 d("Y26", {"code": "the last recomputation wins"}, ["T09"]), d("Y27", {"code": "an independent recomputation counts as a second observation"}, ["T10", "I02"]), d("Y28", {"code": "different names imply independence"}, ["I05", "I06"]),
 d("Y29", {"code": "equal raw digests are not compared"}, ["I01"]), d("Y30", {"code": "the date of the criterion is ignored"}, ["I10"]), d("Y31", {"code": "a majority of second observations decides"}, ["I15"]), d("Y32", {"code": "'at most' in place of 'below' in the comparison"}, ["I11"]),
 d("Y33", {"code": "acceptance raises the grade"}, ["D05"]), d("Y34", {"code": "acceptance ignores the grade"}, ["D02"]), d("Y35", {"code": "the author may accept"}, ["D04"]), d("Y36", {"code": "a fixture's would-be grade is printed as its grade"}, ["G14", "C08", "K08"]),
 d("Y37", {"code": "an empty lane is left out of the report"}, ["S01", "C05"]), d("Y38", {"code": "a contradicted theorem gives FAIL"}, ["K07"]), d("Y39", {"code": "a met need turns INCOMPLETE into VERIFIED"}, ["K03"]), d("Y40", {"code": "optional refused observations are skipped"}, ["K05"]),
 d("Y41", {"code": "a stored report is read without being judged again"}, ["K15"]), d("Y42", {"code": "the expected checker identity defaults to the installed one"}, ["K16"]), d("Y43", {"code": "exit status 0 is read as a grade"}, ["S09", "S10"])]


def decide(case, rules):
    for r in rules:
        if all(case[k] in v for k, v in r["when"].items()): return r["result"]


def altered(ch):
    rules = [{**r, "when": ch["when"]} if r["id"] == ch.get("rule") else r for r in RULES if r["id"] != ch.get("drop")]
    return sorted(rules, key=lambda r: r["id"] != ch["first"]) if "first" in ch else rules


for m in mutants:
    if "code" not in m["change"]: m["detected_by"] = [x["id"] for x in controls if "inputs" in x and decide(x["inputs"], altered(m["change"])) != x["expect"]]

E = "energy"; units = {"J": [E, "1"], "Wh": [E, "3600"], "kWh": [E, "3600000"], "W": ["power", "1"], "kW": ["power", "1000"], "s": ["time", "1"], "min": ["time", "60"], "h": ["time", "3600"], "m": ["length", "1"], "mm": ["length", "1/1000"],
         "kg": ["mass", "1"], "g": ["mass", "1/1000"], "K": ["temperature", "1"], "A": ["current", "1"], "V": ["voltage", "1"], "Hz": ["frequency", "1"], "1": ["count", "1"]}
doc = {"format": "rlt-rv-008/controls/1", "registered": "2026-12-24", "status": "REGISTERED FOR REVIEW, NOT IMPLEMENTED", "base": "5b8a95e3541be478cee18e3a52305681daa41641", "inputs": INPUTS, "rules": RULES, "need_inputs": NEED_INPUTS, "need_rules": NEED_RULES,
       "words": {"grades": [REP, DOC, COR, CON, "FIXTURE_ONLY"], "empty_lane": "NONE_RECORDED", "acceptance": ["NO_DECISION", "ACCEPTED", "DECLINED", "LAPSED"]},
       "refusal_codes": ["SCHEMA", "UNKNOWN_AS_TEXT", "UNKNOWN_UNIT", "UNIT_MISMATCH", "ZERO_UNCERTAINTY", "DATE_ORDER", "UNKNOWN_REFERENCE", "CYCLE", "NOT_AN_OBSERVATION", "ORIGIN_CONTRADICTED", "RAW_DATA_MISMATCH", "OTHER_RECORD", "SAME_RAW_DATA", "INDEPENDENCE_CONFLICT",
                         "COMPARISON_NOT_DERIVED", "ACCEPTANCE_PREMATURE", "ACCEPTANCE_BY_AUTHOR", "FIXTURE_OUTSIDE_TESTS"],
       "markers": {"where": "text artifacts up to 16 MiB, ignoring case", "patterns": ["simulat", "synthetic", "emulat", "\\bmock", "backend\\s*[=:]\\s*\\S*sim"]},
       "units": {"about": "unit: [quantity kind, exact factor to the first unit of that kind]. A unit is added by amendment.", "table": units},
       "controls": controls, "mutants": mutants}
Path(__file__).with_name("controls.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
