"""Registered controls for declaration correspondence (RLT-OXI-002 obligation C).

Each control rewrites a lean4export file in one specified way. Controls that must leave every
declaration structurally identical (index renumbering, record reordering, unsharing) are kept
apart from controls that must be detected (binder name, mdata, statement, proof, dependency,
axiom), so a canonicalization can be shown to erase exactly what it claims and nothing more.

  python -m rlt_rv.correspondence.controls CONTROL IN.ndjson OUT.ndjson [ARGS...]

Deterministic: the same input and arguments give the same bytes.
"""

from __future__ import annotations

import copy
import json
import random
import sys

NAME_REF = {("const", "name"), ("lam", "name"), ("forallE", "name"), ("letE", "name"), ("proj", "typeName")}
EXPR_REF = {("app", "fn"), ("app", "arg"), ("lam", "type"), ("lam", "body"), ("forallE", "type"), ("forallE", "body"),
            ("letE", "type"), ("letE", "value"), ("letE", "body"), ("proj", "struct"), ("mdata", "expr")}


def load(path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def dump(lines: list[dict], path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in lines:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")


def _payload(r: dict):
    (k, v), = ((a, b) for a, b in r.items() if a not in ("in", "il", "ie"))
    return k, v


def _maxes(lines):
    m = {"in": 0, "il": 0, "ie": -1}
    for r in lines:
        for k in m:
            if k in r:
                m[k] = max(m[k], r[k])
    return m


def _decls(lines):
    for i, r in enumerate(lines):
        k = next(iter(r))
        if k in ("axiom", "def", "thm", "opaque", "quot", "inductive"):
            yield i, k, r[k]


def _name_index(lines) -> dict:
    names = {0: ()}
    for r in lines:
        if "in" in r:
            k, v = _payload(r)
            names[r["in"]] = names[v["pre"]] + ((v["str"] if k == "str" else v["i"]),)
    return {".".join(map(str, v)): k for k, v in names.items() if v}


def find_decl(lines, dotted: str, kinds=("thm", "def", "opaque", "axiom")):
    idx = _name_index(lines)[dotted]
    for i, k, v in _decls(lines):
        if k in kinds and v.get("name") == idx:
            return i, k, v
    raise KeyError(dotted)


# ---- controls that must preserve every declaration ---------------------------------------
def renumber(lines: list[dict], seed: int = 1) -> list[dict]:
    """Bijectively renumber every name, level and expression index and shuffle record order
    (the header stays first). Structure is unchanged; bytes and indices are not."""
    rng = random.Random(seed)
    perm = {}
    for key, start in (("in", 1), ("il", 1), ("ie", 0)):
        old = sorted(r[key] for r in lines if key in r)
        new = old[:]
        rng.shuffle(new)
        # keep index ranges but avoid the reserved 0 for names/levels
        perm[key] = dict(zip(old, [n + 10_000_000 for n in new]))
    N = lambda i: 0 if i == 0 else perm["in"][i]
    Lv = lambda i: 0 if i == 0 else perm["il"][i]
    E = lambda i: perm["ie"][i]
    out = []
    for r in lines:
        r = copy.deepcopy(r)
        if "meta" in r:
            out.append(r)
            continue
        if "in" in r:
            k, v = _payload(r)
            r["in"] = N(r["in"])
            v["pre"] = N(v["pre"])
        elif "il" in r:
            k, v = _payload(r)
            r["il"] = Lv(r["il"])
            if k == "succ":
                r[k] = Lv(v)
            elif k in ("max", "imax"):
                r[k] = [Lv(v[0]), Lv(v[1])]
            else:
                r[k] = N(v)
        elif "ie" in r:
            k, v = _payload(r)
            r["ie"] = E(r["ie"])
            if k == "sort":
                r[k] = Lv(v)
            elif isinstance(v, dict):
                for f in list(v):
                    if (k, f) in NAME_REF:
                        v[f] = N(v[f])
                    elif (k, f) in EXPR_REF:
                        v[f] = E(v[f])
                if k == "const":
                    v["us"] = [Lv(u) for u in v["us"]]
        else:
            k, v = next(iter(r.items()))
            members = [v] if k != "inductive" else v["types"] + v["ctors"] + v["recs"]
            for x in members:
                x["name"] = N(x["name"])
                x["levelParams"] = [N(p) for p in x["levelParams"]]
                x["type"] = E(x["type"])
                if "value" in x:
                    x["value"] = E(x["value"])
                for f in ("all", "ctors"):
                    if f in x:
                        x[f] = [N(p) for p in x[f]]
                if "induct" in x:
                    x["induct"] = N(x["induct"])
                for rule in x.get("rules", []):
                    rule["ctor"] = N(rule["ctor"])
                    rule["rhs"] = E(rule["rhs"])
        out.append(r)
    head, rest = out[:1], out[1:]
    rng.shuffle(rest)
    return head + rest


def unshare(lines: list[dict], limit: int = 50) -> list[dict]:
    """Give up to `limit` shared subterms a second, structurally identical record (the
    hash-consing a writer may or may not do). Every declaration keeps its structure."""
    lines = copy.deepcopy(lines)
    m = _maxes(lines)
    refs: dict = {}
    for r in lines:
        if "ie" in r:
            k, v = _payload(r)
            if isinstance(v, dict):
                for f in sorted(v):
                    if (k, f) in EXPR_REF:
                        refs.setdefault(v[f], []).append((r, k, f))
    by_idx = {r["ie"]: r for r in lines if "ie" in r}
    done = 0
    for i in sorted(refs):
        if done >= limit:
            break
        if len(refs[i]) < 2:
            continue
        m["ie"] += 1
        dup = copy.deepcopy(by_idx[i])
        dup["ie"] = m["ie"]
        r, k, f = refs[i][-1]
        r[k][f] = m["ie"]
        pos = lines.index(by_idx[i])
        lines.insert(pos + 1, dup)
        done += 1
    return lines


# ---- controls that must be detected --------------------------------------------------------
def rename_binder(lines: list[dict]) -> list[dict]:
    """Rename the binder of the first named forallE/lam (strict profile only)."""
    lines = copy.deepcopy(lines)
    m = _maxes(lines)
    m["in"] += 1
    new = m["in"]
    lines.insert(1, {"in": new, "str": {"pre": 0, "str": "rlt_control_binder"}})
    for r in lines:
        if "ie" in r:
            k, v = _payload(r)
            if k in ("forallE", "lam") and v["name"] != 0:
                v["name"] = new
                return lines
    raise ValueError("no named binder")


def wrap_mdata(lines: list[dict], dotted: str) -> list[dict]:
    """Wrap a declaration's type in an mdata node (strict profile only)."""
    lines = copy.deepcopy(lines)
    m = _maxes(lines)
    i, k, v = find_decl(lines, dotted)
    m["ie"] += 1
    lines.insert(i, {"ie": m["ie"], "mdata": {"data": {"rlt_control": {"bool": True}}, "expr": v["type"]}})
    lines[i + 1][k]["type"] = m["ie"]
    return lines


def swap_field(lines: list[dict], dotted: str, donor: str, fld: str) -> list[dict]:
    """Give `dotted` the `fld` ("type" or "value") expression of `donor` (a changed statement or proof)."""
    lines = copy.deepcopy(lines)
    _, _, dv = find_decl(lines, donor)
    i, k, v = find_decl(lines, dotted)
    lines[i][k][fld] = dv[fld]
    return lines


def add_axiom_use(lines: list[dict], dotted: str) -> list[dict]:
    """Declare a new axiom (with the theorem's own statement) and make the theorem's proof that axiom."""
    lines = copy.deepcopy(lines)
    m = _maxes(lines)
    i, k, v = find_decl(lines, dotted)
    m["in"] += 1
    nm = m["in"]
    m["ie"] += 1
    c = m["ie"]
    lps = v["levelParams"]
    # universe arguments: the theorem's own parameters, in order (records exist: dumpUparams writes them)
    lvl = {}
    for r in lines:
        if "il" in r:
            kk, vv = _payload(r)
            if kk == "param":
                lvl.setdefault(vv, r["il"])
    us = [lvl[p] for p in lps]
    ins = [{"in": nm, "str": {"pre": 0, "str": "RLTControlAxiom"}},
           {"axiom": {"name": nm, "levelParams": lps, "type": v["type"], "isUnsafe": False}},
           {"ie": c, "const": {"name": nm, "us": us}}]
    for j, rec in enumerate(ins):
        lines.insert(i + j, rec)
    i += len(ins)
    lines[i][k]["value"] = c
    return lines


def set_meta(lines: list[dict], path: str, value: str) -> list[dict]:
    """Set one field of the meta header, e.g. ``lean.version`` (the exporter's Lean version string)."""
    lines = copy.deepcopy(lines)
    d = lines[0]["meta"]
    *head, last = path.split(".")
    for k in head:
        d = d[k]
    if last not in d:
        raise KeyError(path)
    d[last] = value
    return lines


def remove_decl(lines: list[dict], dotted: str) -> list[dict]:
    lines = copy.deepcopy(lines)
    i, _, _ = find_decl(lines, dotted)
    del lines[i]
    return lines


CONTROLS = {"renumber": renumber, "unshare": unshare, "rename_binder": rename_binder, "wrap_mdata": wrap_mdata,
            "swap_field": swap_field, "add_axiom_use": add_axiom_use, "remove_decl": remove_decl,
            "set_meta": set_meta}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 3 or argv[0] not in CONTROLS:
        print(f"usage: controls ({'|'.join(CONTROLS)}) IN OUT [ARGS...]", file=sys.stderr)
        return 2
    fn, src, dst, *args = argv
    extra = [int(a) if a.isdigit() else a for a in args]
    dump(CONTROLS[fn](load(src), *extra), dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
