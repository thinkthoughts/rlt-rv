"""RLT-RV-006B: execution-correspondence records (docs/RLT-RV-006B-REGISTRATION.md, amendment 001).

Does a recorded run of a program agree with an accepted theorem about it, contradict it, or leave that open?
A standalone checker: it runs nothing, issues no proof verdict, and no other RLT-RV module uses it yet.
"""

from .axioms import classify, listing
from .record import Refused, check, decide, export_axioms

__all__ = ["Refused", "check", "classify", "decide", "export_axioms", "listing"]
