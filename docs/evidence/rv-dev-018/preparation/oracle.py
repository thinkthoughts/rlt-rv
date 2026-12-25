"""RV-DEV-018 oracle: what a theorem rests on, literals included. Independent of rlt_rv; the package never imports it.

It computes the expected dependency state of an export from the registered rule and amendment 001, so that the
expected results and the fixtures can be checked before any implementation exists. `rule` holds the deliberately
wrong versions LM01 to LM08 as switches. It checks no proof.
"""
import json

LITERALS = {"natVal": ("Nat",), "strVal": ("String", "String.ofList", "Char.ofNat")}
TABLE = ("4.32.0-rc1", "4.35.0", "4.37.0", "4.37.1")
CHILDREN = {"app": ("fn", "arg"), "lam": ("type", "body"), "forallE": ("type", "body"), "letE": ("type", "value", "body"),
            "proj": ("struct",), "mdata": ("expr",)}


def dotted(parts):
    return ".".join(p if isinstance(p, str) and p and "." not in p else f"«{p}»" if isinstance(p, str) else str(p) for p in parts)


class Export:
    def __init__(self, path):
        self.names, self.exprs, self.decls, self.records, raw = {0: ()}, {}, {}, [], []
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if "meta" in r:
                    self.version = (r["meta"].get("lean") or {}).get("version")
                elif "in" in r:
                    s = r.get("str") or r["num"]
                    self.names[r["in"]] = (s["pre"], s["str"] if "str" in s else s["i"])
                elif "ie" in r:
                    (k, v), = ((k, v) for k, v in r.items() if k != "ie")
                    self.exprs[r["ie"]] = (k, v)
                elif "il" not in r:
                    raw.append(next(iter(r.items())))
        for kind, d in raw:
            if kind == "inductive":
                members = [*d["types"], *d["ctors"], *d["recs"]]
                block = [self.name(m["name"]) for m in members]
                self.records.append((block[0], kind))
                for m, n in zip(members, block):
                    self.decls[n] = dict(kind=kind, type=m["type"], other=[x["rhs"] for x in m.get("rules", ())], value=None, block=block)
            else:
                n = self.name(d["name"])
                self.records.append((n, kind))
                self.decls[n] = dict(kind=kind, type=d["type"], value=d.get("value"), other=[], block=[])

    def name(self, i):
        parts = []
        while i:
            i, part = self.names[i]
            parts.append(part)
        return dotted(reversed(parts))

    def uses(self, roots):
        """(constants named, literal kinds) below these expressions."""
        seen, consts, lits, stack = set(), set(), set(), [r for r in roots if r is not None]
        while stack:
            i = stack.pop()
            if i in seen:
                continue
            seen.add(i)
            k, v = self.exprs[i]
            if k == "const":
                consts.add(self.name(v["name"]))
            elif k == "proj":
                consts.add(self.name(v["typeName"]))
            elif k in LITERALS:
                lits.add(k)
            stack.extend(v[c] for c in CHILDREN.get(k, ()))
        return consts, lits


def dependencies(x, root, rule=None, literals=True):
    """{closure, status, missing, axioms}; rule is None, or a wrong version of the rule."""
    table = {**LITERALS, **({"strVal": ()} if rule == "LM01" else {"natVal": ()} if rule == "LM02" else {})}
    seen, missing, stack, bare = set(), set(), [root], set()
    while stack:
        n = stack.pop()
        if n in seen or n in missing:
            continue
        d = x.decls.get(n)
        if d is None:
            missing.add(n)
            continue
        seen.add(n)
        consts, _ = x.uses([d["type"], d["value"], *d["other"]])
        stack.extend(consts)
        stack.extend(d["block"])
        if literals and not (rule == "LM04" and n != root):
            where = [d["type"]] if rule == "LM03" else [d["type"], d["value"], *([] if rule == "LM05" else d["other"])]
            added = [c for k in x.uses(where)[1] for c in table[k]]
            if rule == "LM06":
                bare.update(added)
            else:
                stack.extend(added)
    missing |= {c for c in bare if c not in x.decls}
    seen |= {c for c in bare if c in x.decls}
    if rule == "LM07":
        missing = set()
    listed = x.version in TABLE or rule == "LM08"
    return {"closure": seen, "status": "INCOMPLETE" if missing else "COMPLETE" if listed else "NOT_ASSESSED",
            "missing": sorted(missing), "axioms": sorted(n for n in seen if x.decls[n]["kind"] == "axiom")}
