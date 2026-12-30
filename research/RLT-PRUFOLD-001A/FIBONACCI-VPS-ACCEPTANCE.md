# RLT-PRUFOLD-001A-FIB — VPS acceptance record

2026-12-30 (America/Denver). Dan Hawkley provided the terminal transcript from srv838187, user dan. External operator-reported evidence, not an independently authenticated SSH session or logs collected by RLT-RV. No new file content asserted beyond transcript.

| Item | Observed |
|---|---|
| Checkout | 076949c47a40f19641dfc850d697e6c0cb6b3f26 |
| Workspace | /home/dan/rlt-prufold-fib-vps.dh1hlz |
| Sealed fixture SHA-256 | 0e4fb1f4ce2783ed247dfb480150cf96ff9223737041556c348a1fe1986519c5 — reported OK |
| Developer evidence SHA-256 | 2e0d6b1c426209e974b5759f138926d758b0c6dd7c9e26f3a4f38afb913510fa — reported OK |
| VPS run-a SHA-256 | 2e0d6b1c426209e974b5759f138926d758b0c6dd7c9e26f3a4f38afb913510fa |
| Arithmetic | 259/259 |
| Literal controls | 6/6 |
| Record controls | 12/12, 1 observed accept, 11 observed reject |
| Two-run and developer-evidence cmp | Silent, followed by PASS under set -euo pipefail |

Outcome: **PASS — operator-reported independent arithmetic replay**, scoped to F02/F03 and deterministic output identity. No claim that the VPS transcript was independently authenticated. F01 induction is not a machine-checked proof. SP1 cryptographic execution verification, RLT/Lean kernel replay, actual Prufold implementation correspondence and reciprocal exchange are still NOT_RUN/BLOCKED. This is independent replay of a synthetic fixture, not an SP1 or Prufold product audit.

Requirements and code: registration cdcbbb7806181b0b0fc5efaaf58babffb00fcd8e; source 1772bd9234a9e069a9e65642cdbbaa82ea7f749e; developer result 0354fb99dc31dab1a6bf5ef9a4d944ec52659a0b. VPS outputs retained at reported workspace; no archive or remote collection performed.
