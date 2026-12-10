# Euler 1747 example verification workspace (synthetic fixture)

Integration fixture shaped like the Euler 1747 reciprocal verification pilot.
All requirement texts, reviewer claims and evidence files are synthetic; they
exercise rlt-rv and describe no actual review.

| Path | Content |
|---|---|
| `package/B-REVIEWER-INPUT/` | reviewer input package: compliance template, spec, SHA256SUMS |
| `reviewers/reviewer-a/review/` | submission A (header-named columns; zip) |
| `reviewers/reviewer-b/review/` | submission B (unrecognised headers → positional columns; tar) |
| `checks.json`, `checks/` | independent checks: a sieve for R-A-09, package integrity for P-02 |
| `make_archives.py` | byte-reproducible zip/tar builder |
| `reviewer-a.sha256` | pinned digest of reviewer A's archive |
| `build.sh` | rebuilds `workspace/` with the `rlt-rv` CLI |
| `workspace/` | generated workspace, including `reports/matrix.md` and `reports/assessment.md` |

Scenario coverage: agreement (R-A-02), contradiction between reviewers (R-A-04),
contradiction between a claim and the independent result (P-02), BLOCKED
(R-A-01), mixed outcomes (R-A-03), unresolved evidence (R-A-05), evidence failing
its embedded hash (R-A-06), no claims (R-A-07), partial coverage (R-A-08),
independent verification (R-A-09), missing evidence (P-03), bare file names and
report aliases (reviewer A), and a claim for an unregistered requirement (R-Z-99).

Rebuild:

```sh
sh examples/euler1747/build.sh /tmp/euler-ws     # needs rlt-rv on PATH (or RLT_RV=/path/to/rlt-rv)
diff -r /tmp/euler-ws examples/euler1747/workspace && echo IDENTICAL
```

The real pilot package imports with the same adapter:

```sh
rlt-rv init ws
rlt-rv -w ws import requirements B-REVIEWER-INPUT.zip --adapter euler1747
rlt-rv -w ws import submission Euler1747-review-Claude-1.zip --reviewer claude-1 --adapter euler1747 --sha256 <digest>
```
