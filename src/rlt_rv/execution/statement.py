"""RLT-RV-006B2: does a kernel-checked theorem say that a program returns a result for given inputs?

Two forms count, read from the theorem's type in the lean4export file (docs/RLT-RV-006B2-REGISTRATION.md):

    ∀ x…, p a… = some v          ∀ x…, ∃ v, p a… = some v

Each argument is a Nat or String literal, or a Nat or String variable of its own, and every variable is one argument.
Anything else is unsupported. The text alone settles nothing: `Eq` and the rest must be Lean's own definitions.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

AXIOMS = ("propext", "Classical.choice", "Quot.sound")
# Lean 4.35.0. SHA-256 over the sorted [name, record digest] pairs of a definition and all it rests on.
CORE = {
    "Eq": "271fe99645fe44c05b0b8ec81564c927def4b5e23ecb533f83a27a11a45bf01e",
    "Option": "cc78e2e173f99f3fcfb635ba7d22b726993783b53fc1dc196543408b14830d0b",
    "Exists": "884a42634e956e07eab0648028123537a046b6f46993ab35e41130432dd9dc75",
    "Nat": "49793468ba3151c6c30c2f0b23f91121c7afad2f3de79c5835f7a15e96cc36aa",
    "OfNat.ofNat": "3a3e36bde903b2bb25cb4529e7bb1feba11470a0843e461e1edf9882abf86970",
    "instOfNatNat": "47e7e41b0f1c5746118f46f5e3fbdfa9b998df8674105d6ce7ecc0bd95a1fccb",
}
STRING_RECORD = "57a30b9a4c3334ad5323d87235a9a981522743eee5de3f01559652be49076961"  # its own record only


class Unsupported(ValueError):
    """The theorem establishes no returned result here. `code` is shape, axioms, core or input."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _need(ok, message: str, code: str = "shape") -> None:
    if not ok:
        raise Unsupported(code, message)


@dataclass(frozen=True)
class Returns:
    """A supported statement: `args` holds ("variable", type) or ("literal", type, value) per argument of the program."""

    form: str
    args: tuple

    def covers(self, inputs: list[dict]) -> None:
        """Raise Unsupported unless the statement speaks of exactly these inputs."""
        _need(len(inputs) == len(self.args), f"the theorem gives the program {len(self.args)} argument(s), the case {len(inputs)}", "input")
        for n, (a, x) in enumerate(zip(self.args, inputs), 1):
            _need(a[1] == x["type"], f"argument {n}: the theorem has type {a[1]}, the case {x['type']}", "input")
            _need(a[0] == "variable" or a[2] == x["value"], f"argument {n}: the theorem is about {a[-1]!r}, the case about {x['value']!r}", "input")


def _tables(data: bytes) -> tuple[dict, dict]:
    """Name parts and expressions of the export by index. Lines are split exactly as lean_export splits them."""
    names, exprs = {}, {}
    for line in data.split(b"\n"):
        r = json.loads(line) if line.strip() else {}
        if "in" in r:
            names[r["in"]] = r["str"] if "str" in r else r["num"]
        elif "ie" in r:
            kind = next(k for k in r if k != "ie")
            exprs[r["ie"]] = (kind, r[kind])
    return names, exprs


class Statements:
    """Statement types of an export that lean_export.read has already validated, from the same bytes."""

    def __init__(self, export, data: bytes):
        self.export, (self.names, self.exprs) = export, _tables(data)

    def _name(self, i: int) -> str:
        """As lean_export writes it: `Option.some` in two parts and «Option.some» in one are different names."""
        parts = []
        while i:
            part = self.names[i].get("str", self.names[i].get("i"))
            parts.append(str(part) if isinstance(part, int) or part and "." not in part else f"«{part}»")
            i = self.names[i]["pre"]
        return ".".join(reversed(parts))

    def _spine(self, i: int) -> tuple[str | None, list[int]]:
        """(name of the constant at the head, or None; arguments)."""
        args = []
        while self.exprs[i][0] == "app":
            args.append(self.exprs[i][1]["arg"])
            i = self.exprs[i][1]["fn"]
        return self._name(self.exprs[i][1]["name"]) if self.exprs[i][0] == "const" else None, args[::-1]

    def _literal(self, i: int, core: set) -> tuple | None:
        kind, v = self.exprs[i]
        if kind in ("natVal", "strVal"):
            core.add("Nat" if kind == "natVal" else "String")
            return ("literal", "Nat" if kind == "natVal" else "String", str(v))
        head, args = self._spine(i)
        if head == "OfNat.ofNat" and len(args) == 3 and self._spine(args[0]) == ("Nat", []) and self.exprs[args[1]][0] == "natVal":
            inst, of = self._spine(args[2])
            if inst == "instOfNatNat" and len(of) == 1 and self.exprs[of[0]] == self.exprs[args[1]]:
                core.update(("Nat", "OfNat.ofNat", "instOfNatNat"))
                return ("literal", "Nat", str(self.exprs[args[1]][1]))
        return None

    def returns(self, theorem: str, program: str) -> Returns:
        """The supported form of `theorem` as a statement about `program`, or Unsupported."""
        core, types, i = {"Eq", "Option"}, [], self.export.declarations[theorem].type_ie
        while self.exprs[i][0] == "forallE":
            types.append(self._spine(self.exprs[i][1]["type"]))
            i = self.exprs[i][1]["body"]
        form, inner = "equation", 0
        head, args = self._spine(i)
        if head == "Exists" and len(args) == 2 and self.exprs[args[1]][0] == "lam":
            form, inner = "existence", 1
            core.add("Exists")
            head, args = self._spine(self.exprs[args[1]][1]["body"])
        _need(head == "Eq" and len(args) == 3, "the statement is no equation about a returned result")
        right, value = self._spine(args[2])
        _need(right == "Option.some" and len(value) == 2, "the right side of the equation is something other than `some v`")
        _need(not inner or self.exprs[value[1]] == ("bvar", 0), "the statement claims the existence of something other than the returned value")
        head, given = self._spine(args[1])
        _need(head == program, f"the left side of the equation is something other than {program} applied to its arguments")
        out, used = [], []
        for a in given:
            lit = self._literal(a, core)
            if lit is None:
                kind, b = self.exprs[a]
                _need(kind == "bvar" and inner <= b < inner + len(types), "an argument is neither a literal nor a variable of the statement")
                used.append(len(types) - 1 - (b - inner))
                name, more = types[used[-1]]
                _need(name in ("Nat", "String") and not more, "a variable has a type other than Nat or String")
                core.add(name)
                lit = ("variable", name)
            out.append(lit)
        _need(len(used) == len(set(used)), "one variable stands for several arguments")
        _need(len(used) == len(types), "a hypothesis, or a variable that is no argument of the program")
        d = self.export.declarations.get(program)
        _need(d is not None and d.kind == "def" and not d.unsafe and not d.partial, f"{program} is no ordinary definition in the export")
        extra = sorted(self.export.axioms_in(self.export.closure({theorem})[0]) - set(AXIOMS))
        _need(not extra, f"the theorem rests on {', '.join(extra)}", "axioms")
        for name in sorted(core):
            _need(self._genuine(name), f"{name} differs from the definition pinned for Lean 4.35.0", "core")
        return Returns(form, tuple(out))

    def _genuine(self, name: str) -> bool:
        decls = self.export.declarations
        if name not in decls:
            return False
        if name == "String":
            return decls[name].record_sha256 == STRING_RECORD
        names, missing = self.export.closure({name})
        pairs = sorted((n, decls[n].record_sha256) for n in names) if not missing else []
        return hashlib.sha256(json.dumps(pairs, separators=(",", ":")).encode()).hexdigest() == CORE[name]

    def text(self, theorem: str, limit: int = 400) -> str:
        """The statement in a plain notation, cut at `limit` characters. For readers; no decision rests on it."""
        out, size, todo = [], 0, [("e", self.export.declarations[theorem].type_ie, 0)]
        while todo and size <= limit:
            kind, x, depth = todo.pop()
            if kind == "e":
                k, v = self.exprs[x]
                if k in ("forallE", "lam"):
                    todo += [("e", v["body"], depth + 1), ("t", ", " if k == "forallE" else " => ", 0), ("e", v["type"], depth),
                             ("t", f"{'∀' if k == 'forallE' else 'fun'} x{depth + 1} : ", 0)]
                    continue
                if k == "app":
                    todo += [("t", ")", 0), ("e", v["arg"], depth), ("t", " ", 0), ("e", v["fn"], depth), ("t", "(", 0)]
                    continue
                x = self._name(v["name"]) if k == "const" else f"x{depth - v}" if k == "bvar" else json.dumps(v, ensure_ascii=False) if k == "strVal" else str(v) if k == "natVal" else f"<{k}>"
            out.append(x)
            size += len(x)
        s = "".join(out).encode("utf-8", "backslashreplace").decode("utf-8")  # a lone surrogate could not be written out
        return s if size <= limit and not todo else s[:limit] + "…"
