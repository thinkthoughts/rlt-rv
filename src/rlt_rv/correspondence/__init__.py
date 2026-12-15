"""Declaration correspondence for Lean exports (RLT-OXI-002).

`lean4export` reads lean4export NDJSON strictly and computes index-free structural digests under
two registered profiles; `compare` reports correspondence level by level (source bytes, export
bytes, declaration, header, statement, body, dependency closure, axioms, native outcomes).
Correspondence statuses are not verification outcomes: no level here checks a proof.
"""

from .compare import FORMAT, LEVELS, STATUSES, compare, load_outcomes
from .lean4export import PROFILES, ExportError, read_export

__all__ = ["FORMAT", "LEVELS", "STATUSES", "PROFILES", "ExportError", "compare", "load_outcomes", "read_export"]
