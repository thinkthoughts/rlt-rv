# RLT-SDK-013: approval record

2026-12-24. **Registration approved. Implementation is not authorized.** The approved files stay byte-identical.

| Document | State | Approved at |
|---|---|---|
| [Registration](RLT-SDK-013-REGISTRATION.md) and [amendment 001](RLT-SDK-013-AMENDMENT-001.md) | conditionally approved by Dan; his conditions are met in the amendments | `d780793bb8e5` |
| [Amendment 002](RLT-SDK-013-AMENDMENT-002.md) | **approved by Dan** | `b26e796c78b0ca21e341acdf5cbd9e2263f831ba` |
| [Amendment 003](RLT-SDK-013-AMENDMENT-003.md): RLT-SDK-018 comes first (Dan, 2026-12-24); the execution lane becomes format 4 | registered for review | – |

Approved with amendment 002: `--strict` alone exits 3 on formats 1 and 2, and exit 1 in strict mode means a contradiction.

## Closing RV-DEV-013

By Dan's decision it needs **all three**, independently accepted:

1. RLT-RV-006C
2. **[RLT-RV-009](https://github.com/thinkthoughts/rlt-rv/blob/97dc0de77ba843a0ceabba4e2f481c37aba922f6/docs/RLT-RV-009-AMENDMENT-001.md)**, the persistent contradiction history
3. RLT-SDK-013

[dependencies-current.json](evidence/rlt-sdk-013/dependencies-current.json) replaces the earlier lists, which are kept as history.

## Still in force

- The [acceptance hold](RLT-RV-006B2-ACCEPTANCE-HOLD.md) on 006B2 and everything that depends on it, this work included.
- RV-DEV-017 is a developer candidate that awaits independent acceptance. RV-DEV-018 follows it.
- All controls are NOT_RUN.

## Open point

RLT-RV-009 amendment 001 adds an outside anchor, reset protection and fail-closed interrupted writes. RLT-SDK-013 shares the record format and resolution rule, and has **none of these three registered**. Extending them to the SDK is Dan's decision.
