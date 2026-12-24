# RLT-RV-006B: acceptance record

Opened 2026-12-23, before any replay result was received. **All three parts are pending or open.** Each part is decided separately, and none implies another.

Candidate: `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e`

| Part | Question | Decided by | Status |
|---|---|---|---|
| **1. Reproduction** | Did an independent run give the candidate's registered results? | David's replay | PENDING |
| **2. Registered scope** | Is the candidate accepted for what it registered, and no more? | Dan | PENDING |
| **3. Termination semantics** | Is the defect in [finding 001](RLT-RV-006B-FINDING-001.md) resolved? | A later correction or decision | **OPEN** |

## Part 1: what the replay has to show

| Item | Expected | Received |
|---|---|---|
| Candidate commit | `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e` | |
| Stages S00 to S08 | nine lines, each `PASS` | |
| Verdict line | `RLT_RV_006B_ACCEPTANCE=PASS`, exit 0 | |
| `results.json` | SHA-256 `baf64f2ee43390d6005996a188b176c9ba909fad6f3412e736b9d7489b28e574` | |
| Suites | RLT-RV 304 run, SDK 139 run, both OK; skips listed | |
| Digest of the run's `SHA256SUMS` | recorded as received; it differs between runs because logs hold times | |
| Machine, account, Python version, date | as reported | |
| Evidence state | *reported by the operator*, or *archive received and inspected* | |

A failed or partial run is recorded as it is.

**What a pass means:** the candidate behaves on another machine as it did here. **What it leaves open:** part 3. No registered control tests termination semantics, so a faithful replay reproduces the defect too.

## Part 2: the scope that can be accepted

- `CONTRADICTED` when a recorded run gives a value that an accepted theorem excludes, by the operator's reading of that theorem.
- `NOT_ESTABLISHED` when a registered condition is missing.
- Termination evidence bound by name to the same program, theorem, contract mode, proof document and case.
- Axiom classes by name. Refusal of altered or malformed records.
- `CONSISTENT` only with the meaning given in finding 001.

**Outside this scope:** independently established termination, the truth or origin of a recorded run, and a check of the operator's reading.

## Part 3: open

Parts 1 and 2 leave this part open. Any summary of 006B's acceptance names it.

## Wording for summaries

> 006B candidate `8ca8ed8`: reproduction [result]; registered scope [decision]; termination-semantics defect (finding 001) open.

## What follows for 006C

Dan approved 006C with [amendment 001](RLT-RV-006C-AMENDMENT-001.md) (`36fdfbfafd19f28937282f2b0852a8099a9f29f9`) as the revised registration on 2026-12-23, conditional on independent acceptance of 006B. He confirmed:

- a contradiction seen only in a recorded run gives `INCOMPLETE`;
- `FAIL` requires a contradiction reproduced independently against a checked theorem.

This matches rules KA4 and KA5 as registered, so the amendment needs no change.

The condition is read here as parts 1 and 2, with part 3 carried forward as an open finding. **006C stays unimplemented until Dan confirms acceptance.** RV-DEV-013 stays open in every case.
