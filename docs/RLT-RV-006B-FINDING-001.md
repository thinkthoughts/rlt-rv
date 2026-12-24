# RLT-RV-006B: finding 001, termination semantics

2026-12-23. **Negative finding, OPEN. Material.** Recorded at Dan's direction. Concerns candidate `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e`, which stays unchanged.

## Finding

**006B does not establish termination.** It checks that a theorem offered as termination evidence is proved and that its statement *names* the program. It never checks that the statement says the program terminates.

| Offered as termination evidence | Result of 006B |
|---|---|
| `O3.stuck i = none`: the program never returns | `CONSISTENT` |
| `RLT.Case.unused ≠ some 0`: says nothing about termination | `CONSISTENT` |
| `O3.count 5 = some 5`, for a case the operator labels input 7 | `CONSISTENT` |

Both kernels accept these theorems. The runs in the probe are synthetic. [Probe](evidence/rlt-rv-006c/amendment-001/termination_probe.py), [output](evidence/rlt-rv-006c/amendment-001/termination-probe-8ca8ed8.txt).

## Reach

| 006B result | Affected |
|---|---|
| `CONSISTENT` | **Every one.** Each rests on the operator's reading that the named theorem means termination for that input |
| `CONTRADICTED` | Unaffected. Rule X4 decides before termination is considered |
| `NOT_ESTABLISHED` | Unaffected |

Withdrawing termination from all 216 rule inputs changes 4 of them, which are all the `CONSISTENT` ones. The registered controls that expect `CONSISTENT` are C04, C07, C15 and L03. Their theorems do state a returned value, by reading; 006B itself does not check this.

## Where the defect lies

- **In the registration as well as the code.** Amendment 001 of 006B asked for a statement that names the program. The code does what was registered.
- **No registered control tests it.** T08 covers a theorem that names *another* program. All 65 controls and 16 mutants pass with the defect present, so a passing replay reproduces it.
- **It was disclosed too weakly.** The result's limits say that the meaning of the termination theorem is the operator's reading. The result also prints `"used": true` for the evidence, which reads as stronger than that.

## How to read 006B until this is resolved

- `CONSISTENT` means: the listed runs agree with an accepted theorem, **and the operator states that termination holds**.
- 006B is not a termination-sound correspondence checker, and its results are not evidence of independently established termination.
- This wording takes precedence over the section "Termination evidence" in the 006B evidence report.

## Resolution

006C registers a check of the statement's shape and input (rule KA8, controls BA01 to BA16, mutant MA06). It would withhold `CONSISTENT` in RLT-RV's integrated path.

**That leaves the standalone command as it is.** 006C keeps 006B's files byte-identical, so `python -m rlt_rv.execution` would still report `CONSISTENT` in the three cases above. Closing this finding needs one of:

1. a corrected 006B candidate, with its own registration and acceptance; or
2. a decision that the standalone command stays limited, with this finding attached to it.

Either is Dan's decision. The finding stays open until then.
