"""Declaration correspondence for Lean exports (RLT-OXI-002).

`lean4export` reads lean4export NDJSON strictly and computes index-free structural digests under
two registered profiles; `compare` reports correspondence level by level (source bytes, export
bytes, declaration, header, statement, body, dependency closure, axioms, native outcomes).
`result` gives one versioned, schema-checked document under one explicit profile (RLT-SDK-003).
Correspondence statuses are not verification outcomes: no level here checks a proof.
"""

from .compare import FORMAT, LEVELS, STATUSES, compare, load_outcomes
from .lean4export import CODES, PROFILES, ExportError, read_export
from .result import OUTCOMES_FORMAT, RESULT_FORMAT, ResultError, check_result, correspond, schema

__all__ = ["CODES", "OUTCOMES_FORMAT", "RESULT_FORMAT", "ResultError", "check_result", "correspond", "schema",
           "FORMAT", "LEVELS", "STATUSES", "PROFILES", "ExportError", "compare", "load_outcomes", "read_export"]
