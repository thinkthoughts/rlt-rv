#!/usr/bin/env python3
"""Builds the five example records, the 31-against-30 control and the nonphysical control.

    RLT_SDK_RLT_ROOT=<kernel at 06763c7> python -I make.py PACKAGE_ROOT     with the accepted SDK 0.1.0.dev5

Four describe existing projects at pinned commits: their text is a written summary, their status words are the projects' own.
RLT-THIRTY, CT-THIRTY-ONE and CT-SPOKES are executed here with the accepted SDK's synthetic studies.
"""
import hashlib, json, shutil, sys, tempfile
from pathlib import Path
from rlt_sdk.workspace import Workspace, examples, export
OUT, D = Path(sys.argv[1]).resolve() / "examples", "2026-12-24"
sha = lambda b: hashlib.sha256(b).hexdigest()
dump = lambda d: (json.dumps(d, indent=1, ensure_ascii=False) + "\n").encode()
OPEN = lambda i, t, w=None, blocks=(): {"id": i, "text": t, "state": "OPEN", "basis": None, "waits_for": w, "blocks": list(blocks)}
OUTS = lambda i, t, b: {"id": i, "text": t, "state": "OUT_OF_SCOPE", "basis": b, "waits_for": None, "blocks": []}
C = lambda i, t, b: {"id": i, "text": t, "basis": b}
Df = lambda i, t, m: {"id": i, "term": t, "meaning": m}
A = lambda i, k, t: {"id": i, "kind": k, "text": t}
P = lambda i, t, k, b="none": {"id": i, "text": t, "kind": k, "bound": b}
def St(i, sys_, name, version, text, ident, parts, assume=(), ob=None): return {"id": i, "system": sys_, "name": name, "version": version, "text": text, "identity": ident and dict(zip(("scheme", "value"), ident)), "parts": list(parts), "assumptions": list(assume), "obligation": ob}
def Ev(i, lane, parts, text, tool, status, run_by, poss, repo, commit, date, st=None, strength=None, trusts=(), art=None, obs=None):
    return {"id": i, "lane": lane, "statement": st, "parts": list(parts), "text": text, "native": {"tool": tool, "status": status}, "strength": strength, "trusts": list(trusts), "run_by": run_by, "possession": poss,
            "repository": repo, "commit": commit, "artifact": art and dict(zip(("sha256", "bytes", "locator", "storage"), (*art, "by-reference") if len(art) == 3 else art)), "date": date, "observation": obs}
def write(name, title, standing, claim, evidence, reqs, reviews=(), replays=(), acceptance=(), package=None):
    d = OUT / name; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    claim = {"format": "rlt-studio/claim/2-draft", "nature": "research", **claim}; cb = dump(claim); cs = sha(cb); (d / "claim.json").write_bytes(cb)
    def put(p, doc): b = dump(doc); (d / p).parent.mkdir(exist_ok=True); (d / p).write_bytes(b); return {"path": p, "sha256": sha(b)}
    st = {s["id"]: s for s in claim["statements"]}
    rv = [put(f"reviews/{r['id']}.json", {"format": "rlt-studio/correspondence/2-draft", "id": r["id"], "claim_sha256": cs, "source_version": claim["source"]["version"], "statement": r["statement"], "statement_text_sha256": sha(st[r["statement"]]["text"].encode()), "statement_version": st[r["statement"]]["version"], **{k: r[k] for k in ("date", "supersedes", "reviewer", "independence", "scope", "items", "context", "result", "rationale", "evidence_refs")}}) for r in reviews]
    rec = {"format": "rlt-studio/research-record/2-draft", "id": claim["id"], "title": title, "standing": dict(zip(("word", "note"), standing)), "claim": {"path": "claim.json", "sha256": cs},
           "evidence": put("evidence.json", {"format": "rlt-studio/evidence/2-draft", "claim_sha256": cs, "items": evidence}),
           "requirements": put("requirements.json", {"format": "rlt-studio/requirements/2-draft", "claim_sha256": cs, "items": reqs}), "reviews": rv, "package": package(d, cb) if package else None, "replays": list(replays), "acceptance": list(acceptance)}
    (d / "record.json").write_bytes(dump(rec)); print(name, cs[:12])

# 1 ---- finite relationship, executed here
def study(name, ident, title, question=None):
    def run(d, cb):
        t = Path(tempfile.mkdtemp()); s = t / "s"; shutil.copytree(Path(examples.__file__).with_suffix("") / name, s); reg = json.loads((s / "registration.json").read_text())
        reg.update(id=ident, title=title)
        if question: reg["question"] = question
        reg["artifacts"].append({"id": "CLAIM", "role": "other", "path": "inputs/claim.json", "sha256": sha(cb), "bytes": len(cb), "required": True})
        reg["obligations"].append({"id": "CLAIM-BYTES", "workflow": "RLT-OP-005", "role": "claim", "required": True, "question": "Is the claim record present as registered?", "spec": {"artifacts": ["CLAIM"]}, "expect": {"native": "INVENTORY_COMPLETE"}})
        (s / "materials/inputs/claim.json").write_bytes(cb); (s / "registration.json").write_text(json.dumps(reg, indent=1))
        w = Workspace.register(s / "registration.json", t / "w"); w.acquire(s / "materials"); w.execute(allow_exec=True); w.reconcile(); m = w.freeze(); w.report(); export(w, d / "package.zip")
        return {"path": "package.zip", "sha256": sha((d / "package.zip").read_bytes()), "freeze_manifest_sha256": m, "claim_path": "workspace/inputs/claim.json"}
    return run
SDKV = "rlt-sdk 0.1.0.dev5, sdk tree b891b732f38908e7a93205c196e2c1a8d0fdbe64"
THIRTY = St("S1", "rlt", None, SDKV + "; kernel 06763c72114953a9b1f2251b8e7d993aae9674a6", "30 = 2 × 3 × 5", ("rlt-statement-sha256", "97847922aa6f967711b16afbbfb727830ab4a82a7f24ba647aab0f01902bc09e"), ["P1"], ["A1"], "OB-PROVE")
write("rlt-thirty", "Thirty from 2, 3 and 5", ("NO_DECISION", "Developer run of the accepted SDK's synthetic study."), {
  "id": "RLT-THIRTY", "text": "Thirty is the product of 2, 3 and 5.", "amends_sha256": None,
  "source": {"kind": "own", "attribution": "RLT SDK, synthetic arithmetic study", "citation": "rlt-sdk 0.1.0.dev5, workspace example 'arithmetic'", "locator": "sdk/src/rlt_sdk/workspace/examples/arithmetic/registration.json", "sha256": None, "wording": "paraphrase", "may_publish": True, "version": SDKV},
  "parts": [P("P1", "2 × 3 × 5 equals 30", "mathematical", "exact")],
  "conventions": [C("C1", "Numerals are decimal; × is multiplication of natural numbers.", "RLT convention NAT-DEC")], "definitions": [], "assumptions": [A("A1", "axiom-set", "PEANO-ARITH, the axiom set named in the kernel's result")],
  "statements": [THIRTY]},
  [], [OPEN("R1", "An independent reader compares the sentence with the formula."), OPEN("R2", "The package is replayed by somebody else on another machine.")], package=study("arithmetic", "RLT-THIRTY", "Thirty from 2, 3 and 5", "Is 30 the product of 2, 3 and 5?"))
write("../controls/thirty-one", "Mandatory control: a false claim beside a true theorem", ("NO_DECISION", "Negative control. The claim is false on purpose."), {
  "id": "CT-THIRTY-ONE", "text": "Thirty-one is the product of 2, 3 and 5.", "amends_sha256": None,
  "source": {"kind": "own", "attribution": "RLT Studio roadmap", "citation": "Probe S3-P03", "version": "2026-12-24", "locator": "docs/rlt-studio-003/reviewed/probes/probes.py", "sha256": None, "wording": "verbatim", "may_publish": True},
  "parts": [P("P1", "2 × 3 × 5 equals 31", "mathematical", "exact")], "conventions": [C("C1", "Numerals are decimal; × is multiplication of natural numbers.", "RLT convention NAT-DEC")], "definitions": [], "assumptions": [A("A1", "axiom-set", "PEANO-ARITH, the axiom set named in the kernel's result")],
  "statements": [THIRTY]}, [], [OPEN("R1", "An independent reader compares the sentence with the formula.")], package=study("arithmetic", "CT-THIRTY-ONE", "A false claim beside a true theorem", "Is thirty-one the product of 2, 3 and 5?"))
write("../nonphysical-control/sdk-spoke-count", "Nonphysical control: the SDK's synthetic spoke count", ("NO_DECISION", "Synthetic by construction. Nobody counted anything."), {
  "id": "CT-SPOKES", "nature": "synthetic-control", "text": "A supplied file states that thirty spokes were counted once each.", "amends_sha256": None,
  "source": {"kind": "own", "attribution": "RLT SDK, synthetic evidence study", "citation": "rlt-sdk 0.1.0.dev5, workspace example 'evidence', record PH-COUNT", "version": SDKV, "locator": "sdk/src/rlt_sdk/workspace/examples/evidence/registration.json", "sha256": None, "wording": "paraphrase", "may_publish": True},
  "parts": [P("P1", "The registered file is present with its registered bytes", "computational")], "conventions": [], "definitions": [], "assumptions": [A("A1", "scope", "The file is invented. It describes no wheel, device or event.")], "statements": []},
  [Ev("E1", "execution", ["P1"], "The SDK compared the file with its registered digest. This is an inventory check of synthetic data.", "rlt-sdk RLT-OP-005", "INVENTORY_COMPLETE", "developer", "INSPECTED", "https://github.com/thinkthoughts/rlt-rv", "78e52864ec61d0bf45e0f7bacd9468aaa9ee1903", D, art=("7584bbebde24818622878f8b6f30dd496b3cc0e1c40299df34c836c3e7ed7204", 23, "workspace/inputs/record/observations.csv", "embedded"))],
  [OUTS("R1", "Any physical count.", "The data are synthetic.")], package=study("evidence", "CT-SPOKES", "Synthetic spoke count"))

# 2 ---- finite relationship with bounds
R, RC = "https://github.com/thinkthoughts/rlt", "6514e29a59e2805b7feded176763318afe05b1d5"
QB = ("edbef6f89ff2e4fb2cd4bbf5b61fc4d81bc75016d685d1e61d90251eee64273d", 553, "research/qec-002b/MANIFEST.sha256"); QA = ("839cb14e5a04a5f12b7adc2ea4829b5fe7a013c57102c6fd7a2837befc3ff8dd", 383, "research/qec-002a/MANIFEST.sha256")
write("rlt-qec-002", "The smallest hidden error in a 90-qubit base complex", ("ACCEPTED", "X sector of the base complex, as recorded in RLT-QEC-002b."), {
  "id": "RLT-QEC-002", "text": "In the X sector of the 90-qubit base complex, k = 8 and the smallest nontrivial cycle has weight between 8 and 10.", "amends_sha256": None,
  "source": {"kind": "own", "attribution": "RLT, on the construction of the QECLean bb-distance-lean project", "citation": "RLT-QEC-002b, section 8", "locator": f"{R}/blob/{RC}/docs/RLT-QEC-002b.md", "sha256": "15b2f3376c2b2a3aa6e2629a1270eb945eba9dd0e3cf3abce922b7f1a0c9917f", "wording": "paraphrase", "may_publish": True, "version": RC},
  "parts": [P("P1", "k = 8", "mathematical", "exact"), P("P2", "d_X ≤ 10", "mathematical", "upper"), P("P3", "d_X ≥ 8", "mathematical", "lower")],
  "conventions": [C("C1", "Arithmetic is modulo 2 over the group Z15 × Z3, with A = x⁹ + y + y² and B = 1 + x¹⁰ + x¹¹.", "RLT-QEC-002b, section 1")],
  "definitions": [Df("D1", "d_X", "the smallest number of qubits in an X cycle that is not a boundary")],
  "assumptions": [A("A1", "scope", "The X sector only; the code distance also needs the Z sector.")],
  "statements": [St("S1", "lean", "base_logical_floor", "a83cafad4d041427af4ddb54085493d3f9dd02d2", "baseCover.LogicalFloor 8", None, ["P3"], ["A1"])]},
  [Ev("E1", "proof", ["P1"], "Rank certificates for both boundary maps, 41 and 41, and a reviewed dimension argument.", "check_witness.py", "level V", "developer", "INSPECTED", R, RC, "2026-11-25", strength="CERTIFICATE_CHECKED", trusts=["the checking program and Python", "a reviewed dimension argument"], art=QB),
   Ev("E2", "proof", ["P2"], "One explicit cycle of weight 10, with a certificate that it is not a boundary.", "check_witness.py", "level V", "developer", "INSPECTED", R, RC, "2026-11-25", strength="CERTIFICATE_CHECKED", trusts=["the checking program and Python"], art=QB),
   Ev("E3", "proof", ["P3"], "Every cycle of weight 7 or less is listed, and each is a boundary. That the list is complete rests on a reviewed argument.", "RLT-QEC-002a", "level R", "developer", "INSPECTED", R, RC, "2026-11-25", strength="REVIEWED_ARGUMENT", trusts=["the completeness argument", "its match with the program"], art=QA),
   Ev("E4", "proof", ["P3"], "The upstream project states this bound as a Lean theorem. RLT has not rebuilt it.", "upstream report", "stated", "claim-author", "REPORTED", "https://github.com/QECLean/bb-distance-lean", "a83cafad4d041427af4ddb54085493d3f9dd02d2", "2026-11-25", st="S1", strength="REPORTED_BY_SOURCE", trusts=["the upstream report"]),
   Ev("E5", "execution", ["P1", "P2", "P3"], "Both reproductions ran again: 46 masks, ranks 41 and 41, k = 8, weight 10.", "reproduce.sh", "PASS", "developer", "INSPECTED", R, RC, "2026-12-23", art=QB)],
  [OPEN("R1", "The exact value of d_X: 8, 9 or 10.", "RLT-QEC-002c"), OPEN("R2", "The Z sector, and with it the code distance.", "obligation O-8"), OPEN("R3", "Rebuild the upstream Lean theorem and list its axioms.", "obligation O-6"), OPEN("R4", "Record strength and direction of each bound under an accepted rule.", "RV-DEV-015"),
   OUTS("R5", "Any device, qubit or error rate.", "The study is mathematics and computation; no device was involved.")],
  replays=[{"by": "ChatGPT execution audit", "relation": "independent", "result": "REPRODUCED", "possession": "REPORTED", "native": "ACCEPT, with two nonblocking findings", "date": "2026-11-25", "scope": "Revision 3 at 444844c. Both findings were addressed afterwards, in Revision 4.", "reference": f"{R}/blob/{RC}/docs/RLT-QEC-002b.md", "differences": []}],
  acceptance=[{"decision": "ACCEPTED", "by": "RLT, as recorded in RLT-QEC-002b", "date": "2026-11-25", "scope": "X sector of the base complex; O-1 to O-8 stay open", "reference": f"{R}/blob/{RC}/docs/RLT-QEC-002b.md"}])

# 3 ---- classical equation
I, IC, IP = "https://github.com/thinkthoughts/InfinityTwo", "74376ec1a459808162b7cea9d1899d0ca6efb852", "82c7a8ad0a7654259804ecd4226a5e289317b8cd"
HL = ("source-file-sha256", "724e35f9fe9c24e1e6f821da9aab515acdb0911d948924234bed93a6d8fb5b4c")
VPS = ("647ab4a7a08cf4747f600258bc2da8a0fe2c6e32b92268ac07871f1d6d858f90", 1415326, "RLT-RL-001A/publication/2026-12-21/rlt-rl-001a-vps-20261221.tar.gz at " + IP[:12])
T1 = "theorem no_stage_matches {m : ℕ} (hm : 0 < m) {κ : ℝ} (hκ : 0 < κ) {u : ℝ → ℝ → ℝ} (hu : HeatSolution κ u) (h0 : ∀ x, u x 0 = 1 + cos (m * x)) : (∀ i : ℤ, u (node m i) 0 = ((1 + 1 * alt i : ℚ) : ℝ)) ∧ ∀ t, 0 < t → ∀ k : ℕ, u (node m 0) t ≠ ((stages k (fun i => 1 + 1 * alt i) 0 : ℚ) : ℝ)"
T2 = "theorem mode_convergence (n h φ : ℝ) (hnh : |n * h| ≤ 1) (k : ℕ) (i : ℤ) : |(stepR^[k] fun j => sin (n * (j * h) + φ)) i - exp (-(n ^ 2 * (k * h ^ 2 / 2))) * sin (n * (i * h) + φ)| ≤ 2 / 3 * n ^ 4 * (k * h ^ 2 / 2) * h ^ 2"
SELF = {"id": "claude-developer", "name": "Claude, developer session", "kind": "model", "role": "formalization-author"}
NOTIND = {"independent": False, "basis": "Wrote the formalization under review.", "recorded_by": "Claude, developer session"}
def rl(i, st, part): return Ev(i, "proof", [part], "Accepted by Lean 4.37.0-rc1 and replayed by OxiLean and pinned Nanoda; only the three standard axioms.", "OxiLean 0.1.7, Nanoda pinned", "PASS, local and closure", "independent", "INSPECTED", I, IC, "2026-12-21", st=st, strength="KERNEL_CHECKED", trusts=["propext", "Classical.choice", "Quot.sound", "the shared Lean export"], art=VPS)
write("rlt-rl-001a-heat", "Averaging neighbours and the classical heat equation", ("ACCEPTED", "The finite formulas within the audited scope. The link from RL.mode_convergence to the classical equation is open and lies outside that acceptance."), {
  "id": "RLT-RL-001A-HEAT", "text": "Repeated averaging of neighbours is not exactly the classical heat equation sampled at points. For a fixed wave it converges to it as the grid is refined.", "amends_sha256": None,
  "source": {"kind": "own", "attribution": "RLT, on David Swanagon's InfinityTwo archive", "citation": "RLT-RL-001A, research conclusions", "locator": f"{I}/blob/{IP}/RLT-RL-001A/publication/2026-12-21/README.md", "sha256": "4a4dde4be60af0317eab494fcd3ae256ef81b2e4b1d36cce9a872ae26d67cc0d", "wording": "paraphrase", "may_publish": True, "version": IP},
  "parts": [P("P1", "On 2m points, starting from 1 + cos(mx), no stage equals the sampled classical solution at any later time", "mathematical"), P("P2", "For a wave with |nh| ≤ 1, the error against the classical solution is at most (2/3) n⁴ (κt) h²", "mathematical", "upper")],
  "conventions": [C("C1", "The heat equation is u_t = κ u_xx on a circle of circumference 2π, with κ > 0.", "RLHeat.lean, HeatSolution"), C("C2", "Agreement means equality of point samples at the grid positions.", "CORRESPONDENCE.md"), C("C3", "Stage k is read as the time with κt = k h²/2.", "CORRESPONDENCE.md")],
  "definitions": [Df("D1", "stage", "one application of u(i) → (u(i−1) + u(i+1)) / 2 at every position"), Df("D2", "classical solution", "continuous down to t = 0, periodic, with the derivatives in the equation for t > 0")],
  "assumptions": [A("A1", "axiom-set", "propext, Classical.choice, Quot.sound"), A("A2", "hypothesis", "|n h| ≤ 1, for P2")],
  "statements": [St("S1", "lean", "RL.no_stage_matches", IC, T1, HL, ["P1"], ["A1"]), St("S2", "lean", "RL.mode_convergence", IC, T2, HL, ["P2"], ["A1", "A2"])]},
  [rl("E1", "S1", "P1"), rl("E2", "S2", "P2"), Ev("E3", "execution", ["P2"], "The archive's own refinement run gives an error ratio of 16.0 from M = 64 to 256.", "E_heat.py", "259 of 259 checks, logs identical", "independent", "INSPECTED", I, IC, "2026-12-21", art=VPS),
   Ev("E4", "execution", ["P1", "P2"], "The Lean export that both checkers replayed. It stays outside this record and is named by its content.", "leanexport", "exit 0", "developer", "REPORTED", I, IC, "2026-12-21", art=("1b39a315998105102b65e19f13531b5667e73da0b3b764e60d8f22426fabc871", 161546492, "rebuilt by the RLT-RL-001A procedure; digest from RLT-RL-001A/evidence/exports.json"))],
  [OPEN("R1", "A claim author or independent reader compares both theorems with the written claim."), OPEN("R2", "Open question: does the explicit wave in RL.mode_convergence equal the classical solution at κt = k h²/2? The theorem bounds the distance to that wave and never mentions HeatSolution. A proof or an accepted convention is needed before P2 counts as shown for the classical heat equation.", blocks=["S2"]),
   OPEN("R3", "Record statement digests that ignore bound names and export order.", "RV-DEV-011, extended"), OPEN("R4", "Studio import of the 161,546,492-byte export, above its 64 MiB upload limit.", "Studio 004, import by reference"),
   OUTS("R5", "Heat in any material.", "The accepted record draws no conclusion about physical observations.")],
  reviews=[{"id": "RV-S1", "statement": "S1", "date": D, "supersedes": None, "reviewer": SELF, "independence": NOTIND, "scope": {"parts": ["P1"], "left_out": "The proof itself, which is the kernel's question."}, "items": [{"part": "P1", "relation": "SAME", "note": "Covers every m > 0 and κ > 0, and every way of assigning times to stages. Site 0 already separates the two."}], "context": [{"ref": "C1", "agrees": True, "note": "HeatSolution states the same equation, circle and sign."}, {"ref": "C2", "agrees": True, "note": "The theorem compares point values."}], "result": "FAITHFUL", "rationale": "Read against RLHeat.lean at the pinned commit. The theorem quantifies over HeatSolution, which states the claimed equation.", "evidence_refs": ["E1"]},
           {"id": "RV-S2", "statement": "S2", "date": D, "supersedes": None, "reviewer": SELF, "independence": NOTIND, "scope": {"parts": ["P2"], "left_out": "Whether the missing relationship is true."}, "items": [{"part": "P2", "relation": "FORMAL_WEAKER", "note": "The theorem bounds the distance to an explicit decaying wave. That this wave is the classical solution is left to the reader."}], "context": [{"ref": "C3", "agrees": True, "note": "k h²/2 stands where κt is meant."}], "result": "FAITHFUL_IN_PART", "rationale": "Read against RLHeat.lean at the pinned commit. wave1_solution covers 1 + cos(mx); no theorem there covers the wave used here.", "evidence_refs": ["E2"]}],
  replays=[{"by": "Dan Hawkley, VPS", "relation": "independent", "result": "REPRODUCED", "possession": "INSPECTED", "native": "RL_ACCEPTANCE=PASS, 14 of 14 stages", "date": "2026-12-21", "scope": "Baseline, corrections, 33 Lean theorems, three engine configurations", "reference": f"{I}/tree/{IP}/RLT-RL-001A/publication/2026-12-21", "differences": []}],
  acceptance=[{"decision": "ACCEPTED", "by": "Dan Hawkley", "date": "2026-12-21", "scope": "The archive's finite formulas within the audited scope", "reference": f"{I}/blob/{IP}/RLT-RL-001A/publication/2026-12-21/README.md"}])

# 4 ---- numerical experiment
F, FC, FR = "https://github.com/thinkthoughts/fractal-neural-synthesis", "e6edb63a473a07a20c7a04da36b35b1621da253d", "dfe7a960524152cb61501f454c49002d25661b24"
write("rlt-bh-001b", "Which gates scramble faster? A preregistered simulation", ("ACCEPTED", "The evidence reproduces. This endorses no general mechanism."), {
  "id": "RLT-BH-001B", "text": "In simulated circuits of 6 to 14 qubits, gates whose successive axes are perpendicular reach more entropy than gates whose axes are parallel. Satisfying the Yang–Baxter equation adds nothing measurable once the axes are fixed.", "amends_sha256": None,
  "source": {"kind": "own", "attribution": "RLT, on Paper 7 v6.0 by Volkan Dagli and co-authors", "citation": "RLT-BH-001B findings, H1 and H2, as read by the RLT-BH-001 report", "locator": f"{F}/blob/{FC}/rlt/bh-001b/FINDINGS.md", "sha256": "e38f49052c6ce490dc282238584dd3dec78beddd8d968c227eebb6016b143c7c", "wording": "paraphrase", "may_publish": True, "version": FC},
  "parts": [P("P1", "The entropy gap between overlap 0 and overlap 1 is 0.144, 0.234, 0.393, 0.512 and 0.672 nats at 6, 8, 10, 12 and 14 qubits", "computational"), P("P2", "With overlap 0 fixed, satisfying the equation changes entropy by less than 10% of that gap", "computational", "upper")],
  "conventions": [C("C1", "Entropy is half-cut entropy in nats, at depth equal to the qubit count.", "REGISTRATION.md"), C("C2", "Rotations follow the paper's Cayley rule. With uniform sampling the effect vanishes.", "REGISTRATION.md, H1c")],
  "definitions": [Df("D1", "axis overlap κ", "how closely the axes of successive gates on a shared qubit line up: 0 perpendicular, 1 parallel")],
  "assumptions": [A("A1", "scope", "Simulation with 24 gates per group and 64 fresh seeds per gate; 99% Welch intervals."), A("A2", "model", "Ideal circuits. No device is modelled.")], "statements": []},
  [Ev("E1", "execution", ["P1"], "H1 CONFIRMED at all five sizes, under a rule fixed before the run.", "rlt/bh-001b/accept.py", "PASS, 49 of 49", "developer", "INSPECTED", F, FC, "2026-12-22", art=("1db6aa538f763be64103d771011f73c7038244e7c13d548a75f6e397e4bb9c44", 44517, "rlt/bh-001b/evidence/results/b3.json")),
   Ev("E2", "execution", ["P2"], "H2: YBE ADDS NOTHING at all five sizes.", "rlt/bh-001b/accept.py", "PASS, 49 of 49", "developer", "INSPECTED", F, FC, "2026-12-22", art=("1db6aa538f763be64103d771011f73c7038244e7c13d548a75f6e397e4bb9c44", 44517, "rlt/bh-001b/evidence/results/b3.json"))],
  [OPEN("R1", "Inspect the archive of the independent run. Its result and digest are reported by the operator.", "RV-DEV-003, extended"), OPEN("R2", "H5, growth with sampling bias, stays NOT ESTABLISHED under its registered rule."), OPEN("R3", "Derive the gap from κ. It is an empirical predictor under the tested conditions.", "RLT-BH-001D, on hold"), OPEN("R4", "A registered comparison that refuses non-finite values.", "RV-DEV-006, extended"),
   OUTS("R5", "Black holes, or any physical system.", "The paper's physical readings were left unassessed.")],
  replays=[{"by": "Dan Hawkley, VPS", "relation": "independent", "result": "REPRODUCED", "possession": "REPORTED", "native": "PASS, 49 of 49", "date": "2026-12-22", "scope": "The 001B evidence, including H5 NOT ESTABLISHED and the mixed iSWAP results", "reference": f"{F}/blob/{FR}/rlt/bh-001-report/ACCEPTANCE.json", "differences": []}],
  acceptance=[{"decision": "ACCEPTED", "by": "Dan Hawkley", "date": "2026-12-22", "scope": "The evidence reproduces. This endorses no general mechanism.", "reference": f"{F}/blob/{FR}/rlt/bh-001-report/ACCEPTANCE.json"}])

# 5 ---- physical observation record: another author's measurements, no RLT acceptance
E_, EC = "https://github.com/thinkthoughts/ai-energy-validation", "5223aad770e96b9978106be13d013786f9ea3d61"
write("rlt-ees-001", "Measured energy beside estimated energy", ("PROVISIONAL", "Approved on 2026-12-24 as an attributed, provisional observation example. RLT has accepted no result of this study and has verified none of its physical measurements."), {
  "id": "RLT-EES-001", "text": "Software estimates of the energy used by AI workloads can differ from measured energy by up to 40 percent.", "amends_sha256": None,
  "source": {"kind": "publication", "attribution": "Raphael Fischer", "citation": "Ground-Truthing AI Energy Consumption, it – Information Technology, 2026, doi:10.1515/itit-2025-0031", "locator": "https://github.com/raphischer/ai-energy-validation/tree/e9bb6bc112096e960ad3516925645c64faccdedf", "sha256": None, "wording": "paraphrase", "may_publish": True, "version": 'published article; repository e9bb6bc112096e960ad3516925645c64faccdedf'},
  "parts": [P("P1", "Measured and estimated energy differ by up to 40 percent in the author's experiments", "physical", "upper")],
  "conventions": [C("C1", "Measured energy is the reading of an external socket or meter over one run.", "upstream README")], "definitions": [Df("D1", "estimate", "the energy that CodeCarbon reports for the same run")],
  "assumptions": [A("A1", "model", "The socket's accuracy and calibration are unknown to RLT.")], "statements": []},
  [Ev("E1", "observation", ["P1"], "120 vision runs with an external reading beside each estimate. The measurements are the author's.", "upstream results table", "published", "claim-author", "INSPECTED", E_, EC, D, art=("c078114510d089a6bc300329882ae80145f06a56ef9d2bdf32da14bfb1017e4e", 92677, "results/imagenet_2026-05-12_14-37-36.csv"),
      obs={"measured_by": "Raphael Fischer, the claim's author", "instrument": "device", "device": "Nous A1T smart socket, as described in the upstream README", "date": "2026-05-12", "raw_data_sha256": None, "analysis": "util/create_plots.py in the same repository", "uncertainty": None}),
   Ev("E2", "execution", ["P1"], "Exact recomputation of 50 plotted models, byte for byte. This checks arithmetic on the readings.", "RLT-EES-001B replay", "exit 0", "independent", "REPORTED", E_, EC, "2026-12-04")],
  [OPEN("R1", "The socket's own log, with its digest. The table holds one value per run."), OPEN("R2", "A stated uncertainty: device accuracy, firmware and calibration.", "the author"), OPEN("R3", "An accepted rule for physical observations.", "RV-DEV-014"), OPEN("R4", "Independent replay of 001C, then an acceptance decision."), OPEN("R5", "Permission before any data file is redistributed. RLT found no licence grant upstream.", "the author")])
