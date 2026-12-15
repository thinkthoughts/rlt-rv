"""Structural correspondence of Lean exports, as an SDK result (RLT-SDK-003).

    from rlt_sdk import correspond
    r = correspond("a.ndjson", "b.ndjson", profile="strict")   # or "kernel"; the profile has no default
    r.status        # CORRESPONDS | DIFFERS | NOT_ESTABLISHED | REFUSED
    r.corresponds   # True only for CORRESPONDS
    r.error_code    # a stable code when an input was refused
    r.different     # names of the declarations that differ, with the levels in r.document

It compares exported terms. It checks no proof, decides no definitional equality, and says nothing about
the source an export came from; `r.boundaries` repeats this in every result. Needs no RLT executable, no
Lean and no optional backend. The comparison itself is rlt_rv.correspondence.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import _pins


@dataclass
class CorrespondenceResult:
    """A typed view of one rlt-rv/correspondence-result/1 document."""
    document: dict = field(repr=False)
    left: str | None = None
    right: str | None = None

    @property
    def status(self) -> str:
        return self.document["status"]

    @property
    def corresponds(self) -> bool:
        return self.status == "CORRESPONDS"

    @property
    def refused(self) -> bool:
        return self.status == "REFUSED"

    @property
    def exit(self) -> int:
        return self.document["exit"]

    @property
    def profile(self) -> str:
        return self.document["profile"]

    @property
    def error_code(self) -> str | None:
        return (self.document["error"] or {}).get("code")

    @property
    def boundaries(self) -> dict:
        return dict(self.document["boundaries"])

    @property
    def declarations(self) -> list[dict]:
        return list(self.document["declarations"])

    def _with(self, *statuses: str) -> list[str]:
        return [r["name"] for r in self.document["declarations"] if set(r["levels"].values()) & set(statuses)]

    @property
    def different(self) -> list[str]:
        return self._with("DIFFERENT", "ABSENT")

    @property
    def not_established(self) -> list[str]:
        return self._with("NOT_ESTABLISHED")

    @property
    def result_sha256(self) -> str:
        return self.document["result_sha256"]

    def to_dict(self) -> dict:
        return {"format": _pins.SDK_RESULT_FORMAT, "kind": "correspondence", "status": self.status, "exit": self.exit,
                "profile": self.profile, "error_code": self.error_code, "left": self.left, "right": self.right,
                "result_sha256": self.result_sha256, "correspondence": self.document}

    def summary(self) -> str:
        d = self.document
        lines = [f"{self.status}  structural correspondence, {self.profile} profile", f"  {d['reason']}"]
        if d["error"]:
            lines.append(f"  {d['error']['code']}" + (f" ({d['error']['side']})" if d["error"]["side"] else "")
                         + f": {d['error']['message']}")
        if d["inputs"]:
            i = d["inputs"]
            lines.append(f"  export bytes {i['bytes']} · header {i['meta']} · source {i['source']['bytes']} · "
                         f"{d['scope']['compared']} compared, {d['scope']['not_compared']} not compared")
            for r in [r for r in d["declarations"] if set(r["levels"].values()) - {"IDENTICAL", "NOT_APPLICABLE"}][:20]:
                lines.append(f"  {r['name']}: " + ", ".join(f"{k} {v}" for k, v in r["levels"].items()
                                                             if v not in ("IDENTICAL", "NOT_APPLICABLE")))
            hidden = len({*self.different, *self.not_established}) - 20
            if hidden > 0:
                lines.append(f"  … {hidden} more (see the result document)")
        o = d["outcomes"]
        if o:
            lines.append(f"  outcomes: {o['left']['engine']} ({o['left']['basis']}) / {o['right']['engine']} "
                         f"({o['right']['basis']}), {'comparable' if o['comparable'] else 'NOT comparable: different bases'}"
                         + ("; both engines read the same export" if o["shared_export"] else ""))
        lines.append("  open: " + " · ".join(f"{k.replace('_', ' ')} {v}" for k, v in d["boundaries"].items()))
        lines.append(f"  result_sha256 {self.result_sha256}")
        return "\n".join(lines)

    __str__ = summary


def correspond(left: str | os.PathLike, right: str | os.PathLike, *, profile: str, targets=None, left_source=None,
               right_source=None, left_outcomes=None, right_outcomes=None) -> CorrespondenceResult:
    """Compare two lean4export files under `profile` ("strict" or "kernel"). Refused inputs are a result
    (status REFUSED, `error_code`), never an exception; ValueError means the call itself is wrong."""
    from rlt_rv.correspondence import correspond as _correspond
    return CorrespondenceResult(_correspond(left, right, profile=profile, targets=targets, left_source=left_source,
                                            right_source=right_source, left_outcomes=left_outcomes,
                                            right_outcomes=right_outcomes), str(left), str(right))


def main(a) -> int:
    if a.cmd == "verify-correspondence":
        from rlt_rv.correspondence import ResultError, check_result
        doc = json.loads(Path(a.file).read_text(encoding="utf-8"))
        if isinstance(doc, dict) and doc.get("kind") == "correspondence":  # saved `--json` output
            doc = doc.get("correspondence")
        try:
            check_result(doc)
        except ResultError as exc:
            print(f"rlt-sdk: not a consistent correspondence result: {exc}", file=sys.stderr)
            return 1
        print(f"consistent: {doc['status']} ({doc['profile']}), result_sha256 {doc['result_sha256']} "
              "(schema, digest and status only; no export was re-read and no proof checked)")
        return 0
    r = correspond(a.left, a.right, profile=a.profile, targets=a.target, left_source=a.left_source,
                   right_source=a.right_source, left_outcomes=a.left_outcomes, right_outcomes=a.right_outcomes)
    if a.out:
        Path(a.out).write_text(json.dumps(r.document, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(r.to_dict(), indent=2, sort_keys=True, ensure_ascii=False) if a.json else r.summary())
    return r.exit
