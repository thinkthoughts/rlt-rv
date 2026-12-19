"""Structured results returned by the SDK.

Statuses that come from RLT or RLT-RV are passed through unchanged. The SDK adds
only process-level statuses for runs that produced no trustworthy response:

  TIMEOUT          the process exceeded its time limit and was killed
  PROCESS_ERROR    the executable could not start, or was killed by a signal
  OUTPUT_ERROR     the output is not a well-formed response of the expected format
  DIGEST_MISMATCH  the response's result_sha256 does not match its content, or its
                   `exit` field disagrees with the process exit status

A digest match establishes internal consistency of the response bytes only. It
does not replay a proof and does not authenticate who produced the response.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import _pins

SDK_STATUSES = ("TIMEOUT", "PROCESS_ERROR", "OUTPUT_ERROR", "DIGEST_MISMATCH")


@dataclass
class AuditResult:
    status: str
    exit: int | None
    claim: dict
    document: dict | None = None          # the rlt-audit/1 response (environment removed)
    environment: dict | None = None       # the response's environment block (outside result_sha256)
    result_sha256: str | None = None
    digest_verified: bool = False
    detail: str | None = None
    stderr: str = ""
    seconds: float = 0.0
    identity: dict = field(default_factory=dict)

    # --- convenience views over the rlt-audit/1 document -----------------------------
    @property
    def verified(self) -> bool:
        return self.status == "VERIFIED" and self.digest_verified

    @property
    def statement(self) -> dict:
        return self.claim.get("statement", {})

    @property
    def axiom_set(self) -> dict:
        return self.claim.get("axiom_set", {})

    def _doc(self, *keys: str) -> Any:
        v: Any = self.document or {}
        for k in keys:
            v = v.get(k) if isinstance(v, dict) else None
        return v

    @property
    def obligations(self) -> list:
        """Open items RLT reports: assumptions, unassessed evidence, discovery not found, …"""
        return list(self._doc("obligations") or [])

    @property
    def evidence(self) -> dict:
        """mathematical, computational and physical evidence, kept separate."""
        return dict(self._doc("evidence") or {})

    @property
    def mathematical(self) -> str | None:
        return self._doc("evidence", "mathematical", "status")

    @property
    def physical(self) -> str | None:
        return self._doc("evidence", "physical", "status")

    @property
    def computational(self) -> list:
        return list(self._doc("evidence", "computational") or [])

    @property
    def discovery(self) -> str | None:
        return self._doc("discovery", "status")

    @property
    def certificate(self) -> dict | None:
        return self._doc("kernel", "certificate")

    @property
    def checked_goal(self) -> str | None:
        return self._doc("kernel", "checked_goal")

    @property
    def errors(self) -> list:
        return list(self._doc("errors") or [])

    def to_dict(self) -> dict:
        return {"format": _pins.SDK_RESULT_FORMAT, "kind": "audit", "status": self.status, "exit": self.exit,
                "verified": self.verified, "digest_verified": self.digest_verified, "detail": self.detail,
                "statement": self.statement, "axiom_set": self.axiom_set, "checked_goal": self.checked_goal,
                "discovery": self.discovery, "evidence": self.evidence, "obligations": self.obligations,
                "result_sha256": self.result_sha256, "identity": self.identity, "audit": self.document}

    def summary(self) -> str:
        s = self.statement
        lines = [f"{self.status}  {s.get('written')}",
                 f"  convention {s.get('convention')} · mode {s.get('mode')} · axiom set {self.axiom_set.get('id')}"]
        if s.get("assumptions"):
            lines.append("  assumptions " + "; ".join(f"{a['name']}: {a['written']}" for a in s["assumptions"]))
        if self.document:
            lines.append(f"  checked goal {self.checked_goal} · discovery {self.discovery}")
            ev = self.evidence
            lines.append("  evidence: mathematical {} · computational {} · physical {}".format(
                (ev.get("mathematical") or {}).get("status"),
                ", ".join(f"{c.get('id')}={c.get('status')}" for c in ev.get("computational") or []) or "none",
                (ev.get("physical") or {}).get("status")))
            for o in self.obligations:
                lines.append(f"  open: {o.get('kind', '')} {o.get('detail', o) if isinstance(o, dict) else o}")
            for e in self.errors:
                lines.append(f"  error: {e}")
            lines.append(f"  result_sha256 {self.result_sha256} ({'digest verified' if self.digest_verified else 'DIGEST NOT VERIFIED'})")
        if self.detail:
            lines.append(f"  detail: {self.detail}")
        return "\n".join(lines)

    __str__ = summary


@dataclass
class CheckResult:
    file: str
    verdict: str            # ACCEPT | REJECT | MALFORMED | EXPLORATORY | TIMEOUT | PROCESS_ERROR | OUTPUT_ERROR
    exit: int | None
    report: str             # the native `rlt check` output, unchanged
    stderr: str = ""
    detail: str = ""        # why the output was not accepted as a check report (OUTPUT_ERROR), or a process diagnostic

    @property
    def accepted(self) -> bool:
        return self.verdict == "ACCEPT"


@dataclass
class CompareResult:
    status: str             # SUPPORTED | NOT_SUPPORTED | INCONCLUSIVE | INVALID (from RLT-RV-004)
    exit: int
    assessment: dict
    digest_verified: bool
    out: str | None = None

    @property
    def reasons(self) -> list:
        return list(self.assessment.get("overall", {}).get("reasons", []))

    @property
    def scope(self) -> str | None:
        return self.assessment.get("overall", {}).get("scope")

    @property
    def assessment_sha256(self) -> str | None:
        return self.assessment.get("assessment_sha256")

    def to_dict(self) -> dict:
        return {"format": _pins.SDK_RESULT_FORMAT, "kind": "compare", "status": self.status, "exit": self.exit,
                "digest_verified": self.digest_verified, "reasons": self.reasons, "scope": self.scope,
                "assessment_sha256": self.assessment_sha256, "out": self.out}

    def summary(self) -> str:
        a = self.assessment
        lines = [f"{self.status}  experiment {(a.get('experiment') or {}).get('id')}"]
        lines += [f"  {r}" for r in self.reasons]
        c = a.get("controls") or {}
        if c:
            lines.append("  controls: " + " · ".join(f"{k} {v.get('status')}" for k, v in sorted(c.items())))
        for r in a.get("requirements") or []:
            lines.append(f"  {r.get('id')}: defect {r.get('defect')} · correction {r.get('correction')} · "
                         f"mathematical {(r.get('mathematical') or {}).get('status')}")
        if self.scope:
            lines.append(f"  scope: {self.scope}")
        lines.append(f"  assessment_sha256 {self.assessment_sha256} "
                     f"({'digest verified' if self.digest_verified else 'DIGEST NOT VERIFIED'})")
        return "\n".join(lines)

    __str__ = summary
