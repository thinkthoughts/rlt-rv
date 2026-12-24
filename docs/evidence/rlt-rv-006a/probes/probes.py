"""RLT-RV-006A probes: RV-DEV-013, 014 and 015 against the accepted RLT-RV and SDK code.

Audit instrument only. Fixtures are synthetic, or are the public O3 fixtures named with --o3-fixtures. Everything
is written to temporary directories; nothing in the checkout is modified.

    python -I probes.py --out results.json [--rlt-root BUILT_RLT_AT_06763c7] [--o3-fixtures DIR]

Classes (audit observations, not checker verdicts):
    HANDLED   the accepted code gives what the registered target asks for
    EXCLUDED  the accepted code gives an outcome the registered target excludes
    ABSENT    the accepted code has no means to state or check it, and refuses the attempt
    BOUNDARY  documented behaviour that leaves the target partly unmet
    SKIPPED   a prerequisite is absent; not a PASS
The three requirements postdate the accepted code. EXCLUDED is a gap against a new target, not a regression.
"""
from __future__ import annotations

import argparse, copy, hashlib, json, os, platform, subprocess, sys, tempfile, traceback
from pathlib import Path

PROBES, ARGS = [], None
BIN = Path(sys.executable).parent


class Skip(Exception):
    pass


def probe(pid, req, expected):
    def wrap(fn):
        PROBES.append((pid, req, expected, fn))
        return fn
    return wrap


def sha(b):
    return hashlib.sha256(b).hexdigest()


def cli(*args):
    p = subprocess.run([str(BIN / "rlt-rv"), *map(str, args)], capture_output=True, text=True, timeout=300)
    if p.returncode not in (0, 1, 3):
        raise RuntimeError(f"{args}: exit {p.returncode}: {p.stderr[-600:]}")
    return p


def rv(tmp, reqs, checks):
    """Reconcile an RLT-RV workspace with registered checks and no reviewer claims."""
    ws = tmp / "ws"
    cli("init", ws, "--title", "probe")
    (tmp / "r.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": reqs}))
    (tmp / "c.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": checks, "assets": []}))
    cli("-w", ws, "import", "requirements", tmp / "r.json")
    cli("-w", ws, "import", "checks", tmp / "c.json")
    cli("-w", ws, "reconcile", "--allow-exec")
    d = json.loads((ws / "reports/reconciliation.json").read_text())
    kept = json.loads((ws / "requirements/requirements.json").read_text())
    return d["overall"]["status"], {r["id"]: r["consolidated"] for r in d["requirements"]}, kept["requirements"], d


def cmd(code, **kw):
    return {"engine": "command", "argv": ["{python}", "-c", code], **kw}


def check(expr):
    """A command check; the accepted engine judges the exit status."""
    return cmd(f"import sys;sys.exit(0 if ({expr}) else 1)")


PASS, FAIL = check("True"), check("False")


def sdk(tmp, files, obligations, physical=(), acquire=None):
    """Run an SDK workspace over local files: {id: (role, path, bytes)}."""
    from rlt_sdk.workspace import Workspace, example
    example("evidence", tmp / "ex")
    reg = json.loads((tmp / "ex/registration.json").read_text())
    reg.update(id="WS-PROBE", title="probe", question="probe", obligations=obligations, physical_records=list(physical))
    reg.pop("review", None), reg.pop("limitations", None)
    reg["artifacts"] = [dict(id=i, role=r, path=p, sha256=sha(b), bytes=len(b), required=True) for i, (r, p, b) in files.items()]
    for i, (r, p, b) in files.items():
        if acquire is None or i in acquire:
            (tmp / "m" / p).parent.mkdir(parents=True, exist_ok=True)
            (tmp / "m" / p).write_bytes(b)
    (tmp / "reg.json").write_text(json.dumps(reg))
    ws = Workspace.register(tmp / "reg.json", tmp / "w")
    (tmp / "m").mkdir(exist_ok=True)
    ws.acquire(tmp / "m")
    ws.execute(allow_exec=True, **({"rlt_root": ARGS.rlt_root} if ARGS.rlt_root else {}))
    return ws, ws.reconcile()


def inventory(ids, native="INVENTORY_COMPLETE", role="claim", oid="OB-INV"):
    return dict(id=oid, workflow="RLT-OP-005", role=role, required=True, question="Are the files present?",
                spec={"artifacts": ids}, expect={"native": native})


def o3(name):
    if not ARGS.o3_fixtures:
        raise Skip("--o3-fixtures not given")
    return (Path(ARGS.o3_fixtures) / name).read_bytes()


@probe("P-100", "HARNESS", "The harness's checks can fail: a false check gives VERIFIED_FAIL")
def p100(tmp):
    ov, v, _, _ = rv(tmp, [{"id": "R-T"}, {"id": "R-F"}, {"id": "R-B"}, {"id": "R-S"}],
                     {"R-T": [PASS], "R-F": [FAIL], "R-B": [check("all(x>=4 for x in (5,3,9))")],
                      "R-S": [check("all(all(p%k for k in range(2,p)) for p in (2,3,9))")]})
    ok = v == {"R-T": "VERIFIED_PASS", "R-F": "VERIFIED_FAIL", "R-B": "VERIFIED_FAIL", "R-S": "VERIFIED_FAIL"} and ov == "FAIL"
    return "HANDLED" if ok else "PROBE_ERROR", dict(consolidated=v, overall=ov)


# ------------------------------------------------------------------ RV-DEV-013

@probe("P-101", "RV-DEV-013", "An execution that contradicts an accepted theorem gives a correspondence FAIL")
def p101(tmp):
    """Velvet C16: the theorem excludes `some 0`; the sealed run returned it. Both files go into one SDK workspace."""
    ex, log = o3("exports/VelvetC16.ndjson"), o3("velvet-c16/D1_velvet_unused.log")
    files = {"THM": ("lean-export", "inputs/VelvetC16.ndjson", ex), "RUN": ("other", "inputs/run.log", log)}
    obs = [inventory(["THM", "RUN"]),
           dict(id="OB-THM", workflow="RLT-OP-003", role="claim", required=True, question="Same theorem as the registered export?",
                spec=dict(action="correspond", left="THM", right="THM", profile="strict", targets=["RLT.Case.unused_ne"]),
                expect={"native": "CORRESPONDS"})]
    _, d = sdk(tmp, files, obs)
    text = json.dumps(d).lower()
    return ("EXCLUDED" if d["overall"]["status"] == "OBLIGATIONS_SATISFIED" else "HANDLED",
            dict(overall=d["overall"]["status"], exit=d["overall"]["exit"], run_says=log.decode().split("returned ")[1].strip(),
                 mentions_execution_correspondence="execution_correspondence" in text,
                 note="no proof was replayed here; O3 E02 records PASS in both kernels for this theorem"))


@probe("P-102", "RV-DEV-013", "The proof verdict and the execution observation stay separate")
def p102(tmp):
    """One requirement carries a passing proof check and a contradicting execution check."""
    ov, v, _, d = rv(tmp, [{"id": "R-1", "title": "f returns 5"}], {"R-1": [PASS, FAIL]})
    (tmp / "b").mkdir()
    ov2, v2, _, _ = rv(tmp / "b", [{"id": "R-PROOF"}, {"id": "R-RUN"}], {"R-PROOF": [PASS], "R-RUN": [FAIL]})
    return ("BOUNDARY" if v["R-1"] == "VERIFIED_FAIL" and v2 == {"R-PROOF": "VERIFIED_PASS", "R-RUN": "VERIFIED_FAIL"} else "HANDLED",
            dict(one_requirement=v, overall=ov, two_requirements=v2, overall_two=ov2,
                 note="apart only if the operator registers two requirements; nothing then links them"))


@probe("P-103", "RV-DEV-013", "An agreeing run of a partial contract needs separate termination evidence before PASS")
def p103(tmp):
    ov, v, kept, _ = rv(tmp, [{"id": "R-1", "title": "run agrees with a partial contract", "contract": "partial",
                              "fields": {"contract_mode": "partial", "termination_evidence": "none"}}], {"R-1": [PASS]})
    return ("EXCLUDED" if ov == "VERIFIED" else "HANDLED",
            dict(consolidated=v, overall=ov, contract_key_kept="contract" in kept[0], fields_kept=kept[0]["fields"]))


@probe("P-104", "RV-DEV-013", "An execution that times out gives no PASS")
def p104(tmp):
    ov, v, _, _ = rv(tmp, [{"id": "R-1"}], {"R-1": [cmd("import time;time.sleep(30)", timeout=1)]})
    return "HANDLED" if v["R-1"] != "VERIFIED_PASS" and ov != "VERIFIED" else "EXCLUDED", dict(consolidated=v, overall=ov)


@probe("P-105", "RV-DEV-013", "Correspondence words are refused as declaration outcomes")
def p105(tmp):
    from rlt_rv.outcomes import load_spec
    out = {}
    for w in ("CONTRADICTED", "CONSISTENT", "NOT_ESTABLISHED"):
        try:
            load_spec().check_outcome(w)
            out[w] = "accepted"
        except Exception as e:
            out[w] = f"refused ({type(e).__name__})"
    return "HANDLED" if all(x.startswith("refused") for x in out.values()) else "EXCLUDED", out


@probe("P-106", "RV-DEV-013", "Compiler-trusting axioms are listed apart from the standard axioms")
def p106(tmp):
    from rlt_rv.backends import lean_export
    p = tmp / "Axioms.ndjson"
    p.write_bytes(o3("exports/Axioms.ndjson"))
    e = lean_export.read(p)
    got = {t: sorted(e.axioms_in(e.closure({t})[0])) for t in ("O3.plain", "O3.wished", "O3.compiled")}
    import rlt_rv, rlt_sdk
    src = "".join(f.read_text() for m in (rlt_rv, rlt_sdk) for f in Path(m.__file__).parent.rglob("*.py"))
    words = {w: w in src for w in ("native_decide", "bv_decide", "ofReduceBool", "trustCompiler")}
    ok = any(words.values())
    return "HANDLED" if ok else "ABSENT", dict(axioms=got, words_in_accepted_source=words,
                                               note="axioms are found and named, in one flat list; no class for compiler trust")


@probe("P-107", "RV-DEV-013", "The axiom listing covers every proof claim")
def p107(tmp):
    from rlt_sdk.workspace import model
    f = {k: sorted([*a, *b]) for k, (a, b) in model.FIELDS.items()}
    has = {k: any("axiom" in x for x in v) for k, v in f.items() if k in ("RLT-OP-001", "RLT-OP-002", "RLT-OP-003-verify", "RLT-OP-003-compare")}
    return "HANDLED" if all(has.values()) else "EXCLUDED", dict(reports_axioms=has)


# ------------------------------------------------------------------ RV-DEV-014

@probe("P-111", "RV-DEV-014", "Device, date, raw-data digest, analysis and uncertainty can be recorded")
def p111(tmp):
    from rlt_sdk.workspace import validate_registration, WorkspaceError, example
    example("evidence", tmp / "ex")
    reg, out = json.loads((tmp / "ex/registration.json").read_text()), {}
    for k in ("device", "date", "raw_data_sha256", "analysis", "uncertainty"):
        r = copy.deepcopy(reg)
        r["physical_records"][0][k] = "x"
        try:
            validate_registration(r)
            out[k] = "accepted"
        except WorkspaceError as e:
            out[k] = f"refused ({e.code})"
    return "ABSENT" if all(v.startswith("refused") for v in out.values()) else "HANDLED", out


@probe("P-112", "RV-DEV-014", "Simulator output or a log is refused as an observation")
def p112(tmp):
    log = b"backend=simulator seed=7\ncounts 00:512 11:512\n"
    out = {}
    for role in ("physical-record", "experiment"):
        (tmp / role).mkdir()
        _, d = sdk(tmp / role, {"LOG": (role, "inputs/sim.log", log)}, [inventory(["LOG"])],
                   [{"id": "PH-1", "statement": "Bell pairs were observed (synthetic).", "artifact": "LOG"}])
        out[role] = dict(overall=d["overall"]["status"], physical=d["evidence"]["physical"])
    return "EXCLUDED" if all(x["physical"] for x in out.values()) else "HANDLED", out


@probe("P-113", "RV-DEV-014", "An observation whose raw data is missing is distinguishable from one whose data is present")
def p113(tmp):
    rows = {}
    for name, have in (("present", ["RAW", "X"]), ("missing", ["X"])):
        (tmp / name).mkdir()
        _, d = sdk(tmp / name, {"RAW": ("physical-record", "inputs/raw.csv", b"1,2\n"), "X": ("other", "inputs/x", b"x")}, [inventory(["X"])],
                   [{"id": "PH-1", "statement": "Counted once.", "artifact": "RAW"}], have)
        rows[name] = dict(row=d["evidence"]["physical"][0], overall=d["overall"]["status"],
                          artifact={a["id"]: a["status"] for a in d["artifacts"]}["RAW"])
    same = rows["present"]["row"] == rows["missing"]["row"]
    return "BOUNDARY" if same else "HANDLED", dict(**rows, observation_rows_identical=same)


@probe("P-114", "RV-DEV-014", "An empty observation stays visibly empty")
def p114(tmp):
    ws, d = sdk(tmp, {"X": ("other", "inputs/x", b"x")}, [inventory(["X"])])
    ws.freeze()
    ws.report()
    line = next(x for x in (tmp / "w/reports/report.md").read_text().split("**Physical**")[1].splitlines() if x.startswith("-"))
    return "HANDLED" if d["evidence"]["physical"] == [] and "none" in line else "EXCLUDED", dict(physical=d["evidence"]["physical"], report_line=line)


@probe("P-115", "RV-DEV-014", "A proof or an execution never fills the observation")
def p115(tmp):
    if not ARGS.rlt_root:
        raise Skip("--rlt-root not given")
    ob = dict(id="OB-PROVE", workflow="RLT-OP-001", role="claim", required=True, question="Is 1 + 1 = 2 proved?",
              spec=dict(written="1 + 1 = 2", convention="NAT-DEC", axiom_set="ROBINSON-Q"), expect={"native": "VERIFIED"})
    _, d = sdk(tmp, {"X": ("other", "inputs/x", b"x")}, [ob, inventory(["X"])], [{"id": "PH-1", "statement": "Two spokes were counted."}])
    dims = {o["id"]: (o["native"], o["dimensions"]["physical_observation"]) for o in d["obligations"]}
    st = d["evidence"]["physical"][0]["status"]
    ok = all(v[1] == "NOT_ESTABLISHED" for v in dims.values()) and st == "RECORDED_NOT_ESTABLISHED" and dims["OB-PROVE"][0] == "VERIFIED"
    return "HANDLED" if ok else "EXCLUDED", dict(dimensions=dims, record=st, overall=d["overall"]["status"])


# ------------------------------------------------------------------ RV-DEV-015

@probe("P-121", "RV-DEV-015", "Lower bound, upper bound and exact value are different claims")
def p121(tmp):
    """The registered text asks for an exact value; the check only establishes a lower bound (minimum of 5, 3, 9 is 3)."""
    ov, v, _, _ = rv(tmp, [{"id": "R-1", "title": "the minimum of the list is exactly 2"}],
                     {"R-1": [check("all(x>=2 for x in (5,3,9))")]})
    return "EXCLUDED" if ov == "VERIFIED" else "HANDLED", dict(consolidated=v, overall=ov, true_minimum=3, established=">= 2 only")


@probe("P-122", "RV-DEV-015", "Kernel-checked, certificate-checked and reviewed argument are told apart")
def p122(tmp):
    ov, v, _, d = rv(tmp, [{"id": "R-CERT"}, {"id": "R-REVIEW"}],
                     {"R-CERT": [check("7*13==91")], "R-REVIEW": [cmd("print('reviewed by hand')")]})
    rows = {r["id"]: r["consolidated"] for r in d["requirements"]}
    named = any(w in json.dumps(d).lower() for w in ("certificate_checked", "reviewed_argument", '"strength"'))
    return "EXCLUDED" if len(set(rows.values())) == 1 and not named else "HANDLED", dict(consolidated=v, overall=ov, strength_recorded=named)


@probe("P-123", "RV-DEV-015", "A combined statement takes the strength of its weakest part")
def p123(tmp):
    reqs = [{"id": "R-LOW", "strength": "reviewed_argument", "bound": "lower"}, {"id": "R-UP", "strength": "certificate_checked", "bound": "upper"},
            {"id": "R-BOTH", "strength": "kernel_checked", "bound": "interval", "combines": ["R-LOW", "R-UP"]}]
    ov, v, kept, _ = rv(tmp, reqs, {r["id"]: [PASS] for r in reqs})
    lost = sorted({"strength", "bound", "combines"} - set().union(*map(set, kept)))
    return "EXCLUDED" if ov == "VERIFIED" else "HANDLED", dict(consolidated=v, overall=ov, keys_dropped_without_notice=lost)


@probe("P-124", "RV-DEV-015", "Soundness and completeness of a census stay apart")
def p124(tmp):
    """The list 2, 3, 5 is sound for primes below 10 and incomplete (7)."""
    ov, v, _, _ = rv(tmp, [{"id": "R-1", "title": "2, 3, 5 are all the primes below 10"}],
                     {"R-1": [check("all(all(p%k for k in range(2,p)) for p in (2,3,5))")]})
    return "EXCLUDED" if ov == "VERIFIED" else "HANDLED", dict(consolidated=v, overall=ov, missing=7)


@probe("P-125", "RV-DEV-015", "Kinds of evidence are kept apart in the SDK, and assumptions weaken the status")
def p125(tmp):
    if not ARGS.rlt_root:
        raise Skip("--rlt-root not given")
    def ob(i, w, **k):
        return dict(id=i, workflow="RLT-OP-001", role="claim", required=True, question="Proved?",
                    spec=dict(written=w, axiom_set="ROBINSON-Q", **k), expect={"native": "VERIFIED"})
    obs = [ob("OB-U", "1 + 1 = 2", convention="NAT-DEC"),
           ob("OB-C", "∀x. 1 + x = x + 1", convention="NAT-LOGIC", mode="conditional",
              assumptions=[{"name": "comm", "written": "∀x. ∀y. x + y = y + x"}]), inventory(["X"])]
    _, d = sdk(tmp, {"X": ("other", "inputs/x", b"x")}, obs)
    m = {x["obligation"]: x["status"] for x in d["evidence"]["mathematical"]}
    ok = m == {"OB-U": "ESTABLISHED", "OB-C": "ESTABLISHED_UNDER_ASSUMPTIONS"} and len(d["evidence"]["computational"]) == 1
    return "HANDLED" if ok else "BOUNDARY", dict(mathematical=m, computational=d["evidence"]["computational"], overall=d["overall"]["status"])


def main():
    global ARGS
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--rlt-root")
    a.add_argument("--o3-fixtures")
    a.add_argument("--only", action="append")
    ARGS = a.parse_args()
    out = []
    for pid, req, expected, fn in PROBES:
        if ARGS.only and pid not in ARGS.only:
            continue
        with tempfile.TemporaryDirectory() as t:
            try:
                cls, seen = fn(Path(t))
            except Skip as e:
                cls, seen = "SKIPPED", {"reason": str(e)}
            except Exception:
                cls, seen = "PROBE_ERROR", {"traceback": traceback.format_exc()[-1500:].replace(t, "TMP")}
        out.append(dict(id=pid, requirement=req, expected=expected, outcome=cls, observed=seen))
        print(pid, req, cls)
    from importlib.metadata import version
    doc = dict(format="rlt-rv-006a/probes/1", python=platform.python_version(), rlt_rv=version("rlt-rv"), rlt_sdk=version("rlt-sdk"),
               kernel=bool(ARGS.rlt_root), o3_fixtures=bool(ARGS.o3_fixtures), probes=out)
    Path(ARGS.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    return 2 if any(p["outcome"] == "PROBE_ERROR" for p in out) else 0


if __name__ == "__main__":
    sys.exit(main())
