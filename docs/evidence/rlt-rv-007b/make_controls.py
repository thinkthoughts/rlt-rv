"""Writes controls.json. The expected results below are written by hand; check_registration.py compares them with the rules."""
import json
from pathlib import Path

R, C, K, REP = "REVIEWED_ARGUMENT", "CERTIFICATE_CHECKED", "KERNEL_CHECKED", "REPORTED_BY_SOURCE"
STD = ["propext", "Classical.choice", "Quot.sound"]
SUB = {"d_X": {"kind": "minimum", "domain": "integer"}, "d": {"kind": "minimum", "domain": "integer"}, "rank2": {"kind": "value", "domain": "integer"},
       "k": {"kind": "value", "domain": "integer"}, "toy": {"kind": "minimum", "domain": "integer"}, "Z7": {"kind": "census", "domain": None},
       "Z7-only-zero": {"kind": "census", "domain": None}, "cycles-all": {"kind": "census", "domain": None}, "max-x(1-x)": {"kind": "maximum", "domain": "rational"},
       "u(0,t)": {"kind": "value", "domain": "real"}, "gap10": {"kind": "value", "domain": "real"}, "2x3x5": {"kind": "value", "domain": "integer"},
       "2x3x5+1": {"kind": "value", "domain": "integer"}, "wave-error": {"kind": "value", "domain": "real"}}


def st(text):
    r, *v = text.split()
    if r in ("eq", "le", "lt", "ge", "gt"): return {"rel": r, "value": v[0]}
    if r == "in": return {"rel": "interval", "lower": {"value": v[0], "strict": "(" in v}, "upper": {"value": v[1], "strict": ")" in v}}
    if r == "approx": return {"rel": r, "value": v[0], "tolerance": v[1]}
    if r == "statistical": return {"rel": r, "lower": v[0], "upper": v[1], "confidence": v[2]}
    return {"rel": r}


def ev(i, about, states, basis, premises=(), axioms=STD, by="reviewed and recorded", strength="derive"):
    b = {"kind": basis}
    if basis == "kernel": b["axioms"] = axioms
    if basis in ("argument", "enumeration"): b["reviewed_by"] = by
    s = {"kernel": K, "certificate": C, "witness": C, "completeness-certificate": C, "argument": R, "enumeration": R, "report": REP, "computation": None}.get(basis)
    if basis == "kernel" and axioms and any("native" in a or "ofReduce" in a for a in axioms): s = C
    return {"id": i, "about": about, "states": st(states), "strength": s if strength == "derive" else strength, "basis": b, "premises": list(premises)}


# RLT-QEC-002 as accepted
COMPLETE = ev("complete", "Z7", "complete", "enumeration")
SOUND = ev("sound", "Z7", "sound", "certificate")
BOUNDARY = ev("boundaries", "Z7", "sound", "certificate")
LOWER = ev("F8", "d_X", "ge 8", "argument", ["complete", "boundaries"])
UPPER = ev("witness10", "d_X", "le 10", "witness")
LEAN = ev("base_logical_floor", "d_X", "ge 8", "report")
QEC = [COMPLETE, SOUND, BOUNDARY, LOWER, UPPER, LEAN]
RLO, RHI = ev("minor", "rank2", "ge 41", "certificate"), ev("kernel-vectors", "rank2", "le 41", "certificate")
LOWK = lambda **k: ev("F8k", "d_X", "ge 8", "kernel", **k)
OUT = []


def c(i, case, about, claim, need, items, result, reason=None, strength=None, missing=(), aside=None, **patch):
    rec = {"subjects": {s: SUB[s] for s in sorted({about, *(x["about"] for x in items)}) if s in SUB}, "claim": {"about": about, "states": st(claim), "required": need}, "evidence": items}
    rec.update(patch.get("record", {}))
    OUT.append({"id": i, "case": case, "record": rec, "expected": {"result": result, "reason": reason, "strength": strength, "missing": list(missing), "set_aside": aside or {}}})


OK, NO, EX, CF, RF = "SUFFICIENT", "INSUFFICIENT", "EXCLUDED", "CONFLICTING", "REFUSED"
A = {"complete": "OTHER_SUBJECT", "sound": "OTHER_SUBJECT", "boundaries": "OTHER_SUBJECT", "base_logical_floor": "REPORTED"}
W14 = ev("witness14", "d_X", "le 14", "witness")

# V: exact values, upper and lower bounds
c("V01", "d_X = 10 from the interval 8 to 10 (OP01)", "d_X", "eq 10", R, QEC, NO, "CONTENT", None, ["lower"], A)
c("V02", "d_X = 14 from a valid cycle of weight 14 (CE01)", "d_X", "eq 14", C, [W14], NO, "CONTENT", None, ["lower"])
c("V03", "rank = 40 from rank >= 40 (CE03)", "rank2", "eq 40", C, [ev("minor40", "rank2", "ge 40", "certificate")], NO, "CONTENT", None, ["upper"])
c("V04", "maximum of x(1-x) = 1 from an enclosure (CE08)", "max-x(1-x)", "eq 1", R, [ev("natural", "max-x(1-x)", "le 1", "argument"), ev("at0", "max-x(1-x)", "ge 0", "witness")], NO, "CONTENT", None, ["lower"])
c("V05", "d_X = 8 from the interval 8 to 10 (OP02)", "d_X", "eq 8", R, QEC, NO, "CONTENT", None, ["upper"], A)
c("V06", "rank = 41 from both halves of its certificate", "rank2", "eq 41", C, [RLO, RHI], OK, None, C)
c("V07", "d_X <= 10 from the registered cycle", "d_X", "le 10", C, [UPPER], OK, None, C)
c("V08", "d_X <= 12 from d_X <= 10: evidence may say more than the claim", "d_X", "le 12", C, [UPPER], OK, None, C)
c("V09", "d_X <= 9 from d_X <= 10", "d_X", "le 9", C, [UPPER], NO, "CONTENT", None, ["upper"])
c("V10", "d_X >= 8 from the upper bound alone", "d_X", "ge 8", R, [UPPER], NO, "CONTENT", None, ["lower"])
c("V11", "8 <= d_X <= 10 from the upper bound alone", "d_X", "in 8 10", R, [UPPER], NO, "CONTENT", None, ["lower"])
c("V12", "rank <= 45 from the exact value", "rank2", "le 45", C, [RLO, RHI], OK, None, C)
# D: strict and non-strict, integer and dense domains
c("D01", "d_X > 8 from d_X >= 8 (OP03)", "d_X", "gt 8", R, QEC, NO, "CONTENT", None, ["lower"], A)
c("D02", "d_X > 7 from d_X >= 8: the same statement for integers", "d_X", "gt 7", R, QEC, OK, None, R, (), A)
c("D03", "error < 1/4 from error <= 1/4, real", "wave-error", "lt 1/4", K, [ev("e", "wave-error", "le 1/4", "kernel")], NO, "CONTENT", None, ["upper"])
c("D04", "error <= 1/4 from error < 1/4, real", "wave-error", "le 1/4", K, [ev("e", "wave-error", "lt 1/4", "kernel")], OK, None, K)
c("D05", "rank < 41 from rank <= 41 (CE02)", "rank2", "lt 41", C, [RHI], NO, "CONTENT", None, ["upper"])
c("D06", "rank < 41 from the whole certificate", "rank2", "lt 41", C, [RLO, RHI], EX, "VALUE", C)
c("D07", "value >= 8 from value > 7, real: integer reasoning is unavailable", "u(0,t)", "ge 8", K, [ev("e", "u(0,t)", "gt 7", "kernel")], NO, "CONTENT", None, ["lower"])
c("D08", "d_X < 11 from d_X <= 10", "d_X", "lt 11", C, [UPPER], OK, None, C)
# S: soundness and completeness of a list
c("S01", "the 46 cycles are all cycles of weight <= 7", "Z7", "exact", R, [COMPLETE, SOUND], OK, None, R)
c("S02", "every listed mask is such a cycle", "Z7", "sound", C, [COMPLETE, SOUND], OK, None, C)
c("S03", "the list {0} is complete, from its soundness (CE04)", "Z7-only-zero", "complete", R, [ev("accept", "Z7-only-zero", "sound", "certificate")], NO, "CONTENT", None, ["complete"])
c("S04", "the list {0} is complete, beside a cycle it lacks", "Z7-only-zero", "complete", R, [ev("accept", "Z7-only-zero", "sound", "certificate"), ev("face", "Z7-only-zero", "incomplete", "witness")], EX, "VALUE", C)
c("S05", "the census is exact, at certificate strength", "Z7", "exact", C, [COMPLETE, SOUND], NO, "STRENGTH", R)
c("S06", "completeness from an ordinary certificate", "Z7", "complete", C, [ev("accept", "Z7", "complete", "certificate")], RF, "BASIS")
c("S07", "completeness from a completeness certificate", "Z7", "complete", C, [ev("trellis", "Z7", "complete", "completeness-certificate")], OK, None, C)
c("S08", "the census is exact, from completeness alone", "Z7", "exact", R, [COMPLETE], NO, "CONTENT", None, ["sound"])
# X: does the quantity exist?
c("X01", "smallest nontrivial cycle >= 1000 in a complex that has none (CE06)", "toy", "ge 1000", R, [ev("vacuous", "toy", "ge 1000", "enumeration")], NO, "EXISTENCE", None, ["existence"])
c("X02", "d_X >= 8 without any nontrivial cycle on record", "d_X", "ge 8", R, [COMPLETE, BOUNDARY, LOWER], NO, "EXISTENCE", None, ["existence"], {"complete": "OTHER_SUBJECT", "boundaries": "OTHER_SUBJECT"})
c("X03", "kernel-checked bound, existence by reviewed argument", "d_X", "ge 8", K, [LOWK(), ev("exists", "d_X", "exists", "argument")], NO, "STRENGTH", R)
c("X04", "a nontrivial cycle exists", "d_X", "exists", C, [UPPER], OK, None, C)
# N: numerical results
c("N01", "u(0,t) = 2 from equal floating-point numbers (CE07)", "u(0,t)", "eq 2", K, [ev("float", "u(0,t)", "approx 2 0", "computation")], NO, "CONTENT", None, ["lower", "upper"], {"float": "NUMERICAL"})
c("N02", "gap = 393/1000 from a rounded value (CE09)", "gap10", "eq 393/1000", R, [ev("mean", "gap10", "approx 393/1000 1/2000", "computation")], NO, "CONTENT", None, ["lower", "upper"], {"mean": "NUMERICAL"})
c("N03", "gap is about 393/1000, from the same value", "gap10", "approx 393/1000 1/1000", None, [ev("mean", "gap10", "approx 393/1000 1/2000", "computation")], OK, "NUMERICAL", None)
c("N04", "gap between 373/1000 and 413/1000 from a 99% interval", "gap10", "in 373/1000 413/1000", R, [ev("ci", "gap10", "statistical 373/1000 413/1000 99/100", "computation")], NO, "CONTENT", None, ["lower", "upper"], {"ci": "STATISTICAL"})
c("N05", "about 393/1000, from a coarser computation", "gap10", "approx 393/1000 1/2000", None, [ev("mean", "gap10", "approx 393/1000 1/100", "computation")], NO, "CONTENT", None, ["lower", "upper"], {"mean": "NUMERICAL"})
c("N06", "about 1/4 within 1/100, from a proved enclosure", "max-x(1-x)", "approx 1/4 1/100", None, [ev("square", "max-x(1-x)", "le 1/4", "kernel"), ev("half", "max-x(1-x)", "ge 1/4", "witness")], OK, None, C)
c("N07", "about 1/2 within 1/100, against a proved bound", "max-x(1-x)", "approx 1/2 1/100", None, [ev("square", "max-x(1-x)", "le 1/4", "kernel"), ev("float", "max-x(1-x)", "approx 1/2 1/1000", "computation")], EX, "VALUE", K, (), {"float": "NUMERICAL"})
c("N08", "a computation offered as an exact statement", "gap10", "eq 393/1000", R, [ev("mean", "gap10", "eq 393/1000", "computation")], RF, "BASIS")
c("N09", "a numerical claim that asks for a proof strength", "gap10", "approx 393/1000 1/1000", K, [ev("mean", "gap10", "approx 393/1000 1/2000", "computation")], RF, "REQUIRED")
c("N10", "about 393/1000 from a 99% interval", "gap10", "approx 393/1000 1/10", None, [ev("ci", "gap10", "statistical 373/1000 413/1000 99/100", "computation")], NO, "CONTENT", None, ["lower", "upper"], {"ci": "STATISTICAL"})
# L: strength
c("L01", "8 <= d_X <= 10, reviewed argument required (Studio RV05)", "d_X", "in 8 10", R, QEC, OK, None, R, (), A)
c("L02", "8 <= d_X <= 10, certificate required (CE11)", "d_X", "in 8 10", C, QEC, NO, "STRENGTH", R, (), A)
c("L03", "8 <= d_X <= 10, kernel proof required", "d_X", "in 8 10", K, QEC, NO, "STRENGTH", R, (), A)
c("L04", "d_X >= 8 from the upstream report (CE12)", "d_X", "ge 8", K, [LEAN, UPPER], NO, "CONTENT", None, ["lower"], {"base_logical_floor": "REPORTED"})
c("L05", "d_X >= 8 from a kernel-checked theorem and a checked cycle", "d_X", "ge 8", K, [LOWK(), UPPER], NO, "STRENGTH", C)
c("L06", "completeness of the census, certificate required (CE10)", "Z7", "complete", C, [COMPLETE, SOUND], NO, "STRENGTH", R)
c("L07", "k = 8 from a theorem that uses native_decide", "k", "eq 8", K, [ev("t", "k", "eq 8", "kernel", axioms=STD + ["K.t._native.native_decide.ax_1_1"])], NO, "STRENGTH", C)
c("L08", "k = 8 from a theorem that rests on sorryAx", "k", "eq 8", R, [ev("t", "k", "eq 8", "kernel", axioms=["sorryAx"])], NO, "CONTENT", None, ["lower", "upper"], {"t": "AXIOMS"})
c("L09", "k = 8 from a theorem whose axioms are unknown", "k", "eq 8", R, [ev("t", "k", "eq 8", "kernel", axioms=None)], NO, "CONTENT", None, ["lower", "upper"], {"t": "AXIOMS"})
c("L10", "an argument that nobody reviewed", "k", "eq 8", R, [ev("a", "k", "eq 8", "argument", by=None)], NO, "CONTENT", None, ["lower", "upper"], {"a": "UNREVIEWED"})
c("L11", "two proofs of one bound: the stronger one counts", "k", "le 8", K, [ev("a", "k", "le 8", "argument"), ev("t", "k", "le 8", "kernel")], OK, None, K)
c("L12", "a stated strength above its basis", "k", "eq 8", K, [ev("a", "k", "eq 8", "argument", strength=K)], RF, "STRENGTH_NOT_DERIVED")
c("L13", "30 = 2 x 3 x 5, kernel proof in RLT", "2x3x5", "eq 30", K, [ev("rlt", "2x3x5", "eq 30", "kernel", axioms=["ROBINSON-Q"])], OK, None, K)
# Q: the same quantity
c("Q01", "code distance >= 8 from the X sector (OP04)", "d", "ge 8", R, [COMPLETE, BOUNDARY, LOWER, UPPER], NO, "CONTENT", None, ["lower"], {"complete": "OTHER_SUBJECT", "boundaries": "OTHER_SUBJECT", "F8": "OTHER_SUBJECT", "witness10": "OTHER_SUBJECT"})
c("Q02", "every cycle, from cycles of weight <= 7 (CE05)", "cycles-all", "complete", R, [COMPLETE, BOUNDARY], NO, "CONTENT", None, ["complete"], {"complete": "OTHER_SUBJECT", "boundaries": "OTHER_SUBJECT"})
c("Q03", "2 x 3 x 5 = 31 from a theorem about 2 x 3 x 5 + 1", "2x3x5", "eq 31", K, [ev("t", "2x3x5+1", "eq 31", "kernel")], NO, "CONTENT", None, ["lower", "upper"], {"t": "OTHER_SUBJECT"})
# C: excluded claims and conflicting evidence
c("C01", "d_X = 14 beside the cycle of weight 10", "d_X", "eq 14", C, [W14, UPPER], EX, "VALUE", C)
c("C02", "2 x 3 x 5 = 31 beside the theorem for 30", "2x3x5", "eq 31", K, [ev("rlt", "2x3x5", "eq 30", "kernel", axioms=["ROBINSON-Q"])], EX, "VALUE", K)
c("C03", "a lower bound 12 and an upper bound 10", "d_X", "le 10", C, [UPPER, ev("wrong", "d_X", "ge 12", "argument")], CF, "EVIDENCE")
c("C04", "a list called complete, and an element it lacks", "Z7-only-zero", "complete", R, [ev("argued", "Z7-only-zero", "complete", "argument"), ev("face", "Z7-only-zero", "incomplete", "witness")], CF, "EVIDENCE")
c("C05", "a computation disagrees with a proof: the proof stands, the computation is listed", "2x3x5", "eq 30", K, [ev("rlt", "2x3x5", "eq 30", "kernel", axioms=["ROBINSON-Q"]), ev("float", "2x3x5", "approx 31 0", "computation")], OK, None, K, (), {"float": "NUMERICAL"})
c("C06", "d_X <= 7 against the reviewed lower bound", "d_X", "le 7", C, QEC, EX, "VALUE", R, (), A)
# P: what a result rests on
c("P01", "a kernel-checked step over a reviewed premise", "d_X", "ge 8", C, [COMPLETE, LOWK(premises=["complete"]), UPPER], NO, "STRENGTH", R, (), {"complete": "OTHER_SUBJECT"})
c("P02", "a kernel-checked step over a reported premise", "d_X", "ge 8", R, [ev("src", "Z7", "complete", "report"), LOWK(premises=["src"]), UPPER], NO, "CONTENT", None, ["lower"], {"src": "REPORTED", "F8k": "PREMISE"})
c("P03", "a kernel-checked step over a computation", "k", "eq 8", R, [ev("num", "gap10", "approx 393/1000 1/2000", "computation"), ev("t", "k", "eq 8", "kernel", ["num"])], NO, "CONTENT", None, ["lower", "upper"], {"num": "NUMERICAL", "t": "PREMISE"})
c("P04", "two statements that rest on each other", "k", "eq 8", R, [ev("a", "k", "le 8", "argument", ["b"]), ev("b", "k", "ge 8", "argument", ["a"])], RF, "PREMISE_CYCLE")
c("P05", "a premise that is missing", "k", "eq 8", R, [ev("a", "k", "eq 8", "argument", ["gone"])], RF, "PREMISE_MISSING")
# R: refused records
c("R01", "one cycle offered as the exact minimum", "d_X", "eq 10", C, [ev("w", "d_X", "eq 10", "witness")], RF, "BASIS")
c("R02", "one cycle offered as a lower bound", "d_X", "ge 10", C, [ev("w", "d_X", "ge 10", "witness")], RF, "BASIS")
c("R03", "two entries with one id", "k", "eq 8", C, [ev("a", "k", "le 8", "certificate"), ev("a", "k", "ge 8", "certificate")], RF, "DUPLICATE_ID")
c("R04", "an unknown field in the record", "k", "eq 8", C, [ev("a", "k", "eq 8", "certificate")], RF, "UNKNOWN_FIELD", record={"note": "exact"})
c("R05", "a decimal value", "gap10", "eq 0.393", R, [ev("a", "gap10", "eq 393/1000", "argument")], RF, "VALUE")
c("R06", "NaN", "gap10", "approx NaN 0", None, [ev("m", "gap10", "approx 393/1000 0", "computation")], RF, "VALUE")
c("R07", "a claim that no value meets", "d_X", "in 9 8", R, [UPPER], RF, "EMPTY_STATEMENT")
c("R08", "8 < d_X < 9 for an integer", "d_X", "in 8 9 ( )", R, [UPPER], RF, "EMPTY_STATEMENT")
c("R09", "no evidence at all", "k", "eq 8", R, [], NO, "CONTENT", None, ["lower", "upper"])
c("R10", "a claim without a required strength", "k", "eq 8", None, [ev("a", "k", "eq 8", "certificate")], RF, "REQUIRED")

MUTANTS = {"direction": "a bound counts as an exact value", "strict": "strict and non-strict are the same", "always-integer": "every quantity is treated as an integer",
           "half": "one covered side is enough", "sound-is-complete": "a sound list counts as complete", "census-certificate": "any certificate shows completeness",
           "vacuous": "existence is never asked for", "numerical": "a computation within its tolerance shows an exact value", "statistical": "a confidence interval counts as an enclosure",
           "strongest-part": "a combination takes its strongest part", "ignore-required": "the required strength is ignored", "reported": "a report counts as a reviewed argument",
           "unreviewed": "an unreviewed argument counts", "compiler": "compiler-trusting axioms are ignored", "axioms": "unknown axioms are ignored", "premises": "premises are ignored",
           "subject": "evidence about another quantity counts", "exclusion": "an excluded claim is only insufficient", "conflict": "conflicting evidence goes unnoticed",
           "witness": "one example can state any bound", "weakest-only": "the stronger of two proofs is lost"}
INTERFACE = [
    ("I01", "a record whose evidence file differs from its stated SHA-256", "REFUSED, DIGEST"),
    ("I02", "an evidence path that leaves the record's folder, directly or by a link", "REFUSED, PATH"),
    ("I03", "a JSON key given twice, at any depth", "REFUSED, DUPLICATE_KEY"),
    ("I04", "a missing or unknown schema label", "REFUSED, SCHEMA"),
    ("I05", "each of the 79 controls with its evidence in reverse order", "the same result, reason, strength and missing parts"),
    ("I06", "the checker is killed before its report is complete", "no result; exit status alone settles nothing"),
    ("I07", "each of the five results", "exit 0 with a complete report that names the record's SHA-256 and the checker's version"),
    ("I08", "a record of 10,001 entries, or a number of 1,001 digits", "REFUSED, LIMIT"),
    ("I09", "every report", "lists each statement as read by a person, with name and checked: false, and correspondence: NOT_ASSESSED"),
    ("I10", "a report whose evidence says more than the claim", "SUFFICIENT with says_more: true; the word FAITHFUL appears nowhere"),
    ("I11", "a computation that disagrees with the proved values", "listed under disagreements; the result is unchanged"),
    ("I12", "accepted code: src, sdk, studio, spec, tests, formal", "byte-identical at the base; no accepted module imports the new one; existing suites give the same results")]
DETECT = json.loads((Path(__file__).parent / "mutants-detected.json").read_text()) if (Path(__file__).parent / "mutants-detected.json").exists() else {}
doc = {"format": "rlt-rv-007b/controls/1", "registered": "2026-12-24", "status": "REGISTERED FOR REVIEW, NOT IMPLEMENTED", "base": "5b8a95e3541be478cee18e3a52305681daa41641",
       "controls": OUT, "interface_controls": [{"id": i, "case": a, "expected": b, "state": "NOT_RUN"} for i, a, b in INTERFACE], "mutants": [{"id": f"M{n:02d}", "wrong_rule": k, "text": v, "detected_by": DETECT.get(k, [])} for n, (k, v) in enumerate(MUTANTS.items(), 1)]}
(Path(__file__).parent / "controls.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
print(len(OUT), "controls,", len(INTERFACE), "interface controls,", len(MUTANTS), "mutants")
