# RLT-CPFS-001A — Held-out commitment receipt 001

Recorded 2026-12-27 (local date; author check timestamp 2026-12-28T02:15:57Z).

Status: COMMITMENT RECEIVED; PRIVATE BYTES NOT INSPECTED; CUSTODY TRANSFER PENDING; AMENDMENT APPROVAL AND IMPLEMENTATION NOT RUN.

## Commitment

| Field | Value |
|---|---|
| Amendment commit | aeab62e51f4cd092ed02877f35d01b4db363b68d |
| Amendment file SHA-256 | 11a2da87f04f66c506606dfac5dc025a85c69c76bc9104f350a3a5239355d534 |
| Fixture SHA-256 | a59f327ec134549ab6980b87afe7c378b0d7e9c9d3ef929a879d2cf1954730ef |
| Schema | rlt-cpfs/holdout/v1 |
| Byte length | 752 |
| Cases | 24 distinct; 12 expected true, 12 expected false (author-reported) |
| Domain | Integers 0 <= n <= 10^9 excluding 7, 25, 29, 59; is_spoke(n) only |
| Oracle | math.gcd(n, 30) == 1; CPython 3.13.18 standard library |
| Generator | gen_holdout.py, secrets.SystemRandom, unseeded |
| Generator SHA-256 | 46086095434d35980bc36ace40bccb60a36bf473f00df4c9d4e9d58b666598a9 |
| Structural checker SHA-256 | 5a24eb1ee32fd119e7a5a37c50c42f289687fd08e22b0ee46e31f79f9422863b |

The supplied commitment-only JSON and accompanying author report agree. The amendment file digest was independently recomputed from the pinned GitHub text and matches. The registration branch was the only CPFS-named branch returned in the repository branch inventory before this receipt; no developer implementation has started in the registration session. This does not establish that no private or differently named external developer work exists. The owner must attest timing before implementation.

## Authorship and separation

Author self-report: Claude Opus 5.6 (Anthropic) in a separate session at the owner's request; read the amendment including public mutation descriptions and had shared account memory about related RLT work; did not open or execute subject, harness or candidate code. Values were written to a private file without displaying them. The author reported structural checks passing; this receipt does not independently verify those checks or fixture bytes. The developer must record any shared vendor/model family, context or infrastructure and not access the author chat, tool logs, private artifact, generator source or undisclosed inputs until candidate/harness freeze. This is a precommitted, separately authored fixture; not a claim of statistical independence or fully blinded research.

## Custody and next gate

The author reports temporary workspace retention of at most 30 days and unseeded generation. Secure the exact private file and any required generator/checker provenance in durable custodian-controlled storage inaccessible to the developer. A custodian may verify the digest and byte length without disclosing case content; do not reveal the fixture or decryption key to the developer. Keep a durable backup and record transfer receipt/date/operator/access boundary and matching digest. A lost or mismatched private artifact blocks A07/A05 and requires a separately approved new commitment BEFORE candidate development, or a newly registered nonblind experiment if development has already begun. Do not regenerate inputs under the original digest.

This receipt records only the commitment; no actual inputs, private file, generator contents or results are committed. It does not authorize developer implementation or measured execution. Owner approval of the amendment, timing disclosure, custody confirmation and pinned backend preflight arrangements remain outstanding. CPFS Runner NOT_RUN.
