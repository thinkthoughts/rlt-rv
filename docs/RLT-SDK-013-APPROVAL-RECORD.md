# RLT-SDK-013: approval record

2026-12-24. **Registration approved. Implementation is not authorized.** The approved files stay byte-identical.

| Document | State | Approved at |
|---|---|---|
| [Registration](RLT-SDK-013-REGISTRATION.md) and [amendment 001](RLT-SDK-013-AMENDMENT-001.md) | conditionally approved by Dan; his conditions are met in the amendments | `d780793bb8e5` |
| [Amendment 002](RLT-SDK-013-AMENDMENT-002.md) | **approved by Dan** | `b26e796c78b0ca21e341acdf5cbd9e2263f831ba` |
| [Amendment 003](RLT-SDK-013-AMENDMENT-003.md): RLT-SDK-018 comes first (Dan, 2026-12-24); the execution lane becomes format 4 | **approved by Dan** | `d673769898b63bc1bf4390445ff94a9471a5b338` |

Approved with amendment 002: `--strict` alone exits 3 on formats 1 and 2, and exit 1 in strict mode means a contradiction.

## Conditions on exit codes (Dan, 2026-12-24)

| | Required before acceptance |
|---|---|
| **1. Migration instructions** | A document for callers that read exit codes, delivered with the candidate. For each affected command it gives the old exit, the new exit, what each one means, and what a caller has to change |
| **2. Explicit tests** | Tests that run the commands as a calling script does and check the exits, for legacy and new documents alike |
| **3. Meaning of a legacy exit 0** | Exit 0 for `CORRESPONDS` says that two structures correspond. **It is never a dependency assessment and never a full verification.** The instructions say so, and tests check that no consumer reads it so |

A candidate that lacks any of these fails its acceptance. They are conditions on the implementation, and change no approved file.

## Closing RV-DEV-013

By Dan's decision it needs **all three**, independently accepted:

1. RLT-RV-006C
2. **[RLT-RV-009](https://github.com/thinkthoughts/rlt-rv/blob/97dc0de77ba843a0ceabba4e2f481c37aba922f6/docs/RLT-RV-009-AMENDMENT-001.md)**, the persistent contradiction history
3. RLT-SDK-013

[dependencies-current.json](evidence/rlt-sdk-013/dependencies-current.json) replaces the earlier lists, which are kept as history.

## Still in force

- The [acceptance hold](RLT-RV-006B2-ACCEPTANCE-HOLD.md) on 006B2 and everything that depends on it, this work included.
- RV-DEV-017 is a frozen developer candidate that awaits a scope-qualified independent acceptance. RV-DEV-018 follows it, then RLT-SDK-018, then this work.
- No further amendment or implementation before that acceptance (Dan, 2026-12-24).
- All controls are NOT_RUN.

## Open point

RLT-RV-009 amendment 001 adds an outside anchor, reset protection and fail-closed interrupted writes. RLT-SDK-013 shares the record format and resolution rule, and has **none of these three registered**. Extending them to the SDK is Dan's decision.
