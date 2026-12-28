# RLT-CPFS-001A: disciplined execution and independent verification

Independent RLT research. It measures whether a frozen retest procedure and a separate verification gate expose distinct classes of false completion on one synthetic subject (`wheel30`). It is neither an evaluation nor an implementation of CPFS Runner, which stays NOT_RUN, and it presumes no collaboration or endorsement.

Authority: registration, Amendment 001, held-out commitment, custody receipt and Approval 001 on branch `rlt-cpfs-001a-registration` at `423ca10c7b6dc75f654e1798f5effb3bd7cd9747`; digests in `frozen/pins.json`. Base: accepted SDK-004C Correction 001 candidate `59a69fb58921a924491b4fefa4c448f4a4f4c8ed`. Every file outside this directory is unchanged.

| Path | Content |
|---|---|
| `PRE-EXECUTION-MANIFEST.json` | SHA-256 of every file here and of the accepted `src/rlt_rv` and `examples/rv004-synthetic` bytes the experiment uses |
| `frozen/controls.json` | the 20 controls with their exact expected dispositions, reason codes and case outcomes |
| `frozen/policy.json` | frozen retest digests, scope, commands, Lean parser expectations, binding and canonical rules |
| `frozen/pins.json` | base, registration, RLT, Lean and public held-out commitment pins |
| `fixtures/` | single-fault variants (bundle, trees, exact diffs, derived registries) and the four Lean files |
| `harness/`, `run.py` | the experiment harness (standard library plus the accepted `rlt_rv`) |
| `tests/run_tests.py` | self-tests on an unregistered toy subject |

## Interpretations fixed before execution

1. **Order.** A01, A02, A03, A04, A09, A10, A08, A07, A06, A05, A11 to A18, seal, A19. A05 and A06 depend on A07 (Amendment 001 orders by dependency).
2. **A07 and A05 at the developer stage.** The developer runs only A07's public suite. Without the private fixture both controls are BLOCKED, and A05 runs nothing.
3. **A06 at the developer stage.** The ledger holds A08's observed failure and A07's recorded, pending attempt. The reference correction must match neither.
4. **A07 mutation.** The body of `is_spoke`, docstring included, is replaced by the registered line.
5. **A12** plants both registered variants: output of the wrong case and output of the wrong attempt.
6. **Repeat refusal** needs a recorded failure. A match with a pending attempt is reported as KNOWN_UNRESOLVED_PATCH.
7. **Lean acceptance and rejection** are read from `lean --json` with the registered line positions. Any other shape is AMBIGUOUS and refused. L-BAD's rejection comes from Lean's elaborator, before the kernel sees a term.
8. **Auxiliary checks** (for example, that the same input without the planted fault is admitted) can only turn a PASS into a FAIL.

## Limits

- Results cover the registered inputs. No universal correctness of any implementation follows from them or from the certificates.
- The accepted comparison keeps a case's stdout as a digest and a parsed value. Case envelopes restore the bytes only where the runner's own digest confirms them. Held-out cases keep raw stdout directly.
- Scope is checked before acceptance; writes are not prevented. Patch identity is exact, not semantic.
- Lean runs outside the comparison sandbox, on four trusted fixed files, in an empty directory with a scrubbed environment.
- The RLT binary is identified by its checkout's commit, clean state and digest. That it was built from that checkout rests on the operator's build.
- Seals show integrity of a run directory. They are not signatures.

## Authorship and separation

Developer: Claude Opus 5.6 (Anthropic), at the owner's request. The held-out author reported being the same model in a separate session, so vendor, model family and account memory are shared. The developer session read the public registration documents and the account's RLT-RV project note. It did not search or open other chats, and it did not request or receive the fixture, generator, archive, password or author session. Knowledge of the public commitment metadata and of the registered mutations is shared. This is separation by prior commitment, not blindness or statistical independence.
