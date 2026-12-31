# Evidence recorded by Claude, 2026-12-31

Made in a cloud sandbox (Ubuntu 24.04), not on the VPS. No SP1 code was compiled and no proof was run.

| Path | What it shows |
|---|---|
| `acquisition/` | Digests of every acquired file, Ubuntu's signed `InRelease`, and the four index entries it covers. The two index files (6.7 MB) are fetched again by `acquire.sh` and checked against the signature |
| `fetch-rehearsal/` | The real `fetch` stage and the recheck before compilation |
| `runner-controls.txt` | 20 control-flow scenarios with stub compilers |
| `regression-tests.txt` | Lock parser and unpacked-source tests, on both real lockfiles |

The rehearsal used a copy of `build.sh` with these edits: stand-ins for `systemd-run` and GNU `time`,
lower memory and disk thresholds, and both compile commands replaced by `false`. It is not a Candidate 4
result. Its `fetch.sha256` lists the full evidence folder, of which this is a selection.
`runner.sha256` therefore differs from the sealed files in the `build.sh` line only.

An earlier rehearsal was refused because the sandbox was short of disk space. It exposed that preflight
refusals gave no reason; they now do.
