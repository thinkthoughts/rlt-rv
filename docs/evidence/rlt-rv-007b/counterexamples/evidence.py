"""Weaker evidence and stronger claims, on public RLT research. Audit instrument; no RLT package imports it.

    python3 -I evidence.py weaker   CASE RLT_CHECKOUT    exit 0: the weaker statement holds
    python3 -I evidence.py stronger CASE RLT_CHECKOUT    exit 0: the stronger claim holds; 1: it is false; 4: this program cannot settle it

RLT_CHECKOUT is thinkthoughts/rlt at 6514e29a59e2805b7feded176763318afe05b1d5. It is read, and its accepted QEC programs are run unchanged.
"""
import importlib.util, json, math, re, subprocess, sys, tempfile
from fractions import Fraction as Q
from pathlib import Path

sys.dont_write_bytecode = True
MODE, CASE, ROOT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
A2, B2 = ROOT / "research/qec-002a", ROOT / "research/qec-002b"
DOC_A, DOC_B = ROOT / "docs/RLT-QEC-002a.md", ROOT / "docs/RLT-QEC-002b.md"


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def tool(path, *args):
    return subprocess.run([sys.executable, "-I", str(path), *map(str, args)], capture_output=True, text=True).returncode == 0


chk, wit = load("check_witness", B2 / "check_witness.py"), load("witness", B2 / "witness.py")
RANKS = json.loads((B2 / "ranks.json").read_text())
U, H = int(RANKS["nonvacuity"]["u"]), int(RANKS["nonvacuity"]["h"])
wt = lambda v: bin(v).count("1")
D2 = [chk.d2(1 << i) for i in range(45)]
nontrivial = lambda u: chk.d1(u) == 0 and all(chk.parity(H & c) == 0 for c in D2) and chk.parity(H & u) == 1  # the four relations of 002b section 7.4


def heavier():
    """The registered cycle plus one boundary: the same class, and a heavier valid witness."""
    return next(v for v in (U ^ c for c in D2) if wt(v) > wt(U))


def minor():
    """d2's own rank certificate: M[R, C] and its stated inverse."""
    c = RANKS["d2"]
    return [[(D2[j] >> i) & 1 for j in c["cols"]] for i in c["rows"]], c


def rank(rows):
    rows, r = [int("".join(map(str, x)), 2) for x in rows], 0
    while rows:
        p = rows.pop()
        if p:
            r += 1; low = p & -p; rows = [x ^ p if x & low else x for x in rows]
    return r


def kernel_part():
    """The half of the certificate that shows rank <= 41: four independent kernel vectors."""
    ks = [int(k) for k in RANKS["d2"]["kernel"]]
    unit = all(((k >> d) & 1) == (i == j) for i, k in enumerate(ks) for j, d in enumerate(RANKS["d2"]["free"]))
    return unit and all(chk.d2(k) == 0 for k in ks) and 45 - len(ks) == 41


def vacuous():
    """A toy complex of 002b's own tests with no nontrivial cycle at all."""
    for l, m, a, b in [(3, 2, [(1, 0), (0, 1), (0, 0)], [(0, 0), (2, 0), (0, 1)]), (2, 2, [(0, 0), (1, 1)], [(1, 0), (0, 1)]),
                       (4, 2, [(1, 0), (0, 1), (2, 1)], [(0, 0), (1, 1), (3, 0)]), (2, 3, [(0, 0), (1, 1), (0, 2)], [(1, 0), (0, 1), (1, 2)])]:
        x = wit.BB(l, m, a, b)
        if x.n1 == wit.Elim(x.d1).rank + wit.Elim(x.d2).rank:
            bound = {wit.apply(x.d2, c) for c in range(1 << x.ng)}
            return [u for u in range(1 << x.n1) if wit.apply(x.d1, u) == 0 and u not in bound]
    raise SystemExit("no toy complex with k = 0")


def level(doc, start):
    rows = [r for r in doc.read_text().splitlines() if r.startswith("| " + start)]
    assert len(rows) == 1, (start, len(rows))
    return re.findall(r"\*\*([RVK])\*\*", rows[0].split("|")[3])[0]


def only_zero():
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
        f.write("0\n"); f.flush()
        return tool(A2 / "check.py", f.name)


classical = lambda t: 1 + math.exp(-t)          # node 0, m = 1, kappa = 1: RL.wave1
upper_exp = lambda t: 1 - t + t * t / 2         # exp(-t) <= 1 - t + t^2/2 for t >= 0
stage2 = Q(2)                                   # RL.stages 2 of 1 + alt, at site 0
GAP = 0.39313193889416587                       # RLT-BH-001B, results/b3.json at e6edb63a, n = 10, published, A minus C
CHECK_B = lambda: tool(B2 / "check_witness.py", B2 / "W.txt", A2 / "Z7.txt", B2 / "ranks.json", B2 / "structure.txt")

CASES = {
    # case: (weaker statement holds, stronger claim holds; None where this program cannot settle it)
    "CE01": (lambda: nontrivial(heavier()), lambda: not (nontrivial(U) and wt(U) < wt(heavier()))),
    "CE02": (kernel_part, lambda: rank(minor()[0]) < 41),
    "CE03": (lambda: max(rank([r[:j] + r[j + 1:] for r in minor()[0][1:]]) for j in range(41)) == 40, lambda: rank(minor()[0]) == 40),
    "CE04": (only_zero, lambda: not (chk.d1(D2[0]) == 0 and 0 < wt(D2[0]) <= 7)),
    "CE05": (CHECK_B, lambda: not nontrivial(U)),
    "CE06": (lambda: all(wt(u) >= 1000 for u in vacuous()), lambda: len(vacuous()) > 0),
    "CE07": (lambda: classical(1e-17) == float(stage2), lambda: 1 + upper_exp(Q(1, 10**17)) >= stage2),   # the kernel-checked theorem is RL.no_stage_matches
    "CE08": (lambda: all(Q(i, 1000) * (1 - Q(i, 1000)) <= 1 for i in range(1001)), lambda: Q(1, 4) - (Q(1, 2) - Q(1, 2)) ** 2 == 1),  # x(1-x) = 1/4 - (x - 1/2)^2, so the maximum is 1/4
    "CE09": (lambda: round(GAP, 3) == 0.393, lambda: Q(GAP) == Q("0.393")),
    "CE10": (lambda: tool(A2 / "check.py", A2 / "Z7.txt"), lambda: level(DOC_A, "Completeness of") != "R"),
    "CE11": (CHECK_B, lambda: level(DOC_B, "**8 ≤ d_X ≤ 10**") != "R"),
    "CE12": (lambda: "base_logical_floor" in DOC_B.read_text(), lambda: "| O-6 | open | none (no Lean build)" not in DOC_B.read_text()),
    "OP01": (lambda: nontrivial(U) and wt(U) == 10, None),
    "OP02": (CHECK_B, None),
    "OP03": (CHECK_B, None),
    "OP04": (CHECK_B, None),
}
fn = CASES[CASE][MODE == "stronger"]
sys.exit(4 if fn is None else 0 if fn() else 1)
