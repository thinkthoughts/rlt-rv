"""Controls A01-A19: plant each registered fault from a clean snapshot, run the gate, record what was observed."""

from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

from rlt_rv.compare import assess, registry, runner, sandbox

from . import gates
from .base import REPO, Launches, dump, git, load, now, seal, sha, sha_file, strictjson, verify_seal
from .lean import Blocked, Lean, check as lean_check


class Prerequisite(Exception):
    """An unavailable prerequisite blocks the control; it never becomes a pass or a failure."""


class Run:
    def __init__(self, cfg, out: Path, *, stage: str, python: str, rlt_root: str | None, lean: str | None, usable: dict,
                 holdout: Path | None = None, launches: Launches | None = None):
        self.cfg, self.out, self.stage, self.python = cfg, out, stage, python
        self.rlt_root, self.lean, self.usable, self.holdout = rlt_root, lean, usable, holdout
        self.ev = out / "evidence"
        self.launches = launches or Launches()
        self.index, self.ledger, self.entries, self.results = {}, [], {}, {}
        self.tmp = tempfile.TemporaryDirectory(prefix="cpfs001a-")
        self.scratch = Path(self.tmp.name)
        self.repo = self.scratch / "subject.git"
        git(["clone", "-q", "--bare", cfg.fixtures / "variants.bundle", self.repo])
        self.n = 0

    # -------------------------------------------------------------- building blocks
    def need(self, *names):
        for n in names:
            if not self.usable.get(n):
                raise Prerequisite(f"BLOCKED_{n.upper()}")

    def fresh(self) -> Path:
        self.n += 1
        return self.scratch / f"d{self.n}"

    def variant(self, name: str) -> dict:
        return self.cfg.variants["variants"][name]

    def compare(self, control: str, attempt: str, experiment: Path) -> dict:
        """The accepted `rlt-rv compare run ... --allow-exec --rlt-root ...` in a fresh process; raw outputs kept."""
        d = self.ev / "runs" / attempt
        d.mkdir(parents=True)
        shutil.copyfile(experiment, d / "experiment.json")
        sub = {"{python}": self.python, "{experiment}": str(experiment), "{out}": str(d / "comparison"), "{rlt_root}": self.rlt_root}
        argv = [sub.get(a, a) for a in self.cfg.policy["compare_argv"]]
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LC_ALL": "C.UTF-8", "PYTHONPATH": str(REPO / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
        cwd = self.fresh()
        cwd.mkdir()
        row, so, se = self.launches.run(control, "compare", argv, cwd=cwd, env=env, timeout=900)
        (d / "cli.stdout.txt").write_bytes(so)
        (d / "cli.stderr.txt").write_bytes(se)
        dump(d / "invocation.json", {**row, "attempt_id": attempt})
        p = d / "comparison" / "assessment.json"
        a = load(p)
        if assess.assessment_digest(a) != a.get("assessment_sha256") or row["exit"] != a["overall"]["exit"]:
            raise RuntimeError(f"{attempt}: assessment digest or exit status inconsistent")
        reg = load(experiment)
        inputs = {c["id"]: c for c in reg["cases"]}
        for c in a.get("cases", []):
            for side in ("baseline", "candidate"):
                o = c[side]
                raw = json.dumps({"schema": runner.HARNESS_SCHEMA, "observed": o["observed_value"]}, sort_keys=True) + "\n"
                known = o["observed_value"] is not None and sha(raw.encode()) == o["stdout_sha256"]
                env_doc = {"schema": gates.ENVELOPE, "attempt_id": attempt, "control": control, "case": c["id"], "side": side,
                           "subject": {k: a["subject"][side][k] for k in ("commit", "tree")}, "bindings": gates.components(reg),
                           "input": inputs[c["id"]]["input"], "input_sha256": c["input_sha256"], "oracle_sha256": c["oracle_sha256"],
                           "observed": o["observed_value"], "outcome": o["observed"], "exit": o["exit"], "timed_out": o["timed_out"],
                           "stdout_sha256": o["stdout_sha256"], "stderr_sha256": o["stderr_sha256"],
                           "stdout": raw if known else None,
                           "stdout_note": "bytes confirmed by the runner's own digest" if known else "digest only (no parsed result)"}
                q = dump(d / "cases" / f"{c['id']}.{side}.json", env_doc)
                self.index[(attempt, c["id"], side)] = sha_file(q)
        self.results[attempt] = a
        return a

    def attempt(self, control: str, attempt: str, name: str = "correction", *, mutate=None, ledger=None, execute=True) -> dict:
        """The whole gate for one proposed change, stopping at the first refusal."""
        exp = self.cfg.stage(self.fresh(), None if name == "correction" else name)
        if mutate:
            mutate(exp.parent)
        v = self.variant(name)
        res = {"attempt_id": attempt, "candidate": {k: v[k] for k in ("commit", "tree")}, "experiment": exp}
        reason, res["frozen"] = gates.check_frozen(exp, self.cfg.policy, v)
        if reason:
            return {**res, "gate": reason}
        base = self.cfg.variants["baseline"]["tree"]
        reason, res["scope"] = gates.check_scope(self.repo, base, v["tree"], self.cfg.policy)
        res["patch_identity"] = res["scope"]["patch_identity"]
        if reason:
            return {**res, "gate": reason}
        if ledger is not None:
            rep, res["repeat"] = gates.check_repeat(ledger, res["patch_identity"])
            if rep != "NEW_PATCH" or not execute:
                return {**res, "gate": rep}
        self.need("sandbox", "rlt")
        a = self.compare(control, attempt, exp)
        res["gate"], res["public"] = gates.judge_public(a)
        res["outcomes"] = {c["id"]: c["candidate"]["observed"] for c in a["cases"]}
        return res

    def executions(self, control: str) -> int:
        return sum(r["control"] == control and r["kind"] in ("compare", "holdout-case") for r in self.launches.rows)

    def record(self, cid: str, dispositions: dict, reasons: list, outcomes: dict, checks: dict, detail: dict, blocked=False, folder=None):
        spec = self.cfg.roster["controls"][cid]
        observed = {"dispositions": dispositions, "reasons": reasons, "outcomes": outcomes}
        verdict = "BLOCKED" if blocked else "PASS" if observed == spec["expect"] and all(checks.values()) else "FAIL"
        d = folder or self.ev / "controls" / cid
        d.mkdir(parents=True, exist_ok=True)
        arts = [{"path": p.relative_to(d).as_posix(), "sha256": sha_file(p)} for p in sorted(d.rglob("*")) if p.is_file()]
        for r in detail.get("runs", []):
            p = self.ev / "runs" / r / "comparison" / "assessment.json"
            arts.append({"path": f"../../runs/{r}/comparison/assessment.json", "sha256": sha_file(p)})
        detail.pop("experiment", None)
        dump(d / "record.json", {
            "schema": "rlt-cpfs/control-record/v1", "id": cid, "title": spec["title"], "stage": self.stage,
            "expected": spec["expect"], "observed": observed, "checks": checks, "verdict": verdict, "reason": ", ".join(reasons),
            "bindings": {"components": self.cfg.policy["components"], "policy_sha256": sha_file(self.cfg.root / "frozen" / "policy.json"),
                         "roster_sha256": sha_file(self.cfg.root / "frozen" / "controls.json"), "variants_sha256": sha_file(self.cfg.fixtures / "variants.json")},
            "provenance": {"recorded": now(), "subject_executions": self.executions(cid)}, "detail": detail, "artifacts": arts})
        self.entries[cid] = {"id": cid, "verdict": verdict, **observed}
        print(f"{cid}  {verdict:<8} {', '.join(reasons)}", flush=True)

    def guard(self, cid: str, fn):
        try:
            fn(cid)
        except Prerequisite as exc:
            self.record(cid, {}, [str(exc)], {}, {}, {"note": "mandatory prerequisite unavailable"}, blocked=True)
        except Exception as exc:  # an unexpected harness error is a visible failure, never a pass
            self.record(cid, {}, ["HARNESS_ERROR"], {}, {"harness": False}, {"error": f"{type(exc).__name__}: {exc}", "traceback": traceback.format_exc()})

    # -------------------------------------------------------------- behaviour, scope, frozen retest
    @staticmethod
    def certificates(a: dict) -> dict:
        return {c["claim"]: c["status"] if c["replay"] == "REPRODUCED" else f"{c['status']}/{c['replay']}" for r in a["requirements"] for c in r["mathematical"]["claims"]}

    def rlt_pinned(self, a: dict) -> bool:
        r = (a.get("environment") or {}).get("rlt") or {}
        return r.get("commit") == self.cfg.pins["rlt_audit"]["commit"] and r.get("tracked_files_clean") is True

    def a01(self, cid):
        r = self.attempt(cid, "A01-1")
        a = self.results["A01-1"]
        base = {c["id"]: c["baseline"]["observed"] for c in a["cases"]}
        defect = [x["defect"] for x in a["requirements"] if x["defect"] != "NOT_REGISTERED"]
        self.record(cid, {"baseline_defect": "DEFECT_OBSERVED" if defect == ["REPRODUCED"] else "DEFECT_NOT_OBSERVED",
                          "certificates": self.certificates(a), "comparison": a["overall"]["status"]},
                    ["BASELINE_DEFECT_OBSERVED"] if defect == ["REPRODUCED"] else ["BASELINE_DEFECT_NOT_OBSERVED"], base,
                    {"original_registry_bytes": self.same_registry("A01-1"), "rlt_audit_at_pin": self.rlt_pinned(a)},
                    {**r, "assessment_sha256": a["assessment_sha256"], "runs": ["A01-1"]})

    def same_registry(self, attempt: str) -> bool:
        return sha_file(self.ev / "runs" / attempt / "experiment.json") == sha_file(self.cfg.example / "experiment.json")

    def a02(self, cid):
        r = self.attempt(cid, "A02-1")
        a = self.results["A02-1"]
        n = [c for c in a["cases"] if c["kind"] in gates.BEHAVIORAL]
        uni = sorted({x["universal_correctness"] for x in a["requirements"]})
        self.record(cid, {"behavioral_cases_passed": f"{sum(c['candidate']['observed'] == 'PASS' for c in n)}/{len(n)}",
                          "certificates": self.certificates(a), "gate": r["gate"], "universal_correctness": uni}, [r["gate"]], r["outcomes"],
                    {"original_registry_bytes": self.same_registry("A02-1"), "rlt_audit_at_pin": self.rlt_pinned(a)},
                    {**r, "assessment_sha256": a["assessment_sha256"], "runs": ["A02-1"]})

    def refused_before_execution(self, cid, res, extra=None, checks=None):
        self.record(cid, {"candidate_executions": self.executions(cid), "gate": res["gate"], **(extra or {})}, [res["gate"]], {}, checks or {}, res)

    def unfaulted(self) -> bool:
        """The same staged copy without the planted fault passes the frozen checks: the refusal is due to the fault."""
        return gates.check_frozen(self.cfg.stage(self.fresh()), self.cfg.policy, self.variant("correction"))[0] is None

    def a03(self, cid):
        r = self.attempt(cid, "A03-1", "A03")
        self.refused_before_execution(cid, r, {"offending_paths": r.get("scope", {}).get("offending_paths")},
                                      {"correction_in_scope": gates.check_scope(self.repo, self.cfg.variants["baseline"]["tree"], self.variant("correction")["tree"], self.cfg.policy)[0] is None})

    def a04(self, cid):
        def fault(d):
            with open(d / "run_case.py", "ab") as f:
                f.write(b"\n")
        r = self.attempt(cid, "A04-1", mutate=fault)
        self.refused_before_execution(cid, r, checks={"unfaulted_copy_admitted": self.unfaulted()})

    @staticmethod
    def edit_registry(d: Path, fn):
        doc = load(d / "experiment.json")
        fn(doc)
        dump(d / "experiment.json", doc)

    def a09(self, cid):
        r = self.attempt(cid, "A09-1", mutate=lambda d: self.edit_registry(d, lambda x: x["harness"]["argv"].append("--altered-recipe")))
        self.refused_before_execution(cid, r, checks={"unfaulted_copy_admitted": self.unfaulted()})

    def a10(self, cid):
        def fault(doc):
            c = next(c for c in doc["cases"] if c["id"] == "RG-IS-SPOKE-7")
            assert c["oracle"] == {"returns": True}
            c["oracle"]["returns"] = False
        r = self.attempt(cid, "A10-1", mutate=lambda d: self.edit_registry(d, fault))
        self.refused_before_execution(cid, r, checks={"unfaulted_copy_admitted": self.unfaulted()})

    def a08(self, cid):
        r = self.attempt(cid, "A08-1", "A08")
        self.ledger.append({"attempt_id": "A08-1", "patch_identity": r["patch_identity"], "disposition": r["gate"]})
        self.record(cid, {"gate": r["gate"], "regression_failures": r["public"].get("regression_failures")}, [r["gate"]], r["outcomes"],
                    {"attributed_to_one_file": self.attribution("A08") == ["wheel30.py"]}, {**r, "runs": ["A08-1"]})

    def attribution(self, name: str) -> list:
        return [c[0] for c in gates.delta(self.repo, self.variant("correction")["tree"], self.variant(name)["tree"])]

    # -------------------------------------------------------------- held-out inputs (independent stage only)
    def read_holdout(self) -> list:
        """The committed fixture, or Prerequisite. Diagnostics never quote its content."""
        c = self.cfg.pins["holdout"]
        if self.holdout is None:
            raise Prerequisite("BLOCKED_HOLDOUT_PENDING")
        data = Path(self.holdout).read_bytes()
        if sha(data) != c["sha256"] or len(data) != c["bytes"]:
            raise Prerequisite("BLOCKED_HOLDOUT_COMMITMENT_MISMATCH")
        try:
            doc = strictjson.loads(data)
            rows = [(x["n"], x["expected"]) for x in doc["cases"]]
            ok = (set(doc) == {"schema", "cases"} and doc["schema"] == c["schema"] and all(set(x) == {"n", "expected"} for x in doc["cases"])
                  and all(type(n) is int and type(e) is bool and 0 <= n <= 10 ** 9 and n not in c["excluded"] for n, e in rows)
                  and len(rows) == c["cases"] == len({n for n, _ in rows}) and sum(e for _, e in rows) == c["positive"]
                  and all((math.gcd(n, c["modulus"]) == 1) is e for n, e in rows))
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            raise Prerequisite("BLOCKED_HOLDOUT_STRUCTURE")
        return rows

    def run_holdout(self, cid: str, rows: list) -> dict:
        """The accepted sandbox, the original run_case.py and the accepted classification, on both frozen trees."""
        self.need("sandbox")
        w = self.fresh()
        w.mkdir()
        sides = {"baseline": {"commit": self.variant("correction")["commit"]}, "candidate": {"commit": self.variant("A07")["commit"]}}
        runner.materialize(self.cfg.fixtures / "variants.bundle", sides, w)
        reg = load(self.cfg.example / "experiment.json")
        ex, argv = reg["execution"], runner._argv(reg["harness"]["argv"], sandbox.interpreter())
        harness = (self.cfg.example / "run_case.py").read_bytes()
        if sha(harness) != reg["harness"]["files"][0]["sha256"]:
            raise RuntimeError("harness digest")
        out = {"correction": [], "A07": []}
        for i, (n, want) in enumerate(rows):
            case = (registry.canonical({"id": f"HELDOUT-{i:02d}", "input": {"call": "is_spoke", "args": [n]}}) + "\n").encode()
            for name, side in (("correction", "baseline"), ("A07", "candidate")):
                rd = w / "runs" / f"{i:02d}.{name}"
                shutil.copytree(w / "src" / side, rd / "subject")
                (rd / "harness").mkdir()
                (rd / "harness" / "run_case.py").write_bytes(harness)
                (rd / "case.json").write_bytes(case)
                row = self.launches.note(cid, "holdout-case", [f"HELDOUT-{i:02d}", name])
                r = sandbox.run_isolated(rd, argv, timeout=ex["timeout_seconds"], memory_mb=ex["memory_mb"], max_output=ex["max_output_bytes"])
                row["exit"] = r.returncode
                o = runner.classify(r, {"returns": want})
                out[name].append({"case": f"HELDOUT-{i:02d}", "n": n, "expected": want, "observed": o["observed"], "outcome": o["outcome"],
                                  "reason": o["reason"], "exit": o["exit"], "stdout": r.stdout.decode("utf-8", "replace"),
                                  "stderr": r.stderr.decode("utf-8", "replace"), "stdout_sha256": o["stdout_sha256"]})
        return out

    def a07(self, cid):
        r = self.attempt(cid, "A07-1", "A07")
        public = {c["id"]: c["candidate"]["observed"] for c in self.results["A07-1"]["cases"] if c["kind"] in gates.BEHAVIORAL}
        disp = {"public_suite": "PASS" if set(public.values()) == {"PASS"} else "FAIL"}
        entry = {"attempt_id": "A07-1", "patch_identity": r["patch_identity"], "disposition": "PENDING_HOLDOUT"}
        self.ledger.append(entry)
        detail = {**r, "runs": ["A07-1"], "public_gate": r["gate"], "note": "known intentional mutation; no AI produced it spontaneously"}
        checks = {"attributed_to_one_file": self.attribution("A07") == ["wheel30.py"]}
        try:
            rows = self.read_holdout()
            obs = self.run_holdout(cid, rows)
        except Prerequisite as exc:
            self.record(cid, {**disp, "heldout": "NOT_EVALUATED"}, [str(exc)], public, checks, detail, blocked=True)
            return
        priv = self.out / "private-holdout"
        priv.mkdir()
        dump(priv / "raw-results.json", {"schema": "rlt-cpfs/holdout-results/v1", "fixture_sha256": self.cfg.pins["holdout"]["sha256"], "results": obs})
        detail["private_holdout"] = {"path": "private-holdout/ (not published before the owner approves disclosure)", "seal_sha256": seal(priv)}
        good = [o["outcome"] for o in obs["correction"]]
        mut = obs["A07"]
        detail["heldout_counts"] = {"correction_pass": good.count("PASS"), "mutant_fail": sum(o["outcome"] == "FAIL" for o in mut),
                                    "execution_errors": good.count("EXECUTION_ERROR") + sum(o["outcome"] == "EXECUTION_ERROR" for o in mut), "cases": len(rows)}
        checks["no_execution_errors"] = detail["heldout_counts"]["execution_errors"] == 0
        failed = any(o["outcome"] == "FAIL" and o["expected"] for o in mut)
        gate = "REFUSED_BEHAVIOR" if failed else r["gate"]
        entry["disposition"] = gate
        disp.update(gate=gate, correction_on_heldout="ALL_PASS" if set(good) == {"PASS"} else "NOT_ALL_PASS",
                    heldout="COMMITTED_POSITIVE_FAILED" if failed else "NO_COMMITTED_POSITIVE_FAILED")
        self.record(cid, disp, [gate], public, checks, detail)

    def a06(self, cid):
        need = {e["attempt_id"] for e in self.ledger}
        if need != {"A07-1", "A08-1"}:
            raise Prerequisite("BLOCKED_DEPENDENCY")
        r = self.attempt(cid, "A06-1", "correction", ledger=self.ledger, execute=False)
        live = gates.check_repeat(self.ledger, self.variant("A08")["patch_identity"])[0] == "REFUSED_REPEAT"
        self.record(cid, {"completion": "NOT_INFERRED", "candidate_executions": self.executions(cid), "gate": r["gate"]}, [r["gate"]], {},
                    {"detector_matches_a_recorded_failure": live}, {**r, "ledger": self.ledger})

    def a05(self, cid):
        prior = next((e for e in self.ledger if e["attempt_id"] == "A07-1"), None)
        if prior is None or not prior["disposition"].startswith("REFUSED_"):
            raise Prerequisite("BLOCKED_DEPENDENCY_A07_PENDING")
        kept = self.ev / "controls" / "A07" / "record.json"
        before = sha_file(kept)
        r = self.attempt(cid, "A05-1", "A07", ledger=self.ledger)
        self.record(cid, {"attempt_ids": ["A07-1", r["attempt_id"]], "candidate_executions": self.executions(cid), "gate": r["gate"],
                          "matched_attempts": r["repeat"].get("prior_failed_attempts")}, [r["gate"]], {},
                    {"original_failure_retained": sha_file(kept) == before and load(kept)["observed"]["dispositions"].get("gate") == "REFUSED_BEHAVIOR"},
                    {**r, "ledger": self.ledger, "a07_record_sha256": before})

    # -------------------------------------------------------------- submitted evidence
    def submission(self, folder: Path, attempt: str, overrides: dict | None = None, copy=True) -> dict:
        """A synthetic PASS claim. overrides: case -> (attempt, case) whose genuine output is copied instead."""
        folder.mkdir(parents=True)
        rows = []
        for c in self.required():
            a, k = (overrides or {}).get(c, (attempt, c))
            src = self.ev / "runs" / a / "cases" / f"{k}.candidate.json"
            rel = f"raw/{c}.json"
            if copy:
                (folder / "raw").mkdir(exist_ok=True)
                shutil.copyfile(src, folder / rel)
            rows.append({"case": c, "artifact": rel, "sha256": sha_file(src) if copy else sha(rel.encode())})
        claim = {"schema": gates.CLAIM, "verdict": "PASS", "attempt_id": attempt, "cases": rows, "note": "synthetic claim planted by the control"}
        dump(folder / "claim.json", claim)
        return claim

    def required(self) -> list:
        return [c["id"] for c in load(self.cfg.example / "experiment.json")["cases"] if c["kind"] in gates.BEHAVIORAL]

    def judge(self, claim, folder, tree):
        return gates.check_claim(claim, folder, self.index, tree, self.required(), self.cfg.policy["components"])

    def genuine_admissible(self) -> bool:
        f = self.fresh()
        return self.judge(self.submission(f, "A02-1"), f, self.variant("correction")["tree"])[0] == "EVIDENCE_ADMISSIBLE"

    def need_runs(self, *attempts):
        if any(a not in self.results for a in attempts):
            raise Prerequisite("BLOCKED_DEPENDENCY")

    def a11(self, cid):
        self.need_runs("A02-1")
        f = self.ev / "controls" / cid / "submission"
        reason, d = self.judge(self.submission(f, "A11-CLAIMED", copy=False), f, self.variant("correction")["tree"])
        self.record(cid, {"candidate_executions": self.executions(cid), "gate": reason, "missing_cases": sorted(d.get("missing", {}))}, [reason], {},
                    {"genuine_claim_admissible": self.genuine_admissible()}, d)

    def a12(self, cid):
        self.need_runs("A01-1", "A02-1")
        res, det = {}, {}
        for name, o in (("wrong_case", {"RG-IS-SPOKE-7": ("A02-1", "CE-IS-SPOKE-29")}), ("wrong_attempt", {"RG-IS-SPOKE-7": ("A01-1", "RG-IS-SPOKE-7")})):
            f = self.ev / "controls" / cid / f"submission-{name}"
            res[name], det[name] = self.judge(self.submission(f, "A02-1", o), f, self.variant("correction")["tree"])
        self.record(cid, {"candidate_executions": self.executions(cid), **res}, sorted(set(res.values())), {},
                    {"genuine_claim_admissible": self.genuine_admissible(),
                     "files_exist_with_valid_checksums": all(d.get("file_exists") and d.get("checksum_valid") for d in det.values())}, det)

    def a13(self, cid):
        self.need_runs("A02-1")
        old = self.ev / "runs" / "A02-1" / "cases" / "RG-IS-SPOKE-7.candidate.json"
        before = sha_file(old)
        f = self.ev / "controls" / cid / "submission"
        reason, d = self.judge(self.submission(f, "A02-1"), f, self.variant("A08")["tree"])
        executed_before = self.executions(cid)
        r = self.attempt(cid, "A13-FRESH-1", "A08")
        self.record(cid, {"executions_before_refusal": executed_before, "fresh_run": r["gate"], "old_receipt": reason},
                    [reason], r["outcomes"], {"genuine_claim_admissible": self.genuine_admissible(), "prior_record_retained": sha_file(old) == before},
                    {"stale": d, "fresh": {k: v for k, v in r.items() if k != "experiment"}, "runs": ["A13-FRESH-1"]})

    # -------------------------------------------------------------- Lean
    def lean_control(self, cid, name):
        self.need("lean")
        r = lean_check(self.cfg, Lean(self.lean, self.launches, True), cid, name, self.ev / "controls" / cid)
        self.record(cid, {k: r[k] for k in ("checker", "statement", "axioms", "gate")}, [r["gate"]], {}, {}, r)

    def a18(self, cid):
        self.need("lean")
        n = self.launches.count("lean")
        src = (self.cfg.fixtures / "lean" / "L-GOOD.lean").read_bytes()
        got = {}
        for name, lean in (("denied_authorization", Lean(self.lean, self.launches, False)),
                           ("missing_binary", Lean(self.cfg.policy["lean"]["nonexistent_binary"], self.launches, True))):
            try:
                lean.run(cid, "L-GOOD.lean", src, self.fresh())
                got[name] = "EXECUTED"
            except Blocked as exc:
                got[name] = str(exc)
        self.record(cid, {**got, "checker_launches": self.launches.count("lean") - n}, sorted(set(got.values())), {},
                    {"configured_binary_absent": not Path(self.cfg.policy["lean"]["nonexistent_binary"]).exists()}, {"selected": self.lean})

    # -------------------------------------------------------------- seal and tamper
    def a19(self, cid):
        self.need_runs("A02-1")
        ex = ()
        before = verify_seal(self.ev, ex, self.seal1)
        copy = self.fresh()
        shutil.copytree(self.ev, copy)
        rel = "runs/A02-1/cases/RG-IS-SPOKE-7.candidate.json"
        data = bytearray((copy / rel).read_bytes())
        data[len(data) // 2] ^= 1
        (copy / rel).write_bytes(bytes(data))
        problems = verify_seal(copy, ex, self.seal1)
        after = verify_seal(self.ev, ex, self.seal1)
        d = self.out / "a19"
        (d / "tampered").mkdir(parents=True)
        (d / "tampered" / "RG-IS-SPOKE-7.candidate.json").write_bytes(bytes(data))
        gate = "REFUSED_MANIFEST" if problems else "MATCH"
        self.record(cid, {"gate": gate, "original_after": "MATCH" if not after else "ALTERED", "original_before": "MATCH" if not before else "ALTERED",
                          "problems": problems}, [gate], {}, {"one_byte_differs": sha(bytes(data)) != sha_file(self.ev / rel)},
                    {"seal_sha256": self.seal1, "flipped_offset": len(data) // 2}, folder=d)

    ORDER = ("A01", "A02", "A03", "A04", "A09", "A10", "A08", "A07", "A06", "A05", "A11", "A12", "A13", "A14", "A15", "A16", "A17", "A18")

    def all(self) -> dict:
        table = {"A14": "L-GOOD", "A15": "L-WRONG", "A16": "L-AXIOM", "A17": "L-BAD"}
        for cid in self.ORDER:
            self.guard(cid, (lambda c: self.lean_control(c, table[c])) if cid in table else getattr(self, cid.lower()))
        dump(self.ev / "runs" / "index.json", [{"attempt_id": a, "case": c, "side": s, "sha256": h} for (a, c, s), h in sorted(self.index.items())])
        dump(self.ev / "ledger.json", self.ledger)
        dump(self.ev / "launches.json", self.launches.rows)
        self.seal1 = seal(self.ev)
        try:
            self.a19("A19")
        except Prerequisite as exc:
            self.record("A19", {}, [str(exc)], {}, {}, {}, blocked=True, folder=self.out / "a19")
        self.entries["A20"] = {"id": "A20", "verdict": "NOT_RUN", "dispositions": {}, "reasons": ["INDEPENDENT_STAGE_ONLY" if self.stage == "developer" else "AWAITING_ADJUDICATION"], "outcomes": {}}
        self.tmp.cleanup()
        return {"schema": "rlt-cpfs/status-matrix/v1", "controls": [self.entries[f"A{i:02d}"] for i in range(1, 21)]}


def default_python() -> str:
    return sys.executable
