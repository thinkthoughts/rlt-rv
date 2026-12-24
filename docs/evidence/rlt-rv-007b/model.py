"""Reference model of the rules registered for RLT-RV-007B. For checking the registration only: no RLT package imports it, and it is no candidate.

evaluate(record, wrong=None) -> {"result", "reason", "strength", "missing", "set_aside"}; `wrong` names one deliberately wrong rule.
"""
import re
from fractions import Fraction as Q
from math import ceil, floor

ORDER = ["REVIEWED_ARGUMENT", "CERTIFICATE_CHECKED", "KERNEL_CHECKED"]          # weakest first; REPORTED_BY_SOURCE and null never count
SUBJECTS = ("minimum", "maximum", "value", "census")
RELS = {"eq", "le", "lt", "ge", "gt", "interval", "exists", "approx", "statistical"}
CENSUS = {"sound", "complete", "exact", "unsound", "incomplete"}
STANDARD = {"propext", "Classical.choice", "Quot.sound", "ROBINSON-Q"}
COMPILER = re.compile(r"Lean\.(ofReduceBool|ofReduceNat|trustCompiler)|.+\._native\.(native_decide|bv_decide)\.ax_[0-9_]+")
NUMBER = re.compile(r"(0|-?[1-9][0-9]*)(/([2-9]|[1-9][0-9]+))?")
FIELDS = {"record": {"subjects", "claim", "evidence"}, "claim": {"about", "states", "required"},
          "item": {"id", "about", "states", "strength", "basis", "premises"}, "basis": {"kind", "axioms", "reviewed_by"}}
STATES = {**{r: {"rel", "value"} for r in ("eq", "le", "lt", "ge", "gt")}, "interval": {"rel", "lower", "upper"}, "approx": {"rel", "value", "tolerance"},
          "statistical": {"rel", "lower", "upper", "confidence"}, **{r: {"rel"} for r in CENSUS | {"exists"}}}


class Refused(Exception):
    pass


def number(s):
    m = NUMBER.fullmatch(s) if isinstance(s, str) else None
    if not m or (m[2] and str(Q(s)) != s):
        raise Refused("VALUE")
    return Q(s)


def bounds(st, domain, wrong=None):
    """The set of values a statement leaves open, as ((low, strict), (high, strict)); None is no bound."""
    r, lo, hi = st["rel"], None, None
    if r == "interval":
        lo, hi = ((number(st[k]["value"]), st[k]["strict"]) for k in ("lower", "upper"))
    elif r in ("eq", "le", "lt", "ge", "gt"):
        v = number(st["value"])
        if r in ("eq", "ge", "gt"): lo = (v, r == "gt" and wrong != "strict")
        if r in ("eq", "le", "lt"): hi = (v, r == "lt" and wrong != "strict")
        if wrong == "direction" and r in ("le", "ge"): lo = hi = (v, False)
    if domain == "integer" or wrong == "always-integer":
        if lo: lo = (Q(floor(lo[0]) + 1 if lo[1] else ceil(lo[0])), False)
        if hi: hi = (Q(ceil(hi[0]) - 1 if hi[1] else floor(hi[0])), False)
    return lo, hi


def meet(a, b):
    lo = max((x for x in (a[0], b[0]) if x), default=None)                       # (v, True) > (v, False): the strict one is tighter
    hi = min((x for x in (a[1], b[1]) if x), key=lambda x: (x[0], not x[1]), default=None)
    return lo, hi


empty = lambda s: bool(s[0] and s[1]) and (s[0][0] > s[1][0] or s[0][0] == s[1][0] and (s[0][1] or s[1][1]))
low_ok = lambda e, c: c[0] is None or e[0] is not None and e[0] >= c[0]
high_ok = lambda e, c: c[1] is None or e[1] is not None and (e[1][0], not e[1][1]) <= (c[1][0], not c[1][1])


def derived(item, wrong=None):
    """(strength, reason to set aside) from the basis alone."""
    b = item["basis"]; k = b["kind"]
    if k == "kernel":
        ax = set(b.get("axioms") or [])
        other = {a for a in ax - STANDARD if not COMPILER.fullmatch(a)}
        s = "CERTIFICATE_CHECKED" if any(COMPILER.fullmatch(a) for a in ax) and wrong != "compiler" else "KERNEL_CHECKED"
        return s, "AXIOMS" if (other or b.get("axioms") is None) and wrong != "axioms" else None
    if k in ("certificate", "witness", "completeness-certificate"):
        return "CERTIFICATE_CHECKED", None
    if k in ("argument", "enumeration"):
        return "REVIEWED_ARGUMENT", None if b.get("reviewed_by") or wrong == "unreviewed" else "UNREVIEWED"
    if k == "report":
        return "REPORTED_BY_SOURCE", None if wrong == "reported" else "REPORTED"
    if k == "computation":
        return None, "STATISTICAL" if item["states"]["rel"] == "statistical" else "NUMERICAL"
    raise Refused("BASIS")


def fits(item, kind, wrong=None):
    """May this basis support this kind of statement at all?"""
    k, r = item["basis"]["kind"], item["states"]["rel"]
    if (k == "computation") != (r in ("approx", "statistical")):
        return False
    if k == "witness" and wrong != "witness":
        return r in {"minimum": ("le", "exists"), "maximum": ("ge", "exists"), "census": ("unsound", "incomplete"), "value": ()}[kind]
    if k == "certificate" and r in ("complete", "exact") and wrong != "census-certificate":
        return False
    return k != "completeness-certificate" or r in ("complete", "exact")


def shape(d, allowed, required=None):
    if not isinstance(d, dict) or set(d) - allowed:
        raise Refused("UNKNOWN_FIELD")
    if (required or allowed) - set(d):
        raise Refused("MISSING_FIELD")


def evaluate(rec, wrong=None):
    try:
        return _evaluate(rec, wrong)
    except Refused as e:
        return {"result": "REFUSED", "reason": str(e), "strength": None, "missing": [], "set_aside": {}}


def _evaluate(rec, wrong):
    shape(rec, FIELDS["record"]); shape(rec["claim"], FIELDS["claim"])
    subjects, claim, items = rec["subjects"], rec["claim"], {}
    for s in subjects.values():
        shape(s, {"kind", "domain"})
        if s["kind"] not in SUBJECTS or s["domain"] not in ("integer", "rational", "real", None): raise Refused("SUBJECT")

    def statement(st, about):
        if about not in subjects: raise Refused("SUBJECT")
        census = subjects[about]["kind"] == "census"
        if st.get("rel") not in (CENSUS if census else RELS): raise Refused("RELATION")
        shape(st, STATES[st["rel"]])
        if census or st["rel"] == "exists": return (None, None)
        if st["rel"] == "approx":
            if number(st["tolerance"]) < 0: raise Refused("VALUE")
            number(st["value"]); return (None, None)
        if st["rel"] == "statistical":
            [number(st[k]) for k in ("lower", "upper", "confidence")]; return (None, None)
        b = bounds(st, subjects[about]["domain"], wrong)
        if empty(b): raise Refused("EMPTY_STATEMENT")
        return b

    goal, rel = statement(claim["states"], claim["about"]), claim["states"]["rel"]
    if rel in ("statistical", "unsound", "incomplete"): raise Refused("RELATION")
    if (rel == "approx") != (claim["required"] is None) or claim["required"] not in (None, *ORDER): raise Refused("REQUIRED")
    sets = {}
    for i in rec["evidence"]:
        shape(i, FIELDS["item"]); shape(i["basis"], FIELDS["basis"], {"kind"})
        if i["id"] in items: raise Refused("DUPLICATE_ID")
        items[i["id"]] = i; sets[i["id"]] = statement(i["states"], i["about"])
        if i["strength"] != derived(i)[0]: raise Refused("STRENGTH_NOT_DERIVED")
        if not fits(i, subjects[i["about"]]["kind"], wrong): raise Refused("BASIS")

    memo, busy = {}, set()

    def effective(n):
        """(strength with everything it rests on, reason to set aside)"""
        if n not in items: raise Refused("PREMISE_MISSING")
        if n in busy: raise Refused("PREMISE_CYCLE")
        if n not in memo:
            busy.add(n); s, why = derived(items[n], wrong)
            for p in items[n]["premises"]:
                ps, pw = effective(p)
                if wrong == "premises": continue
                if pw: why = why or "PREMISE"
                elif not why: s = min(s, ps, key=lambda x: ORDER.index(x) if x in ORDER else -1)
            busy.discard(n); memo[n] = (s, why)
        return memo[n]

    aside, use = {}, []
    for n, i in items.items():
        s, why = effective(n)
        if i["about"] != claim["about"] and wrong != "subject": why = why or "OTHER_SUBJECT"
        if why: aside[n] = why
        else: use.append((n, i, "REVIEWED_ARGUMENT" if s == "REPORTED_BY_SOURCE" else s))
    kind = subjects[claim["about"]]["kind"]
    out = lambda result, reason=None, strength=None, missing=(): {"result": result, "reason": reason, "strength": strength, "missing": list(missing), "set_aside": aside}
    need = claim["required"]

    def graded(best, missing, otherwise):
        if best is None: return out("INSUFFICIENT", otherwise, None, missing)
        if need and ORDER.index(best) < ORDER.index(need) and wrong != "ignore-required": return out("INSUFFICIENT", "STRENGTH", best)
        return out("SUFFICIENT", None, best)

    levels = [ORDER[0]] if wrong == "weakest-only" else ORDER[::-1]
    at = lambda level: [i for _, i, s in use if ORDER.index(s) >= ORDER.index(level)]
    if kind == "census":
        has = lambda level, p: any(i["states"]["rel"] in ((p, "exact") if p in ("sound", "complete") else (p,)) for i in at(level))
        parts = ["sound", "complete"] if rel == "exact" else [rel]
        if wrong == "sound-is-complete": parts = ["sound"]
        clash = [p for p in ("sound", "complete") if has(ORDER[0], p) and has(ORDER[0], {"sound": "unsound", "complete": "incomplete"}[p])]
        if clash: return out("CONFLICTING", "EVIDENCE")
        hit = [l for l in ORDER[::-1] for p in parts if has(l, {"sound": "unsound", "complete": "incomplete"}[p])]
        if hit: return out("EXCLUDED", "VALUE", hit[0])
        best = next((l for l in levels if all(has(l, p) for p in parts)), None)
        return graded(best, [p for p in parts if not has(ORDER[0], p)], "CONTENT")

    def known(level):
        s = (None, None)
        for i in at(level): s = meet(s, sets[i["id"]])
        return s

    def exists(level):
        return kind == "value" or wrong == "vacuous" or any(i["states"]["rel"] == "exists" or i["basis"]["kind"] == "witness" for i in at(level))

    if empty(known(ORDER[0])) and wrong != "conflict": return out("CONFLICTING", "EVIDENCE")
    if rel == "approx":
        v, t = number(claim["states"]["value"]), number(claim["states"]["tolerance"])
        goal = ((v - t, False), (v + t, False))
    if rel != "exists":
        hit = [l for l in ORDER[::-1] if empty(meet(known(l), goal))]
        if hit and wrong != "exclusion": return out("EXCLUDED", "VALUE", hit[0])
    covered = lambda l: rel == "exists" or low_ok(known(l), goal) and high_ok(known(l), goal)
    if wrong == "half": covered = lambda l: rel == "exists" or (goal[0] and low_ok(known(l), goal)) or (goal[1] and high_ok(known(l), goal))
    best = next((l for l in levels if covered(l) and exists(l)), None)
    if wrong == "strongest-part" and best: best = max((s for _, _, s in use), key=ORDER.index)
    k = known(ORDER[0])
    if best is None and (rel == "approx" or wrong == "numerical"):
        for i in items.values():
            st = i["states"]
            if i["about"] != claim["about"] or st["rel"] not in (("approx", "statistical") if wrong == "statistical" else ("approx",)): continue
            if st["rel"] == "statistical": a, b = number(st["lower"]), number(st["upper"])
            else: a, b = number(st["value"]) - number(st["tolerance"]), number(st["value"]) + number(st["tolerance"])
            if wrong == "numerical" and rel != "approx" and goal[0] and goal[1] and a <= goal[0][0] <= b: return out("SUFFICIENT", None, need)
            if rel == "approx" and goal[0][0] <= a and b <= goal[1][0]:
                aside.pop(i["id"], None); return out("SUFFICIENT", "NUMERICAL")
    missing = [] if rel == "exists" else [n for n, ok in (("lower", low_ok(k, goal)), ("upper", high_ok(k, goal))) if not ok]
    if not missing and not exists(ORDER[0]) and best is None: return out("INSUFFICIENT", "EXISTENCE", None, ["existence"])
    return graded(best, missing, "CONTENT")
