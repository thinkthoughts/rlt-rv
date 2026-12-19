"""An independent, RLT-side reader of lean4export NDJSON (formats 3.0.0 and 3.1.0).

This module never decides whether a proof is correct. It establishes, from the
export bytes alone and independently of any proof checker, the facts an RLT
backend must hold a checker's report against:

* which declarations the file contains (name, kind, file order, safety);
* which constants each declaration mentions (types, values, constructors,
  recursor rules), and from that the **dependency closure** of any target;
* which axioms a closure rests on, including ``sorryAx`` (an admitted proof);
* a structural **statement digest** of every declaration: a Merkle hash over the
  expression DAG with names and levels resolved to text, so two exports that
  intern terms differently but state the same thing get the same digest, and
  shared subterms cost one hash each.

Anything the reader does not recognise is an :class:`ExportError` (fail closed):
an unknown record shape, a dangling or duplicate index, a duplicate declaration.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from ..strictjson import loads as strict_loads_json

SUPPORTED_FORMAT_MAJOR = "3"
SORRY_AXIOM = "sorryAx"

_EXPR_CHILD_KEYS = {
    "app": ("fn", "arg"),
    "lam": ("type", "body"),
    "forallE": ("type", "body"),
    "letE": ("type", "value", "body"),
    "proj": ("struct",),
    "mdata": ("expr",),
}
_EXPR_KINDS = set(_EXPR_CHILD_KEYS) | {"bvar", "sort", "const", "natVal", "strVal"}
_DECL_KINDS_31 = {"axiom", "def", "thm", "opaque", "quot", "inductive"}


class ExportError(ValueError):
    """The export is malformed or outside what this reader recognises."""


@dataclass
class Declaration:
    name: str
    kind: str  # axiom | def | thm | opaque | quot | inductive | ctor | recursor
    order: int  # position of its record in the file (bundle members share it)
    level_params: tuple[str, ...]
    type_ie: int
    value_ie: int | None = None
    unsafe: bool = False
    partial: bool = False
    bundle: tuple[str, ...] = ()  # inductive bundle members (types, ctors, recursors)
    extra_ies: tuple[int, ...] = ()  # recursor rule right-hand sides
    attrs: tuple = ()  # structural fields (hints, safety, numParams, k, rule shapes, ...) as sorted pairs
    deps: frozenset[str] = frozenset()
    statement_sha256: str = ""  # level parameters + type
    record_sha256: str = ""  # everything a kernel reads from the record: kind, type, value, rules, attrs


@dataclass
class Export:
    path: str
    sha256: str
    size_bytes: int
    meta: dict
    declarations: dict[str, Declaration] = field(default_factory=dict)
    records: list[tuple[str, str]] = field(default_factory=list)  # (record name, record kind) in file order

    def record_of(self, name: str) -> str:
        """The record a declaration is reported under: an inductive bundle reports under its first type."""
        d = self.declarations[name]
        return d.bundle[0] if d.bundle else d.name

    @property
    def format_version(self) -> str | None:
        return (self.meta.get("format") or {}).get("version")

    @property
    def lean_version(self) -> str | None:
        return (self.meta.get("lean") or {}).get("version")

    @property
    def lean_githash(self) -> str | None:
        return (self.meta.get("lean") or {}).get("githash")

    def closure(self, roots) -> tuple[set[str], set[str]]:
        """(declared names reachable from roots, referenced names that are not declared)."""
        seen: set[str] = set()
        missing: set[str] = set()
        stack = list(roots)
        while stack:
            n = stack.pop()
            if n in seen or n in missing:
                continue
            d = self.declarations.get(n)
            if d is None:
                missing.add(n)
                continue
            seen.add(n)
            stack.extend(d.deps)
            stack.extend(d.bundle)
        return seen, missing

    def axioms_in(self, names) -> set[str]:
        return {n for n in names if self.declarations[n].kind == "axiom"}

    def statement_closure_sha256(self, name: str) -> tuple[str, set[str]]:
        """Digest of what a statement *means*: the declaration's statement digest together with the
        record digest of every declaration its type mentions, transitively (through their types and
        values). Two exports agree on it exactly when the statement and every definition it rests on
        are structurally identical. Returns (digest, undeclared names); undeclared names make the
        meaning unestablished and are folded into the digest."""
        d = self.declarations[name]
        roots = set(self._type_consts[name]) - {name}
        names, missing = self.closure(roots)
        h = hashlib.sha256(b"rlt-oxi/statement-closure/1\0" + d.statement_sha256.encode())
        for n in sorted(names - {name}):
            h.update(f"\0{n}\0{self.declarations[n].record_sha256}".encode())
        for n in sorted(missing):
            h.update(f"\0{n}\0MISSING".encode())
        return h.hexdigest(), missing

    _type_consts: dict = field(default_factory=dict, repr=False)


def _sha256_file(p: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    size = 0
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size


def _int(v, what):
    if not isinstance(v, int) or isinstance(v, bool) or v < 0:
        raise ExportError(f"{what}: expected a non-negative integer index, got {v!r}")
    return v


def read(path: str | Path) -> Export:
    p = Path(path)
    sha, size = _sha256_file(p)
    names: dict[int, tuple] = {0: ("anon",)}
    levels: dict[int, tuple] = {0: ("zero",)}
    exprs: dict[int, tuple[str, dict]] = {}
    raw_decls: list[tuple[int, str, dict]] = []
    meta = None
    with open(p, "rb") as f:
        for lineno, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rec = strict_loads_json(line)
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ExportError(f"line {lineno}: invalid JSON ({exc})") from None
            if not isinstance(rec, dict) or not rec:
                raise ExportError(f"line {lineno}: record is not a JSON object")
            if "in" in rec:
                idx = _int(rec["in"], f"line {lineno} name index")
                body = {k: v for k, v in rec.items() if k != "in"}
                if len(body) != 1 or idx in names:
                    raise ExportError(f"line {lineno}: malformed or duplicate name record {idx}")
                (k, v), = body.items()
                if k == "str" and isinstance(v, dict) and isinstance(v.get("str"), str):
                    names[idx] = ("str", _int(v.get("pre"), f"line {lineno}"), v["str"])
                elif k == "num" and isinstance(v, dict):
                    names[idx] = ("num", _int(v.get("pre"), f"line {lineno}"), _int(v.get("i"), f"line {lineno}"))
                else:
                    raise ExportError(f"line {lineno}: unknown name record {k!r}")
            elif "il" in rec:
                idx = _int(rec["il"], f"line {lineno} level index")
                body = {k: v for k, v in rec.items() if k != "il"}
                if len(body) != 1 or idx in levels:
                    raise ExportError(f"line {lineno}: malformed or duplicate level record {idx}")
                (k, v), = body.items()
                if k == "succ":
                    levels[idx] = ("succ", _int(v, f"line {lineno}"))
                elif k in ("max", "imax") and isinstance(v, list) and len(v) == 2:
                    levels[idx] = (k, _int(v[0], f"line {lineno}"), _int(v[1], f"line {lineno}"))
                elif k == "param":
                    levels[idx] = ("param", _int(v, f"line {lineno}"))
                else:
                    raise ExportError(f"line {lineno}: unknown level record {k!r}")
            elif "ie" in rec:
                idx = _int(rec["ie"], f"line {lineno} expr index")
                body = {k: v for k, v in rec.items() if k != "ie"}
                if len(body) != 1 or idx in exprs:
                    raise ExportError(f"line {lineno}: malformed or duplicate expression record {idx}")
                (k, v), = body.items()
                if k not in _EXPR_KINDS:
                    raise ExportError(f"line {lineno}: unknown expression kind {k!r}")
                exprs[idx] = (k, v)
            elif "meta" in rec:
                if meta is not None or len(rec) != 1 or not isinstance(rec["meta"], dict):
                    raise ExportError(f"line {lineno}: malformed or repeated meta record")
                meta = rec["meta"]
            else:
                if len(rec) != 1:
                    raise ExportError(f"line {lineno}: unrecognised record with keys {sorted(rec)}")
                (k, v), = rec.items()
                if k not in _DECL_KINDS_31:
                    raise ExportError(f"line {lineno}: unknown declaration kind {k!r}")
                for item in (v if isinstance(v, list) else [v]):  # 3.0.0 wraps declarations in a list
                    if not isinstance(item, dict):
                        raise ExportError(f"line {lineno}: malformed {k} record")
                    raw_decls.append((lineno, k, item))
    if meta is None:
        raise ExportError("no meta record (not a lean4export file)")
    fmt = (meta.get("format") or {}).get("version")
    if not isinstance(fmt, str) or fmt.split(".")[0] != SUPPORTED_FORMAT_MAJOR:
        raise ExportError(f"unsupported export format version {fmt!r} (major {SUPPORTED_FORMAT_MAJOR} required)")
    return _build(p, sha, size, meta, names, levels, exprs, raw_decls)


def _build(p, sha, size, meta, names, levels, exprs, raw_decls) -> Export:
    name_txt: dict[int, str] = {}

    def nm(i: int) -> str:
        if i in name_txt:
            return name_txt[i]
        chain, j = [], i
        while j != 0:
            r = names.get(j)
            if r is None:
                raise ExportError(f"dangling name index {j}")
            chain.append(r)
            j = r[1]
            if len(chain) > 100000:
                raise ExportError("cyclic name records")
        # A string component holding a dot (or empty) is written «…», as Lean does, so the flat
        # one-component name «A.rec» and the hierarchical A.rec never render alike.
        parts = [str(r[2]) if r[0] == "num" or (r[2] and "." not in r[2]) else f"«{r[2]}»"
                 for r in reversed(chain)]
        s = ".".join(parts) if parts else "[anonymous]"
        name_txt[i] = s
        return s

    lvl_txt: dict[int, str] = {}

    def lv(i: int) -> str:
        if i in lvl_txt:
            return lvl_txt[i]
        stack = [i]
        while stack:
            j = stack[-1]
            if j in lvl_txt:
                stack.pop()
                continue
            r = levels.get(j)
            if r is None:
                raise ExportError(f"dangling level index {j}")
            kids = [c for c in r[1:] if r[0] != "param"] if r[0] != "zero" else []
            todo = [c for c in kids if c not in lvl_txt]
            if todo:
                if len(stack) > 100000:
                    raise ExportError("cyclic level records")
                stack.extend(todo)
                continue
            stack.pop()
            if r[0] == "zero":
                lvl_txt[j] = "0"
            elif r[0] == "succ":
                lvl_txt[j] = f"(succ {lvl_txt[r[1]]})"
            elif r[0] == "param":
                lvl_txt[j] = f"(param {json.dumps(nm(r[1]))})"
            else:
                lvl_txt[j] = f"({r[0]} {lvl_txt[r[1]]} {lvl_txt[r[2]]})"
        return lvl_txt[i]

    # Merkle hashes and constant sets over the expression DAG, computed iteratively.
    ehash: dict[int, bytes] = {}
    econst: dict[int, frozenset] = {}

    def children(i: int) -> list[int]:
        k, v = exprs[i]
        keys = _EXPR_CHILD_KEYS.get(k, ())
        if keys and not isinstance(v, dict):
            raise ExportError(f"expression {i}: malformed {k}")
        return [_int(v.get(key), f"expression {i}.{key}") for key in keys]

    def node(i: int) -> tuple[bytes, frozenset]:
        if i in ehash:
            return ehash[i], econst[i]
        stack = [i]
        while stack:
            j = stack[-1]
            if j in ehash:
                stack.pop()
                continue
            if j not in exprs:
                raise ExportError(f"dangling expression index {j}")
            kids = children(j)
            todo = [c for c in kids if c not in ehash]
            if todo:
                if len(stack) > 10_000_000:
                    raise ExportError("expression graph too deep or cyclic")
                for c in todo:
                    if c not in exprs:
                        raise ExportError(f"expression {j} refers to missing expression {c}")
                stack.extend(todo)
                continue
            stack.pop()
            k, v = exprs[j]
            consts: set = set()
            for c in kids:
                consts |= econst[c]
            if k == "bvar":
                payload = ["bvar", _int(v, f"expression {j}")]
            elif k == "sort":
                payload = ["sort", lv(_int(v, f"expression {j}"))]
            elif k == "const":
                if not isinstance(v, dict) or not isinstance(v.get("us"), list):
                    raise ExportError(f"expression {j}: malformed const")
                cname = nm(_int(v.get("name"), f"expression {j}"))
                consts.add(cname)
                payload = ["const", cname, [lv(_int(u, f"expression {j}")) for u in v["us"]]]
            elif k == "natVal":
                if not isinstance(v, str) or not v.isdigit():
                    raise ExportError(f"expression {j}: malformed natVal")
                payload = ["natVal", v]
            elif k == "strVal":
                if not isinstance(v, str):
                    raise ExportError(f"expression {j}: malformed strVal")
                payload = ["strVal", v]
            elif k in ("lam", "forallE"):
                payload = [k, nm(_int(v.get("name"), f"expression {j}")), str(v.get("binderInfo"))]
            elif k == "letE":
                payload = [k, nm(_int(v.get("name"), f"expression {j}")), bool(v.get("nondep"))]
            elif k == "proj":
                tn = nm(_int(v.get("typeName"), f"expression {j}"))
                consts.add(tn)
                payload = [k, tn, _int(v.get("idx"), f"expression {j}")]
            elif k == "mdata":
                payload = [k]  # metadata carries no logical content
            else:
                payload = [k]
            h = hashlib.sha256(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode())
            for c in kids:
                h.update(ehash[c])
            ehash[j] = h.digest()
            econst[j] = frozenset(consts)
        return ehash[i], econst[i]

    def statement(name: str, lps, ty: int) -> str:
        h = hashlib.sha256(json.dumps(["stmt", name, list(lps)]).encode())
        h.update(node(ty)[0])
        return h.hexdigest()

    exp = Export(path=str(p), sha256=sha, size_bytes=size, meta=meta)
    decls = exp.declarations

    def add(d: Declaration):
        if d.name in decls:
            raise ExportError(f"duplicate declaration {d.name!r}")
        deps: set = set()
        for ie in (d.type_ie, d.value_ie, *d.extra_ies):
            if ie is not None:
                deps |= node(ie)[1]
        deps.discard(d.name)
        d.deps = frozenset(deps)
        d.statement_sha256 = statement(d.name, d.level_params, d.type_ie)
        exp._type_consts[d.name] = node(d.type_ie)[1]
        h = hashlib.sha256(json.dumps(["record", d.kind, d.name, list(d.level_params), d.unsafe, d.partial,
                                       list(d.bundle), [list(a) for a in d.attrs]],
                                      separators=(",", ":"), ensure_ascii=False).encode())
        for ie in (d.type_ie, d.value_ie, *d.extra_ies):
            h.update(b"\0" if ie is None else node(ie)[0])
        d.record_sha256 = h.hexdigest()
        decls[d.name] = d

    def attrs(item, skip, where):
        out = []
        for k in sorted(item):
            if k in skip:
                continue
            v = item[k]
            if k in ("all", "ctors", "induct"):  # name indices -> names
                v = [nm(_int(x, where)) for x in v] if isinstance(v, list) else nm(_int(v, where))
            elif k == "rules":  # rule shapes; right-hand sides are hashed as expressions
                v = [[nm(_int(r.get("ctor"), where)), r.get("nfields")] for r in v]
            out.append((k, json.dumps(v, sort_keys=True)))
        return tuple(out)

    def lps(item, where):
        v = item.get("levelParams")
        if not isinstance(v, list):
            raise ExportError(f"{where}: levelParams missing")
        return tuple(nm(_int(x, where)) for x in v)

    for order, (lineno, k, item) in enumerate(raw_decls):
        where = f"line {lineno} {k}"
        if k == "inductive":
            types = item.get("types", item.get("inductiveVals"))
            ctors = item.get("ctors", item.get("constructorVals"))
            recs = item.get("recs", item.get("recursorVals"))
            if not all(isinstance(x, list) for x in (types, ctors, recs)) or not types:
                raise ExportError(f"{where}: malformed inductive bundle")
            members = tuple(nm(_int(x.get("name"), where)) for x in (*types, *ctors, *recs))
            exp.records.append((members[0], "inductive"))
            base = {"name", "type", "levelParams", "isUnsafe"}
            for t in types:
                add(Declaration(nm(_int(t.get("name"), where)), "inductive", order, lps(t, where),
                                _int(t.get("type"), where), unsafe=bool(t.get("isUnsafe")), bundle=members,
                                attrs=attrs(t, base, where)))
            for c in ctors:
                add(Declaration(nm(_int(c.get("name"), where)), "ctor", order, lps(c, where),
                                _int(c.get("type"), where), unsafe=bool(c.get("isUnsafe")), bundle=members,
                                attrs=attrs(c, base, where)))
            for r in recs:
                rules = r.get("rules")
                if not isinstance(rules, list):
                    raise ExportError(f"{where}: recursor without rules")
                rhs = tuple(_int(x.get("rhs"), where) for x in rules)
                add(Declaration(nm(_int(r.get("name"), where)), "recursor", order, lps(r, where),
                                _int(r.get("type"), where), unsafe=bool(r.get("isUnsafe")), bundle=members,
                                extra_ies=rhs, attrs=attrs(r, base, where)))
        else:
            name = nm(_int(item.get("name"), where))
            val = _int(item["value"], where) if k in ("def", "thm", "opaque") else None
            if k in ("def", "thm", "opaque") and "value" not in item:
                raise ExportError(f"{where}: {k} without value")
            safety = item.get("safety", "safe")
            exp.records.append((name, k))
            add(Declaration(name, k, order, lps(item, where), _int(item.get("type"), where), val,
                            unsafe=bool(item.get("isUnsafe")) or safety == "unsafe", partial=safety == "partial",
                            attrs=attrs(item, {"name", "type", "value", "levelParams", "isUnsafe", "safety"}, where)))
    return exp
