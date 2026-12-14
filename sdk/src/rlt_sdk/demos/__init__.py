"""Local demonstrations (RLT-SDK-001 D1–D8). No AI model and no network are involved.

    rlt-sdk demo            # D1–D4 and D8 (mathematical; need only the RLT executable)
    rlt-sdk demo all --allow-exec   # adds D5–D7 (comparative; need Linux user namespaces and git)
    rlt-sdk demo 3          # one demonstration

Each demonstration states what it expects, runs, and reports MATCH or MISMATCH.
A demonstration that needs unavailable isolation reports SKIPPED with the reason.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from importlib import resources
from pathlib import Path

from ..client import RLT
from ..discovery import sha256_file

TAMPER_FROM = "(s1 (= (+ 6 0) 6) (inst add_zero (x 6)))"
TAMPER_TO = "(s1 (= (+ 6 0) 7) (inst add_zero (x 6)))"


def _data() -> Path:
    return Path(str(resources.files(__package__) / "data"))


class Demo:
    def __init__(self, rlt: RLT, workdir: Path, verbose: bool = True):
        self.rlt, self.work, self.verbose = rlt, workdir, verbose
        self.rows: list[dict] = []
        self._cert: Path | None = None

    def expect(self, demo: str, what: str, observed, expected) -> bool:
        ok = observed == expected
        self.rows.append({"demo": demo, "check": what, "observed": observed, "expected": expected,
                          "result": "MATCH" if ok else "MISMATCH"})
        if self.verbose:
            print(f"    {'MATCH   ' if ok else 'MISMATCH'} {what}: {observed!r}" + ("" if ok else f" (expected {expected!r})"))
        return ok

    def show(self, res) -> None:
        if self.verbose:
            print("    " + res.summary().replace("\n", "\n    "))

    def certificate(self) -> Path:
        """A kernel-replayed certificate for 30 = 2 × 3 × 5, found by D1 and copied out of RLT's area."""
        if self._cert is None:
            res = self.rlt.prove("30 = 2 × 3 × 5", id="DEMO-THIRTY")
            c = (res.certificate or {}).get("path")
            if not res.verified or not c:
                raise RuntimeError(f"cannot obtain a certificate: {res.status}")
            self._cert = self.work / "thirty.rlt"
            shutil.copyfile(self.rlt.root / c, self._cert)
        return self._cert

    # D1 -------------------------------------------------------------------------------------
    def d1(self):
        """A proved mathematical relationship: 30 = 2 × 3 × 5 under NAT-DEC and PEANO-ARITH."""
        r = self.rlt.prove("30 = 2 × 3 × 5", id="DEMO-THIRTY")
        self.show(r)
        self.expect("D1", "status", r.status, "VERIFIED")
        self.expect("D1", "discovery", r.discovery, "PROVED")
        self.expect("D1", "independent replay of the discovered certificate",
                    (r.document or {}).get("replay", {}).get("status"), "REPRODUCED")
        self.expect("D1", "mathematical evidence", r.mathematical, "ESTABLISHED")
        self.expect("D1", "result digest recomputed in Python and by rlt", r.digest_verified and
                    self.rlt.verify_result({**r.document, **({"environment": r.environment} if r.environment else {})}), True)
        s = self.rlt.verify("30 = 2 × 3 × 5", self.certificate(), id="DEMO-THIRTY-SUPPLIED")
        self.expect("D1", "the same certificate supplied for independent checking", s.status, "VERIFIED")

    # D2 -------------------------------------------------------------------------------------
    def d2(self):
        """A rejected certificate: one step of a valid proof is altered (6 + 0 = 7)."""
        text = self.certificate().read_text(encoding="utf-8")
        if TAMPER_FROM not in text:
            raise RuntimeError("certificate layout changed; update the demonstration")
        bad = self.work / "thirty-tampered.rlt"
        bad.write_text(text.replace(TAMPER_FROM, TAMPER_TO, 1), encoding="utf-8")
        r = self.rlt.verify("30 = 2 × 3 × 5", bad, id="DEMO-TAMPERED")
        self.show(r)
        self.expect("D2", "status", r.status, "NOT_VERIFIED")
        self.expect("D2", "kernel verdict", (r.document or {}).get("kernel", {}).get("status"), "REJECT")
        self.expect("D2", "mathematical evidence", r.mathematical, "NOT_ESTABLISHED")

    # D3 -------------------------------------------------------------------------------------
    def d3(self):
        """A statement mismatch: a kernel-valid proof of 30 = 2 × 3 × 5 offered for 30 = 3 × 2 × 5."""
        r = self.rlt.verify("30 = 3 × 2 × 5", self.certificate(), id="DEMO-MISMATCH")
        self.show(r)
        self.expect("D3", "status", r.status, "STATEMENT_MISMATCH")
        self.expect("D3", "mathematical evidence", r.mathematical, "NOT_ESTABLISHED")

    # D4 -------------------------------------------------------------------------------------
    def d4(self):
        """Proof search exhaustion, which claims nothing about truth.

        Commutativity of addition holds in the natural numbers but is not provable in Robinson's Q
        (no induction); 30 = 2 × 3 × 7 is false. Bounded search reports the same thing for both:
        no proof within the bounds. Neither result is a claim of falsehood."""
        a = self.rlt.prove("∀x. ∀y. x + y = y + x", convention="NAT-LOGIC", axiom_set="ROBINSON-Q",
                           id="DEMO-COMMUTATIVITY")
        b = self.rlt.prove("30 = 2 × 3 × 7", bounds={"depth": 4}, id="DEMO-PRODUCT-237")
        for r, n in ((a, "x + y = y + x in ROBINSON-Q"), (b, "30 = 2 × 3 × 7")):
            self.show(r)
            self.expect("D4", f"{n}: status", r.status, "NOT_VERIFIED")
            self.expect("D4", f"{n}: discovery", r.discovery, "NOT_FOUND_WITHIN_BOUNDS")
            self.expect("D4", f"{n}: open obligation", [o.get("kind") for o in r.obligations], ["discovery"])
        self.expect("D4", "mathematical evidence is the same for both: not established (no refutation is claimed)",
                    [a.mathematical, b.mathematical], ["NOT_ESTABLISHED", "NOT_ESTABLISHED"])

    # D5–D7 ----------------------------------------------------------------------------------
    def _experiment(self) -> Path:
        dst = self.work / "rv004-synthetic"
        if not dst.exists():
            shutil.copytree(_data() / "rv004-synthetic", dst)
        return dst / "experiment.json"

    def _compare(self):
        if not hasattr(self, "_cmp"):
            from rlt_rv.compare.sandbox import IsolationUnavailable, probe
            try:
                probe()
            except IsolationUnavailable as exc:
                self._cmp = exc
                return exc
            self._cmp = self.rlt.compare(self._experiment(), self.work / "rv004-out", allow_exec=True)
            self.show(self._cmp)
        return self._cmp

    def _skip(self, demo, res) -> bool:
        if isinstance(res, Exception):
            self.rows.append({"demo": demo, "check": "isolation", "observed": str(res)[:200], "expected": None,
                              "result": "SKIPPED"})
            if self.verbose:
                print(f"    SKIPPED  isolation unavailable: {res}")
            return True
        return False

    def d5(self):
        """A reproduced software defect: wheel30 spokes() omits residue 29 on the baseline commit."""
        c = self._compare()
        if self._skip("D5", c):
            return
        spokes = next(r for r in c.assessment["requirements"] if r["id"] == "REQ-SPOKES")
        self.expect("D5", "REQ-SPOKES defect", spokes["defect"], "REPRODUCED")
        self.expect("D5", "registered RLT claims for the requirement", spokes["mathematical"]["status"], "VERIFIED")

    def d6(self):
        """A correction demonstrated on registered cases, with no universal-correctness claim."""
        c = self._compare()
        if self._skip("D6", c):
            return
        spokes = next(r for r in c.assessment["requirements"] if r["id"] == "REQ-SPOKES")
        self.expect("D6", "REQ-SPOKES correction", spokes["correction"], "DEMONSTRATED_ON_REGISTERED_CASES")
        self.expect("D6", "universal correctness", spokes["universal_correctness"], "NOT_ESTABLISHED")
        self.expect("D6", "overall", c.status, "SUPPORTED")
        ref = json.loads((_data() / "rv004-synthetic" / "expected" / "assessment.json").read_text(encoding="utf-8"))
        self.expect("D6", "assessment digest equals the committed RLT-RV-004 reference",
                    c.assessment_sha256, ref["assessment_sha256"])

    def d7(self):
        """Regression and negative controls, including SDK-level negatives that must refuse to run."""
        c = self._compare()
        if self._skip("D7", c):
            return
        ctl = c.assessment["controls"]
        self.expect("D7", "regression control", ctl["regression"]["status"], "PRESERVED")
        self.expect("D7", "negative control (discriminates baseline from candidate)", ctl["negative"]["status"],
                    "DISCRIMINATING")
        self.expect("D7", "execution-error control", ctl["execution"]["status"], "ERRORS_DETECTED")
        n1 = self.rlt.compare(self._experiment(), None, allow_exec=False)
        self.expect("D7", "without --allow-exec nothing runs", n1.status, "INVALID")
        exp = self._experiment()
        bad = exp.parent.parent / "rv004-tampered"
        if bad.exists():
            shutil.rmtree(bad)
        shutil.copytree(exp.parent, bad)
        with open(bad / "subject.bundle", "ab") as f:
            f.write(b"\0")
        n2 = self.rlt.compare(bad / "experiment.json", None, allow_exec=True)
        self.expect("D7", "a subject bundle that differs from its pinned digest is refused", n2.status, "INVALID")
        n3 = self.rlt.compare(exp, None, allow_exec=True, skip_rlt=True)
        self.expect("D7", "without the RLT audits the result is at most", n3.status, "INCONCLUSIVE")

    # D8 -------------------------------------------------------------------------------------
    def d8(self):
        """Separate mathematical, computational and physical evidence records."""
        art = "schemas/rlt-claim-1.schema.json"
        ev = {"computational": [{"id": "schema-file", "description": "a file identified by its bytes only",
                                 "artifact": {"path": art, "sha256": sha256_file(self.rlt.root / art)}}],
              "physical": {"applicability": "claimed", "claims": ["thirty is the modulus of a 30-spoke wheel"]}}
        r = self.rlt.prove("(1 + 1) × 3 × 5 = 30", evidence=ev, id="DEMO-EVIDENCE")
        self.show(r)
        self.expect("D8", "mathematical", r.mathematical, "ESTABLISHED")
        self.expect("D8", "computational (bytes identified; content not evaluated)",
                    [c.get("status") for c in r.computational], ["IDENTITY_VERIFIED"])
        self.expect("D8", "physical (recorded as stated, never established by the kernel)", r.physical, "UNESTABLISHED")
        c = self.rlt.prove("∀x. 1 + x = x + 1", convention="NAT-LOGIC", axiom_set="ROBINSON-Q",
                           assumptions=[("comm", "∀x. ∀y. x + y = y + x")], id="DEMO-CONDITIONAL")
        self.show(c)
        self.expect("D8", "conditional statement", c.mathematical, "ESTABLISHED_UNDER_ASSUMPTIONS")
        self.expect("D8", "the assumption stays an open obligation", [o.get("kind") for o in c.obligations],
                    ["assumptions"])


ALL = ["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8"]
MATH = ["d1", "d2", "d3", "d4", "d8"]


def run(rlt: RLT, which: list[str], verbose: bool = True) -> list[dict]:
    with tempfile.TemporaryDirectory(prefix="rlt-sdk-demo-") as td:
        d = Demo(rlt, Path(td), verbose)
        for name in which:
            fn = getattr(d, name)
            if verbose:
                print(f"\n{name.upper()}  {fn.__doc__.splitlines()[0]}")
            try:
                fn()
            except Exception as exc:  # a crash is a mismatch, reported, never hidden
                d.rows.append({"demo": name.upper(), "check": "ran without error", "observed": repr(exc),
                               "expected": None, "result": "MISMATCH"})
                if verbose:
                    print(f"    MISMATCH crashed: {exc!r}")
        return d.rows


def main(args) -> int:
    from ..cli import _client
    rlt = _client(args)
    w = args.which.lower()
    if w == "all":
        which = ALL if args.allow_exec else MATH
    else:
        which = ["d" + w.lstrip("d")]
        if which[0] not in ALL:
            print(f"unknown demonstration {args.which!r}; choose 1-8 or all")
            return 64
        if which[0] in ("d5", "d6", "d7") and not args.allow_exec:
            print("D5-D7 execute subject code inside the isolation sandbox; pass --allow-exec")
            return 64
    rows = run(rlt, which, verbose=not args.json)
    bad = [r for r in rows if r["result"] == "MISMATCH"]
    skipped = [r for r in rows if r["result"] == "SKIPPED"]
    if args.json:
        print(json.dumps({"format": "rlt-sdk/demo/1", "rows": rows}, indent=2, ensure_ascii=False))
    else:
        print(f"\ndemonstrations: {len(rows) - len(bad) - len(skipped)} MATCH, {len(bad)} MISMATCH, "
              f"{len(skipped)} SKIPPED" + ("" if args.allow_exec or args.which != "all" else
                                          " (D5-D7 need --allow-exec)"))
    return 1 if bad else 0
