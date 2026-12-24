# RLT Studio 003 roadmap package

**Prototype, provisional formats and developer evidence. No RLT package imports anything here.** Start with the [roadmap](../RLT-STUDIO-003-ROADMAP.md).

| Path | Content |
|---|---|
| `reviewed/` | the package Dan reviewed on 2026-12-24, unchanged, with its own SHA256SUMS |
| `SEMANTICS.md` | rules of draft 2 |
| `schemas/` | five `/2-draft` formats, generator, `STATUS.json` with exact digests |
| `controls/` | `controls.json` (67 reviewed), `additional.json` (30), `run.py`, `results.json`, `references.json`, and `thirty-one/`, the mandatory negative control |
| `examples/` | five records and their generator |
| `nonphysical-control/` | the SDK's synthetic spoke count |
| `prototype/` | `record_check.py`, the reference reader; `index.html` and its sources |
| `dependency.py`, `DEPENDENCIES.md`, `dependency-matrix.json` | the dependency matrix |

```sh
cd docs/rlt-studio-003
sha256sum -c SHA256SUMS
python3 controls/run.py                                       # needs jsonschema and node
python3 prototype/record_check.py controls/thirty-one         # needs jsonschema
python3 prototype/record_check.py RECORD E4=/path/to/file     # compare an import by reference
```

`examples/make.py` needs the accepted SDK 0.1.0.dev5 and the kernel at `06763c7`. Rebuilt packages get new digests, because a workspace records its times.
