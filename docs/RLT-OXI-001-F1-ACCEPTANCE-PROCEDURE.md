# RLT-OXI-001-F1 — Independent acceptance procedure

Operator: Dan Hawkley, on the VPS, as an ordinary user. **Run this after the O3 acceptance.** It takes about two minutes, builds nothing, and reads the O3 output in place of repeating it.

## What each run covers

| | O3 acceptance | F1 acceptance |
|---|---|---|
| Subject | candidate `6ade33b8d33a1db161bf11f9bbe7f362f69d01d7` | candidate `bbe3894b4a43793d12ae6f3d785caa7b1c596d4c` |
| Runs | 50 O3 checks, O1 and O2 controls, 285-test suite | 25-level fuel sweeps on small exports, seven negative controls |
| Shared evidence | produces U01, V05 and Q03 | reads U01 from the finished O3 run (stage A03) |
| Toolchains | Lean 4.35.0, Rust 1.97.0, both Nanoda builds | the accepted OxiLean executable only |

## Run

```sh
git clone -b rlt-oxi-001-f1 https://github.com/thinkthoughts/rlt-rv f1 && cd f1
git checkout bbe3894b4a43793d12ae6f3d785caa7b1c596d4c
export RLT_SDK_OXILEAN_VERIFY=… RLT_SDK_OXILEAN_PROVENANCE=…     # the pair accepted under O1
F1_CANDIDATE=bbe3894b4a43793d12ae6f3d785caa7b1c596d4c O3_OUT=<your O3 output directory> \
  sh docs/evidence/rlt-oxi-001-integration/f1/acceptance.sh ~/f1-acceptance
```

## Reading the result

| Stage | PASS means |
|---|---|
| A01-IDENTITY | clean candidate; registrations are ancestors; every file of the O3 evidence head is unchanged |
| A02-EXECUTABLE | digest recorded, with a note when it differs from the O1 executable |
| A03-O3-RESULT | the O3 seal and verdict verify, exactly U01, V05 and Q03 deviate, and all U01 rejections start at `Quot` with `Eq` resource-limited |
| A04-INVESTIGATION | H1 to H4 and X1 are identical to the developer record |
| A05-CRITERIA | the uncorrected baseline is identical: K1 to K3 fail as registered, N1 to N7 hold, W0 to W4 discriminate |

`F1_ACCEPTANCE=PASS` accepts the **finding, its root cause and its criteria** on the uncorrected build. It accepts no correction. Without `O3_OUT` the verdict is `INCOMPLETE`.

A mismatch in A04 or A05 on another machine is itself a finding: fuel is documented as deterministic. Keep the output directory and compare `investigation.json` with the committed copy.

## Decisions for the reviewer

1. Accept the root cause and the criteria K1 to K5 with N1 to N7, or amend them.
2. Choose where a correction would be made: OxiLean's replayer, or an RLT-RV adapter rule with its own registration.
3. Decide whether the finding is reported upstream. Nothing has been sent.

Developer rehearsal: PASS from a fresh clone as an ordinary user, reading the developer's own O3 run. That rehearsal is developer evidence.
