# RLT-PRUFOLD-001A-FIB — developer result and meeting handoff

2026-12-30. Registration cdcbbb7806181b0b0fc5efaaf58babffb00fcd8e; fixture sealed 1772bd9234a9e069a9e65642cdbbaa82ea7f749e before execution; raw evidence 076949c47a40f19641dfc850d697e6c0cb6b3f26. All findings are independent RLT-FRO preliminary work; no Prufold source, agreement, or implementation verification.

## F01 — source identity and mathematical relationship

SP1 fork commit 7534b7c89e2747b42a2b989abc9c2a7518118ab8. Git object identities retrieved:

| File | Git blob SHA |
|---|---|
| examples/fibonacci/program/src/main.rs | 9d5dd74e69580c1e4a54849f8b5f5777e7ff6776 |
| examples/fibonacci/script/src/main.rs | 5b0601ca7bf1928a435518c20bf75baca8655300 |
| crates/sdk/src/prover.rs | e58cb58301c66642b2009707a323425d2c2c50aa |
| crates/sdk/src/proof.rs | 13054434be41d4a8c8517185616a910ec80ed050 |
| crates/sdk/src/env/mod.rs | 0bf1ee0d50cd0b5b6c8ecdfb009fb790e91137a9 |
| crates/sdk/src/mock/mod.rs | ea937abba29550c263a350f66139bf2c372d7891 |

Interpretation from guest source: the initial pair is (0,1), and each step updates the pair to (b,(a+b) mod 7919). Write F_0=0, F_1=1 and F_(k+2)=F_(k+1)+F_k. Base case k=0 is immediate. Assuming (a,b)=(F_k mod M,F_(k+1) mod M), addition respects congruence modulo M, so the new pair is (F_(k+1) mod M,F_(k+2) mod M). Induction proves the stated ideal recurrence for any finite n. Also 0 <= a,b < M throughout, and a+b <= 15836 < 2^32, so the bounded unsigned addition does not overflow under these model assumptions. This is a mathematical argument, not an RLT or Lean kernel replay; compiled/runtime correspondence is not established.

Independent oracle uses exact integer fast doubling via Fibonacci addition identities F_(2k)=F_k(2F_(k+1)-F_k) and F_(2k+1)=F_k^2+F_(k+1)^2, reducing only at the end. The other routine uses modular iteration at each step. Different implementation paths, same foundational Fibonacci definition; no claim of organizational independence.

## F02/F03 — execution evidence

Python 3.12.16; no Lean, Cargo, or cargo-prove available on PATH at environment probe. Developer executed identical byte-verified sealed source twice with Python isolated mode; both returned exit 0; cmp found byte-identical JSON. No SP1 binary, external service, or mock proof invoked.

| Registered check | Observed |
|---|---:|
| Arithmetic pairs matched | 259/259 |
| Literal boundary controls matched | 6/6 |
| Statement-record controls matched | 12/12 |
| Valid synthetic records accepted | 1/1 |
| Invalid synthetic records rejected | 11/11 |
| Deterministic evidence output | Equal in both runs |

Source SHA-256: 0e4fb1f4ce2783ed247dfb480150cf96ff9223737041556c348a1fe1986519c5
Both run SHA-256: 2e0d6b1c426209e974b5759f138926d758b0c6dd7c9e26f3a4f38afb913510fa
Local evidence Git blob SHA: 70bab439673e138ea993b77040eb68900a4c4eaf; verified identical to published JSON blob. Raw record includes inputs, outcomes, expected values, and the source digest.

### Concrete observation: documentation versus modeled output

At the pinned revision, the host script specifies n=700000. Both arithmetic routines give a=4208, b=6278, with the guest convention just described. The host file contains commented values a=5965 and b=3651, and an earlier input comment mentions writing 500. Those comments are not live execution evidence and may be left over from another run or input. No SP1 proof failure, incorrect upstream execution, or security vulnerability is alleged. The guest doc comment also differs from the actual index/modulus convention. This makes a small, specific and constructive example of why source claim, program relation, recorded evidence and cryptographic verifier acceptance should be independently represented.

## F04 — status ledger

| Item | Status |
|---|---|
| Statement extraction and induction argument | Developer documented; no machine proof |
| Arithmetic fixture | Developer PASS, bounded registered suite |
| Statement controls | Developer PASS, synthetic only |
| Independent verifier / VPS execution | NOT_RUN |
| RLT/Lean formal certificate check | BLOCKED (toolchains not available here) |
| SP1 compiled guest and genuine proof | BLOCKED (toolchain/configuration not available here) |
| SP1 public-value and verifier-key correspondence | NOT_RUN |
| Prufold code or theorem verification | BLOCKED (artifacts not supplied) |
| Full RLT-RV SDK integration | NOT_RUN |

Arithmetic evidence cannot be promoted to cryptographic proof evidence. The JSON records NOT_RUN for the cryptographic and kernel checks; the environment blockers are recorded in this report. A mock result is not offered as genuine evidence. This is RLT-RV research registered on its own branch, not a completed SDK backend integration.

## F05 — independent replay (Python 3.10+ and Git; no external Python dependency)

```sh
(
  set -euo pipefail
  W=$(mktemp -d)
  git clone --branch rlt-prufold-001a https://github.com/thinkthoughts/rlt-rv.git "$W"
  cd "$W"
  git checkout --detach 076949c47a40f19641dfc850d697e6c0cb6b3f26
  cd research/RLT-PRUFOLD-001A
  printf '%s  %s\n' \
    0e4fb1f4ce2783ed247dfb480150cf96ff9223737041556c348a1fe1986519c5 fibonacci_fixture.py \
    2e0d6b1c426209e974b5759f138926d758b0c6dd7c9e26f3a4f38afb913510fa fibonacci-evidence.json | sha256sum -c -
  python3 -I fibonacci_fixture.py > "$W/replay-a.json"
  python3 -I fibonacci_fixture.py > "$W/replay-b.json"
  cmp "$W/replay-a.json" "$W/replay-b.json"
  cmp fibonacci-evidence.json "$W/replay-a.json"
  sha256sum "$W/replay-a.json"
  python3 -c 'import json; print(json.load(open("fibonacci-evidence.json"))["summary"])'
)
```

No acceptance register update until independent run evidence is available.

## Meeting contribution and next gate

Show Anish one leading specification, an independently derived arithmetic relationship, two deterministic model runs, and 12 record controls. Ask what minimal shareable execution evidence Prufold could generate for this exact public computation and whether its independent verifier can bind the identified program, expected input, public output and execution context. RLT can independently examine the evidence; Prufold may in return attest an RLT-RV run. Do not assume this offer is accepted.

Next: prospectively register the real proving route (exact SP1 toolchain, guest ELF build provenance, proof kind, key and verified public statement; resource budget, local genuine mode, independent verifier, tampered statement/refusal tests). Any future GPU/network/paid service requires separate approval. Also consider an RLT or Lean formal certificate for the recurrence relationship within genuinely supported logic. No actual SP1 execution benchmark or cryptographic guarantee is established here.
