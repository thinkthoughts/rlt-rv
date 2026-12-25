# RLT-OXI-003: using the cross-kernel controls

A request states what you want checked and which programs you trust to be which. **You write it, and you keep your own copy.**

```json
{
 "format": "rlt-rv/cross-kernel-request/1",
 "id": "my-theorem",
 "export": {"path": "my.ndjson", "sha256": "<digest of the lean4export file>"},
 "targets": [{"name": "my_theorem", "statement_closure_sha256": "<from: rlt-sdk lean digest my.ndjson my_theorem>"}],
 "engines": {
  "oxilean": {"role": "required", "executable_sha256": "<sha256sum of your oxilean-verify>"},
  "nanoda":  {"role": "required", "executable_sha256": "<sha256sum of your harness>"}
 },
 "permitted_axioms": ["propext", "Classical.choice", "Quot.sound"],
 "scope": "kernel"
}
```

Optional: `reported_axioms` (target to list, for example what `#print axioms` or an author states) and `limits` (`timeout_s`, `memory_mib`).

```sh
python -m rlt_rv.crosskernel run request.json --engine oxilean=PATH --engine nanoda=PATH --out evidence
python -m rlt_rv.crosskernel check evidence --request request.json
```

`run` ends with 0 `ACCEPTED`, 1 `REJECTED`, `DISAGREEMENT` or `NOT_ESTABLISHED`, 3 `INCOMPLETE`, 2 refused. `check` ends with 0 when the results follow from the raw output, and 2 otherwise; `--verdict-exit` passes on the evidence's own status.

**Scope.** `kernel` asks only whether the kernels accept the target and everything under it. `full` also asks for a registered statement, axioms recognised by content and a complete dependency closure. The last two wait for RV-DEV-017 and RV-DEV-018, so `full` ends as `INCOMPLETE` today.

**Reading a result.** Each engine shows `local|closure`. `PASS|UNSUPPORTED/resource_limit` means that the target itself was accepted and something under it met a limit. `coverage` counts the records that got a verdict, and names those that got none.

**Adding an engine.** Register a profile in `src/rlt_rv/data/engine-profiles-1.json` with its family, protocol and pins. Protocols: `oxilean-report`, `declaration-lines` (one JSON verdict per declaration) and `whole-file`. A whole-file result names no declaration, so it supports no target until a registered rule says what it covers. An API caller can try a profile through `run(..., profiles=...)`; such a run ends at best as `INCOMPLETE`. The corpus needs no change; an engine without registered expectations is listed as `NOT_REGISTERED`.
