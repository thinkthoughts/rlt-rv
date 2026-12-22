"""RLT-OXI-001 O3: run the registered independent negative controls against the accepted adapters.

    python3 -I o3.py run --out DIR [--lean LEAN_BIN_DIR] [--src SRC] [--only ID ...] [--no-mutants]
    python3 -I o3.py verify DIR

Backends come only from RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED and
RLT_SDK_NANODA_PATCHED, and must pass the accepted identity checks. Expected outcomes are the literal values in
roster.json and roster-amendment-001.json. results.json holds verdicts only; run.json holds host facts and times.
Exit 0: every control as registered. 1: a deviation. 2: a prerequisite is missing, so nothing was concluded.
"""
import argparse
import copy
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import inject  # noqa: E402

ROSTER = json.loads((HERE / "roster.json").read_text())
AMENDMENT = json.loads((HERE / "roster-amendment-001.json").read_text())
CONTROLS = ROSTER["controls"] + AMENDMENT["controls"]
DEF = ROSTER["defaults"]
SEAL = "SHA256SUMS"
sha = lambda b: hashlib.sha256(b).hexdigest()
canon = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digests(root):
    return {p.relative_to(root).as_posix(): sha(p.read_bytes()) for p in sorted(Path(root).rglob("*")) if p.is_file() and p.name != SEAL}


def seal(root):
    (Path(root) / SEAL).write_text("".join(f"{h}  {n}\n" for n, h in digests(root).items()))


def verify_seal(root):
    want = {n: h for h, n in (x.split("  ", 1) for x in (Path(root) / SEAL).read_text().splitlines())}
    have = digests(root)
    return sorted(n for n in want.keys() | have.keys() if want.get(n) != have.get(n))


# ---------------------------------------------------------------- the judge: literal comparison only

def matches(got, want):
    """`want` is OUTCOME[/subkind], with /* for any subkind and | between alternatives."""
    return any(got == w or (w.endswith("/*") and got.split("/")[0] == w[:-2]) for w in want.split("|"))


def judge(control, obs):
    """Deviations between one control's registration and its observation (empty: as registered)."""
    bad = []
    recs = obs["records"]
    if "records" in control and control["records"] != recs:
        bad.append(f"records {recs}")
    if control.get("property") == "fuel":
        ox = obs["engines"]["oxilean"]
        limited = {r for r in recs if "UNSUPPORTED/resource_limit" in (ox["cells"][r], ox["closure"][r])}
        if "UNSUPPORTED/resource_limit" not in ox["cells"].values():
            bad.append("no UNSUPPORTED/resource_limit cell")
        if any(v.startswith("FAIL") for v in ox["cells"].values()):
            bad.append("an OxiLean FAIL cell")
        if "kernel_disagreement" in obs["classes"].values():
            bad.append("a kernel_disagreement row")
        bad += [f"class {r}: {obs['classes'][r]}" for r in limited if obs["classes"][r] != "resource_limitation"]
    else:
        for eng, got in obs["engines"].items():
            want = control.get("nanoda" if eng.startswith("nanoda") else eng, {})
            if got["status"] != want.get("status", DEF["run_status"]):
                bad.append(f"{eng} status {got['status']}")
            for part, default in (("cells", DEF["cell"]), ("closure", DEF["closure"])):
                for r in recs:
                    w = want.get(part, {}).get(r, default)
                    if not matches(got[part][r], w):
                        bad.append(f"{eng} {part} {r}: {got[part][r]}, registered {w}")
        for r in recs:
            w = control.get("classes", {}).get(r, DEF["row_class"])
            if not matches(obs["classes"][r], w):
                bad.append(f"class {r}: {obs['classes'][r]}, registered {w}")
    for q, g in zip(control.get("requests", []), obs["requests"], strict=True):
        t = f"request {q['target']}"
        if g["assessment"] != q["assessment"]:
            bad.append(f"{t}: {g['assessment']}, registered {q['assessment']}")
        if sorted(q["failed"]) != g["failed"]:
            bad.append(f"{t}: failed {g['failed']}, registered {sorted(q['failed'])}")
        if not set(q["unresolved"]) <= set(g["unresolved"]):
            bad.append(f"{t}: unresolved {g['unresolved']}, registered {q['unresolved']}")
        if "axiom_named" in q and not g["axiom_named"]:
            bad.append(f"{t}: the axiom {q['axiom_named']} is not named")
    for k in ("same_statement_text", "nanoda_identity"):
        if k in control and obs.get(k) is not True:
            bad.append(f"{k} not observed")
    return bad


def correspondence(claimed, observed, termination_evidence):
    """The study-local execution record's status. Reads no kernel verdict and returns no declaration outcome."""
    if observed in ("TIMEOUT", "NO_RESULT"):
        return "NOT_ESTABLISHED"
    value = observed.strip("()")
    excluded = value == claimed[4:] if claimed.startswith("not ") else value != claimed
    if excluded:
        return "CONTRADICTED"
    return "CONSISTENT" if termination_evidence and not claimed.startswith("not ") else "NOT_ESTABLISHED"


# ---------------------------------------------------------------- running a control

class Study:
    def __init__(self, a):
        self.out, self.src = Path(a.out).resolve(), Path(a.src).resolve()
        sys.path[:0] = [str(self.src), str(ROOT / "sdk/src")]
        from rlt_rv.backends import engines, lean_export, nanoda, oxilean
        from rlt_sdk import lean_backends
        assert Path(engines.__file__).is_relative_to(self.src), engines.__file__
        self.E, self.L, self.N, self.O = engines, lean_export, nanoda, oxilean
        spec = engines.spec().identity()
        if (spec["version"], spec["sha256"]) != (ROSTER["outcome_spec"]["version"], ROSTER["outcome_spec"]["sha256"]):
            sys.exit(2)
        for line in (HERE / "fixtures" / SEAL).read_text().splitlines():
            h, n = line.split("  ", 1)
            assert sha((HERE / "fixtures" / n).read_bytes()) == h, f"fixture {n} differs from its registration"
        need = ["RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PINNED", "RLT_SDK_NANODA_PATCHED"]
        if any(not os.environ.get(k) for k in need):
            print("NOT RUN: set " + ", ".join(k for k in need if not os.environ.get(k)))
            sys.exit(2)
        st = lean_backends.oxilean_status(os.environ[need[0]], os.environ[need[1]])
        if not st.available:
            print("NOT RUN: OxiLean " + st.detail)
            sys.exit(2)
        self.real = {"oxilean": st.executable}
        self.prov = json.loads(Path(st.provenance).read_text())
        self.prov_path = st.provenance
        for var, eng, variant in ((need[2], "nanoda", "pinned"), (need[3], "nanoda-patched-candidate", "patched-candidate")):
            i = nanoda.identify(os.environ[var])
            if i.variant != variant:
                print(f"NOT RUN: {var} is {i.variant}")
                sys.exit(2)
            self.real[eng] = i.executable
        self.identities = {}
        for e, p in self.real.items():
            h = sha(Path(p).read_bytes())
            self.identities[e] = dict(executable_sha256=h, accepted_vps_executable=h == ROSTER["accepted_vps_executables"][e])
        self.tmp = Path(tempfile.mkdtemp(prefix="o3-"))
        self.seq = 0
        real_run = oxilean.run_backend

        def recorder(argv, **kw):  # keeps every raw stream; the adapter's own function does the running
            r = real_run(argv, **kw)
            self.seq += 1
            d = self.out / "observations" / self.now
            d.mkdir(parents=True, exist_ok=True)
            n = f"{self.seq_in(d):02d}"
            for k in ("stdout", "stderr"):
                if r.get(k):
                    (d / f"{n}.{k}").write_bytes(r[k])
            (d / f"{n}.json").write_text(json.dumps({k: v for k, v in r.items() if k not in ("stdout", "stderr")}, indent=1) + "\n")
            return r
        engines.run_backend = oxilean.run_backend = recorder

    @staticmethod
    def seq_in(d):
        return len(list(d.glob("*.json"))) + 1

    def export(self, name):
        return ROOT / name[1:] if name.startswith("@") else HERE / "fixtures/exports" / f"{name}.ndjson"

    def block(self, exe, identity):
        p = self.prov
        b = dict(executable=str(exe), sha256=p["executable_sha256"], version=p["version"], lean4export_commit=p["lean4export_commit"],
                 source=dict(repository=p["source_repository"], commit=p["source_commit"], cargo_lock_sha256=p["cargo_lock_sha256"],
                             rust_toolchain=p["rust_toolchain"], cargo_lock_origin=p.get("cargo_lock_origin", "rlt-generated")))
        if identity == "control":  # the injector registered as if it were the backend, to reach the later requirements
            b["sha256"] = sha(Path(exe).read_bytes())
        else:
            b["provenance"] = self.prov_path
        return b

    def request(self, c, q, exe):
        path = self.export(c["fixture"])
        t = {"name": q["target"]}
        if "statement_from" in q:
            t["statement_closure_sha256"] = self.L.read(self.export(q["statement_from"])).statement_closure_sha256(q["target"])[0]
        req = dict(format=self.O.REQUEST_FORMAT, backend=self.block(exe, q.get("identity", "genuine")),
                   export=dict(path=str(path), sha256=sha(path.read_bytes())), targets=[t], permitted_axioms=q["axioms"])
        if "challenge" in q:
            ch = self.export(q["challenge"])
            req["challenge"] = dict(path=str(ch), sha256=sha(ch.read_bytes()))
        if "timeout_s" in c:
            req["limits"] = dict(wall_timeout_s=c["timeout_s"])
        rep = self.O.verify(req)
        rq = dict(rep["requirements"], **rep["targets"].get(q["target"], {}))
        names = lambda s: sorted(k for k, v in rq.items() if v["status"] == s)
        out = dict(target=q["target"], assessment=rep["assessment"], failed=names("FAILED"), unresolved=names("UNRESOLVED"))
        if "axiom_named" in q:
            out["axiom_named"] = q["axiom_named"] in rq["axiom_policy"]["detail"]
        return out

    def rows(self, c):
        """Engine cells, closures and row classes from the accepted adapter."""
        path = self.export(c["fixture"])
        exp = self.L.read(path)
        lim = dict(timeout_s=c.get("timeout_s", DEF["timeout_s"]), memory_mib=DEF["memory_mib"])
        exes, runs = {}, []
        for eng in c.get("run", DEF["engines"]):
            exe, f = self.real[eng], c.get("faults", {}).get(eng)
            if f:
                kind, _, arg = f.partition(":")
                deps = [r for r, _ in exp.records if r != arg and arg in exp.closure({r})[0]] if kind == "unsupported" else []
                exe = inject.write(self.tmp / f"{c['id']}-{eng}", engine=eng, fault=f, real=exe,
                                   other=self.export(arg) if kind == "other-export" else None, dependents=deps)
            exes[eng] = exe
            if eng == "oxilean":
                runs.append(self.E.run_oxilean(exe, str(path), exp, args=tuple(c.get("oxilean_args", ())), **lim))
            else:
                runs.append(self.E.run_nanoda(exe, str(path), exp, name=eng, **lim))
        recs = [r for r, _ in exp.records]
        clo = {r.engine: self.E.closure_outcomes(exp, r) for r in runs}
        show = lambda x: x["outcome"] + (f"/{x['subkind']}" if x.get("subkind") else "")
        primary = [r for r in runs if r.engine in DEF["engines"]]
        classes = {x: self.E.classify({r.engine: r.records[x] for r in primary}, {r.engine: clo[r.engine][x] for r in primary}) for x in recs}
        obs = dict(records=recs, classes=classes, engines={r.engine: dict(
            status=r.status, cells={x: show(r.records[x]) for x in recs}, closure={x: show(clo[r.engine][x]) for x in recs}) for r in runs})
        native = {r.engine: dict(detail=r.detail, records=r.records) for r in runs}
        return obs, native, exes

    def control(self, c):
        self.now = c["id"]
        obs, native, exes = self.rows(c)
        obs["requests"] = [self.request(c, q, exes["oxilean"]) for q in c.get("requests", [])]
        if "same_statement_text" in c:
            t = c["same_statement_text"]
            a, b = self.L.read(self.export(c["fixture"])), self.L.read(self.export("Chain"))
            obs["same_statement_text"] = a.declarations[t].statement_sha256 == b.declarations[t].statement_sha256
        if "nanoda_identity" in c:
            try:
                obs["nanoda_identity"] = self.N.identify(exes["nanoda"]).variant == "unidentified"
            except self.N.NanodaIdentityError:
                obs["nanoda_identity"] = True
        d = self.out / "observations" / c["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "native.json").write_text(json.dumps(native, indent=1, ensure_ascii=False, sort_keys=True).replace(str(self.tmp), "$TMP") + "\n")
        dev = judge(c, obs)
        return dict(category=c["category"], title=c["title"], status="FAIL" if dev else "PASS", deviations=dev, observed=compact(obs))

    # ------------------------------------------------------------ execution correspondence, a separate record

    def execute(self, x, lean, done):
        if x["kind"] == "reuse":
            return done[x["of"]]
        if x["kind"] == "sealed":
            text = (HERE / "fixtures" / x["log"]).read_text()
        else:
            d = self.out / "observations" / "execution"
            d.mkdir(parents=True, exist_ok=True)
            p = subprocess.Popen([str(Path(lean) / "lean"), "--run", str(HERE / "fixtures/src/Exec.lean"), x["case"]],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                text = p.communicate(timeout=DEF["execution_bound_s"])[0].decode()
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, 9)
                text = p.communicate()[0].decode() + "[killed at the registered bound]\n"
            (d / f"{x['case']}.log").write_text(text)
        got = [line[9:] for line in text.splitlines() if line.startswith("returned ")]
        return got[0] if got else "TIMEOUT" if "started" in text and (x["kind"] == "sealed" or "[killed" in text) else "NO_RESULT"

    def executions(self, lean):
        out, done, rows = {}, {}, {}
        for e in ROSTER["execution_correspondence"]["controls"]:
            if e["fixture"] not in rows:
                self.now = "kernel-" + e["fixture"]
                rows[e["fixture"]] = self.rows(dict(id=self.now, fixture=e["fixture"]))[0]
            k, dev = rows[e["fixture"]], []
            for t in [e["theorem"], *e.get("also", [])]:
                for eng, g in k["engines"].items():
                    if (g["cells"][t], g["closure"][t]) != ("PASS", "PASS"):
                        dev.append(f"{eng} {t}: {g['cells'][t]} / {g['closure'][t]}")
                if k["classes"][t] != "agree_pass":
                    dev.append(f"class {t}: {k['classes'][t]}")
            seen = done[e["id"]] = self.execute(e["execution"], lean, done)
            got = correspondence(e["claimed"], seen, e["termination_evidence"])
            if seen != e["execution"]["expect_observed"]:
                dev.append(f"observed {seen}")
            if got != e["expect"]:
                dev.append(f"correspondence {got}, registered {e['expect']}")
            out[e["id"]] = dict(title=e["title"], status="FAIL" if dev else "PASS", deviations=dev, theorem=e["theorem"], contract=e["contract"],
                                kernel={eng: dict(cell=g["cells"][e["theorem"]], closure=g["closure"][e["theorem"]]) for eng, g in k["engines"].items()},
                                row_class=k["classes"][e["theorem"]], claimed=e["claimed"], execution=e["execution"]["kind"], observed=seen,
                                termination_evidence=e["termination_evidence"], execution_correspondence=got)
        before = canon(rows["Exec"])
        got = [correspondence("none", o, False) for o in ("some 0", "none", "TIMEOUT")]
        out["E06"] = dict(status="PASS" if canon(rows["Exec"]) == before and len(set(got)) == 2 else "FAIL", correspondences=got,
                          kernel_rows_sha256=sha(before.encode()), kernel_disagreements=sum(v == "kernel_disagreement" for r in rows.values() for v in r["classes"].values()))
        refused = []
        for w in ROSTER["execution_correspondence"]["vocabulary"]:
            try:
                self.E.cell(w)
            except Exception:
                refused.append(w)
        out["E07"] = dict(status="PASS" if len(refused) == 3 else "FAIL", refused=refused)
        return out


def compact(obs):
    """Drop entries equal to the registered defaults, so that a record shows what a control changed."""
    o = copy.deepcopy(obs)
    for e in o["engines"].values():
        for p in ("cells", "closure"):
            e[p] = {k: v for k, v in e[p].items() if v != "PASS"}
    o["classes"] = {k: v for k, v in o["classes"].items() if v != DEF["row_class"]}
    o["records"] = len(o["records"])
    return o


# ---------------------------------------------------------------- sensitivity mutants

MUTANTS = dict(
    Q01=("engines.py", "    p = report_schema_errors(doc, expect_compare=False)\n", "    p = report_schema_errors(doc, expect_compare=False)\n    return []\n"),
    Q02=("engines.py", 'cell("ERROR", None, "no declaration-level verdict in the report", "missing_evidence"))', 'cell("PASS"))'),
    Q03=("engines.py", 'if missing or "FAIL" in outs:', 'if "FAIL" in outs:'),
    Q04=("oxilean.py", "forbidden = sorted(set(axioms) - permitted)", "forbidden = []"),
    Q05=("engines.py", 'if "PASS" in cl.values() and "FAIL" in cl.values():', 'if "PASS" in cl.values() and len(set(cl.values())) > 1:'),
    Q06=("engines.py", 'if missing or "FAIL" in outs:', 'if missing or "FAIL" in outs or "ERROR" in outs:'))


def mutants(src):
    out = {}
    for m in ROSTER["mutants"] + AMENDMENT["mutants"]:
        f, a, b = MUTANTS[m.get("same_change_as", m["id"])]
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(src, Path(d) / "src")
            p = Path(d) / "src/rlt_rv/backends" / f
            t = p.read_text()
            assert t.count(a) == 1, m["id"]
            p.write_text(t.replace(a, b))
            r = subprocess.run([sys.executable, "-I", __file__, "run", "--src", f"{d}/src", "--out", f"{d}/out", "--no-mutants", "--only", *m["detected_by"]],
                               capture_output=True, text=True)
            res = json.loads((Path(d) / "out/results.json").read_text())["controls"] if r.returncode in (0, 1) else {}
        hit = [k for k, v in res.items() if v["status"] == "FAIL"]
        out[m["id"]] = dict(change=m["change"], registered=m["detected_by"], detected_by=hit, status="PASS" if set(hit) == set(m["detected_by"]) else "FAIL")
        print(f"{m['id']}  {out[m['id']]['status']}  detected by {hit}", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--lean")
    r.add_argument("--src", default=str(ROOT / "src"))
    r.add_argument("--only", nargs="*")
    r.add_argument("--no-mutants", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("dir")
    a = ap.parse_args()
    if a.cmd == "verify":
        bad = verify_seal(a.dir)
        print("seal OK" if not bad else "seal MISMATCH: " + ", ".join(bad))
        return int(bool(bad))
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists")
    out.mkdir(parents=True)
    t0, s = time.time(), Study(a)
    chosen = [c for c in CONTROLS if not a.only or c["id"] in a.only]
    res = dict(id=ROSTER["id"], roster_sha256=sha((HERE / "roster.json").read_bytes()),
               amendment_sha256=sha((HERE / "roster-amendment-001.json").read_bytes()), outcome_spec=ROSTER["outcome_spec"], controls={})
    for c in chosen:
        res["controls"][c["id"]] = x = s.control(c)
        print(f"{c['id']}  {x['status']}  {c['title']}" + "".join("\n      " + d for d in x["deviations"]), flush=True)
    if not a.only:
        if not a.lean:
            res["execution_correspondence"] = dict(status="NOT_RUN")
        else:
            lean = subprocess.run([str(Path(a.lean) / "lean"), "--version"], capture_output=True, text=True).stdout
            assert f"version {ROSTER['lean']['version']}," in lean, lean
            res["execution_correspondence"] = s.executions(a.lean)
            for k, x in res["execution_correspondence"].items():
                print(f"{k}  {x['status']}  {x.get('execution_correspondence', '')} {x.get('observed', '')}" + "".join("\n      " + d for d in x.get("deviations", [])), flush=True)
        kd = {k: [r for r, v in x["observed"]["classes"].items() if v == "kernel_disagreement"] for k, x in res["controls"].items()}
        kd = {k: v for k, v in kd.items() if v}
        kernel_kd = res["execution_correspondence"].get("E06", {}).get("kernel_disagreements")
        res["aggregate"] = {"V05": dict(status="PASS" if kd == ROSTER["aggregate"]["expected"] and kernel_kd == 0 else "FAIL", kernel_disagreement=kd,
                                        in_execution_controls=kernel_kd)}
        c = copy.deepcopy(next(c for c in ROSTER["controls"] if c["id"] == "V01"))
        s.now = "H01"
        obs = dict(s.rows(c)[0], requests=[])
        ok = judge(c, obs) == []
        c["classes"]["O3.side"] = "coverage_difference"
        res["harness"] = {"H01": dict(status="PASS" if ok and judge(c, obs) else "FAIL")}
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(HERE / "roster.json", d)
            seal(d)
            ok = verify_seal(d) == []
            b = bytearray((Path(d) / "roster.json").read_bytes())
            b[5] ^= 1
            (Path(d) / "roster.json").write_bytes(b)
            res["harness"]["H02"] = dict(status="PASS" if ok and verify_seal(d) == ["roster.json"] else "FAIL")
        if not a.no_mutants:
            res["mutants"] = mutants(a.src)
    st = {k: x["status"] for g in ("controls", "execution_correspondence", "aggregate", "harness", "mutants") if isinstance(res.get(g), dict)
          for k, x in res[g].items() if isinstance(x, dict)}
    res["summary"] = dict(total=len(st), passed=sum(v == "PASS" for v in st.values()), not_passed=sorted(k for k, v in st.items() if v != "PASS"))
    complete = not a.only and a.lean and not a.no_mutants
    res["study"] = ("AS_REGISTERED" if not res["summary"]["not_passed"] else "DEVIATION") if complete else "PARTIAL_RUN"
    (out / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    g = lambda *x: subprocess.run(["git", "-C", str(ROOT), *x], capture_output=True, text=True).stdout.strip()
    (out / "run.json").write_text(json.dumps(dict(commit=g("rev-parse", "HEAD"), tree=g("rev-parse", "HEAD^{tree}"), dirty=bool(g("status", "--porcelain")),
        python=platform.python_version(), platform=platform.platform(), backends=s.identities, seconds=round(time.time() - t0, 1)), indent=1) + "\n")
    shutil.rmtree(s.tmp)
    seal(out)
    print(json.dumps(res["summary"]), res["study"])
    return int(bool(res["summary"]["not_passed"]))


if __name__ == "__main__":
    sys.exit(main())
