"""Strict reader and index-free structural digests for lean4export NDJSON (format 3.x).

Registered for RLT-OXI-002 (obligation C) before it was applied to any research conclusion.
The reader refuses anything it cannot read unambiguously; the digests make two exports
comparable without trusting either file's index numbering, record order or sharing.

Reading (``read_export``), fail closed (:class:`ExportError`):

* the first record is the ``meta`` header and names format ``3.x``; there is exactly one header;
* every record is a JSON object with exactly one payload key besides its index key, of a kind
  this reader implements: names ``in`` (``str``/``num``), levels ``il`` (``succ``/``max``/
  ``imax``/``param``; index 0 is ``zero``), expressions ``ie`` (``bvar``, ``sort``, ``const``,
  ``app``, ``lam``, ``forallE``, ``letE``, ``natVal``, ``strVal``, ``proj``, ``mdata``), and the
  declaration records ``axiom``, ``def``, ``thm``, ``opaque``, ``quot``, ``inductive``;
* no index is defined twice, every reference resolves (in any order), names are acyclic,
  expressions are acyclic;
* no constant name is declared twice (an ambiguous identity); unknown fields are refused.

Digests (``Digester``) are SHA-256 Merkle digests over canonical JSON of each node with its
children replaced by their digests, so they depend on structure alone, never on indices,
record order or how often a subterm is shared. Two registered profiles:

``strict``  every field the export records: binder names, binder information, ``mdata`` and
            its data, the ``nondep`` flag of ``letE``, universe parameter names.
``kernel``  the fields Lean's kernel uses: binder names and binder information are dropped,
            ``mdata`` nodes are transparent (``mdata(e)`` has the digest of ``e``), ``nondep`` is
            dropped, and a universe parameter is identified by its position in the
            declaration's ``levelParams`` (alpha-renaming of universes).

Limitations (registered): equal ``kernel`` digests mean the two terms are syntactically equal
up to the erasures above; they do not mean definitional equality, and different digests do not
mean the terms are not definitionally equal. No digest is a verification result: a declaration
whose digests correspond still has to be checked by a kernel, and an export's integrity says
nothing about the source it came from. The reader is a structural reader; it does not check types.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

DECL_KINDS = ("axiom", "def", "thm", "opaque", "quot", "inductive")
EXPR_KINDS = ("bvar", "sort", "const", "app", "lam", "forallE", "letE", "natVal", "strVal", "proj", "mdata")
LEVEL_KINDS = ("succ", "max", "imax", "param")
PROFILES = ("strict", "kernel")

# Exact field sets of LeanExport's records (Lean v4.37.0-rc1 src/LeanExport/Basic.lean).
EXPR_FIELDS = {
    "const": {"name", "us"}, "app": {"fn", "arg"}, "lam": {"name", "type", "body", "binderInfo"},
    "forallE": {"name", "type", "body", "binderInfo"}, "letE": {"name", "type", "value", "body", "nondep"},
    "proj": {"typeName", "idx", "struct"}, "mdata": {"data", "expr"},
}
DECL_FIELDS = {
    "axiom": {"name", "levelParams", "type", "isUnsafe"},
    "def": {"name", "levelParams", "type", "value", "hints", "safety", "all"},
    "thm": {"name", "levelParams", "type", "value", "all"},
    "opaque": {"name", "levelParams", "type", "value", "all", "isUnsafe"},
    "quot": {"name", "levelParams", "type", "kind"},
}
INDUCT_FIELDS = {"name", "levelParams", "type", "numParams", "numIndices", "all", "ctors", "numNested", "isRec",
                 "isReflexive", "isUnsafe"}
CTOR_FIELDS = {"name", "levelParams", "type", "induct", "cidx", "numParams", "numFields", "isUnsafe"}
REC_FIELDS = {"name", "levelParams", "type", "all", "numParams", "numIndices", "numMotives", "numMinors", "rules", "k",
              "isUnsafe"}
RULE_FIELDS = {"ctor", "nfields", "rhs"}
BINDER_INFO = {"default", "implicit", "strictImplicit", "instImplicit"}


class ExportError(ValueError):
    """The export cannot be read unambiguously."""


@dataclass
class Constant:
    """One constant: a top-level declaration, or a type, constructor or recursor of an inductive record."""

    name: tuple
    kind: str                      # axiom def thm opaque quot induct ctor rec
    level_params: tuple            # name indices
    type: int                      # expression index
    value: int | None = None       # def/thm/opaque
    header: dict = field(default_factory=dict)   # scalar fields (indices of names resolved later)
    rules: tuple = ()              # rec: ((ctor name index, nfields, rhs index), ...)
    block: int | None = None       # inductive record number (members of one record share it)
    record: int = 0                # position of the declaration record in the file


@dataclass
class Export:
    meta: dict
    names: dict          # idx -> tuple of components
    levels: dict         # idx -> (kind, payload)
    exprs: dict          # idx -> (kind, payload)
    constants: dict      # name tuple -> Constant
    blocks: dict         # block number -> [name tuple]
    records: int         # number of declaration records
    sha256: str
    lines: int


def _expect(cond: bool, msg: str) -> None:
    if not cond:
        raise ExportError(msg)


def _nat(x, what: str) -> int:
    _expect(isinstance(x, int) and not isinstance(x, bool) and x >= 0, f"{what}: expected a natural number, got {x!r}")
    return x


def read_export(path) -> Export:
    """Read and validate a lean4export NDJSON file (see the module docstring for every refusal)."""
    h = hashlib.sha256()
    names: dict = {0: ()}
    name_raw: dict = {}
    levels: dict = {}
    exprs: dict = {}
    decls: list = []
    meta = None
    n = 0
    with open(path, "rb") as f:
        for n, raw in enumerate(f, 1):
            h.update(raw)
            try:
                r = json.loads(raw)
            except ValueError as exc:
                raise ExportError(f"line {n}: not JSON ({exc})") from None
            _expect(isinstance(r, dict), f"line {n}: not a JSON object")
            if n == 1:
                _expect(set(r) == {"meta"}, "line 1: the meta header is missing")
                meta = r["meta"]
                fmt = (meta.get("format") or {}).get("version") if isinstance(meta, dict) else None
                _expect(isinstance(fmt, str) and fmt.startswith("3."), f"unsupported export format {fmt!r}")
                continue
            _expect("meta" not in r, f"line {n}: a second meta header")
            if "in" in r:
                idx = _nat(r["in"], f"line {n}")
                _expect(idx != 0 and idx not in name_raw, f"line {n}: name index {idx} defined twice or reserved")
                rest = {k: v for k, v in r.items() if k != "in"}
                _expect(len(rest) == 1 and next(iter(rest)) in ("str", "num"), f"line {n}: malformed name record")
                (k, v), = rest.items()
                _expect(isinstance(v, dict) and set(v) == {"pre", ("str" if k == "str" else "i")},
                        f"line {n}: malformed name record")
                comp = v["str"] if k == "str" else _nat(v["i"], f"line {n}")
                _expect(k == "num" or isinstance(comp, str), f"line {n}: malformed name component")
                name_raw[idx] = (_nat(v["pre"], f"line {n}"), comp)
            elif "il" in r:
                idx = _nat(r["il"], f"line {n}")
                _expect(idx != 0 and idx not in levels, f"line {n}: level index {idx} defined twice or reserved")
                rest = {k: v for k, v in r.items() if k != "il"}
                _expect(len(rest) == 1 and next(iter(rest)) in LEVEL_KINDS, f"line {n}: malformed level record")
                (k, v), = rest.items()
                if k in ("max", "imax"):
                    _expect(isinstance(v, list) and len(v) == 2, f"line {n}: malformed {k}")
                    v = (_nat(v[0], f"line {n}"), _nat(v[1], f"line {n}"))
                else:
                    v = _nat(v, f"line {n}")
                levels[idx] = (k, v)
            elif "ie" in r:
                idx = _nat(r["ie"], f"line {n}")
                _expect(idx not in exprs, f"line {n}: expression index {idx} defined twice")
                rest = {k: v for k, v in r.items() if k != "ie"}
                _expect(len(rest) == 1 and next(iter(rest)) in EXPR_KINDS, f"line {n}: malformed expression record")
                (k, v), = rest.items()
                if k in EXPR_FIELDS:
                    _expect(isinstance(v, dict) and set(v) == EXPR_FIELDS[k], f"line {n}: fields of {k}: {sorted(v) if isinstance(v, dict) else v!r}")
                elif k in ("natVal", "strVal"):
                    _expect(isinstance(v, str) and (k == "strVal" or v.isdigit()), f"line {n}: malformed {k}")
                else:
                    _nat(v, f"line {n}")
                exprs[idx] = (k, v)
            else:
                _expect(len(r) == 1 and next(iter(r)) in DECL_KINDS, f"line {n}: unknown record {sorted(r)}")
                (k, v), = r.items()
                _expect(isinstance(v, dict), f"line {n}: malformed {k} record")
                decls.append((n, k, v))
    _expect(meta is not None, "empty export")

    # names: resolve prefixes (acyclic: a prefix must exist; depth bounded by the table size)
    def resolve_name(i: int, seen=()) -> tuple:
        if i in names:
            return names[i]
        _expect(i in name_raw, f"undefined name index {i}")
        _expect(i not in seen, f"cyclic name {i}")
        pre, comp = name_raw[i]
        val = resolve_name(pre, seen + (i,)) + (comp,)
        names[i] = val
        return val

    for i in sorted(name_raw):
        resolve_name(i)
    for i, (k, v) in levels.items():
        for c in (v if isinstance(v, tuple) else (v,)):
            if k == "param":
                _expect(c in names and c != 0, f"level {i}: undefined name {c}")
            else:
                _expect(c == 0 or c in levels, f"level {i}: undefined level {c}")

    def lvl(i):
        _expect(i == 0 or i in levels, f"undefined level index {i}")

    def ex(i):
        _expect(isinstance(i, int) and i in exprs, f"undefined expression index {i!r}")

    def nm(i):
        _expect(isinstance(i, int) and i in names and i != 0, f"undefined name index {i!r}")

    for i, (k, v) in exprs.items():
        if k == "sort":
            lvl(v)
        elif k == "const":
            nm(v["name"])
            _expect(isinstance(v["us"], list), f"expression {i}: malformed universe list")
            for u in v["us"]:
                lvl(u)
        elif k == "app":
            ex(v["fn"]); ex(v["arg"])
        elif k in ("lam", "forallE"):
            nm(v["name"]) if v["name"] != 0 else None
            ex(v["type"]); ex(v["body"])
            _expect(v["binderInfo"] in BINDER_INFO, f"expression {i}: binder info {v['binderInfo']!r}")
        elif k == "letE":
            ex(v["type"]); ex(v["value"]); ex(v["body"])
            _expect(isinstance(v["nondep"], bool), f"expression {i}: nondep")
        elif k == "proj":
            nm(v["typeName"]); _nat(v["idx"], f"expression {i}"); ex(v["struct"])
        elif k == "mdata":
            ex(v["expr"])
    _check_acyclic(exprs)

    constants: dict = {}
    blocks: dict = {}

    def add(c: Constant) -> None:
        _expect(c.name not in constants, f"constant {'.'.join(map(str, c.name))} declared twice (ambiguous identity)")
        ex(c.type)
        for p in c.level_params:
            nm(p)
        if c.value is not None:
            ex(c.value)
        constants[c.name] = c

    def lps(v, where):
        _expect(isinstance(v.get("levelParams"), list), f"{where}: levelParams")
        return tuple(v["levelParams"])

    for b, (line, k, v) in enumerate(decls):
        where = f"line {line} ({k})"
        if k == "inductive":
            _expect(set(v) == {"types", "ctors", "recs"}, f"{where}: fields {sorted(v)}")
            members = []
            for grp, kind, fields in (("types", "induct", INDUCT_FIELDS), ("ctors", "ctor", CTOR_FIELDS),
                                      ("recs", "rec", REC_FIELDS)):
                _expect(isinstance(v[grp], list), f"{where}: {grp}")
                for x in v[grp]:
                    _expect(isinstance(x, dict) and set(x) == fields, f"{where}: {kind} fields {sorted(x) if isinstance(x, dict) else x!r}")
                    nm(x["name"])
                    hdr = {f: x[f] for f in sorted(fields - {"name", "levelParams", "type", "rules"})}
                    rules = ()
                    if kind == "rec":
                        rs = []
                        for rule in x["rules"]:
                            _expect(isinstance(rule, dict) and set(rule) == RULE_FIELDS, f"{where}: recursor rule")
                            nm(rule["ctor"]); ex(rule["rhs"])
                            rs.append((rule["ctor"], _nat(rule["nfields"], where), rule["rhs"]))
                        rules = tuple(rs)
                    c = Constant(names[x["name"]], kind, lps(x, where), x["type"], None, hdr, rules, b, line)
                    add(c)
                    members.append(c.name)
            _expect(bool(v["types"]), f"{where}: no types")
            blocks[b] = members
        else:
            _expect(set(v) == DECL_FIELDS[k], f"{where}: fields {sorted(v)}")
            nm(v["name"])
            hdr = {f: v[f] for f in sorted(DECL_FIELDS[k] - {"name", "levelParams", "type", "value"})}
            add(Constant(names[v["name"]], {"def": "def", "thm": "thm", "opaque": "opaque", "axiom": "axiom",
                                           "quot": "quot"}[k], lps(v, where), v["type"], v.get("value"), hdr, (), None, line))
    return Export(meta, names, levels, exprs, constants, blocks, len(decls), h.hexdigest(), n)


def _check_acyclic(exprs: dict) -> None:
    state: dict = {}
    for root in exprs:
        if root in state:
            continue
        stack = [(root, False)]
        while stack:
            i, done = stack.pop()
            if done:
                state[i] = 2
                continue
            if state.get(i) == 2:
                continue
            if state.get(i) == 1:
                raise ExportError(f"cyclic expression {i}")
            state[i] = 1
            stack.append((i, True))
            for c in _children(exprs[i]):
                if state.get(c) == 1:
                    raise ExportError(f"cyclic expression {c}")
                if state.get(c) != 2:
                    stack.append((c, False))


def _children(node) -> tuple:
    k, v = node
    if k == "app":
        return (v["fn"], v["arg"])
    if k in ("lam", "forallE"):
        return (v["type"], v["body"])
    if k == "letE":
        return (v["type"], v["value"], v["body"])
    if k == "proj":
        return (v["struct"],)
    if k == "mdata":
        return (v["expr"],)
    return ()


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


class Digester:
    """Index-free structural digests of one export under one profile."""

    def __init__(self, export: Export, profile: str):
        if profile not in PROFILES:
            raise ValueError(f"unknown profile {profile!r}")
        self.x, self.profile = export, profile
        self._lvl: dict = {}
        self._expr: dict = {}

    def name(self, i: int):
        return list(self.x.names[i])

    def level(self, i: int, lp: tuple) -> str:
        key = (i, lp if self.profile == "kernel" else ())
        if key in self._lvl:
            return self._lvl[key]
        if i == 0:
            d = _h(["zero"])
        else:
            k, v = self.x.levels[i]
            if k == "succ":
                d = _h(["succ", self.level(v, lp)])
            elif k in ("max", "imax"):
                d = _h([k, self.level(v[0], lp), self.level(v[1], lp)])
            else:
                nm = self.x.names[v]
                if self.profile == "kernel":
                    pos = [j for j, p in enumerate(lp) if self.x.names[p] == nm]
                    d = _h(["param", pos[0]] if pos else ["param-free", list(nm)])
                else:
                    d = _h(["param", list(nm)])
        self._lvl[key] = d
        return d

    def expr(self, root: int, lp: tuple) -> str:
        """Digest of an expression (iterative: deep terms do not exhaust Python's stack)."""
        lpk = lp if self.profile == "kernel" else ()
        memo = self._expr.setdefault(lpk, {})
        if root in memo:
            return memo[root]
        stack = [root]
        while stack:
            i = stack[-1]
            if i in memo:
                stack.pop()
                continue
            pending = [c for c in _children(self.x.exprs[i]) if c not in memo]
            if pending:
                stack.extend(pending)
                continue
            stack.pop()
            memo[i] = self._node(i, lp, memo)
        return memo[root]

    def _node(self, i: int, lp: tuple, memo: dict) -> str:
        k, v = self.x.exprs[i]
        strict = self.profile == "strict"
        if k == "bvar":
            return _h(["bvar", v])
        if k == "sort":
            return _h(["sort", self.level(v, lp)])
        if k == "const":
            return _h(["const", self.name(v["name"]), [self.level(u, lp) for u in v["us"]]])
        if k == "app":
            return _h(["app", memo[v["fn"]], memo[v["arg"]]])
        if k in ("lam", "forallE"):
            extra = [self.name(v["name"]) if v["name"] else [], v["binderInfo"]] if strict else []
            return _h([k, memo[v["type"]], memo[v["body"]], *extra])
        if k == "letE":
            extra = [self.name(v["name"]) if v["name"] else [], v["nondep"]] if strict else []
            return _h(["letE", memo[v["type"]], memo[v["value"]], memo[v["body"]], *extra])
        if k in ("natVal", "strVal"):
            return _h([k, v])
        if k == "proj":
            return _h(["proj", self.name(v["typeName"]), v["idx"], memo[v["struct"]]])
        if k == "mdata":
            return _h(["mdata", v["data"], memo[v["expr"]]]) if strict else memo[v["expr"]]
        raise ExportError(f"unknown expression kind {k}")

    # ---- constants ------------------------------------------------------------------
    def _names_field(self, x):
        if isinstance(x, list):
            return [self.name(i) for i in x]
        return self.name(x)

    def header(self, c: Constant) -> str:
        h = {}
        for f, val in c.header.items():
            h[f] = self._names_field(val) if f in ("all", "ctors", "induct") else val
        lp = len(c.level_params) if self.profile == "kernel" else [self.name(p) for p in c.level_params]
        return _h([c.kind, list(c.name), lp, h])

    def statement(self, c: Constant) -> str:
        return self.expr(c.type, c.level_params)

    def body(self, c: Constant) -> str | None:
        if c.value is not None:
            return self.expr(c.value, c.level_params)
        if c.kind == "rec":
            return _h([[self.name(ct), nf, self.expr(rhs, c.level_params)] for ct, nf, rhs in c.rules])
        return None


def references(export: Export, c: Constant) -> set:
    """Constant names used by a constant's own type, value and recursor rules (not its block)."""
    roots = [c.type] + ([c.value] if c.value is not None else []) + [r[2] for r in c.rules]
    seen, out, stack = set(), set(), list(roots)
    while stack:
        i = stack.pop()
        if i in seen:
            continue
        seen.add(i)
        k, v = export.exprs[i]
        if k == "const":
            out.add(export.names[v["name"]])
        elif k == "proj":
            out.add(export.names[v["typeName"]])
        stack.extend(_children((k, v)))
    for ct, _, _ in c.rules:
        out.add(export.names[ct])
    return out


def closure(export: Export, name: tuple, _cache: dict | None = None) -> tuple[frozenset, frozenset]:
    """(constants reachable from `name`, including itself; referenced names absent from the export).

    Edges: every constant a member's type, value or recursor rules use, and every other member of
    the same inductive record (a block is checked as a unit)."""
    seen, missing, stack = set(), set(), [name]
    while stack:
        n = stack.pop()
        if n in seen or n in missing:
            continue
        c = export.constants.get(n)
        if c is None:
            missing.add(n)
            continue
        seen.add(n)
        stack.extend(references(export, c))
        if c.block is not None:
            stack.extend(export.blocks[c.block])
    return frozenset(seen), frozenset(missing)
