"""Declaration correspondence between two lean4export files, level by level (RLT-OXI-002 obligation C).

Levels are reported separately and never merged into one verdict:

``source``        source bytes (SHA-256 of the given source files), when both are given
``export``        export bytes (SHA-256 of the files) and the ``meta`` header
``declaration``   the named constant exists on both sides with the same kind
``header``        kind-specific declaration fields (universe parameters, inductive counts, hints, …)
``statement``     the type, by structural digest (profiles ``strict`` and ``kernel``)
``body``          the value of a definition, theorem or opaque; a recursor's rules
``closure``       the dependency closure: completeness on each side, the same constant names,
                  and every member corresponding at header, statement and body (``kernel``)
``axioms``        the axioms (and ``Quot`` primitives) in the closure, by name and statement
``native``        native verification outcomes under ``rlt-rv/verification-outcomes`` (optional input)

Per level the status is one of ``IDENTICAL``, ``DIFFERENT``, ``ABSENT`` (the constant or input is
missing on one side), ``NOT_APPLICABLE`` (e.g. the body of an axiom) and ``NOT_ESTABLISHED``
(a closure that is incomplete on either side cannot correspond). These are correspondence
statuses, deliberately distinct from verification outcomes: IDENTICAL is not PASS, and no
level here checks a proof. Requested declarations that neither export holds are refused.
"""

from __future__ import annotations

import collections
import hashlib
import json
from pathlib import Path

from .lean4export import PROFILES, Digester, Export, ExportError, closure, read_export
from ..strictjson import loads as strict_loads_json

FORMAT = "rlt-rv/declaration-correspondence/1"
LEVELS = ("declaration", "header", "statement_strict", "statement_kernel", "body_strict", "body_kernel",
          "closure", "axioms", "native")
STATUSES = ("IDENTICAL", "DIFFERENT", "ABSENT", "NOT_APPLICABLE", "NOT_ESTABLISHED", "NOT_RUN")


def _dotted(n: tuple) -> str:
    return ".".join(str(c) for c in n)


def _parse_name(s: str) -> tuple:
    """`a.b.1` → ('a', 'b', 1). Names whose components contain dots must be given as JSON arrays."""
    if s.startswith("["):
        v = json.loads(s)
        if not v or not all(isinstance(c, (str, int)) and not isinstance(c, bool) for c in v):
            raise ValueError(f"declaration name {s!r}: expected a JSON array of strings and numbers")
        return tuple(v)
    return tuple(int(p) if p.isascii() and p.isdigit() else p for p in s.split("."))


def _shared_displays(names) -> set:
    """Dotted names shown by more than one constant (`«A.rec»` and `A.rec` both occur in real exports)."""
    n = collections.Counter(map(_dotted, names))
    return {d for d, k in n.items() if k > 1}


def _select(names: set, targets) -> list:
    """The requested constants, in order (None: every constant). Absent or repeated requests are refused."""
    if targets is None:
        # the second part only separates names that differ in a component's kind (`"1"` and `1`)
        return sorted(names, key=lambda t: (tuple(map(str, t)), tuple(isinstance(c, str) for c in t)))
    tg = [_parse_name(t) if isinstance(t, str) else tuple(t) for t in targets]
    unknown = [_dotted(t) for t in tg if t not in names]
    if unknown:
        raise ExportError(f"requested declarations absent from both exports: {unknown[:10]}", "TARGET_NOT_FOUND")
    if len(set(tg)) != len(tg):
        raise ExportError("a requested declaration is listed twice", "DUPLICATE_TARGET")
    return tg


def _sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class Side:
    def __init__(self, export: Export):
        self.x = export
        self.d = {p: Digester(export, p) for p in PROFILES}
        self._closure: dict = {}
        self._kdig: dict = {}

    def digests(self, n: tuple, profile: str) -> tuple:
        c = self.x.constants[n]
        d = self.d[profile]
        return d.header(c), d.statement(c), d.body(c)

    def kernel(self, n: tuple) -> tuple:
        if n not in self._kdig:
            self._kdig[n] = self.digests(n, "kernel")
        return self._kdig[n]

    def closure(self, n: tuple):
        if n not in self._closure:
            self._closure[n] = closure(self.x, n)
        return self._closure[n]


def _status(a, b) -> str:
    if a is None and b is None:
        return "NOT_APPLICABLE"
    return "IDENTICAL" if a == b else "DIFFERENT"


def compare_constant(L: Side, R: Side, n: tuple, native: tuple | None = None) -> dict:
    row = {"name": _dotted(n), "levels": {}}
    lv = row["levels"]
    cl, cr = L.x.constants.get(n), R.x.constants.get(n)
    if cl is None or cr is None:
        for k in LEVELS:
            lv[k] = "ABSENT"
        row["absent_on"] = "left" if cl is None else "right"
        if cl is None and cr is None:
            row["absent_on"] = "both"
        lv["native"] = _native_status(n, native)
        return row
    row["kind"] = cl.kind if cl.kind == cr.kind else [cl.kind, cr.kind]
    lv["declaration"] = "IDENTICAL" if cl.kind == cr.kind else "DIFFERENT"
    for p in PROFILES:
        hl, sl, bl = L.digests(n, p)
        hr, sr, br = R.digests(n, p)
        if p == "kernel":
            lv["header"] = _status(hl, hr)
        lv[f"statement_{p}"] = _status(sl, sr)
        lv[f"body_{p}"] = _status(bl, br)
    if lv["header"] == "IDENTICAL" and L.digests(n, "strict")[0] != R.digests(n, "strict")[0]:
        # the header level is kernel-profile; a strict-only difference here is the universe parameter names
        row["universe_parameter_names"] = "DIFFERENT"
    (sl_, ml), (sr_, mr) = L.closure(n), R.closure(n)
    row["closure_size"] = [len(sl_), len(sr_)]
    if ml or mr:
        lv["closure"] = "NOT_ESTABLISHED"
        row["closure_missing"] = {"left": sorted(map(_dotted, ml)), "right": sorted(map(_dotted, mr))}
    elif sl_ != sr_:
        lv["closure"] = "DIFFERENT"
        row["closure_names_only_left"] = sorted(map(_dotted, sl_ - sr_))[:50]
        row["closure_names_only_right"] = sorted(map(_dotted, sr_ - sl_))[:50]
    else:
        diff = sorted(_dotted(m) for m in sl_ if L.kernel(m) != R.kernel(m))
        lv["closure"] = "DIFFERENT" if diff else "IDENTICAL"
        if diff:
            row["closure_members_different"] = diff[:50]
    ax = lambda S, s: sorted((_dotted(m), S.kernel(m)[1]) for m in s if S.x.constants[m].kind in ("axiom", "quot"))
    al, ar = ax(L, sl_), ax(R, sr_)
    row["axioms"] = [a for a, _ in al] if al == ar else {"left": [a for a, _ in al], "right": [a for a, _ in ar]}
    lv["axioms"] = "NOT_ESTABLISHED" if (ml or mr) else ("IDENTICAL" if al == ar else "DIFFERENT")
    lv["native"] = _native_status(n, native)
    return row


def _native_status(n: tuple, native: tuple | None) -> str:
    if native is None:
        return "NOT_RUN"
    left, right = native
    a, b = left.get(_dotted(n)), right.get(_dotted(n))
    if a is None or b is None:
        return "ABSENT"
    return "IDENTICAL" if a == b else "DIFFERENT"


def load_outcomes(path) -> dict:
    """{declaration: outcome} under the pinned outcome specification (unknown outcomes refused)."""
    from rlt_rv.outcomes import load_spec
    spec = load_spec()
    allowed = set(spec.doc["outcomes"]) if isinstance(spec.doc.get("outcomes"), dict) else set(
        o["id"] if isinstance(o, dict) else o for o in spec.doc["outcomes"])
    doc = strict_loads_json(Path(path).read_bytes())  # RLT-SDK-004B: a declaration named twice is refused, never last-wins
    out = {}
    for k, v in doc.items():
        o = v["outcome"] if isinstance(v, dict) else v
        if o not in allowed:
            raise ValueError(f"{path}: {k}: outcome {o!r} is not in {spec.version}")
        out[k] = o
    return out


def compare(left, right, *, targets=None, left_source=None, right_source=None, native=None) -> dict:
    """Compare two exports. `targets`: declaration names to report (default: every constant of either)."""
    xl, xr = read_export(left), read_export(right)
    L, R = Side(xl), Side(xr)
    names = set(xl.constants) | set(xr.constants)
    tg = _select(names, targets)
    rows = [compare_constant(L, R, n, native) for n in tg]
    shared = _shared_displays(names)
    if shared:
        for n, r in zip(tg, rows):
            if r["name"] in shared:
                r["name_components"] = list(n)
                if native is not None and any(r["name"] in side for side in native):
                    raise ExportError(f"outcomes name {r['name']}, which two constants display", "AMBIGUOUS_IDENTITY")
    summary = {k: dict(sorted(collections.Counter(r["levels"][k] for r in rows).items())) for k in LEVELS}
    files = {
        "export": {"left": {"sha256": xl.sha256, "lines": xl.lines, "declaration_records": xl.records,
                            "constants": len(xl.constants)},
                   "right": {"sha256": xr.sha256, "lines": xr.lines, "declaration_records": xr.records,
                             "constants": len(xr.constants)},
                   "bytes": "IDENTICAL" if xl.sha256 == xr.sha256 else "DIFFERENT",
                   "meta": "IDENTICAL" if xl.meta == xr.meta else "DIFFERENT"},
        "constant_sets": {"only_left": len(set(xl.constants) - set(xr.constants)),
                          "only_right": len(set(xr.constants) - set(xl.constants)), "both": len(set(xl.constants) & set(xr.constants))},
    }
    if left_source and right_source:
        files["source"] = "IDENTICAL" if _sha(left_source) == _sha(right_source) else "DIFFERENT"
    else:
        files["source"] = "NOT_RUN"
    return {"format": FORMAT, "files": files, "targets": len(rows), "summary": summary,
            "diagnosis": diagnose(files, summary, len(rows), uncompared=len(names) - len(rows),
                                  universe_names_differ=any("universe_parameter_names" in r for r in rows)),
            "declarations": rows}


def diagnose(files: dict, summary: dict, n: int, uncompared: int = 0, universe_names_differ: bool = False) -> dict:
    """A registered, conservative reading of the summary (never a verification result).

    `uncompared`: constants outside the requested targets. A reading of the whole file's byte
    difference needs every constant, so a partial comparison says what it covers instead."""
    all_id = lambda k: summary[k].get("IDENTICAL", 0) + summary[k].get("NOT_APPLICABLE", 0) == n
    if files["export"]["bytes"] == "IDENTICAL":
        cls = "BYTE_IDENTICAL"
    elif files["constant_sets"]["only_left"] or files["constant_sets"]["only_right"]:
        cls = "CONSTANT_SETS_DIFFER"
    elif not universe_names_differ and all(all_id(k) for k in ("declaration", "header", "statement_strict", "body_strict",
                                                               "closure", "axioms")):
        cls = "STRUCTURALLY_IDENTICAL_STRICT" if files["export"]["meta"] == "IDENTICAL" else "META_HEADER_ONLY"
    elif all(all_id(k) for k in ("declaration", "header", "statement_kernel", "body_kernel", "closure", "axioms")):
        cls = "KERNEL_PROFILE_IDENTICAL"
    else:
        cls = "STRUCTURAL_DIFFERENCES"
    meaning = {
        "BYTE_IDENTICAL": "the export files are the same bytes",
        "CONSTANT_SETS_DIFFER": "the exports hold different constants",
        "STRUCTURALLY_IDENTICAL_STRICT": "every compared constant has identical strict digests (every recorded field) and "
                                         "the headers agree: the byte difference lies in index numbering, record order "
                                         "or sharing only",
        "META_HEADER_ONLY": "every compared constant has identical strict digests; the export headers (meta: "
                            "exporter, format or Lean version and githash) differ",
        "KERNEL_PROFILE_IDENTICAL": "every compared constant is identical under the kernel profile; some differ in "
                                    "binder names, binder information, mdata, nondep or universe parameter names",
        "STRUCTURAL_DIFFERENCES": "at least one compared constant differs in a kernel-relevant field",
    }[cls]
    if uncompared and cls != "BYTE_IDENTICAL":
        if cls in ("STRUCTURALLY_IDENTICAL_STRICT", "META_HEADER_ONLY"):
            meaning = "every compared constant has identical strict digests"
        meaning += (f"; {uncompared} constant(s) outside the requested declarations were not compared, so this says "
                    "nothing about the rest of the files")
    return {"class": cls, "meaning": meaning,
            "limitation": "structural correspondence of exported terms only; not a verification result, not "
                          "definitional equality, and silent about the source the exports came from"}


def _result_main(a) -> int:
    import sys
    from .result import correspond
    targets = None
    if a.targets:
        targets = [l.strip() for l in Path(a.targets).read_text(encoding="utf-8").splitlines() if l.strip()]
    doc = correspond(a.left, a.right, profile=a.profile, targets=targets, left_source=a.left_source,
                     right_source=a.right_source, left_outcomes=a.left_outcomes, right_outcomes=a.right_outcomes)
    text = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    print(f"correspondence: {doc['status']} ({doc['profile']}) — {doc['reason']}", file=sys.stderr)
    return doc["exit"]


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m rlt_rv.correspondence",
                                 description="Declaration correspondence between two lean4export files")
    ap.add_argument("left")
    ap.add_argument("right")
    ap.add_argument("--targets", help="file with one declaration name per line (default: every constant)")
    ap.add_argument("--left-source")
    ap.add_argument("--right-source")
    ap.add_argument("--left-outcomes", help="JSON {declaration: outcome} (rlt-rv/verification-outcomes)")
    ap.add_argument("--right-outcomes")
    ap.add_argument("--out", help="write the report here (default: stdout)")
    ap.add_argument("--profile", choices=PROFILES, help="write the versioned single-profile result "
                    "(rlt-rv/correspondence-result/1; exit 0/1/2/3) instead of the research report")
    a = ap.parse_args(argv)
    if a.profile:
        return _result_main(a)
    try:
        targets = None
        if a.targets:
            targets = [l.strip() for l in Path(a.targets).read_text(encoding="utf-8").splitlines() if l.strip()]
        native = None
        if a.left_outcomes or a.right_outcomes:
            if not (a.left_outcomes and a.right_outcomes):
                raise ValueError("--left-outcomes and --right-outcomes go together")
            native = (load_outcomes(a.left_outcomes), load_outcomes(a.right_outcomes))
        doc = compare(a.left, a.right, targets=targets, left_source=a.left_source, right_source=a.right_source,
                      native=native)
    except (ExportError, ValueError, OSError) as exc:
        print(f"correspondence: REFUSED: {exc}")
        return 2
    text = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    d = doc["diagnosis"]
    print(f"correspondence: {d['class']} — {d['meaning']}", file=__import__("sys").stderr)
    return 0
