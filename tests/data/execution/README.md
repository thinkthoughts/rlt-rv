# Fixtures of the execution-correspondence checker

| Files | Origin |
|---|---|
| `o3/*.ndjson`, `Exec.lean`, `Chain.lean`, `D1_velvet*`, `unused.log`, `used.log`, `count_five.log` | copied byte for byte from RLT-OXI-001 O3, `018f214` |
| `velvet/StateT.lean`, `Statements.lean`, `S3_exec.log`, `statements.log` | copied byte for byte from Velvet 001A, `ff04165` |
| `o3/*.comparison.json`, `velvet/S3.outcomes.json` | made once by `make_fixtures.py` with the accepted SDK and pinned engines |

O3 and Velvet 001A await independent acceptance. `SHA256SUMS` fixes every file here.
