# RLT Studio 003–005 roadmap package

**Proposed, 2026-12-24. Prototype and planning files only.** Start with [ROADMAP.md](ROADMAP.md).

| Folder | Content |
|---|---|
| `prototype/` | `index.html`, the clickable interface; `record_check.py`, the reference reader; `page.html`, `derive.js` and `build.py`, their sources |
| `schemas/` | five draft formats and their generator |
| `examples/` | five records and their generator |
| `controls/` | 67 proposed controls, the runner and its results |
| `probes/` | seven probes of the accepted SDK, with results |

```sh
python3 prototype/record_check.py examples/rlt-rl-001a-heat     # needs jsonschema
python3 controls/run.py                                          # needs jsonschema and node
sha256sum -c SHA256SUMS
```

`probes/probes.py` and `examples/make.py` also need the accepted SDK 0.1.0.dev5 (tree `b891b732`) and the RLT kernel built at `06763c7`, named by `RLT_SDK_RLT_ROOT`. Rebuilding `rlt-thirty` gives new digests, because a workspace records its times.
