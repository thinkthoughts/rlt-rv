"""Developer demonstrations for the adjudication of A07, D10 and K03, run against an unchanged checkout of the candidate.

    python -B deviation_demonstrations.py CHECKOUT      # CHECKOUT at ddc92bc129598c18226c4cfd149d57b24615c6d5

These were written after the results were known. They are neither registered controls nor reviewer challenges.
"""
import collections
import dataclasses
import json
import subprocess
import sys
from pathlib import Path
from unittest import mock

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "src")]
from rlt_rv.backends import engines  # noqa: E402
from rlt_rv.correspondence.result import ResultError, _validate  # noqa: E402
from rlt_rv.execution import caller  # noqa: E402
from rlt_rv.outcomes import SpecError, load_spec  # noqa: E402
from tests import test_execution_caller as C  # noqa: E402
from tests import test_execution_correspondence as B  # noqa: E402

E, out = C.Env(), {"candidate": subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()}


def show(o):
    return {"kind": o.kind, "verdict": o.verdict, "code": o.code}


def rejects(f, *a) -> bool:
    try:
        f(*a)
    except (SpecError, ResultError, TypeError):
        return True
    return False


# ---------------------------------------------------------------- A07
def engine_timeout():
    b = B.count()
    b.outcome("O3.count_five", "TIMEOUT")
    return b


def run_timeout():
    b = B.count()
    run = b.claim["cases"][0]["run"]
    run["status"] = "TIMEOUT"
    run.pop("printed", None)
    return b


C.BOXES.update(engine_timeout=engine_timeout, run_timeout=run_timeout)
late = E.stand_in(finish="time.sleep(60)", timeout=0.5)
engine, recorded = E.checker(kind="engine_timeout"), E.checker(kind="run_timeout")
schemas = sorted({p.name: p for d in ("sdk/src", "studio/src", "spec") for p in (root / d).rglob("*.schema.json")}.values())
accepted = []
for p in schemas:
    s = json.loads(p.read_text(encoding="utf-8"))
    try:
        _validate(json.loads(json.dumps(dataclasses.asdict(late))), s, s, p.name)
        accepted.append(p.name)
    except ResultError:
        pass
out["A07"] = {
    "three_events_named_TIMEOUT": {
        "the checker itself ran out of time": show(late),
        "a kernel engine ran out of time on the theorem": {**show(engine), "closure_outcomes": engine.report["result"]["proof"]["closure_outcomes"], "rule": engine.report["result"]["cases"][0]["rule"]},
        "the recorded program run was out of time": {**show(recorded), "run_status": recorded.report["result"]["cases"][0]["run_status"], "rule": recorded.report["result"]["cases"][0]["rule"]}},
    "the_whole_outcome_given_to_accepted_code": {
        "specification.check_outcome rejects it": rejects(load_spec().check_outcome, late), "engines.cell rejects it": rejects(engines.cell, late),
        "accepted schemas tried with its JSON form": len(schemas), "schemas that accept it": accepted},
    "the_bare_word_given_to_accepted_code": {"specification.check_outcome rejects 'TIMEOUT'": rejects(load_spec().check_outcome, late.code)},
    "specification_text": json.loads((root / "src/rlt_rv/data/verification-outcomes-1.0.0.json").read_text(encoding="utf-8"))["outcomes"]["TIMEOUT"],
}

# ---------------------------------------------------------------- D10
CHECKED = C.EDITS["D10"][0]
d10 = E.stand_in(CHECKED)
real = caller._validate
with mock.patch.object(caller, "_validate", lambda part, s, r, name: None if name == "correspondence-2" else real(part, s, r, name)):
    later = E.stand_in(CHECKED)
text = E.stand_in("doc['result']['reading']['text'] = 'another reading'; inner()")
out["D10"] = {
    "observed": {**show(d10), "detail": d10.detail}, "with the inner schema check left out": {**show(later), "detail": later.detail},
    "for comparison, a schema-valid change of the reading's text": {**show(text), "detail": text.detail}}

# ---------------------------------------------------------------- K03
f = C.side_file("legacy.json")
killed = C.direct(E, "half_written()", "check", C.registered("agree")[0], "--out", f)
whole = C.side_file("whole.json")
C.direct(E, "", "check", C.registered("agree")[0], "--out", whole)
data, codes = C.template("agree").read_bytes(), collections.Counter()
for n in range(len(data) + 1):
    try:
        caller._parse(data[:n])
        codes[f"complete JSON document, cut by {len(data) - n} byte(s)"] += 1
    except caller.Failure as exc:
        codes[exc.code] += 1
put = "import shutil; shutil.copy(%r, place)"
out["K03"] = {
    "older command killed while writing": {"signal": -killed.returncode, "bytes left": f.stat().st_size},
    "that partial file at the report path": show(E.stand_in(finish=put % str(f))),
    "a complete file of the older command at the report path": show(E.stand_in(finish=put % str(whole))),
    "a report of the new command cut at every length": dict(sorted(codes.items())),
    "the new command killed while writing leaves a file": not C.leaves_nothing(E, "half_written()"),
    "nothing in src, sdk or studio starts the checker or reads its status, apart from the caller": C.AA10(E)}
print(json.dumps(out, indent=1, ensure_ascii=False))
