# RLT-RV-004 synthetic demonstration — wheel30

A self-contained comparative verification. Everything it needs is in this directory.

| File | Role |
|---|---|
| `make_subject.py` | recreates the two-commit `wheel30` repository (fixed authors and dates, so the commit ids are reproducible) and writes `subject.bundle` |
| `subject.bundle` | the subject repository, pinned by SHA-256 in `experiment.json` |
| `run_case.py` | the registered harness: runs one case against one subject tree and prints one result line |
| `claims/*.json` | `rlt-claim/1` requests for the arithmetic the requirement uses |
| `experiment.json` | the registry: commits, trees, harness, limits, requirements, ten cases with expectations |
| `expected/` | reference `assessment.json`, `assessment.md`, `rlt-audits/` |

```sh
rlt-rv compare validate experiment.json
rlt-rv compare run experiment.json --out /tmp/rv004 --allow-exec --rlt-root PATH/TO/rlt
rlt-rv compare replay experiment.json --against expected --allow-exec --rlt-root PATH/TO/rlt
```

`PATH/TO/rlt` is a built RLT checkout that provides `rlt audit` (RLT-AGENT-001). The run uses neither network nor any AI model.
