"""Versioned, domain-neutral semantic comparison of JSON documents under registered policies (RLT-SDK-004C).

A policy is data (`rlt-sdk/comparison-policy/1`): typed rules over paths, a finite set of comparators, no code.
It is identified by id, semantic version and the SHA-256 of its bytes, which must be its canonical serialization.
Policies come from registries the comparing party controls: the SDK's built-in registry (digests pinned below)
and, optionally, an operator directory. A subject or a package never supplies the policy that judges it.

Comparison keeps four observations apart: input integrity, raw byte identity, canonical identity and semantic
equivalence under the policy. Neither identity decides a verdict; both sides are validated before any value is
compared. Verdicts, first match: NOT_COMPARABLE (integrity), INVALID (types, forbidden paths, duplicates in a set
whose contract forbids them), INCOMPLETE (required paths, unknown fields), DIFFERENT, EQUIVALENT.

    from rlt_sdk.workspace import semantic
    p = semantic.load_policy(policy_bytes)
    rec = semantic.compare(p, semantic.raw(left_bytes), semantic.raw(right_bytes))
    rec["verdict"]
"""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from ._io import ID, WorkspaceError, canonical, parse, sha256

POLICY_FORMAT = "rlt-sdk/comparison-policy/1"
RECORD_FORMAT = "rlt-sdk/comparison/1"
STABLE_DOCUMENT = "rlt-sdk/stable-reading/1"
CANONICALIZATIONS = {("rlt-sdk/json-canonical", "1")}
VERDICTS = ("NOT_COMPARABLE", "INVALID", "INCOMPLETE", "DIFFERENT", "EQUIVALENT")
SCALARS = ("null", "bool", "int", "string", "digest")
KINDS = SCALARS + ("enum", "list", "object", "json", "union")
_SEMVER = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
_HEX = re.compile(r"[0-9a-f]{64}")
_FILE = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]{0,63})@((?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))\.json")
BUILTIN_DIR = Path(__file__).resolve().parent / "policies"
BUILTIN = {  # registered in docs/RLT-SDK-004C-SUPPLEMENT.md §3.4; a changed file is refused
    "rlt-sdk.stable.op-001@1.0.0": "c8b58736498134dff59ec246be1390ca9f3d6abe1bb8b18f876f4a1d7b3dd269",
    "rlt-sdk.stable.op-002@1.0.0": "520b11ba413ba39d2d3c26bcae59ce821b1dd86224e05e1c9808896c68ae1b36",
    "rlt-sdk.stable.op-003-verify@1.0.0": "7a485595642909098030e8bcbf4c9080913f2efcf8bf3beadb359399c83f900f",
    "rlt-sdk.stable.op-003-compare@1.0.0": "867a2650a13711dd684872f6a78b364a1c803f8c5052d6d7abdeda467cbd4264",
    "rlt-sdk.stable.op-003-correspond@1.0.0": "c91d1eb0bbc5cd7f0056a2fcf9eb1d974258ff1fc5207bdeddcb46420c1fb143",
    "rlt-sdk.stable.op-004@1.0.0": "aa179df58ec8dbf5184b7c2f545452b1e086f4abfc3268c311b573ee477fe7df",
    "rlt-sdk.stable.op-005@1.0.0": "f24a1f2a3b606a335302b55bb1c2adabe162770674cdbd24b6bd6a68d0669a63",
}
DERIVED = ("derived projection {native, stable fields} of a recorded native document; it was never stored as bytes, "
           "so no raw digest exists")
VALUE_LIMIT = 4096


def _bad(code: str, msg: str):
    raise WorkspaceError(code, msg)


def pointer(path: tuple) -> str:
    """RFC 6901 JSON Pointer of a concrete path (keys and list indices)."""
    return "".join("/" + (str(p) if isinstance(p, int) else p.replace("~", "~0").replace("/", "~1")) for p in path)


def kind_of(v) -> str:
    if v is None:
        return "null"
    if type(v) is bool:
        return "bool"
    if type(v) is int:
        return "int"
    if type(v) is str:
        return "string"
    if type(v) is list:
        return "list"
    if type(v) is dict:
        return "object"
    return "unknown"


def _value(v) -> dict:
    data = canonical(v)
    if len(data) > VALUE_LIMIT:
        return {"kind": kind_of(v), "sha256": sha256(data), "bytes": len(data)}
    return {"kind": kind_of(v), "value": v}


# ============================================================================ policies

class Policy:
    """A validated policy: its document, identity and compiled rules."""

    def __init__(self, doc: dict, data: bytes):
        self.doc, self.data, self.sha256 = doc, data, sha256(data)
        self.id, self.version = doc["id"], doc["version"]
        self.rules = doc["rules"]
        self.children: dict = {}  # parent path (tuple of segment keys) -> [(index, rule)]
        for i, r in enumerate(self.rules):
            self.children.setdefault(tuple(_segkey(s) for s in r["path"][:-1]), []).append((i, r))

    @property
    def identity(self) -> dict:
        return {"id": self.id, "version": self.version, "sha256": self.sha256}

    @property
    def canonicalization(self) -> dict:
        return dict(self.doc["canonicalization"])

    def match(self, parent: tuple, key: str):
        """(index, rule) governing `key` under the rule path `parent`, or (None, None): exact, longest prefix, any."""
        cands = self.children.get(parent, [])
        for i, r in cands:
            if isinstance(r["path"][-1], str) and r["path"][-1] == key:
                return i, r
        best = None
        for i, r in cands:
            s = r["path"][-1]
            if isinstance(s, dict) and "prefix" in s and key.startswith(s["prefix"]) and (best is None or len(s["prefix"]) > len(best[1]["path"][-1]["prefix"])):
                best = (i, r)
        if best:
            return best
        for i, r in cands:
            if isinstance(r["path"][-1], dict) and "any" in r["path"][-1]:
                return i, r
        return None, None

    def has_children(self, path: tuple) -> bool:
        return bool(self.children.get(path))


def _segkey(s):
    if isinstance(s, str):
        return ("key", s)
    if "prefix" in s:
        return ("prefix", s["prefix"])
    return ("any",)


def _check_type(t, at: str, inner: bool = False) -> None:
    if type(t) is not dict or t.get("kind") not in KINDS:
        _bad("POLICY_MALFORMED", f"{at}: type needs a kind among {', '.join(KINDS)}")
    k = t["kind"]
    allowed = {"kind"} | {"enum": {"values"}, "list": {"items"}, "union": {"of"}}.get(k, set())
    if set(t) != allowed:
        _bad("POLICY_MALFORMED", f"{at}: a {k} type has exactly the keys {sorted(allowed)}")
    if k == "enum":
        v = t["values"]
        if type(v) is not list or not v or any(type(x) is not str for x in v) or len(set(v)) != len(v):
            _bad("POLICY_MALFORMED", f"{at}: enum values are distinct strings, at least one")
    elif k == "list":
        _check_type(t["items"], f"{at}.items", inner)
    elif k == "union":
        of = t["of"]
        if inner or type(of) is not list or len(of) < 2:
            _bad("POLICY_MALFORMED", f"{at}: a union has at least two members and is not nested in another union")
        for j, m in enumerate(of):
            _check_type(m, f"{at}.of[{j}]", True)
        kinds = [m["kind"] for m in of]
        if len(set(kinds)) != len(kinds) or kinds.count("list") > 1:
            _bad("POLICY_MALFORMED", f"{at}: union members have distinct kinds")


def _kinds(t) -> set:
    return {m["kind"] for m in t["of"]} if t["kind"] == "union" else {t["kind"]}


def _check_rule(r, i: int) -> None:
    at = f"rules[{i}]"
    if type(r) is not dict or "path" not in r:
        _bad("POLICY_MALFORMED", f"{at}: a rule is an object with a path")
    p = r["path"]
    if type(p) is not list or not p:
        _bad("POLICY_MALFORMED", f"{at}.path: a non-empty array of segments")
    for s in p:
        ok = type(s) is str or (type(s) is dict and (set(s) == {"prefix"} and type(s["prefix"]) is str and s["prefix"]
                                                     or set(s) == {"any"} and s["any"] is True))
        if not ok:
            _bad("POLICY_MALFORMED", f"{at}.path: a segment is a key, {{\"prefix\": text}} or {{\"any\": true}}")
    wild = type(p[-1]) is dict
    c = r.get("comparator")
    if c == "ignore":
        if set(r) != {"path", "comparator", "reason"} or type(r["reason"]) is not str or not r["reason"].strip():
            _bad("POLICY_MALFORMED", f"{at}: an ignore rule has exactly a path, the comparator and a non-empty reason")
        return
    pres = r.get("presence")
    if pres == "forbidden":
        if set(r) != {"path", "presence"}:
            _bad("POLICY_MALFORMED", f"{at}: a forbidden rule has exactly a path and its presence")
        return
    if pres not in ("required", "optional"):
        _bad("POLICY_MALFORMED", f"{at}.presence: required, optional or forbidden")
    if wild and pres == "required":
        _bad("POLICY_MALFORMED", f"{at}: a wildcard rule cannot be required")
    if c not in ("exact", "ordered", "set"):
        _bad("POLICY_MALFORMED", f"{at}.comparator: exact, ordered, set or ignore")
    keys = {"path", "presence", "type", "comparator"} | ({"duplicates"} if c == "set" else set())
    if set(r) != keys:
        _bad("POLICY_MALFORMED", f"{at}: a {c} rule has exactly the keys {sorted(keys)}")
    _check_type(r["type"], f"{at}.type")
    if c in ("ordered", "set") and "list" not in _kinds(r["type"]):
        _bad("POLICY_MALFORMED", f"{at}: the {c} comparator needs a list type")
    if c == "set" and r["duplicates"] not in ("invalid", "different"):
        _bad("POLICY_MALFORMED", f"{at}.duplicates: invalid or different")


def load_policy(data: bytes, what: str = "policy") -> Policy:
    """Parse and validate policy bytes. The bytes must be the canonical serialization of the document."""
    if type(data) is not bytes:
        _bad("POLICY_MALFORMED", f"{what}: bytes expected")
    try:
        doc = parse(data, what)
    except WorkspaceError as exc:
        _bad("POLICY_MALFORMED", str(exc))
    if type(doc) is not dict:
        _bad("POLICY_MALFORMED", f"{what}: an object expected")
    need = {"format", "id", "version", "applies_to", "canonicalization", "unknown_fields", "rules"}
    if not need <= set(doc) or set(doc) - need - {"description"}:
        _bad("POLICY_MALFORMED", f"{what}: keys {sorted(need)} and optionally description, no others")
    if doc["format"] != POLICY_FORMAT:
        _bad("POLICY_MALFORMED", f"{what}: format {POLICY_FORMAT} expected")
    c = doc["canonicalization"]
    if type(c) is not dict or set(c) != {"id", "version"} or not all(type(x) is str for x in c.values()):
        _bad("POLICY_MALFORMED", f"{what}: canonicalization is {{id, version}}")
    if (c["id"], c["version"]) not in CANONICALIZATIONS:
        _bad("POLICY_CANONICALIZATION_UNKNOWN", f"{what}: canonicalization {c['id']} {c['version']} is not registered")
    if type(doc["id"]) is not str or not ID.fullmatch(doc["id"]):
        _bad("POLICY_MALFORMED", f"{what}: id")
    if type(doc["version"]) is not str or not _SEMVER.fullmatch(doc["version"]):
        _bad("POLICY_MALFORMED", f"{what}: version MAJOR.MINOR.PATCH")
    a = doc["applies_to"]
    if type(a) is not dict or "document" not in a or set(a) - {"document", "kind"} or not all(type(x) is str for x in a.values()):
        _bad("POLICY_MALFORMED", f"{what}: applies_to is {{document[, kind]}}")
    if doc["unknown_fields"] != "fail":
        _bad("POLICY_MALFORMED", f"{what}: unknown_fields is \"fail\" (only explicit ignore rules exempt a path)")
    if "description" in doc and type(doc["description"]) is not str:
        _bad("POLICY_MALFORMED", f"{what}: description is text")
    rules = doc["rules"]
    if type(rules) is not list or not rules:
        _bad("POLICY_MALFORMED", f"{what}: at least one rule")
    for i, r in enumerate(rules):
        _check_rule(r, i)
    seen: dict = {}
    for i, r in enumerate(rules):
        key = tuple(_segkey(s) for s in r["path"])
        if key in seen:
            _bad("POLICY_MALFORMED", f"{what}: rules[{seen[key]}] and rules[{i}] have the same path")
        seen[key] = i
    for i, r in enumerate(rules):
        if len(r["path"]) > 1:
            parent = seen.get(tuple(_segkey(s) for s in r["path"][:-1]))
            if parent is None:
                _bad("POLICY_MALFORMED", f"{what}: rules[{i}] has no parent rule")
            pr = rules[parent]
            if pr.get("comparator") != "exact" or "object" not in _kinds(pr["type"]):
                _bad("POLICY_MALFORMED", f"{what}: rules[{i}]'s parent is not an exact object rule")
    if canonical(doc) != data:
        _bad("POLICY_MALFORMED", f"{what}: the bytes are not the canonical serialization of the policy")
    return Policy(doc, data)


class Registry:
    """The built-in registry, plus an operator directory when given. Lookups compare actual bytes."""

    def __init__(self, operator=None, *, builtin_dir: Path | None = None):
        self.operator = None if operator is None else Path(operator).resolve()
        self.entries: dict[str, tuple[bytes, str]] = {}  # "id@version" -> (bytes, "builtin"|"operator")
        bdir = builtin_dir or BUILTIN_DIR
        for name, want in BUILTIN.items():
            p = bdir / f"{name}.json"
            try:
                data = p.read_bytes() if p.is_file() and not p.is_symlink() else None
            except OSError:
                data = None
            if data is None or sha256(data) != want:
                _bad("POLICY_DIGEST_MISMATCH", f"built-in policy {name} is missing or differs from its pinned digest")
            self.entries[name] = (data, "builtin")
        if self.operator is not None:
            self._load_operator(self.operator)

    def _load_operator(self, d: Path) -> None:
        if not d.is_dir() or Path(os.fspath(d)).is_symlink():
            _bad("POLICY_REGISTRY_MALFORMED", f"{d}: not a directory")
        for e in sorted(os.scandir(d), key=lambda e: e.name):
            st = os.lstat(e.path)
            m = _FILE.fullmatch(e.name)
            if not stat.S_ISREG(st.st_mode) or not m:
                _bad("POLICY_REGISTRY_MALFORMED", f"{e.name}: a policy registry holds only regular files named ID@VERSION.json")
            data = Path(e.path).read_bytes()
            p = load_policy(data, e.name)
            if (p.id, p.version) != (m[1], m[2]):
                _bad("POLICY_MALFORMED", f"{e.name}: holds {p.id}@{p.version}")
            key = f"{p.id}@{p.version}"
            if key in self.entries and self.entries[key][0] != data:
                _bad("POLICY_CONFLICT", f"{key}: the operator registry's bytes differ from the built-in policy's")
            self.entries.setdefault(key, (data, "operator"))

    def check_independent(self, *roots) -> None:
        """The operator registry lies outside every directory being judged (workspace, package, replay output)."""
        if self.operator is None:
            return
        for r in roots:
            if r is None:
                continue
            r = Path(r).resolve()
            if self.operator == r or self.operator.is_relative_to(r) or r.is_relative_to(self.operator):
                _bad("POLICY_NOT_INDEPENDENT", f"the policy registry {self.operator} is inside, or contains, {r}, which it would judge")

    def resolve(self, ref: dict) -> tuple[Policy, str]:
        """The policy a reference names, with its registry; the reference's digest must be the stored bytes'."""
        key = f"{ref['id']}@{ref['version']}"
        if key not in self.entries:
            _bad("POLICY_UNREGISTERED", f"policy {key} is in no registry this operation uses")
        data, where = self.entries[key]
        if sha256(data) != ref["sha256"]:
            _bad("POLICY_DIGEST_MISMATCH", f"policy {key}: the registry holds bytes with SHA-256 {sha256(data)}, the reference names {ref['sha256']}")
        return load_policy(data, key), where


def parse_ref(text: str) -> dict:
    """ID@VERSION=SHA256, as given on a command line."""
    m = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]{0,63})@(\S+)=([0-9a-f]{64})", text or "")
    if not m or not _SEMVER.fullmatch(m[2]):
        _bad("INVALID_ARGUMENT", f"--policy expects ID@VERSION=SHA256, got {text!r}")
    return {"id": m[1], "version": m[2], "sha256": m[3]}


# ============================================================================ inputs

def raw(data: bytes, recorded_sha256: str | None = None, label: str = "input", source: dict | None = None) -> dict:
    """An input given as exact stored bytes, optionally with the digest recorded for them."""
    return {"label": label, "bytes": data, "recorded_sha256": recorded_sha256, "source": source or {}}


def derived(doc, label: str, source: dict | None = None, integrity: str = "MATCH", detail: str | None = None) -> dict:
    """An input that is a derived projection of recorded evidence (no raw bytes exist)."""
    return {"label": label, "doc": doc, "integrity": integrity, "detail": detail, "source": source or {}}


def _prepare(x: dict):
    """(INPUT record, document): integrity first. Whether a side is admitted is its record's integrity (FAILED or not),
    never its document's value: an intact input may parse to null (SDK-004C correction 001)."""
    rec = {"label": x["label"], "integrity": "MATCH", "detail": None, "canonical_sha256": None, "source": x.get("source", {})}
    if "bytes" in x:
        data = x["bytes"]
        rec["raw"] = {"available": True, "sha256": sha256(data), "boundary": None}
        if x.get("recorded_sha256") is None:
            rec["integrity"] = "NOT_RECORDED"
        elif x["recorded_sha256"] != sha256(data):
            rec.update(integrity="FAILED", detail=f"bytes have SHA-256 {sha256(data)}, recorded {x['recorded_sha256']}")
            return rec, None
        try:
            doc = parse(data, x["label"])
        except WorkspaceError as exc:
            rec.update(integrity="FAILED", detail=str(exc))
            return rec, None
    else:
        rec["raw"] = {"available": False, "sha256": None, "boundary": DERIVED}
        rec["integrity"], rec["detail"] = x.get("integrity", "MATCH"), x.get("detail")
        if rec["integrity"] == "FAILED":
            return rec, None
        doc = x["doc"]
    rec["canonical_sha256"] = sha256(canonical(doc))
    return rec, doc


# ============================================================================ validation

def _type_ok(v, t) -> bool:
    k = t["kind"]
    if k == "union":
        return any(_type_ok(v, m) for m in t["of"])
    if k == "null":
        return v is None
    if k == "bool":
        return type(v) is bool
    if k == "int":
        return type(v) is int
    if k == "string":
        return type(v) is str
    if k == "digest":
        return type(v) is str and bool(_HEX.fullmatch(v))
    if k == "enum":
        return type(v) is str and v in t["values"]
    if k == "object":
        return type(v) is dict
    if k == "json":
        return True
    if k == "list":
        return type(v) is list
    return False


def _list_member(v, t):
    """The list type a list value is checked against, if any."""
    if t["kind"] == "list":
        return t
    if t["kind"] == "union":
        return next((m for m in t["of"] if m["kind"] == "list"), None)
    return None


def _validate_value(v, t, path: tuple, out: list, rule: int) -> bool:
    """Type check, recursing into list items; findings name the deepest offending path."""
    if not _type_ok(v, t):
        out.append({"pointer": pointer(path), "code": "TYPE_INVALID", "rule": rule})
        return False
    lt = _list_member(v, t) if type(v) is list else None
    ok = True
    if lt is not None:
        for j, x in enumerate(v):
            ok = _validate_value(x, lt["items"], path + (j,), out, rule) and ok
    return ok


def _validate(policy: Policy, doc, out: list, coverage: dict, *, partial: bool = False) -> None:
    """Validate a document against the policy; `partial` (an expectation) checks present paths only."""
    if type(doc) is not dict:
        out.append({"pointer": "", "code": "TYPE_INVALID", "rule": None})
        return
    _validate_object(policy, doc, (), (), out, coverage, partial, top=True)


def _validate_object(policy, obj: dict, path: tuple, rpath: tuple, out: list, coverage: dict, partial: bool, top: bool) -> None:
    for key in sorted(obj):
        i, r = policy.match(rpath, key)
        here = path + (key,)
        if r is None:
            out.append({"pointer": pointer(here), "code": "UNKNOWN_FIELD", "rule": None})
            continue
        if r.get("comparator") == "ignore":
            if partial:
                out.append({"pointer": pointer(here), "code": "IGNORED_PATH_REGISTERED", "rule": i})
            continue
        if r.get("presence") == "forbidden":
            out.append({"pointer": pointer(here), "code": "FORBIDDEN_PRESENT", "rule": i})
            continue
        v = obj[key]
        if not _validate_value(v, r["type"], here, out, i):
            continue
        if r["comparator"] == "set" and r["duplicates"] == "invalid" and type(v) is list:
            keys = [canonical(x) for x in v]
            if len(set(keys)) != len(keys):
                out.append({"pointer": pointer(here), "code": "DUPLICATE_IN_SET", "rule": i})
        sub = rpath + (_segkey(r["path"][-1]),)
        if type(v) is dict and policy.has_children(sub):
            _validate_object(policy, v, here, sub, out, coverage, False, top=False)
    if partial and top:
        return
    for i, r in policy.children.get(rpath, []):
        s = r["path"][-1]
        if type(s) is str and r.get("presence") == "required" and s not in obj:
            out.append({"pointer": pointer(path + (s,)), "code": "REQUIRED_MISSING", "rule": i})


INVALID_CODES = ("TYPE_INVALID", "FORBIDDEN_PRESENT", "DUPLICATE_IN_SET", "IGNORED_PATH_REGISTERED")
INCOMPLETE_CODES = ("REQUIRED_MISSING", "UNKNOWN_FIELD")


# ============================================================================ value comparison

def _exact(a, b, path: tuple, out: list, rule) -> None:
    """Typed, recursive, exact: kinds first, then values; every difference named at its deepest path."""
    ka, kb = kind_of(a), kind_of(b)
    if ka != kb:
        out.append({"pointer": pointer(path), "status": "TYPE_MISMATCH", "rule": rule, "left": _value(a), "right": _value(b)})
        return
    if ka == "object":
        for k in sorted(set(a) | set(b)):
            if k not in b:
                out.append({"pointer": pointer(path + (k,)), "status": "MISSING_RIGHT", "rule": rule, "left": _value(a[k])})
            elif k not in a:
                out.append({"pointer": pointer(path + (k,)), "status": "MISSING_LEFT", "rule": rule, "right": _value(b[k])})
            else:
                _exact(a[k], b[k], path + (k,), out, rule)
        return
    if ka == "list":
        for j in range(max(len(a), len(b))):
            if j >= len(b):
                out.append({"pointer": pointer(path + (j,)), "status": "MISSING_RIGHT", "rule": rule, "left": _value(a[j])})
            elif j >= len(a):
                out.append({"pointer": pointer(path + (j,)), "status": "MISSING_LEFT", "rule": rule, "right": _value(b[j])})
            else:
                _exact(a[j], b[j], path + (j,), out, rule)
        return
    if a != b:  # same JSON kind here, so equality is typed
        out.append({"pointer": pointer(path), "status": "DIFFERENT", "rule": rule, "left": _value(a), "right": _value(b)})


def _compare_rule(policy, r, i: int, a, b, path: tuple, rpath: tuple, out: list) -> None:
    sub = rpath + (_segkey(r["path"][-1]),)
    if type(a) is dict and type(b) is dict and policy.has_children(sub):
        _compare_object(policy, a, b, path, sub, out, set(a) | set(b))
        return
    if kind_of(a) != kind_of(b):
        out.append({"pointer": pointer(path), "status": "TYPE_MISMATCH", "rule": i, "left": _value(a), "right": _value(b)})
        return
    if r["comparator"] == "set" and type(a) is list:
        ka, kb = sorted(canonical(x) for x in a), sorted(canonical(x) for x in b)
        dup = len(set(ka)) != len(ka) or len(set(kb)) != len(kb)
        same = not dup and set(ka) == set(kb)
        out.append({"pointer": pointer(path), "status": "EQUAL" if same else "DIFFERENT", "rule": i,
                    **({} if same else {"left": _value(a), "right": _value(b)})})
        return
    before = len(out)
    _exact(a, b, path, out, i)
    if len(out) == before:
        out.append({"pointer": pointer(path), "status": "EQUAL", "rule": i})


def _compare_object(policy, a: dict, b: dict, path: tuple, rpath: tuple, out: list, keys) -> None:
    for key in sorted(keys):
        i, r = policy.match(rpath, key)
        here = path + (key,)
        if r is None or r.get("presence") == "forbidden":
            continue  # reported by validation
        if r.get("comparator") == "ignore":
            out.append({"pointer": pointer(here), "status": "IGNORED", "rule": i})
            continue
        if key not in b:
            out.append({"pointer": pointer(here), "status": "MISSING_RIGHT", "rule": i, "left": _value(a[key])})
        elif key not in a:
            out.append({"pointer": pointer(here), "status": "MISSING_LEFT", "rule": i, "right": _value(b[key])})
        else:
            _compare_rule(policy, r, i, a[key], b[key], here, rpath, out)


def _unmatched(policy, a, b) -> list[int]:
    """Indices of top-level and child rules that matched no value on either side."""
    used: set = set()

    def walk(x, rpath):
        if type(x) is not dict:
            return
        for k, v in x.items():
            i, r = policy.match(rpath, k)
            if r is not None:
                used.add(i)
                if r.get("comparator") != "ignore" and r.get("presence") != "forbidden":
                    walk(v, rpath + (_segkey(r["path"][-1]),))
    for d in (a, b):
        walk(d, ())
    return [i for i in range(len(policy.rules)) if i not in used]


def compare(policy: Policy, left: dict, right: dict, *, mode: str = "symmetric") -> dict:
    """Compare two inputs (from `raw` or `derived`) under `policy`; returns an `rlt-sdk/comparison/1` record."""
    if mode not in ("symmetric", "expectation"):
        raise ValueError("mode: symmetric or expectation")
    li, ld = _prepare(left)
    ri, rd = _prepare(right)
    admitted = li["integrity"] != "FAILED" and ri["integrity"] != "FAILED"
    rec = {"format": RECORD_FORMAT, "mode": mode, "policy": policy.identity, "canonicalization": policy.canonicalization,
           "inputs": {"left": li, "right": ri},
           "identities": {"raw_byte_identical": (li["raw"]["sha256"] == ri["raw"]["sha256"]) if li["raw"]["available"] and ri["raw"]["available"] else None,
                          "canonical_identical": (li["canonical_sha256"] == ri["canonical_sha256"]) if admitted else None},
           "validation": {"left": [], "right": []}, "findings": [],
           "coverage": {"paths": 0, "compared": 0, "ignored": 0, "unknown": 0, "not_registered": 0, "ignored_paths": [], "unmatched_rules": []}}
    if not admitted:
        bad = [s for s, i in (("left", li), ("right", ri)) if i["integrity"] == "FAILED"]
        return _finish(rec, "NOT_COMPARABLE", "V1", f"integrity failed on the {' and '.join(bad)} input")
    _validate(policy, ld, rec["validation"]["left"], rec["coverage"], partial=(mode == "expectation"))
    _validate(policy, rd, rec["validation"]["right"], rec["coverage"])
    for side in ("left", "right"):
        rec["validation"][side].sort(key=lambda f: (f["pointer"], f["code"]))
    codes = {f["code"] for s in ("left", "right") for f in rec["validation"][s]}
    unknown = sum(f["code"] == "UNKNOWN_FIELD" for s in ("left", "right") for f in rec["validation"][s])
    rec["coverage"]["unknown"] = unknown
    if type(ld) is dict and type(rd) is dict:
        keys = set(ld) if mode == "expectation" else set(ld) | set(rd)
        _compare_object(policy, ld, rd, (), (), rec["findings"], keys)
        if mode == "expectation":
            for k in sorted(set(rd) - set(ld)):
                i, r = policy.match((), k)
                if r is not None and r.get("comparator") != "ignore" and r.get("presence") != "forbidden":
                    rec["findings"].append({"pointer": pointer((k,)), "status": "NOT_REGISTERED", "rule": i})
                elif r is not None and r.get("comparator") == "ignore":
                    rec["findings"].append({"pointer": pointer((k,)), "status": "IGNORED", "rule": i})
        rec["coverage"]["unmatched_rules"] = _unmatched(policy, ld, rd)
    rec["findings"].sort(key=lambda f: (f["pointer"], f["status"]))
    cov = rec["coverage"]
    cov["ignored_paths"] = [f["pointer"] for f in rec["findings"] if f["status"] == "IGNORED"]
    cov["ignored"] = len(cov["ignored_paths"])
    cov["not_registered"] = sum(f["status"] == "NOT_REGISTERED" for f in rec["findings"])
    cov["compared"] = len({f["pointer"] for f in rec["findings"] if f["status"] not in ("IGNORED", "NOT_REGISTERED")})
    cov["paths"] = cov["compared"] + cov["ignored"] + cov["unknown"] + cov["not_registered"]
    if codes & set(INVALID_CODES):
        return _finish(rec, "INVALID", "V2", "a side does not conform to the policy's types: " + _where(rec, INVALID_CODES))
    if codes & set(INCOMPLETE_CODES):
        return _finish(rec, "INCOMPLETE", "V3", "a required path is missing or a field is unknown: " + _where(rec, INCOMPLETE_CODES))
    diff = [f for f in rec["findings"] if f["status"] in ("DIFFERENT", "TYPE_MISMATCH", "MISSING_LEFT", "MISSING_RIGHT")]
    if diff:
        return _finish(rec, "DIFFERENT", "V4", f"{len(diff)} registered path(s) differ: " + ", ".join(f["pointer"] or "/" for f in diff[:8]))
    return _finish(rec, "EQUIVALENT", "V5", "both sides intact and conforming; every registered path equal or ignored with a reason")


def _where(rec, codes) -> str:
    return "; ".join(f"{s} {f['pointer'] or '/'} {f['code']}" for s in ("left", "right") for f in rec["validation"][s] if f["code"] in codes)[:600]


def _finish(rec: dict, verdict: str, rule: str, reason: str) -> dict:
    rec.update(verdict=verdict, rule=rule, reason=reason)
    return rec


def swap(rec: dict) -> dict:
    """The record of the same comparison with the inputs in the other order (for order-independence checks)."""
    flip = {"MISSING_LEFT": "MISSING_RIGHT", "MISSING_RIGHT": "MISSING_LEFT"}
    out = dict(rec)
    out["inputs"] = {"left": rec["inputs"]["right"], "right": rec["inputs"]["left"]}
    out["validation"] = {"left": rec["validation"]["right"], "right": rec["validation"]["left"]}
    fs = []
    for f in rec["findings"]:
        g = dict(f, status=flip.get(f["status"], f["status"]))
        if "left" in f or "right" in f:
            g.pop("left", None)
            g.pop("right", None)
            if "right" in f:
                g["left"] = f["right"]
            if "left" in f:
                g["right"] = f["left"]
        fs.append(g)
    out["findings"] = sorted(fs, key=lambda f: (f["pointer"], f["status"]))
    return out


def validate_expectation(policy: Policy, doc) -> list[dict]:
    """Findings of a registered expectation (partial at the top level, complete below): empty when it conforms."""
    out: list = []
    _validate(policy, doc, out, {}, partial=True)
    return sorted(out, key=lambda f: (f["pointer"], f["code"]))
