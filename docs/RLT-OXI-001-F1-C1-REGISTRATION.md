# RLT-OXI-001-F1-C1 — Native replayer correction: registration

Registered 2026-12-22. **State: REGISTERED, BLOCKED. No corrected build exists and no OxiLean source is changed.** Dan Hawkley chose the native replayer as the place for a correction on 2026-12-22.

## Conditions before implementation

1. O3 has its independent VPS run and Dan's ruling on U01, V05 and Q03.
2. F1 is independently accepted: root cause, K1 to K5, N1 to N7.
3. Dan approves this registration for implementation.

If F1's acceptance changes a finding or criterion, this registration is amended first.

## Subject

| | |
|---|---|
| Source | OxiLean 0.1.7, `906967a92fe89636fbf6c03b4baba748c0d30345` |
| File | `crates/oxilean-export/src/replay.rs`, `Replayer` only |
| Branch, once approved | `rlt-oxi-001-f1-c1` in `thinkthoughts/oxilean`, from that commit |
| Accepted executable | `47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575`; it stays the accepted backend |

A corrected build is a **new subject** with its own source, digest and provenance record. O1, O2, O3 and F1 stay verdicts of the uncorrected build. U01, V05 and Q03 stay recorded as deviations.

## The rule

> When setting up quotients fails, `Eq` is absent from the environment, `Eq` is in the deferred set, and `Eq` is outside the rejected set, the quotient record is `Unsupported` with the existing feature `DEFERRED_DEPENDENCY`, and its name joins the deferred set. In every other case the outcome stays as it is.

| Part of the rule | Why it is there |
|---|---|
| after the failure | a record that the kernel accepts today keeps its verdict |
| `Eq` absent from the environment | an `Eq` of the wrong shape is present, and its rejection is genuine |
| in the deferred set | separates "ran out of resources" from "missing from the file" |
| outside the rejected set | a declaration that was also rejected keeps its rejection |
| name joins the deferred set | dependents then follow through the existing cascade |

**A tempting variant is refused in advance:** treating `Eq` as *mentioned* by every quotient record. The existing cascade blocks a mentioned name even when the environment holds it. In a file with `Eq`, `Eq` again, then `Quot`, that variant would turn a verified `Quot` into a rejected one. Control C2 catches it.

## Allowed change

The rule above in `Replayer`, its comments, and new tests in `crates/oxilean-export`. `oxilean-kernel`, the reader, the command line, outcome names, output format, exit codes and defaults stay byte-identical. So do the stateless entry points `replay_decl` and `replay_quot`, which keep no record of earlier failures. RLT-RV, its adapters and specification v1.0.0 stay as accepted.

## Criteria

Inherited unchanged from [registration 002](RLT-OXI-001-F1-CRITERIA.md): **K1 to K5** and **N1 to N7**. For the corrected build all of them must hold. New here:

| Id | Case | Uncorrected build, predicted | Corrected build, required |
|---|---|---|---|
| C1 | `Eq` deferred by a route other than fuel (an oversized record), as a Rust test | `Quot` rejected | `Quot` and dependents unsupported |
| C2 | `Eq`, `Eq` again, `Quot`, at the default fuel | verified, rejected, verified | the same |
| C3 | the same file with the first `Eq` over budget | unsupported, rejected, rejected | the same |
| C4 | `Eq` ill-formed (N3) | rejected, with its current message | the same verdict and message |
| C5 | every fixture and all O2 and O3 exports at the default fuel | output recorded | byte-identical output |
| C6 | source difference against the subject | none | only the allowed files |
| C7 | the O3 study with the corrected executable, recorded as a separate run | U01, V05 and Q03 deviate | U01 and V05 as O3 registered them; Q03 is judged by its own registered text; the original run is unchanged |
| C8 | two clean builds on one machine | not run | same digest, or the difference explained before acceptance |

Any verdict that moves in a direction other than `rejected` to `unsupported` stops the work.

## Mutants to build once implementation is approved

| Id | Altered rule | Must be caught by |
|---|---|---|
| M1 | every quotient setup failure is unsupported | N1, N2, N3, N7 |
| M2 | the "outside the rejected set" part is dropped | C3 |
| M3 | `Eq` treated as mentioned by every quotient record | C2 |
| M4 | `Quot` is unsupported and its name is left out of the deferred set | K1 |
| M5 | the "in the deferred set" part is dropped | N1, N7 |
| M6 | the quotient record is reported as checked | K1, N1 |

## Stop line

This registration and its baseline on the unmodified build. Implementation, an issue or pull request upstream, a change of accepted backend, O4 and SDK-004D are outside it.

## Baseline, 2026-12-22, after the registration was committed

Unmodified OxiLean, [recorded output](evidence/rlt-oxi-001-integration/f1/c1/baseline.json). **The three predictions that can be measured without building anything held:**

| Id | `Eq`, second `Eq`, `Quot` | |
|---|---|---|
| C2 | verified, rejected, verified | so the variant refused above would withdraw a verified result |
| C3 | unsupported, rejected, rejected | |
| C4 | `Eq` rejected, `Quot` rejected with "`Eq` must be declared …" | from the N3 file, where `Eq` is ill-formed |

C1 needs a Rust test and is unmeasured. K1 to K4 and N1 to N7 are measured in F1.

## Amendment 001, 2026-12-22

- **C5:** OxiLean prints the time each declaration took, so raw output differs between any two runs. C5 compares the output with those times removed.
- **C7:** Q03 is expected to deviate again. Its cause is a mutant that D01 cannot detect, and it is unrelated to quotients.
