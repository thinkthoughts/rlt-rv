# RLT-OXI-001 O3 — Independent negative controls (registration 001)

Registered 2026-12-22 on `rlt-oxi-001-o3`, branched from the O2 closeout `5b8a95e`. Committed before any O3 harness code and before any checker read an O3 export. Implements the O3 gate of the [integration registration](RLT-OXI-001-INTEGRATION-REGISTRATION.md). Expected outcomes are literal values in the [roster](evidence/rlt-oxi-001-integration/o3/roster.json).

## Boundary

- Accepted O1 and O2 evidence, adapters, tests, fixtures, SDK and Studio stay byte-identical. New files are this page, later O3 pages, and `docs/evidence/rlt-oxi-001-integration/o3/`.
- [Specification v1.0.0](../spec/verification-outcomes.json) (`dc77329d…0c05ec0c`) is read, never extended.
- O3 imports nothing from the O1 or O2 control code. It has its own exports, fault injector and judge, and calls only the accepted adapters.
- A defect found in an accepted adapter is reported with a minimal case. Correcting it needs a separate registration.

## Controls

| Category from the O3 gate | Controls |
|---|---|
| Tampered report | T01–T06 |
| Missing declaration verdict | M01–M03 |
| Unsupported | U01, U02 |
| Timeout | X01, X02 |
| Execution crash | C01–C05 |
| Bad proof | B01 |
| Wrong statement | S01–S03 |
| Disallowed axiom | A01, A02 |
| Dependency-closure propagation | D01, and the closures of B01, M01–M03, U02 and C02 |
| Contradiction apart from coverage and environment | V01–V05 |
| Positive | P01, P02 |

"Live" controls run the real engines on O3's own exports. The others wrap a real engine run and alter its report, exit status or timing.

Four are **boundary controls** (T04, T05, T06, C04). They register that the adapter admits the input, and name what does expose it. A result matching the registration there is a documented limit.

## Execution correspondence is a separate record

Velvet 001A control C16 enters as E01 (core Lean) and E02 (the sealed Velvet theorem and run). The theorem is accepted by the kernels and must stay `PASS` / `agree_pass`. The run returns a value the theorem excludes, and that is recorded as `CONTRADICTED` in a study-local execution record. It is never a proof rejection, a kernel disagreement or a declaration outcome. E06 and E07 check that separation. This is a first exercise of [RV-DEV-013](https://github.com/thinkthoughts/rlt-rv/blob/main/BACKLOG.md); it implements nothing in RLT-RV itself.

## Sensitivity of the controls

Six single-line mutants (Q01–Q06) of a temporary copy of the accepted source must each be detected by the controls named in the roster. H01 and H02 check the judge and the seal.

## Fixtures

`fixtures/SHA256SUMS` fixes every source and export. Exports come from the `leanexport` shipped with Lean 4.35.0, format 3.1.0. `mutate.py` writes the two altered exports by text edit. Before registration they were read only by the accepted export reader, to count records and list axioms.

## Gates

1. Every control matches its registered outcome; a deviation is a FAIL and the expectation stays.
2. Incumbent gates on the same tree: O1 controls 46/46, O2 controls, the RLT-RV suite.
3. Developer backends must pass the accepted identity checks. The independent run uses the executables accepted under O1 and O2.
4. **Stop** at a pinned developer candidate for independent VPS acceptance. O4, SDK-004D, backend changes and a main merge need separate approval.

## Amendment 001, 2026-12-22, after the first complete run

[roster-amendment-001.json](evidence/rlt-oxi-001-integration/o3/roster-amendment-001.json) adds controls D02 and U03 and mutant Q07, registered before they were run. `roster.json` is unchanged, and U01, V05 and Q03 stay recorded as deviations. The harness compared detected mutants in list order; it now compares them as sets (Q06).
