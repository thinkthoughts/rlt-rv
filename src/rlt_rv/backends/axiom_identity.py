"""Which axiom is it? Canonical identities of axioms in lean4export files (RV-DEV-017, rule ``rlt-rv/axiom-identity/1``).

A name never says what an axiom states. The identity of an axiom is a SHA-256 over its name, kind, header and
statement, and over every constant the statement rests on: name, kind, header, statement and body. It uses the
name-blind ``kernel`` profile of :mod:`rlt_rv.correspondence.lean4export`, because Lean's exporter shares terms that
differ only in bound-variable names, so a strict digest of one axiom changes with whatever else is exported.
Literals rest on constants that no term mentions (``LITERALS``); they count here as well.

    python -m rlt_rv.backends.axiom_identity EXPORT      one line per axiom: identity, standing, name

An identity says which axiom it is. It does not say that the axiom is true.
"""

from __future__ import annotations

import hashlib
import json
import sys

from ..correspondence import lean4export as reader

RULE = "rlt-rv/axiom-identity/1"
# The same in exports of Lean 4.32.0-rc1 to 4.37.1 (docs/RV-DEV-017-REGISTRATION.md).
CANONICAL = {
    "propext": "df74af1d82586071649238c1e89a88112956f96bf04f758ba5b83070bc389419",
    "Classical.choice": "83e0b7e1cba06418379ae9bdec30be95852f88c370aa118d0c2c8d6370b4aa0a",
    "Quot.sound": "a0286daa04d062ccbfd40424064f83fc117d6fd76da4240ca4f2864d901d8d44",
}
# What Lean's kernel uses to unfold a literal.
LITERALS = {"natVal": (("Nat",),), "strVal": (("String",), ("String", "ofList"), ("Char", "ofNat"))}

_SATISFIED, _FAILED, _UNRESOLVED = "SATISFIED", "FAILED", "UNRESOLVED"
STANDING = {"CANONICAL": _SATISFIED, "REGISTERED": _SATISFIED, "CHALLENGE": _SATISFIED, "COUNTERFEIT": _FAILED,
            "DIFFERS": _FAILED, "NAME_ONLY": _UNRESOLVED, "NOT_ESTABLISHED": _UNRESOLVED}


def dotted(name: tuple) -> str:
    """The text rlt_rv.backends.lean_export gives a name: «…» marks a part that is empty or holds a dot."""
    return ".".join(str(p) if not isinstance(p, str) or (p and "." not in p) else f"«{p}»" for p in name)


def _uses(x, c) -> set:
    out, seen = set(reader.references(x, c)), set()
    stack = [c.type, *([] if c.value is None else [c.value]), *(r[2] for r in c.rules)]
    while stack:
        i = stack.pop()
        if i not in seen:
            seen.add(i)
            out.update(LITERALS.get(x.exprs[i][0], ()))
            stack.extend(reader._children(x.exprs[i]))
    return out


def _identity(x, digest, axiom: tuple) -> tuple[str | None, list[str]]:
    """(identity, constants the export leaves out); without them there is no identity."""
    rests, missing, todo = set(), set(), [axiom]
    while todo:
        n = todo.pop()
        if n in rests or n in missing:
            continue
        c = x.constants.get(n)
        if c is None:
            missing.add(n)
            continue
        rests.add(n)
        todo.extend(_uses(x, c))
        if c.block is not None:
            todo.extend(x.blocks[c.block])
    if missing:
        return None, sorted(map(dotted, missing))
    rests.discard(axiom)

    def row(n):
        c = x.constants[n]
        return [list(n), c.kind, digest.header(c), digest.statement(c)]
    doc = [RULE, row(axiom), [row(n) + [digest.body(x.constants[n])] for n in sorted(rests, key=lambda n: json.dumps(list(n)))]]
    return hashlib.sha256(json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest(), []


def identities(path, names=None, sha256: str | None = None) -> dict[str, tuple[str | None, list[str]]]:
    """name -> (identity or None, missing constants) for the axioms of an export, or for those named.

    With `sha256` the bytes read here must be those: the export may have changed since it was checked."""
    x = reader.read_export(path)
    if sha256 is not None and x.sha256 != sha256:
        raise reader.ExportError(f"SHA-256 {x.sha256} is not the registered {sha256}")
    digest = reader.Digester(x, "kernel")
    return {dotted(n): _identity(x, digest, n) for n, c in x.constants.items()
            if c.kind == "axiom" and (names is None or dotted(n) in names)}


def judge(axioms, found: dict, registered: dict, challenge: dict) -> dict[str, dict]:
    """The basis on which each axiom (already permitted by name) is, or is not, the permitted one."""
    out = {}
    for name in axioms:
        identity, missing = found.get(name, (None, []))
        want = CANONICAL.get(name) or registered.get(name) or challenge.get(name, (None,))[0]
        if identity is None:
            basis = "NOT_ESTABLISHED"
        elif name in CANONICAL:
            basis = "CANONICAL" if identity == want else "COUNTERFEIT"
        elif want is None:
            basis = "NAME_ONLY"
        elif identity != want:
            basis = "DIFFERS"
        else:
            basis = "REGISTERED" if name in registered else "CHALLENGE"
        out[name] = {"basis": basis, "identity": identity, **({"expected": want} if want and want != identity else {}),
                     **({"missing": missing[:10]} if missing else {})}
    return out


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        found = identities(args[0])
    except (OSError, reader.ExportError) as exc:
        print(f"unreadable export: {exc}", file=sys.stderr)
        return 2
    for name, row in judge(sorted(found), found, {}, {}).items():
        print(f"{row['identity'] or '-':64}  {row['basis']:15}  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
