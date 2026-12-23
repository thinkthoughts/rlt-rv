"""Registration 002 measured on one OxiLean build. Expectations are read from criteria.json."""
import hashlib
import json

import f1

C = json.loads((f1.HERE / "criteria.json").read_text())
LEVELS = sorted({2**k for k in range(25)} | {837, 838})
SETUP = "cannot initialize quotients"


def path(name):
    if name == "simple_add.invalid-term" or name == "simple_add.solution":
        return f1.ROOT / f"sdk/src/rlt_sdk/demos/data/lean/{name}.ndjson"
    if name == "RLT001":
        return f1.ROOT / "tests/data/correspondence/RLT001.ndjson"
    p = f1.FX / f"{name}.ndjson"
    return p if p.exists() else f1.O3X / f"{name}.ndjson"


FULL = ["QuotMin", "Strings", "Chain", "ChainRedefined", "Axioms", "Exec", "VelvetC16", "simple_add.solution", "RLT001"]


def table(exe):
    names = ["Min", *FULL, *(n["fixture"] for n in C["negative_controls"].values())]
    return {n: {f: f1.replay(exe, path(n), f) for f in LEVELS} for n in names}


def negative(t, n):
    run, bad = t[n["fixture"]], []
    for level, want in ((C["default_fuel"], n["default"]), *(((1, n["fuel_1"]),) if "fuel_1" in n else ())):
        for name, v, _ in run[level]["decls"]:
            w = want.get(name, want.get("*"))
            if w and v != w:
                bad.append(f"fuel {level} {name}: {v}, registered {w}")
    genuine = {x for x, v, _ in run[C["default_fuel"]]["decls"] if v == "rejected"}
    if not genuine:
        bad.append("nothing is rejected at the default fuel")
    bad += [f"fuel {f} {x} verified" for f in LEVELS for x, v, _ in run[f]["decls"] if v == "verified" and x in genuine]
    return bad


def evaluate(t):
    """Failures of K1, K2 and N1 to N7 over one table of verdicts."""
    k1 = [f"{n} fuel {f} {x}: {v}" for n in ("Min", "QuotMin") for f in LEVELS if f < 838 for x, v, _ in t[n][f]["decls"] if v != "unsupported"]
    k1 += [f"{n} fuel {f}: exit {t[n][f]['exit']}" for n in ("Min", "QuotMin") for f in LEVELS if f < 838 and t[n][f]["exit"] != 0]
    k2 = [f"{n} fuel {f}: {c} rejected" for n in FULL for f in LEVELS if (c := f1.tally(t[n][f])["rejected"])]
    return {"K1": k1, "K2": k2, **{i: negative(t, n) for i, n in C["negative_controls"].items()}}


def rule(name, run):
    """W0 to W4 on one recorded run: a thought experiment on verdicts, not an implementation."""
    d = [list(x) for x in run["decls"]]
    order = [x[0] for x in d]
    v = {x[0]: x[1] for x in d}
    root = next((x for x in d if x[1] == "rejected" and SETUP in x[2]), None)
    limited = root and "Eq" in order[:order.index(root[0])] and v["Eq"] == "unsupported"
    if name == "W2":
        if "unsupported" in v.values():
            d = [[n, "unsupported" if x == "rejected" else x, y] for n, x, y in d]
    elif root and (name != "W0" or limited):
        new = "verified" if name == "W3" else "unsupported"
        moved = {root[0]}
        for x in d:
            follows = x[2].startswith("depends on rejected declaration") and x[2][len("depends on rejected declaration '"):-1] in moved
            if x[0] == root[0] or (follows and name != "W4") or (x[1] == "rejected" and SETUP in x[2]):
                x[1] = new
                moved.add(x[0])
    return dict(exit=1 if any(x[1] == "rejected" for x in d) else 0, decls=[tuple(x) for x in d])


def run(exe):
    t = table(exe)
    ev = evaluate(t)
    out = {}
    for k in ("K1", "K2"):
        out[k] = dict(status="FAIL" if ev[k] else "PASS", registered_for_uncorrected=C["criteria"][k]["uncorrected"], failures=len(ev[k]), first=ev[k][:4])
    a, b = (f1.request(path("QuotMin"), "O3.q", f)["assessment"] for f in (256, C["default_fuel"]))
    out["K3"] = dict(status="PASS" if (a, b) == ("UNRESOLVED", "VERIFIED_PASS") else "FAIL", registered_for_uncorrected=C["criteria"]["K3"]["uncorrected"], fuel_256=a, default=b)
    flat = {n: {str(f): r for f, r in v.items()} for n, v in t.items()}
    out["K4"] = dict(status="BASELINE_RECORDED", runs=sum(map(len, t.values())),
                     baseline_sha256={n: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest() for n, v in flat.items()})
    out["K5"] = dict(status="NOT_RUN")
    for i, n in C["negative_controls"].items():
        out[i] = dict(status="FAIL" if ev[i] else "PASS", fixture=n["fixture"], failures=ev[i][:4])
    for w, spec in C["discrimination"].items():
        if w == "about":
            continue
        e = evaluate({n: {f: rule(w, r) for f, r in v.items()} for n, v in t.items()})
        caught = sorted(k for k, x in e.items() if x)
        out[w] = dict(status="PASS" if (set(spec["expected_caught_by"]) <= set(caught) if "expected_caught_by" in spec else not caught) else "FAIL", caught_by=caught,
                      registered=spec.get("expected_caught_by", []), first={k: e[k][0] for k in caught})
    return out
