# Developer evidence

| Path | Content |
|---|---|
| `preflight-1-superseded/` | first sealed preflight; its `git` was a workspace wrapper on PATH, while the comparison uses `/usr/bin/git`. No control ran under it. |
| `preflight/` | sealed preflight used by the developer run (PATH `/usr/local/bin:/usr/bin:/bin`), committed before the run |
| `lean-distribution.txt` | archive and executable digests of the Lean v4.21.0 release |
