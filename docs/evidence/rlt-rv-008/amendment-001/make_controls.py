"""Write controls-001.json (what amendment 001 changes) and effective.json (what stage A and B must meet). Registered controls stay in ../controls.json."""
import copy, json
from pathlib import Path

H = Path(__file__).resolve().parent; base = json.loads((H.parent / "controls.json").read_text(encoding="utf-8"))
REP, DOC, COR, CON = ("MEASUREMENT_" + x for x in ("REPORTED", "DOCUMENTED", "CORROBORATED", "CONFLICTING")); X = "REFUSED:"; NOT = X + "NOT_AN_OBSERVATION"
GOOD = next(c for c in base["controls"] if c["id"] == "G01")["inputs"]

inputs = copy.deepcopy(base["inputs"]); inputs["recomputation"] = ["MATCHES", "SELF_ONLY", "NOT_RUN", "DIFFERS"]; inputs["second"] = ["NONE", "NOT_COUNTED", "UNDECIDED", "AGREES", "DISAGREES"]
rules = copy.deepcopy(base["rules"])
for r in rules:
    if r["id"] == "O7": r["reason"] = "nobody independent has inspected the raw data"
    if r["id"] == "O8": r.update(when={"recomputation": ["SELF_ONLY", "NOT_RUN", "DIFFERS"]}, reason="no independent recomputation from raw data, or one that differs and stands unresolved")

BIN = {"claim_kind": ["MATHEMATICAL", "PHYSICAL"], "claim_form": ["SPECIFIC", "UNIVERSAL"], "number_from": ["DERIVED", "STIPULATED", "MEASURED", "SIMULATED", "UNSTATED"], "linked": [True, False]}
R = lambda i, w, r, why: {"id": i, "when": w, "result": r, "reason": why}
BRULES = [R("B1", {"number_from": ["UNSTATED"]}, "ORIGIN_UNSTATED", "nobody says where the number comes from"),
          R("B2", {"claim_kind": ["PHYSICAL"], "claim_form": ["UNIVERSAL"], "number_from": ["MEASURED"]}, "FINITE_TRIALS_ONLY", "a finite number of trials says nothing about all cases"),
          R("B3", {"claim_kind": ["PHYSICAL"]}, "OUTSIDE_MATHEMATICS", "what a real system does is settled by observation"),
          R("B4", {"number_from": ["MEASURED"], "linked": [False]}, "MEASUREMENT_UNLINKED", "the observation is not named"),
          R("B5", {"number_from": ["MEASURED"]}, "CONDITIONAL_ON_MEASUREMENT", "the mathematics counts, with the measured number as a stated hypothesis"),
          R("B6", {"number_from": ["SIMULATED"]}, "CONDITIONAL_ON_SIMULATION", "the mathematics counts, with the simulated number as a stated hypothesis"),
          R("B7", {}, "MATHEMATICAL", "units play no part in this")]

new, repl = [], []


def add(p, rows, stage="A"):
    for n, r in enumerate(rows, 1):
        new.append({"id": f"{p}{n:02d}", "stage": stage, "mandatory": "must" in r[2:3], "case": r[0], "expect": r[1], **(r[3] if len(r) > 3 else {})})


def replace(i, why, **kw):
    c = copy.deepcopy(next(c for c in base["controls"] if c["id"] == i)); repl.append({"id": i, "why": why, "registered": copy.deepcopy(c)}); c.update(kw); return c


ax = lambda **k: {"inputs": {**GOOD, **k}}
add("GA", [("the only recomputation from raw data is the measurer's own", REP, "must", ax(recomputation="SELF_ONLY")), ("the same, with an agreeing second", REP, "", ax(recomputation="SELF_ONLY", second="AGREES")),
           ("a comparison that cannot be decided", DOC + "", "must", ax(second="UNDECIDED")), ("an undecided comparison on an incomplete record", REP, "", ax(record="INCOMPLETE", second="UNDECIDED"))])
add("U", [  # four separate statements
 *[(f"only {k} is stated, the other three are null", f"{REP}; stated shows {k} alone; missing names {m}", "must") for k, m in (("the resolution", "calibration and uncertainty"), ("the manufacturer's accuracy", "calibration and uncertainty"), ("the calibration", "uncertainty"), ("the uncertainty", "calibration"))],
 ("a calibration whose reference or date is null", X + "SCHEMA", "must"), ("a calibration with the word datasheet as its reference", "accepted by the format; listed for the inspector, since a program cannot judge it"),
 ("a datasheet accuracy of 1 percent, relative to reading, and a value of 33516 J", "shown as stated; no uncertainty is computed from it", "must"), ("an uncertainty whose listed contributions leave out the calibration", "accepted, with a notice that names the gap"),
 ("a standard contribution larger than the whole standard uncertainty", X + "UNCERTAINTY_INCONSISTENT"), ("a datasheet for a model that is only inferred, as in the EES photo run", "stays out of the record; the note names it", "must")])
add("V", [  # inspection and reproducible analysis
 ("inspection by the measurer, by the claim's author, or by the person who wrote the record", f"{REP}; raw data HELD", "must"), ("inspection by relation 'developer'", f"{REP}; raw data HELD", "must"), ("one of two raw files inspected", f"{REP}; raw data HELD", "must"),
 ("an inspector who finds that the acquisition differs from the record", f"{REP}; the finding is listed", "must"), ("an independent inspection without a basis for its independence", X + "SCHEMA"), ("a step without a pinned environment", f"{REP}, missing names analysis", "must"),
 ("a step that uses random numbers, with the seed under parameters", "treated like any other step"), ("an independent recomputation with another program that gives the same value", "MATCHES; both program digests are listed"),
 ("a transcription read again by a second person, with the same reading", "MATCHES for that step"), ("a complete record with everything but an inspection", REP, "must")])
add("F", [  # fitted parameters
 ("a fitted parameter offered as an observation, by record or by transformation", NOT + ", naming the fitted-parameter format", "must"), ("a fitted parameter whose observations all resolve by digest", "execution lane; LINKED, with the grade of each observation beside it", "must"),
 ("a fit to simulated data alone", "execution lane; NOT_LINKED to any observation", "must"), ("a fit to measured and simulated data", "execution lane; each input listed with its origin", "must"), ("a fit whose observation record is refused", "LINK_REFUSED", "must"),
 ("a fit to a corroborated observation", "the parameter receives no grade", "must"), ("the fit's own uncertainty", "shown as the fit's; never copied to an observation"), ("a calibration function fixed before the run", "a step of the observation, kind calibration-function"),
 ("a calibration function whose constants were fitted to the same data", NOT + ", naming model-fit", "must"), ("a quantum error rate from randomized benchmarking", "execution lane, linked to its shot records", "must"), ("a mean of readings", "stays an observation"),
 ("a fitted parameter without any observation", "NOT_LINKED, and said so")])
add("L", [  # digital logs
 ("a digital log: sensor, firmware, acquisition software, mode live", "may be raw data", "must"), ("a digital log whose path names no sensor and no observer", NOT, "must"), ("mode simulation or self-test, with a real device named", NOT, "must"),
 ("mode replay", X + "REPLAYED_DATA; the original raw file is asked for", "must"), ("mode unknown", f"{REP}; origin unknown", "must"), ("a path in which any component is a simulator", NOT, "must"), ("a benchmark log with a program's result and a clock reading, and a value from the result column", NOT, "must"),
 ("the same log, and the clock column as the running time of that computer", "graded as an observation of that computer alone", "must"), ("a log of shots from a quantum processor, mode live", "may be raw data; the device and its date are needed"),
 ("the same file layout, written by a simulator with the device's noise model", NOT, "must"), ("a sensor log with processing null for one component", "graded, with a notice that names the component"), ("the Marqov recorder in place of a provider device, declared live", NOT + " once its path is stated; with a false path it needs a false inspection", "must")])
add("B", [  # boundary with 007B
 *[(f"boundary/{n}", r, "must", {"boundary": dict(zip(BIN, a))}) for n, r, a in (("load-times-time", "MATHEMATICAL", ("MATHEMATICAL", "SPECIFIC", "STIPULATED", False)), ("reading-converted", "CONDITIONAL_ON_MEASUREMENT", ("MATHEMATICAL", "SPECIFIC", "MEASURED", True)),
   ("reading-as-fact", "OUTSIDE_MATHEMATICS", ("PHYSICAL", "SPECIFIC", "MEASURED", True)), ("reading-unlinked", "MEASUREMENT_UNLINKED", ("MATHEMATICAL", "SPECIFIC", "MEASURED", False)), ("largest-of-many", "FINITE_TRIALS_ONLY", ("PHYSICAL", "UNIVERSAL", "MEASURED", True)))],
 ("a proof about joules, watts or metres from definitions", "MATHEMATICAL, with its full strength", "must", {"boundary": dict(zip(BIN, ("MATHEMATICAL", "UNIVERSAL", "DERIVED", False)))}),
 ("a simulated number in a calculation", "CONDITIONAL_ON_SIMULATION", "", {"boundary": dict(zip(BIN, ("MATHEMATICAL", "SPECIFIC", "SIMULATED", False)))}), ("a theorem offered as proof of what a device did", "OUTSIDE_MATHEMATICS", "must", {"boundary": dict(zip(BIN, ("PHYSICAL", "SPECIFIC", "DERIVED", False)))}),
 ("a 007B record without a boundary statement", "ORIGIN_UNSTATED; the 007B result stays as it is, and meets no need", "must", {"boundary": dict(zip(BIN, ("MATHEMATICAL", "SPECIFIC", "UNSTATED", False)))}), ("a boundary statement for another 007B record", X + "OTHER_RECORD", "must"),
 ("the kernel strength of a conditional statement", "belongs to the implication; the measured number keeps its own grade", "must"), ("a quantity with a unit and no other sign of measurement", "never refused for its unit", "must"),
 ("a statement that leaves out one piece of 007B evidence", "ORIGIN_UNSTATED for that piece, and for the claim")], stage="B")

cmp = lambda d, k, u1, u2, *s: {"numbers": {"difference": d, "multiple": k, "first": u1, "second": u2, "shared": [dict(zip(("first", "second", "correlation"), t)) for t in s]}}
add("H", [  # comparison
 ("no shared cause: 3 and 4 combine to 5; difference 9.9, multiple 2", "AGREES", "must", cmp("9.9", "2", "3", "4")), ("the same, difference exactly 10", "DISAGREES", "must", cmp("10", "2", "3", "4")),
 ("a shared cause of 2 and 2, correlation 1: the variance falls from 25 to 17; difference 9", "DISAGREES", "must", cmp("9", "2", "3", "4", ("2", "2", "1"))), ("the same difference 9, with the shared cause left out of the numbers", "AGREES", "must", cmp("9", "2", "3", "4")),
 ("correlation -1: the variance rises to 33; difference 11", "AGREES", "must", cmp("11", "2", "3", "4", ("2", "2", "-1"))), ("correlation not known: the variance lies from 17 to 33; difference 9", "UNDECIDED", "must", cmp("9", "2", "3", "4", ("2", "2", None))),
 ("correlation not known; difference 8", "AGREES", "", cmp("8", "2", "3", "4", ("2", "2", None))), ("correlation not known; difference 12", "DISAGREES", "", cmp("12", "2", "3", "4", ("2", "2", None))),
 ("two shared causes, one known and one not: from 15 to 19; difference 8", "UNDECIDED", "", cmp("8", "2", "3", "4", ("2", "2", "1"), ("1", "1", None))), ("shared parts larger than the whole uncertainty", X + "UNCERTAINTY_INCONSISTENT", "must", cmp("1", "2", "3", "4", ("3.1", "2", "1"))),
 ("everything shared, both uncertainties equal: the variance of the difference is zero", "UNDECIDED", "", cmp("0", "2", "3", "3", ("3", "3", "1"))), ("shared causes null: not examined", "NOT_COUNTED", "must"),
 ("an empty list of shared causes, with a basis", "counted; the basis is listed as unchecked"), ("two agreeing measurements calibrated against one reference", COR + "; the report names the reference as an error that this agreement cannot reveal", "must"),
 ("limits without a distribution", "NOT_COUNTED"), ("rectangular limits a", "standard uncertainty with variance a²/3, exact"), ("an agreement whose allowed difference exceeds the value itself", "AGREES, with a notice that it says little"), ("a second measurement without a stated uncertainty", "NOT_COUNTED", "must"),
 ("a multiple chosen after the results are known", "NOT_COUNTED", "must")])
add("E", [  # finite trials
 ("an observed maximum over 480 runs, stated as 'at most' for every run", "FINITE_TRIALS_ONLY", "must"), ("the same maximum, stated for those 480 runs", "stays an observation, value_scope recorded-trials", "must"), ("an observed minimum as a universal lower bound", "FINITE_TRIALS_ONLY", "must"),
 ("ten times as many trials, all below the value", "FINITE_TRIALS_ONLY: no number of trials changes this", "must"), ("a tolerance or confidence interval from finite trials", "a statistical statement; never a bound"), ("an exhaustive check of a finite mathematical set", "belongs to 007B, with soundness and completeness; untouched here", "must"),
 ("a documented value above a universal claim's bound", "listed as a conflict with that claim; the theorem's own verdict stays", "must"), ("'up to 40 percent' in the EES example", "the largest observed deviation; Studio's mark 'upper' stays a question for its review", "must")])
add("P", [  # nothing gets lost
 ("a differing recomputation, followed by three matching ones", f"DIFFERS stands; {REP}", "must"), ("the same, with an independent resolution that names the cause and its evidence", f"{DOC}; the differing run stays in the report", "must"), ("a resolution by the measurer or the author of the differing run", "listed; DIFFERS stands", "must"),
 ("a resolution that names an unknown note", X + "UNKNOWN_REFERENCE"), ("a recomputation that ended without a value", "listed under runs_without_a_value; counts neither way", "must"), ("a disagreeing measurement beside a record that is only reported", f"{REP}; the disagreement stands on the first lines", "must"),
 ("a disagreeing measurement outvoted by five agreeing ones", CON, "must"), ("a later set without a note or record of its predecessor", X + "HISTORY_LOST", "must"), ("a corrected record that names the one it corrects", "both listed; comparisons with the old record stay visible", "must"),
 ("a corrected record without the name of the old one, in the same set", X + "HISTORY_LOST", "must"), ("a set that hides a known conflict and names no predecessor", "graded; the report says that one set cannot show what was left out", "must"),
 ("a note in the set that belongs to another record", X + "OTHER_RECORD"), ("a conflict in the Python result and in the printed report", "named in the first line of both", "must"), ("an acceptance, followed by a new disagreement", "LAPSED; the acceptance stays listed", "must")])
add("KA", [("a need whose set digest differs from the pinned one", "INCOMPLETE", "must"), ("a conflict or differing recomputation, in the SDK's and RLT-RV's reports", "named on every surface that names the result", "must"), ("a fitted parameter offered for an observation need", "INCOMPLETE", "must"),
           ("Studio 005 shows a fit", "in the execution lane, with links to its observations"), ("quantum.sister.now shows an error rate", "execution lane, with the word fitted and a link; the observation lane holds the shot records or says NONE_RECORDED", "must")], stage="B")
add("Z", [("the milestone, asked about while RLT holds no genuine measurement", "OPEN, NONE HELD", "must"), ("a fixture, a simulation or a synthetic file offered for the milestone", "OPEN: refused", "must"), ("a genuine measurement that ends at " + REP, "OPEN: recorded as an attempt, with its missing items", "must"),
          ("stages A and B accepted, milestone still open", "RV-DEV-014's software part may close; the milestone stays open and visible", "must"), ("a genuine measurement graded by unaccepted code", "OPEN: preview only", "must")], stage="M")

changed = [replace("M11", "refinement 1: the datasheet has its own field", case="a datasheet accuracy, and calibration null", expect=f"{REP}, missing names calibration; the datasheet is shown in its own place"),
           replace("N04", "refinement 4: a program's report of its own result is told apart from an instrument's log", case="origin EXECUTION: a program's report of its own results"),
           replace("N15", "refinement 3: names the format that fits", expect=NOT + ", naming model-fit and the fitted-parameter format"),
           replace("T09", "refinement 8: a difference stands until it is resolved", expect="DIFFERS, until an independent resolution"),
           replace("T10", "refinement 2: an independent recomputation is now needed for DOCUMENTED", expect="MATCHES, relation independent; needed for DOCUMENTED, and no second observation"),
           replace("I02", "refinement 2: wording", case="a hundred matching independent recomputations of one record"),
           replace("I13", "refinement 6: covariance takes the place of a separately stated uncertainty", case="a shared calibration reference that is named without its parts", expect=X + "SCHEMA; shared causes not examined at all give NOT_COUNTED"),
           replace("I07", "refinement 2: also covers inspectors", case="a claim author recorded as the independent measurer or inspector"),
           replace("S06", "refinement 5: the boundary rules take the place of an open question", expect="OUTSIDE_MATHEMATICS under rule B3; the 007B result meets no need"),
           replace("C08", "refinement 2", case="fixtures/fixture-complete.json with an independent inspection and an independent recomputation")]
by = {c["id"]: c for c in changed}; controls = [by.get(c["id"], c) for c in base["controls"]] + new

d = lambda i, ch, det: {"id": i, "change": ch, "detected_by": det}
muts = copy.deepcopy(base["mutants"])
for m in muts:
    if m["id"] == "Y12": m["change"]["when"] = {"recomputation": ["SELF_ONLY", "NOT_RUN"]}
    if m["id"] == "Y22": m["detected_by"] = ["M11", "U02"]
    if m["id"] == "Y26": m["detected_by"] = ["T09", "P01"]
    if m["id"] == "Y31": m["detected_by"] = ["I15", "P07"]
muts += [d("YA01", {"rule": "O8", "when": {"recomputation": ["NOT_RUN", "DIFFERS"]}}, []), d("YA02", {"rule": "O10", "when": {"second": ["AGREES", "UNDECIDED"]}}, []),
 *[d(f"YA{n:02d}", {"boundary_drop": b}, []) for n, b in enumerate(("B1", "B2", "B3", "B4", "B5"), 3)],
 *[d(f"YA{n:02d}", {"comparison": w}, []) for n, w in enumerate(("shared causes ignored", "unknown correlation taken as 0", "unknown correlation taken as 1", "covariance added in place of subtracted", "only the first uncertainty used", "at most in place of below"), 8)],
 d("YA14", {"code": "resolution, datasheet or calibration is copied into the uncertainty"}, ["U01", "U02", "U03", "U07"]), d("YA15", {"code": "a developer's inspection counts as independent"}, ["V02"]), d("YA16", {"code": "one inspected file stands for all"}, ["V03"]),
 d("YA17", {"code": "a fitted parameter inherits the grade of its observations"}, ["F06"]), d("YA18", {"code": "a fit without observations is shown as linked"}, ["F03", "F12"]), d("YA19", {"code": "a named device settles the origin, whatever the mode"}, ["L03", "L10"]),
 d("YA20", {"code": "every digital log is refused"}, ["L01", "L08"]), d("YA21", {"code": "a value with a physical unit is refused as mathematics"}, ["B01", "B06", "B12"]), d("YA22", {"code": "a maximum over many trials becomes an upper bound"}, ["E01", "E04"]),
 d("YA23", {"code": "a later matching run clears a differing one"}, ["P01"]), d("YA24", {"code": "a resolution removes the differing run from the report"}, ["P02"]), d("YA25", {"code": "a run without a value is dropped"}, ["P05"]), d("YA26", {"code": "conflicts are shown only at the grade conflicting"}, ["P06"]),
 d("YA27", {"code": "the predecessor of a set is not read"}, ["P08"]), d("YA28", {"code": "a fixture or an attempt completes the milestone"}, ["Z02", "Z03"]), d("YA29", {"code": "agreement hides a shared error"}, ["H14"])]
eff = {**base, "format": "rlt-rv-008/effective/1", "status": "REGISTERED UNDER DAN'S CONDITIONAL APPROVAL OF 2026-12-24, NOT IMPLEMENTED", "inputs": inputs, "rules": rules, "boundary_inputs": BIN, "boundary_rules": BRULES,
       "refusal_codes": base["refusal_codes"] + ["UNCERTAINTY_INCONSISTENT", "REPLAYED_DATA", "HISTORY_LOST"], "link_words": ["LINKED", "NOT_LINKED", "LINK_REFUSED"], "comparison_words": ["AGREES", "DISAGREES", "UNDECIDED", "NOT_COUNTED"],
       "comparison_rule": {"variance": "first² + second² - 2 Σ correlation × part_first × part_second", "agrees": "difference² < multiple² × lowest variance", "disagrees": "difference² ≥ multiple² × highest variance", "otherwise": "UNDECIDED", "zero_highest_variance": "UNDECIDED for equal values, DISAGREES otherwise", "arithmetic": "exact fractions; squares are compared, so no root is taken"},
       "milestone": {"id": "RV-DEV-014-M1", "what": "a genuine physical measurement, with raw data that RLT may inspect, reaches MEASUREMENT_DOCUMENTED or higher through the accepted stage A and stage B", "state": "OPEN, NONE HELD", "blocks": "nothing; it is reported apart from the acceptance of the software"},
       "controls": controls, "mutants": muts}
from check_amendment import derive_mutants
derive_mutants(eff)
old = {m["id"]: m for m in base["mutants"]}
delta = {"format": "rlt-rv-008/controls-001/1", "registered": "2026-12-24", "added": [c["id"] for c in new], "replaced": repl, "mutants_added": [m["id"] for m in eff["mutants"] if m["id"] not in old], "mutants_changed": [m["id"] for m in eff["mutants"] if m["id"] in old and m != old[m["id"]]], "removed": []}
for n, doc in (("effective.json", eff), ("controls-001.json", delta)): (H / n).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
