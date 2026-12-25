"""Cross-kernel verification controls (RLT-OXI-003, docs/RLT-OXI-003-REGISTRATION.md).

    python -m rlt_rv.crosskernel run    REQUEST --engine NAME=EXECUTABLE ... --out DIR
    python -m rlt_rv.crosskernel check  DIR --request REQUEST
    python -m rlt_rv.crosskernel corpus CORPUS --root CHECKOUT --engine NAME=EXECUTABLE ... --out FILE

Kernel outcomes come from the adapters accepted in RLT-OXI-001 O1 under outcome specification v1.0.0.
This package decides what they add up to for a registered target, and keeps the evidence checkable.
Formats are PROVISIONAL. Agreement of kernels says that these programs accepted these bytes.
"""
from .core import EXIT, STATUSES, RequestInvalid, check, run, validate_request

__all__ = ["EXIT", "STATUSES", "RequestInvalid", "check", "run", "validate_request"]
