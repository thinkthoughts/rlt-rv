# Developer evidence

| Path | Content |
|---|---|
| `preflight-1-superseded/` | first sealed preflight; its `git` was a workspace wrapper on PATH, while the comparison uses `/usr/bin/git`. No control ran under it. |
| `preflight/` | sealed preflight used by the developer run (PATH `/usr/local/bin:/usr/bin:/bin`), committed before the run |
| `lean-distribution.txt` | archive and executable digests of the Lean v4.21.0 release |
| `run-1/` | the only measured developer run, from a clean checkout of the frozen candidate. `STATUS-MATRIX.md` and `matrix.canonical.json` summarize it; `evidence/` holds records, raw outputs, launch log and seal |
| `run-1.console.txt` | its console output; exit 3 means mandatory controls are BLOCKED |
| `self-tests/` | harness self-tests on the unregistered toy subject: before the freeze (Python 3.13.18, root) and on the frozen candidate (Python 3.10.22, non-root), plus that host user's preflight. None is a registered control |
| `SHA256SUMS` | seal over this directory |
