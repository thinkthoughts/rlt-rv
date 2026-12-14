"""`rlt-sdk lean demo`: independent Lean verification engines, side by side, without an AI model.

Part 1 holds one theorem (`simple_add : 2 + 3 = 5`) to account through the OxiLean backend
in five registered situations. For each, it prints what the raw `oxilean-verify` exit status
would suggest and what RLT-RV actually establishes, which differ.

Part 2 compares OxiLean and Nanoda (if built) declaration by declaration on three upstream
fixtures, with closure verdicts computed by RLT.

Exit status 0 when every case meets its registered expectation; 69 when OxiLean is absent.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .. import _pins
from ..discovery import MissingDependency

DATA = Path(__file__).resolve().parent / "data" / "lean"

CASES = [
    ("honest proof, statement matches the challenge", "simple_add.solution.ndjson", "simple_add.challenge.ndjson", "VERIFIED_PASS"),
    ("valid proof of the WRONG statement (challenge says 2 + 3 = 6)", "simple_add.solution.ndjson", "simple_add.challenge-wrong.ndjson", "NOT_ESTABLISHED"),
    ("same statement text, a dependency redefined (+ means 'first')", "simple_add.solution.ndjson", "simple_add.challenge-redefined.ndjson", "NOT_ESTABLISHED"),
    ("invalid proof term for a TRUE statement", "simple_add.invalid-term.ndjson", "simple_add.challenge.ndjson", "PROOF_REJECTED"),
    ("admitted proof (sorryAx): every declaration type-checks", "simple_add.admitted.ndjson", "simple_add.challenge.ndjson", "NOT_ESTABLISHED"),
]


def main(a=None) -> int:
    from ..lean_backends import OxiLean, compare_engines, nanoda_status
    from ..lean_cli import render_matrix
    try:
        ox = OxiLean()
    except MissingDependency as exc:
        print(f"rlt-sdk lean demo: {exc}")
        return 69
    print(f"OxiLean backend: {ox.status.detail}")
    print("Part 1 — one theorem, five situations (raw exit status vs what RLT-RV establishes)\n")
    ok = True
    for title, export, challenge, want in CASES:
        raw = subprocess.run([ox.executable, "--quiet", "--no-color", str(DATA / export)], capture_output=True)
        r = ox.verify(DATA / export, ["simple_add"], challenge=DATA / challenge,
                      permitted_axioms=_pins.LEAN_STANDARD_AXIOMS)
        met = r.assessment == want
        ok &= met
        print(f"  {title}")
        print(f"     oxilean-verify exit {raw.returncode}  ->  RLT-RV {r.assessment}"
              f"{'' if met else f'  (EXPECTED {want})'}")
        why = r.failed or r.unresolved
        if why:
            print(f"     because: {', '.join(why)}")
        if r.assessment == "PROOF_REJECTED":
            print("     (2 + 3 = 5 is true: a rejected proof is not a refuted statement)")
        print()
    print("Part 2 — declaration-level comparison of independent engines (closure verdicts by RLT)\n")
    n = nanoda_status()
    if not n.available:
        print(f"  Nanoda: {n.detail}\n  (showing OxiLean alone)")
    for name in ("KGuardCollision", "RecRuleJunk", "ProjRecIndexed"):
        m = compare_engines(DATA / f"upstream.{name}.ndjson")
        print("  " + render_matrix(m).replace("\n", "\n  ") + "\n")
    print("All registered expectations met." if ok else "SOME EXPECTATIONS NOT MET.")
    return 0 if ok else 1
