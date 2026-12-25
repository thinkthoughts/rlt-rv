# RV-DEV-017: developer evidence

2026-12-24. **Developer candidate, awaiting independent acceptance.**

| Pin | Value |
|---|---|
| Accepted base | `5b8a95e3541be478cee18e3a52305681daa41641` |
| [Registration](RV-DEV-017-REGISTRATION.md), pushed before any code | `0f57dd4eae6c880246a530a71ba0fc468b31f713` |
| **Candidate** | `1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a` |

An axiom named `propext` that states something else no longer passes, by either route. 177 source lines were added, of at most 260.

## Results

| Check | Result |
|---|---|
| Rule controls, stand-in backend that accepts everything | 32 of 32 |
| Behaviour controls | 13 of 13 |
| Mutants caught | 15 of 15 |
| Python 3.13.18 and 3.10.20 | byte-identical [results](evidence/rv-dev-017/results.json) |
| **Rule controls with pinned OxiLean** | **26 of the 29 that can run there; 3 deviations below** |
| Accepted RLT-RV suite | 290 run, OK: the 285 of the base with the same results, and 5 new ones |
| Accepted SDK suite | 139 run, OK, same result for every test |
| Accepted Studio suite | 54 run, OK, same result for every test |
| Acceptance procedure, fresh clone, ordinary user | [PASS](evidence/rv-dev-017/rehearsal/stages.tsv), all 8 stages. A rehearsal by the developer |
| [Earlier results](RV-DEV-017-HISTORY.md) | none found affected; some unchecked |

## Deviations with OxiLean

| Control | Registered | Observed |
|---|---|---|
| NE04, NE08: counterfeit `Quot.sound` | FAILED on the axiom, `NOT_ESTABLISHED` | OxiLean rejects the axiom itself first: `PROOF_REJECTED` |
| NE11: axiom under a quoted name | FAILED, `NOT_ESTABLISHED` | OxiLean refuses the name: `INVALID` |

**All three still refuse a pass.** With the stand-in they behave as registered, which shows that the correction works without OxiLean's help. The [record](evidence/rv-dev-017/results-oxilean.json) keeps both values.

NE09, NE10 and NE13, and the shuffled form of CA04, run with the stand-in only, because OxiLean refuses files of that shape.

## Departures after the registration

1. **The first pin failed its rehearsal.** `2552cbce6f2f5651d0a841219979656a49ade66f` was published, and then stage S06 [failed](evidence/rv-dev-017/rehearsal/first-pin-stages.txt). Four compatibility controls (KO01, KO02, KO03, KO06) compare with the accepted base through Git, while the accepted `scripts/replay.sh` tests a copy that has no history. The second pin skips these four there, and says why. Five lines of the test file changed; the source is identical. Stage S04 always runs all 13 and never skips.
2. **Fixtures changed.** Lean gives an unnamed binder a hidden name that contains the module's name, so two files that should state the same axiom differed. `Wish`, `WishDeclared` and `WishOther` now name the binder. The control and its expected result are unchanged; the checksum list was updated.
3. **One hardening beyond the registration.** The identity reader checks that it reads the bytes with the registered SHA-256, since the file could change after the first check. An extra test covers it, outside the 45 controls.

## Acceptance

As an ordinary user, on Linux with git, Python 3.10 or later and network for pip:

```sh
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv
git checkout 1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a
C017=1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a sh docs/evidence/rv-dev-017/acceptance.sh ~/rv-dev-017-out
```

- Set `RLT_SDK_OXILEAN_VERIFY` and `RLT_SDK_OXILEAN_PROVENANCE` to the accepted OxiLean build to include stage S05. Without them the verdict is `PASS_WITHOUT_OXILEAN`.
- Allow about 20 minutes, nearly all of it for the accepted suite.
- `PASS` means that the recorded results reproduce, with the three deviations.
- The Studio suite is outside this procedure.

A reviewer should also write a counterfeit axiom of their own, since every fixture here has the same author as the code.

## Limits

- **The same developer wrote the correction, its controls and its tests.** The OxiLean used here was a developer build of the pinned source.
- **A2 stays open and has a demonstrated effect.** When `String.ofList` rests on `sorryAx`, a theorem about a string literal still gets `VERIFIED_PASS` with "axioms: none". [RV-DEV-018](https://github.com/thinkthoughts/rlt-rv/blob/6e07ebea516165b0c1a298c616eb5fc35df7f40f/docs/RV-DEV-018-REGISTRATION.md) covers this.
- An axiom permitted by name alone, those of `native_decide` included, now gives `UNRESOLVED` until its identity is registered.
- The export is read a second time when a theorem rests on an axiom. On a 239 MB file the identity reader alone needed 2.7 GB of memory.
- Code outside the adapter that compares axiom names is unchanged.
- An identity says which axiom it is. Whether to accept that axiom remains the operator's decision.

## Standing

No VPS work, merge or release. Accepted branches are unchanged. **RV-DEV-016 stays unimplemented until this correction is independently accepted.**
