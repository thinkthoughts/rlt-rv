"""RV-DEV-016 probes: native Lean, OxiLean and Nanoda, against the accepted RLT-RV code at 5b8a95e.

Assessment instrument only. It implements nothing of RV-DEV-016 and changes no accepted file. All work happens in
temporary directories.

    python -I probes.py --lean DIR_4.35.0 --lean DIR_4.37.1 --oxilean EXE --oxilean-provenance JSON --nanoda EXE --accepted CHECKOUT_5b8a95e --out results.json

Classes (observations, never checker verdicts):
    HANDLED   today's behaviour already meets the registered target
    EXCLUDED  today's behaviour gives an outcome that the target excludes
    BOUNDARY  documented behaviour that leaves the target partly unmet
    ABSENT    the accepted code has no means to state or check it
    FACT      a property of the tools that the design must respect
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"
ap = argparse.ArgumentParser()
ap.add_argument("--lean", action="append", required=True)
for k in ("--accepted", "--oxilean", "--oxilean-provenance", "--nanoda", "--out"):
    ap.add_argument(k, required=True)
A = ap.parse_args()
os.environ["RLT_SDK_OXILEAN_VERIFY"], os.environ["RLT_SDK_OXILEAN_PROVENANCE"] = A.oxilean, A.oxilean_provenance
from rlt_rv.backends import engines as E, lean_export as L
from rlt_sdk.lean_backends import OxiLean, statement_digest

BIN, T = Path(sys.executable).parent, "Rv.target"
NAMES = [p.stem for p in sorted(FIX.glob("*.lean"))]
TARGETS = {"Forged": ["Rv.anything"], "Heavy": ["Rv.pow", "Rv.big", "Rv.str"],
           "Rec": ["Rv.structural_eq", "Rv.wf_self", "Rv.fix_self", "Rv.slow_eq", "Rv.part_self"]}
OUT = []


def note(pid, cls, question, observed):
    OUT.append({"id": pid, "class": cls, "question": question, "observed": observed})
    print(pid, cls, json.dumps(observed)[:200], flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def env(lean, **kw):
    return {"PATH": f"{lean}/bin:{BIN}:/usr/bin:/bin", "HOME": str(TMP), "LANG": "C.UTF-8", **kw}


def run(argv, cwd, lean, **kw):
    p = subprocess.run([str(a) for a in argv], cwd=cwd, env=env(lean, **kw), capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout, p.stderr


def rv(cwd, lean, *a):
    return run([BIN / "rlt-rv", *a], cwd, lean)


def workspace(d, lean, checks, files):
    """An accepted RLT-RV workspace with one Lake project; returns a function that reconciles it."""
    ws = d / "ws"
    rv(d, lean, "init", ws, "--title", "probe")
    pr = ws / "proj"
    pr.mkdir()
    (pr / "lakefile.toml").write_text('name = "probe"\n')
    for f in files:
        shutil.copy(FIX / f"{f}.lean", pr)
    (d / "r.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": [{"id": r} for r in checks]}))
    (d / "c.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "assets": [], "checks": {r: [c] for r, c in checks.items()}}))
    for k in ("requirements", "checks"):
        c, o, e = rv(d, lean, "-w", ws, "import", k, d / f"{k[0]}.json")
        assert c == 0, o + e

    def go(*flags, using=lean):
        c, o, e = rv(d, using, "-w", ws, "reconcile", "--allow-exec", *flags)
        doc = json.loads((ws / "reports/reconciliation.json").read_text())
        res = json.loads((ws / "independent/results.json").read_text())["results"]
        return doc["overall"]["status"], {r["id"]: r["consolidated"] for r in doc["requirements"]}, {k: v["runs"][0] for k, v in res.items()}
    return pr, go


TMP = Path(tempfile.mkdtemp())
LEANS = [str(Path(x).resolve()) for x in A.lean]
VER = {x: run([f"{x}/bin/lean", "--version"], TMP, x)[1].split("version ")[1].split(",")[0] for x in LEANS}
NEW = LEANS[-1]

# --- the accepted `lean` engine -------------------------------------------------------------------
chk = lambda f, **kw: {"engine": "lean", "project": "proj", "file": f"{f}.lean", **kw}
d = Path(tempfile.mkdtemp(dir=TMP))
CASES = ["Good", "Empty", "Renamed", "Changed", "Redefined", "Sorry", "QuietSorry", "Axiom", "Native", "Bad", "Forged"]
checks = {f"R-{c}": chk(c) for c in CASES}
checks["R-ForgedText"] = chk("ForgedText", expect_stdout="'Rv.target' does not depend on any axioms")
pr, go = workspace(d, NEW, checks, CASES + ["ForgedText"])
ov, con, runs = go()
st = {k[2:]: v["status"] for k, v in runs.items()}
note("N01", "HANDLED" if (st["Good"], st["Bad"], st["Sorry"]) == ("PASS", "FAIL", "FAIL") else "PROBE_ERROR", "Does the accepted engine accept a good file, refuse a broken one and see an ordinary sorry?", {k: st[k] for k in ("Good", "Bad", "Sorry")})
note("N02", "ABSENT", "Does its result name the theorem, its axioms or the Lean version?", {"detail": runs["R-Good"]["detail"], "evidence": runs["R-Good"].get("evidence"), "environment": runs["R-Good"]["binding"]["environment"]})
for i, (c, q) in enumerate([("Empty", "a file with no theorem at all"), ("Renamed", "the theorem under another name"), ("Changed", "another statement under the same name"),
                            ("Redefined", "the same statement over a changed definition"), ("QuietSorry", "sorry with its warning switched off"), ("Axiom", "a declared axiom that assumes the claim"),
                            ("Native", "a proof by native_decide, which trusts compiled code"), ("Forged", "a false theorem added without a kernel check"), ("ForgedText", "a printed line that imitates #print axioms")], 3):
    note(f"N{i:02}", "EXCLUDED" if st[c] == "PASS" else "HANDLED", f"Accepted engine on {q}", {"status": st[c], "consolidated": con[f"R-{c}"]})

d = Path(tempfile.mkdtemp(dir=TMP))
pr, go = workspace(d, NEW, {"R": chk("UsesDep")}, ["UsesDep", "Dep"])
run(["lean", "-o", "Dep.olean", "Dep.lean"], pr, NEW)
os.environ["LEAN_PATH"] = str(pr)
_env = env
env = lambda lean, **kw: _env(lean, LEAN_PATH=str(pr), **kw)
first = go()
(pr / "Dep.lean").write_text("def Dep.value : Nat := 2\n")
run(["lean", "-o", "Dep.olean", "Dep.lean"], pr, NEW)
cached, fresh = go("--cached"), go()
note("N12", "BOUNDARY" if cached[2]["R"]["status"] == "PASS" and fresh[2]["R"]["status"] == "FAIL" else "HANDLED", "After an imported module changes, is a stored result reused?", {"first": first[2]["R"]["status"], "cached": [cached[2]["R"]["status"], cached[2]["R"]["provenance"], cached[0]], "fresh": fresh[2]["R"]["status"]})
env = _env
d = Path(tempfile.mkdtemp(dir=TMP))
pr, go = workspace(d, NEW, {"R": chk("Good")}, ["Good"])
go()
other = go("--cached", using=LEANS[0])
note("N13", "BOUNDARY" if other[2]["R"]["provenance"] == "cached" else "HANDLED", "After the Lean version changes, is a stored result reused?", {"provenance": other[2]["R"]["provenance"], "overall": other[0]})

# --- the native tools -----------------------------------------------------------------------------
W = {}
for x in LEANS:
    w = W[x] = Path(tempfile.mkdtemp(dir=TMP))
    row = {}
    for m in NAMES:
        shutil.copy(FIX / f"{m}.lean", w)
    for m in ["Dep"] + [n for n in NAMES if n != "Dep"]:
        c, o, e = run(["lean", "-o", f"{m}.olean", f"{m}.lean"], w, x, LEAN_PATH=str(w))
        row[m] = {"lean": c, "said": [s for s in o.splitlines() if "axioms" in s]}
        if c == 0:
            c, o, e = run(["leanexport", m, "--", *TARGETS.get(m, [T])], w, x, LEAN_PATH=str(w))
            (w / f"{m}.ndjson").write_text(o)
            c2, o2, e2 = run(["leanchecker", "--from-export", f"{m}.ndjson"], w, x)
            row[m].update(export=c, lines=len(o.splitlines()), panic="PANIC" in e, from_export=c2, reply=(o2.strip().splitlines() or [""])[0][:150])
            c3, o3, e3 = run(["leanchecker", m], w, x, LEAN_PATH=str(w))
            row[m]["module_check"] = c3
    W[x, "row"] = row
R = {VER[x]: W[x, "row"] for x in LEANS}
pick = lambda m, *k: {v: {q: r[m].get(q) for q in k} for v, r in R.items()}
note("T01", "FACT", "Is a clean #print axioms line enough? (a false theorem added without a kernel check)", pick("Forged", "lean", "said", "module_check", "from_export"))
note("T02", "FACT", "What happens when the named theorem is absent from the module?", pick("Renamed", "export", "panic", "lines", "from_export", "reply"))
note("T03", "FACT", "Does the native check say which theorem it checked, or report sorry and axioms?", {m: pick(m, "from_export", "reply") for m in ("Good", "Sorry", "QuietSorry", "Axiom", "Native")})
note("T04", "FACT", "Is one kernel's answer the same by two routes? (string literal proof: source, then its export)", pick("Heavy", "lean", "module_check", "from_export", "reply"))
note("T05", "FACT", "Can reading a source file run arbitrary programs?", {VER[x]: (W[x] / "written-by-elaboration.txt").is_file() for x in LEANS})
uns = {}
for x in LEANS:
    c, o, e = run(["leanexport", "--export-unsafe", "Rec", "--", "Rv.uns"], W[x], x, LEAN_PATH=str(W[x]))
    (W[x] / "Uns.ndjson").write_text(o)
    c2, o2, _ = run(["leanchecker", "--from-export", "Uns.ndjson"], W[x], x)
    exp = L.read(W[x] / "Uns.ndjson")
    cmp = E.compare_engines(str(W[x] / "Uns.ndjson"), {"oxilean": A.oxilean, "nanoda": A.nanoda})
    cell = next(r for r in cmp["rows"] if r["record"] == "Rv.uns")["cells"]
    uns[VER[x]] = {"native_exit": c2, "native_reply": o2.strip(), **{k: [v["outcome"], v.get("subkind")] for k, v in cell.items()}}
note("T06", "FACT", "Three kernels on one export of an unsafe definition", uns)
rep = {}
for x in LEANS:
    ds = []
    for i in range(2):
        w = Path(tempfile.mkdtemp(dir=TMP, prefix="abc"[: i + 1]))
        shutil.copy(FIX / "Good.lean", w)
        run(["lean", "-o", "Good.olean", "Good.lean"], w, x)
        c, o, _ = run(["leanexport", "Good", "--", T], w, x, LEAN_PATH=str(w))
        ds.append((sha(w / "Good.olean"), hashlib.sha256(o.encode()).hexdigest()))
    rep[VER[x]] = {"olean_repeats": ds[0][0] == ds[1][0], "export_repeats": ds[0][1] == ds[1][1], "export_sha256": ds[0][1]}
note("T07", "FACT", "Do two builds in different folders give the same bytes?", rep)

# --- statement identity and axioms ----------------------------------------------------------------
ids = {}
for m in ("Good", "Sorry", "Binder", "Redefined", "Changed", "False", "SameText"):
    for x in LEANS:
        exp = L.read(W[x] / f"{m}.ndjson")
        cl, miss = exp.closure([T])
        ids.setdefault(m, {})[VER[x]] = {"statement": exp.declarations[T].statement_sha256[:12], "with_definitions": exp.statement_closure_sha256(T)[0][:12], "axioms": sorted(exp.axioms_in(cl)), "closure": len(cl)}
v0, v1 = VER[LEANS[0]], VER[NEW]
note("I01", "FACT", "Statement identity: same, renamed variable, changed definition, changed statement", {m: {v: [r["statement"], r["with_definitions"]] for v, r in ids[m].items()} for m in ("Good", "Sorry", "Binder", "Redefined", "Changed")})
note("I02", "FACT", "One source under two Lean versions: do the axioms agree?", {v: ids["Good"][v]["axioms"] for v in (v0, v1)})
note("I03", "FACT", "Two files whose theorem lines are the same text: `2 + 2 = 5` over the usual and over a local addition", {m: {v: [r["statement"], r["axioms"]] for v, r in ids[m].items()} for m in ("False", "SameText")})
lit = {}
for x in LEANS:
    exp = L.read(W[x] / "Heavy.ndjson")
    cl, _ = exp.closure(["Rv.str"])
    lit[VER[x]] = {n: {"in_export": n in exp.declarations, "in_closure": n in cl} for n in ("String.ofList", "Char.ofNat")}
note("I04", "EXCLUDED" if not all(q["in_closure"] for r in lit.values() for q in r.values()) else "HANDLED", "Does the accepted closure hold the constants that string literals rest on?", lit)
forged = W[NEW] / "CounterfeitAxiom.ndjson"
lines = []
for s in (W[NEW] / "False.ndjson").read_text().splitlines():
    r = json.loads(s)
    if isinstance(r.get("str"), dict) and r["str"].get("str") == "wish":
        s = json.dumps({**r, "str": {"pre": 0, "str": "propext"}})
    lines.append(s)
forged.write_text("\n".join(lines) + "\n")
ox, dig = OxiLean(A.oxilean, A.oxilean_provenance), statement_digest(W[NEW] / "False.ndjson", T)
r1 = ox.verify(forged, [T], statement_digests={T: dig})
r0 = ox.verify(W[NEW] / "False.ndjson", [T], statement_digests={T: dig})
(W[NEW] / "Challenge.lean").write_text("theorem Rv.target : 2 + 2 = 5 := sorry\n")
run(["lean", "-o", "Challenge.olean", "Challenge.lean"], W[NEW], NEW)
(W[NEW] / "Challenge.ndjson").write_text(run(["leanexport", "Challenge", "--", T], W[NEW], NEW, LEAN_PATH=str(W[NEW]))[1])
r2 = ox.verify(forged, [T], challenge=W[NEW] / "Challenge.ndjson")
c = run(["leanchecker", "--from-export", forged.name], W[NEW], NEW)
note("I05", "EXCLUDED" if r1.assessment == "VERIFIED_PASS" else "HANDLED", "An altered export proves 2 + 2 = 5 from an axiom that is only NAMED propext: accepted OxiLean adapter",
     {"honest_name": r0.assessment, "named_propext_with_statement_digest": r1.assessment, "named_propext_with_challenge_file": r2.assessment, "native_kernel_exit": c[0]})

STD = ("propext", "Classical.choice", "Quot.sound")
std = {VER[x]: {n: L.read(W[x] / "Rec.ndjson").statement_closure_sha256(n)[0] for n in STD} for x in LEANS}
tracked = subprocess.run(["git", "ls-files", "*.ndjson"], cwd=A.accepted, capture_output=True, text=True, check=True).stdout.split()
held = [f for f in tracked if any(n in L.read(Path(A.accepted) / f).declarations for n in STD)]
note("I06", "FACT", "Are the genuine standard axioms the same in both Lean versions, and do accepted exports declare any?", {"identities": std, "same": std[v0] == std[v1], "tracked_exports": len(tracked), "declaring_one": held})

# --- three kernels on the same bytes ---------------------------------------------------------------
three = {}
for x in LEANS:
    for m in ("Good", "Sorry", "Axiom", "Native", "Forged", "Heavy", "Renamed"):
        t = TARGETS.get(m, [T])[-1]
        cmp = E.compare_engines(str(W[x] / f"{m}.ndjson"), {"oxilean": A.oxilean, "nanoda": A.nanoda})
        row = next((r for r in cmp["rows"] if r["record"] == t), None)
        three.setdefault(m, {})[VER[x]] = {"native_whole_file_exit": R[VER[x]][m]["from_export"], "records": cmp["export"]["records"],
                                          **({k: [row["cells"][k]["outcome"], row["closure"][k]["outcome"]] for k in ("oxilean", "nanoda")} if row else {"oxilean": None, "nanoda": None})}
note("K01", "FACT", "Native kernel, OxiLean and pinned Nanoda on the same exports ([own, closure] outcomes)", three)

# --- exploratory: can the native kernel name each declaration? ---------------------------------------
per = {}
for x in LEANS:
    for m in ("Good", "Sorry", "Forged", "Heavy", "Uns", "Renamed"):
        c, o, e = run(["lean", "--run", HERE / "PerDecl.lean", W[x] / f"{m}.ndjson"], W[x], x)
        rows = [json.loads(s) for s in o.splitlines()]
        per.setdefault(m, {})[VER[x]] = {"exit": c, "verified": sum(r["verdict"] == "verified" for r in rows), "rejected": [r["name"] for r in rows if r["verdict"] == "rejected"]}
note("X01", "FACT", "Exploratory: one verdict per declaration from the native kernel, in file order", per)

# --- recursion and compiled replacements -------------------------------------------------------------
rec = {}
for x in LEANS:
    exp = L.read(W[x] / "Rec.ndjson")
    D = exp.declarations
    rec[VER[x]] = {n: [D[n].kind, sorted(k for k in D[n].deps if k in ("Nat.brecOn", "WellFounded.Nat.fix", "WellFounded.fix", "Lean.Order.fix"))] for n in ("Rv.structural", "Rv.wf", "Rv.fixpoint", "Rv.part")}
    rec[VER[x]]["replacement of Rv.slow visible"] = "Rv.fast" in D or b"implemented_by" in (W[x] / "Rec.ndjson").read_bytes()
note("R01", "FACT", "What the export shows about recursion, and about implemented_by", rec)

doc = {"format": "rv-dev-016/probes/1", "accepted_base": "5b8a95e3541be478cee18e3a52305681daa41641",
       "lean": {VER[x]: {t: sha(f"{x}/bin/{t}") for t in ("lean", "leanexport", "leanchecker")} for x in LEANS},
       "oxilean_sha256": sha(A.oxilean), "nanoda_sha256": sha(A.nanoda), "probes": OUT}
Path(A.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
shutil.rmtree(TMP)
print({c: sum(o["class"] == c for o in OUT) for c in sorted({o["class"] for o in OUT})})
