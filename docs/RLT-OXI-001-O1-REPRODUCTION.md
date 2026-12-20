# RLT-OXI-001 O1 — Reproduction of the registered false-PASS findings (developer host)

2026-12-20, before any control registration or code change. Branch `rlt-oxi-001-integration` at registration commit `d5d7463a26dee5b2d84344e5913dc81f27fa5766`.

Procedure: a fresh detached worktree of the accepted baseline `59a69fb58921a924491b4fefa4c448f4a4f4c8ed` (tree `4d5fc6bd1f74619908379237ed48744566dda67e`, verified; `git status --porcelain` empty before and after), then from its root:

```sh
PYTHONPATH=src python3 PATH_TO/docs/evidence/rlt-oxi-001-integration/o1/o1-diagnostic.py
```

using the registered script unchanged. On the registration branch, `src/`, `sdk/` and `tests/` are identical to `59a69fb` (`git diff --stat 59a69fb d5d7463 -- src sdk tests` is empty).

Result: exit 0. The output is byte-identical to the registered [o1-diagnostic.jsonl](evidence/rlt-oxi-001-integration/o1/o1-diagnostic.jsonl), SHA-256 `b37f154744d04b8b34ff8a280e00113fcd797c7614d8031807b78205a311f02e`. Copy: [reproduction-59a69fb/o1-diagnostic.jsonl](evidence/rlt-oxi-001-integration/o1/reproduction-59a69fb/o1-diagnostic.jsonl); host: [environment.txt](evidence/rlt-oxi-001-integration/o1/reproduction-59a69fb/environment.txt) (Python 3.13, developer container, not the VPS).

| ID | Registered (local / closure) | Reproduced |
|---|---|---|
| O1-P01 | PASS / PASS | PASS / PASS |
| O1-P02 | PASS / PASS | PASS / PASS |
| O1-N01 | PASS / PASS (false PASS) | PASS / PASS |
| O1-N02 | PASS / PASS (false PASS) | PASS / PASS |
| O1-N03 | PASS / PASS (false PASS) | PASS / PASS |
| O1-N04 | PASS / PASS (false PASS) | PASS / PASS |

All four registered false-PASS findings are reproduced on the unchanged accepted baseline. Export digest `22744c602b038410155898c13fbacb9fa90a190bc7251ac57827a81c0277d6be`.
