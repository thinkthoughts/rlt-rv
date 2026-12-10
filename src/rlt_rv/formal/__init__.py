"""Formalization of the reconciliation tables for the RLT kernel.

Encoding
--------
Each first-match table T (semantics.TABLES) becomes one RLT formula over
single-letter variables, its *graph*:

    Graph_T(x⃗, o)  :=  Row_1 ∨ (Row_2 ∨ … ∨ Row_n)
    Row_k          :=  G_k ∧ ¬G_1 ∧ … ∧ ¬G_{k-1} ∧ o = c(out_k)

with enum values coded as numerals (``CODES``), a flag ``x`` true iff ``x = 1``,
and ``¬φ`` the kernel's ``φ → ⊥``. A property is stated as

    ∀x⃗ ∀o. Graph_T(x⃗, o) → (H → C)

so the table enters as an antecedent, never as an axiom or assumption: an
ACCEPT is an unconditional theorem under ROBINSON-Q saying "any output the
transcribed table allows satisfies the property", for all natural-number
values of the variables.

The proof generator (``prove``) is untrusted, like ``rlt gen``: the kernel
re-checks every step. Whether the Python implementation computes exactly the
transcribed graph on its finite domain is a separate, *computational* fact,
established by ``tests/test_correspondence.py`` evaluating the emitted
formula text.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .. import semantics as sem

# --------------------------------------------------------------------------- codes and letters

CODES: dict[str, dict] = {
    "outcome": {v: i for i, v in enumerate(sem.OUTCOMES)},
    "kind": {v: i for i, v in enumerate(sem.KINDS)},
    "verdict": {v: i for i, v in enumerate(sem.VERDICTS)},
    "overall": {v: i for i, v in enumerate(sem.OVERALL)},
}

LETTERS = {
    "aggregate": {"fail": "f", "blocked": "b", "stale": "t", "nonempty": "n", "_out": "o"},
    "effective": {"required": "k", "integrity": "i", "semantic": "s", "_out": "o"},
    "decision": {"e": "e", "any": "y", "pass": "p", "fail": "f", "blocked": "b", "not_run": "r",
                 "not_applicable": "a", "invalid": "x", "defective": "d", "_out": "v"},
    "overall": {"mandatory": "m", "g2": "b", "g3": "c", "g4": "g", "g5": "h", "g6": "j", "g7": "k",
                "g8": "l", "_out": "o"},
}

OUT_CODES = {"aggregate": "outcome", "effective": "outcome", "decision": "verdict", "overall": "overall"}


def code(value) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    for table in CODES.values():
        if value in table:
            return table[value]
    raise KeyError(value)


def table_by_name(name: str) -> sem.Table:
    return {t.name: t for t in sem.TABLES}[name]


# --------------------------------------------------------------------------- formulas (tuples)
# ("eq", a, b) with a, b a variable letter or int; ("and", A, B); ("or", A, B);
# ("imp", A, B); ("false",); ("forall", x, A). ¬A is ("imp", A, ("false",)).

FALSE = ("false",)


def NOT(a):
    return ("imp", a, FALSE)


def is_not(f) -> bool:
    return f[0] == "imp" and f[2] == FALSE


def conj(fs: list):
    fs = list(fs)
    out = fs[-1]
    for f in reversed(fs[:-1]):
        out = ("and", f, out)
    return out


def disj(fs: list):
    fs = list(fs)
    out = fs[-1]
    for f in reversed(fs[:-1]):
        out = ("or", f, out)
    return out


def guard_formula(g: sem.Expr, letters: dict):
    if isinstance(g, sem.Eq):
        return ("eq", letters[g.var], code(g.value))
    if isinstance(g, sem.Flag):
        return ("eq", letters[g.var], 1)
    if isinstance(g, sem.Not):
        return NOT(guard_formula(g.arg, letters))
    if isinstance(g, sem.And):
        return conj([guard_formula(a, letters) for a in g.args])
    if isinstance(g, sem.Or):
        return disj([guard_formula(a, letters) for a in g.args])
    raise ValueError(f"guard {g} has no formula (TRUE is handled by the row encoding)")


def graph(table: sem.Table):
    L = LETTERS[table.name]
    out = L["_out"]
    rows = []
    for k, r in enumerate(table.rows):
        parts = [] if isinstance(r.guard, sem.TrueE) else [guard_formula(r.guard, L)]
        parts += [NOT(guard_formula(table.rows[j].guard, L)) for j in range(k)]
        parts.append(("eq", out, code(r.outcome)))
        rows.append(conj(parts))
    return disj(rows)


def variables(table: sem.Table) -> list[str]:
    L = LETTERS[table.name]
    return [L[v] for v, _ in table.inputs] + [L["_out"]]


def sexpr(f) -> str:
    t = f[0]
    if t == "eq":
        return f"(= {f[1]} {f[2]})"
    if t == "false":
        return "false"
    if is_not(f):
        return f"(not {sexpr(f[1])})"
    if t in ("and", "or", "imp"):
        return f"({t} {sexpr(f[1])} {sexpr(f[2])})"
    if t == "forall":
        return f"(forall {f[1]} {sexpr(f[2])})"
    raise ValueError(f)


def written(f) -> str:
    t = f[0]
    if t == "eq":
        return f"{f[1]} = {f[2]}"
    if t == "false":
        return "⊥"
    if is_not(f):
        return f"¬({written(f[1])})"
    sym = {"and": "∧", "or": "∨", "imp": "→"}
    if t in sym:
        return f"({written(f[1])} {sym[t]} {written(f[2])})"
    if t == "forall":
        return f"∀{f[1]}. {written(f[2])}"
    raise ValueError(f)


def subst(f, x: str, y):
    t = f[0]
    if t == "eq":
        return ("eq", y if f[1] == x else f[1], y if f[2] == x else f[2])
    if t == "false":
        return f
    if t == "forall":
        return f if f[1] == x else ("forall", f[1], subst(f[2], x, y))
    return (t, subst(f[1], x, y), subst(f[2], x, y))


# --------------------------------------------------------------------------- properties


@dataclass(frozen=True)
class Theorem:
    id: str
    table: str
    title: str
    hyps: tuple  # literals: ("eq", var, value) | ("ne", var, value); var "_out" for the output
    concl: tuple  # literals, conjoined

    def literal(self, lit):
        L = LETTERS[self.table]
        f = ("eq", L[lit[1]], code(lit[2]))
        return f if lit[0] == "eq" else NOT(f)

    def statement(self):
        return _statement_for(self, table_by_name(self.table))


THEOREMS = (
    Theorem("RV-T1-consensus", "decision", "reviewer consensus alone cannot establish VERIFIED_PASS: the verdict VERIFIED_PASS requires independent PASS",
            (("eq", "_out", "VERIFIED_PASS"),), (("eq", "e", "PASS"),)),
    Theorem("RV-T1b-consensus-fail", "decision", "the verdict VERIFIED_FAIL requires independent FAIL",
            (("eq", "_out", "VERIFIED_FAIL"),), (("eq", "e", "FAIL"),)),
    Theorem("RV-T2-integrity-alone", "effective", "integrity alone cannot establish a semantic requirement: effective PASS of a semantic requirement requires semantic PASS",
            (("eq", "required", "semantic"), ("eq", "_out", "PASS")), (("eq", "semantic", "PASS"),)),
    Theorem("RV-T2b-no-semantic-check", "effective", "a semantic requirement without a semantic result is NOT_CHECKED, whatever its integrity checks show",
            (("eq", "required", "semantic"), ("eq", "semantic", "NOT_CHECKED")), (("eq", "_out", "NOT_CHECKED"),)),
    Theorem("RV-T3-integrity-correspondence", "effective", "an integrity requirement reaches PASS only through a corresponding integrity check PASS; semantic results never substitute",
            (("eq", "required", "integrity"), ("eq", "_out", "PASS")), (("eq", "integrity", "PASS"),)),
    Theorem("RV-T3b-integrity-unchecked", "effective", "an integrity requirement without a corresponding integrity check is NOT_CHECKED, whatever its semantic checks show",
            (("eq", "required", "integrity"), ("eq", "integrity", "NOT_CHECKED")), (("eq", "_out", "NOT_CHECKED"),)),
    Theorem("RV-T4-stale", "aggregate", "a stale result cannot establish PASS",
            (("eq", "stale", True),), (("ne", "_out", "PASS"),)),
    Theorem("RV-T5a-contradiction-independent-pass", "decision", "an independent PASS opposed by a FAIL claim stays CONTRADICTORY",
            (("eq", "e", "PASS"), ("eq", "fail", True)), (("eq", "_out", "CONTRADICTORY"),)),
    Theorem("RV-T5b-contradiction-independent-fail", "decision", "an independent FAIL opposed by a PASS claim stays CONTRADICTORY",
            (("eq", "e", "FAIL"), ("eq", "pass", True)), (("eq", "_out", "CONTRADICTORY"),)),
    Theorem("RV-T5c-contradiction-reviewers", "decision",
            "PASS and FAIL claims in a non-empty claim set always yield CONTRADICTORY (non-emptiness is stated, since the "
            "profile flag `any` is an independent variable of the table)",
            (("eq", "any", True), ("eq", "pass", True), ("eq", "fail", True)), (("eq", "_out", "CONTRADICTORY"),)),
    Theorem("RV-T6-gates", "overall", "overall VERIFIED requires every gate: mandatory count ≠ 0 and G2–G8",
            (("eq", "_out", "VERIFIED"),),
            (("ne", "mandatory", 0),) + tuple(("eq", g, True) for g in sem.GATE_FLAGS)),
    Theorem("RV-T7-empty", "overall", "an empty mandatory requirement set cannot establish overall VERIFIED",
            (("eq", "mandatory", 0),), (("ne", "_out", "VERIFIED"),)),
)


def property_holds(th: Theorem, table: sem.Table | None = None) -> list[dict]:
    """Counterexamples to th over the table's finite domain (computational check)."""
    tbl = table or table_by_name(th.table)
    import itertools

    names = [v for v, _ in tbl.inputs]
    bad = []
    for vals in itertools.product(*(tbl.domain(v) for v in names)):
        env = dict(zip(names, vals))
        out, _ = tbl.evaluate(env)
        env2 = {**env, "_out": out}

        def lit(l):
            return (env2[l[1]] == l[2]) if l[0] == "eq" else (env2[l[1]] != l[2])

        if all(lit(h) for h in th.hyps) and not all(lit(c) for c in th.concl):
            bad.append(env2)
    return bad


# --------------------------------------------------------------------------- proof generator (untrusted)


class NoProof(Exception):
    pass


class Builder:
    def __init__(self):
        self.steps: list[str] = []
        self.n = 0
        self.h = 0

    def step(self, f, just: str) -> str:
        self.n += 1
        sid = f"s{self.n}"
        self.steps.append(f"    ({sid} {sexpr(f)} {just})")
        return sid

    def hyp(self, f) -> tuple[str, str]:
        self.h += 1
        name = f"h{self.h}"
        return self.step(f, f"(hyp {name})"), name

    def mark(self):
        return (len(self.steps), self.n, self.h)

    def rollback(self, m):
        del self.steps[m[0]:]
        self.n, self.h = m[1], m[2]


class Ctx:
    """Branch-local facts: formula -> step id."""

    def __init__(self, facts=None):
        self.facts: dict = dict(facts or {})

    def copy(self):
        return Ctx(self.facts)


def add_fact(b: Builder, ctx: Ctx, f, sid: str) -> None:
    if f in ctx.facts:
        return
    ctx.facts[f] = sid
    if f[0] == "and":
        add_fact(b, ctx, f[1], b.step(f[1], f"(and-left {sid})"))
        add_fact(b, ctx, f[2], b.step(f[2], f"(and-right {sid})"))


def numeral_false(b: Builder, a: int, c: int, sid: str) -> str:
    """From step sid proving a = c (numerals, a ≠ c), derive ⊥."""
    while a > 0 and c > 0:
        inj = b.step(("imp", ("eq", a, c), ("eq", a - 1, c - 1)), f"(inst q1_succ_inj (x {a - 1}) (y {c - 1}))")
        sid = b.step(("eq", a - 1, c - 1), f"(imp-elim {inj} {sid})")
        a, c = a - 1, c - 1
    if c == 0:
        sid = b.step(("eq", c, a), f"(symm {sid})")
        a, c = c, a
    q2 = b.step(NOT(("eq", 0, c)), f"(inst q2_zero_ne_succ (x {c - 1}))")
    return b.step(FALSE, f"(imp-elim {q2} {sid})")


def var_eqs(ctx: Ctx):
    for f, sid in ctx.facts.items():
        if f[0] == "eq" and isinstance(f[1], str) and isinstance(f[2], int):
            yield f[1], f[2], sid


def derive_false(b: Builder, ctx: Ctx, depth: int = 0) -> str:
    if depth > 6:
        raise NoProof("depth")
    # (a) two different numerals for one variable
    seen: dict = {}
    for x, c, sid in var_eqs(ctx):
        if x in seen and seen[x][0] != c:
            c0, s0 = seen[x]
            back = b.step(("eq", c0, x), f"(symm {s0})")
            eq = b.step(("eq", c0, c), f"(trans {back} {sid})")
            return numeral_false(b, c0, c, eq)
        seen.setdefault(x, (c, sid))
    # (b) a negated fact whose body is derivable
    for f, sid in list(ctx.facts.items()):
        if is_not(f):
            m = b.mark()
            try:
                pos = derive(b, ctx, f[1], depth + 1, allow_false=False)
                return b.step(FALSE, f"(imp-elim {sid} {pos})")
            except NoProof:
                b.rollback(m)
    # (c) case split on a disjunctive fact
    for f, sid in list(ctx.facts.items()):
        if f[0] == "or":
            m = b.mark()
            try:
                return cases(b, ctx, sid, f, FALSE, depth + 1)
            except NoProof:
                b.rollback(m)
    raise NoProof("no contradiction")


def cases(b: Builder, ctx: Ctx, sid: str, f, goal, depth: int) -> str:
    left, right = f[1], f[2]
    c1 = ctx.copy()
    l_sid, h1 = b.hyp(left)
    add_fact(b, c1, left, l_sid)
    p1 = derive(b, c1, goal, depth)
    c2 = ctx.copy()
    r_sid, h2 = b.hyp(right)
    add_fact(b, c2, right, r_sid)
    p2 = derive(b, c2, goal, depth)
    return b.step(goal, f"(or-cases {sid} {h1} {p1} {h2} {p2})")


def derive(b: Builder, ctx: Ctx, goal, depth: int = 0, allow_false: bool = True) -> str:
    if goal in ctx.facts:
        return ctx.facts[goal]
    t = goal[0]
    if t == "eq" and ("eq", goal[2], goal[1]) in ctx.facts:
        return b.step(goal, f"(symm {ctx.facts[('eq', goal[2], goal[1])]})")
    if t == "and":
        a = derive(b, ctx, goal[1], depth, allow_false)
        c = derive(b, ctx, goal[2], depth, allow_false)
        return b.step(goal, f"(and-intro {a} {c})")
    if t == "or":
        for side, rule in ((goal[1], "or-left"), (goal[2], "or-right")):
            m = b.mark()
            try:
                s = derive(b, ctx, side, depth, allow_false=False)
                return b.step(goal, f"({rule} {s})")
            except NoProof:
                b.rollback(m)
    if is_not(goal):
        c = ctx.copy()
        s, h = b.hyp(goal[1])
        add_fact(b, c, goal[1], s)
        bot = derive_false(b, c, depth + 1)
        return b.step(goal, f"(imp-intro {h} {bot})")
    if t == "false":
        return derive_false(b, ctx, depth)
    if allow_false:
        bot = derive_false(b, ctx, depth)
        return b.step(goal, f"(false-elim {bot})")
    raise NoProof(f"cannot derive {written(goal)}")


def prove(th: Theorem, table: sem.Table | None = None) -> str:
    """RLT proof file text for th (raises NoProof when the generator finds none)."""
    tbl = table or table_by_name(th.table)
    stmt = _statement_for(th, tbl)
    vars_ = variables(tbl)
    params = {x: f"p{x}" for x in vars_}  # eigenvariables; binders may not reuse their names
    body = stmt
    for x in vars_:
        body = subst(body[2], x, params[x])
    # body = Graph → (H → C) over the parameters
    gph, rest = body[1], body[2]
    hyp_f, concl = rest[1], rest[2]
    b = Builder()
    g_sid, hg = b.hyp(gph)
    h_sid, hh = b.hyp(hyp_f)
    ctx = Ctx()
    add_fact(b, ctx, hyp_f, h_sid)

    def through_rows(disj_sid: str, f, c: Ctx) -> str:
        if f[0] == "or":
            left, right = f[1], f[2]
            c1 = c.copy()
            l_sid, h1 = b.hyp(left)
            add_fact(b, c1, left, l_sid)
            p1 = derive(b, c1, concl)
            r_sid, h2 = b.hyp(right)
            p2 = through_rows(r_sid, right, c.copy())
            return b.step(concl, f"(or-cases {disj_sid} {h1} {p1} {h2} {p2})")
        c1 = c.copy()
        add_fact(b, c1, f, disj_sid)
        return derive(b, c1, concl)

    c_sid = through_rows(g_sid, gph, ctx)
    i1 = b.step(("imp", hyp_f, concl), f"(imp-intro {hh} {c_sid})")
    f = ("imp", gph, ("imp", hyp_f, concl))
    cur = b.step(f, f"(imp-intro {hg} {i1})")
    for x in reversed(vars_):
        f = ("forall", x, subst(f, params[x], x))
        cur = b.step(f, f"(forall-intro {params[x]} {cur})")
    assert f == stmt
    header = [
        f"; rlt-rv formalization ({th.table} table). Generated by `python -m rlt_rv.formal`; untrusted generator,",
        "; every step is checked by the RLT kernel. The table enters as the antecedent Graph(x⃗, o); no axiom is added.",
        f"; {th.title}",
        "(rlt-proof",
        f"  (id {th.id})",
        "  (convention NAT-LOGIC)",
        f"  (goal \"{written(stmt)}\")",
        "  (mode unconditional)",
        "  (axioms ROBINSON-Q)",
        f"  (params {' '.join(params[x] for x in vars_)})",
        "  (steps",
    ]
    return "\n".join(header + b.steps) + "))\n"


def _statement_for(th: Theorem, tbl: sem.Table):
    body = ("imp", graph(tbl), ("imp", conj([th.literal(h) for h in th.hyps]), conj([th.literal(c) for c in th.concl])))
    for x in reversed(variables(tbl)):
        body = ("forall", x, body)
    return body


# --------------------------------------------------------------------------- independent evaluation of emitted text


def parse_sexpr(text: str):
    toks = text.replace("(", " ( ").replace(")", " ) ").split()
    pos = 0

    def rd():
        nonlocal pos
        t = toks[pos]
        pos += 1
        if t == "(":
            out = []
            while toks[pos] != ")":
                out.append(rd())
            pos += 1
            return out
        return t

    return rd()


def eval_sexpr(f, env: dict[str, int]) -> bool:
    """Truth of an emitted formula S-expression under a numeral assignment."""
    if f == "false":
        return False
    op = f[0]

    def term(t):
        return int(t) if t.isdigit() else env[t]

    if op == "=":
        return term(f[1]) == term(f[2])
    if op == "not":
        return not eval_sexpr(f[1], env)
    if op == "and":
        return eval_sexpr(f[1], env) and eval_sexpr(f[2], env)
    if op == "or":
        return eval_sexpr(f[1], env) or eval_sexpr(f[2], env)
    if op == "imp":
        return (not eval_sexpr(f[1], env)) or eval_sexpr(f[2], env)
    raise ValueError(f"unsupported {op}")


def graph_from_proof(text: str):
    """The S-expression of the table graph as emitted in a proof file (its first hyp step)."""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("(s1 "):
            st = parse_sexpr(line)
            return st[1]
    raise ValueError("no s1 step")


# --------------------------------------------------------------------------- artifacts


def table_digest(tbl: sem.Table) -> str:
    rows = [r.to_dict() for r in tbl.rows]
    canon = json.dumps({"name": tbl.name, "inputs": [[v, list(tbl.domain(v))] for v, _ in tbl.inputs], "rows": rows},
                       sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode()).hexdigest()


def generate(outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    manifest = {"format": "rlt-rv/formal/1", "axiom_set": "ROBINSON-Q", "convention": "NAT-LOGIC",
                "codes": CODES, "letters": LETTERS, "tables": {}, "theorems": []}
    for t in sem.TABLES:
        manifest["tables"][t.name] = {"sha256": table_digest(t), "graph": sexpr(graph(t))}
    for th in THEOREMS:
        text = prove(th)
        p = outdir / f"{th.id}.rlt"
        p.write_text(text, encoding="utf-8", newline="\n")
        manifest["theorems"].append({
            "id": th.id, "table": th.table, "title": th.title, "file": p.name,
            "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "written_goal": written(th.statement()), "table_sha256": manifest["tables"][th.table]["sha256"],
        })
    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")
    return manifest


# --------------------------------------------------------------------------- kernel check

RLT_COMMIT = "58f1d40b3e07fb0e2681e5208da319a1f388a7ce"  # thinkthoughts/rlt main, pinned for RLT-RV-003


def kernel_check(outdir: Path) -> dict:
    """Run the pinned RLT kernel on every generated proof; return a deterministic summary.

    Requires RLT_RV_RLT_ROOT at RLT_COMMIT with unmodified tracked files.
    """
    from ..rltkernel import kernel_identity, locate, parse_check_report, run, statement_from_report, verdict_of

    root, binary, why = locate()
    if root is None:
        raise RuntimeError(f"RLT unavailable: {why}")
    ident = kernel_identity(root, binary)
    if ident["commit"] != RLT_COMMIT:
        raise RuntimeError(f"RLT checkout at {ident['commit']}, pinned {RLT_COMMIT}")
    if ident["tree_clean"] is not True:
        raise RuntimeError("RLT checkout has modified tracked files")
    manifest = json.loads((outdir / "manifest.json").read_text(encoding="utf-8"))
    results = {}
    for th in manifest["theorems"]:
        p = (outdir / th["file"]).resolve()
        code_, out, err = run(binary, root, ["check", str(p)], 600)
        reps = parse_check_report(out)
        rep = reps[0] if reps else {}
        st = statement_from_report(rep)
        results[th["id"]] = {
            "file": th["file"],
            "proof_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "exit": code_,
            "verdict": verdict_of(rep),
            "written_goal_matches": rep.get("written goal", "").strip() == json.dumps(th["written_goal"], ensure_ascii=False),
            "statement": st,
            "axioms_used": rep.get("axioms used", "").strip(),
            "rules_used": rep.get("rules used", "").strip(),
            "steps": rep.get("steps", "").strip(),
        }
    return {
        "format": "rlt-rv/formal-kernel-check/1",
        "rlt_commit": ident["commit"],
        "rlt_tree_clean": ident["tree_clean"],
        "rlt_crate_versions": ident["crate_versions"],
        "results": results,
        "all_accepted": all(r["verdict"] == "ACCEPT" and r["exit"] == 0 and r["written_goal_matches"]
                            and r["statement"]["mode"] == "unconditional" and r["statement"]["assumptions"] == "Γ = ∅"
                            for r in results.values()),
    }
