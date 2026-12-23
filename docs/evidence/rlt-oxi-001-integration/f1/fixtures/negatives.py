"""Altered exports for the negative controls, by text edits of QuotMin.ndjson. No checker is run.

NoEq          `Eq` consistently renamed to `Eqq`: the file never declares `Eq`.
WrongEq       a well-formed `Eq` of another shape, followed by the four quotient records.
IllFormedEq   `Eq.refl` is given the type of `Eq`: the `Eq` record itself is wrong.
WrongQuot     `Quot.mk` is given the type of `Quot`.
BadProof      the proof of O3.q is replaced by its own statement.
EqAfterQuot   the `Eq` record is moved behind the `Quot` record.
"""
import json
from pathlib import Path

D = Path(__file__).resolve().parent
L = (D / "QuotMin.ndjson").read_text().splitlines()
R = [json.loads(x) for x in L]
dump = lambda r: json.dumps(r, separators=(",", ":"), ensure_ascii=False)
write = lambda n, lines: (D / f"{n}.ndjson").write_text("\n".join(lines) + "\n")
at = lambda f: next(i for i, r in enumerate(R) if f(r))


def edited(i, change):
    r = json.loads(L[i])
    change(r)
    return L[:i] + [dump(r)] + L[i + 1:]


eq, quot, mk = at(lambda r: "inductive" in r), at(lambda r: r.get("quot", {}).get("kind") == "type"), at(lambda r: r.get("quot", {}).get("kind") == "ctor")
thm = at(lambda r: "thm" in r)
name = at(lambda r: r.get("str", {}).get("str") == "Eq" and r["str"]["pre"] == 0)
write("NoEq", edited(name, lambda r: r["str"].update(str="Eqq")))
write("IllFormedEq", edited(eq, lambda r: r["inductive"]["ctors"][0].update(type=r["inductive"]["types"][0]["type"])))
write("WrongQuot", edited(mk, lambda r: r["quot"].update(type=R[quot]["quot"]["type"])))
write("BadProof", edited(thm, lambda r: r["thm"].update(value=r["thm"]["type"])))
write("EqAfterQuot", L[:eq] + L[eq + 1:quot + 1] + [L[eq]] + L[quot + 1:])

# WrongEq: the quotient part of QuotMin with every index shifted behind WrongEqOnly's
W = (D / "WrongEqOnly.ndjson").read_text().splitlines()
top = {k: max([json.loads(x).get(k, 0) for x in W] + [0]) for k in ("in", "il", "ie")}
top["ie"] += 1  # expressions count from 0; name 0 and level 0 are reserved and never shifted
n = lambda i: i and i + top["in"]
lv = lambda i: i and i + top["il"]
e = lambda i: i + top["ie"]
tail = []
for r in R[1:]:
    if "in" in r:
        k = "str" if "str" in r else "num"
        r = {"in": n(r["in"]), k: dict(r[k], pre=n(r[k]["pre"]))}
    elif "il" in r:
        k = next(k for k in r if k != "il")
        v = r[k]
        r = {"il": lv(r["il"]), k: n(v) if k == "param" else lv(v) if k == "succ" else [lv(x) for x in v]}
    elif "ie" in r:
        k = next(k for k in r if k != "ie")
        v = r[k]
        v = {"bvar": lambda: v, "sort": lambda: lv(v), "const": lambda: dict(name=n(v["name"]), us=[lv(x) for x in v["us"]]),
             "app": lambda: dict(fn=e(v["fn"]), arg=e(v["arg"])),
             "lam": lambda: dict(v, name=n(v["name"]), type=e(v["type"]), body=e(v["body"])),
             "forallE": lambda: dict(v, name=n(v["name"]), type=e(v["type"]), body=e(v["body"]))}[k]()
        r = {"ie": e(r["ie"]), k: v}
    elif "quot" in r:
        q = r["quot"]
        r = {"quot": dict(q, name=n(q["name"]), type=e(q["type"]), levelParams=[n(x) for x in q["levelParams"]])}
    else:
        continue
    tail.append(dump(r))
write("WrongEq", W + tail)
