"""RLT SDK (RLT-SDK-001 developer preview).

A conventional Python interface to the RLT proof checker and bounded prover
(`rlt audit`, `rlt check`) and to RLT-RV-004 comparative verification. It runs
locally and offline, with no AI model, and never duplicates RLT's mathematical
kernel: every verdict comes from the pinned RLT executable.
"""

from ._pins import CLAIM_FORMAT, AUDIT_FORMAT, RLT_COMMIT, SDK_VERSION as __version__
from .client import RLT
from .discovery import IdentityError, MissingDependency, SDKError
from .correspondence import CorrespondenceResult, correspond
from .results import AuditResult, CheckResult, CompareResult

__all__ = ["RLT", "AuditResult", "CheckResult", "CompareResult", "CorrespondenceResult", "correspond", "SDKError", "MissingDependency",
           "IdentityError", "RLT_COMMIT", "CLAIM_FORMAT", "AUDIT_FORMAT", "__version__"]
