# RLT-OXI-001 O1 — Comparison report admission correction registration 001

Registered 2026-12-20 before implementation. Diagnostic source is accepted SDK-004C `59a69fb58921a924491b4fefa4c448f4a4f4c8ed`. O0 is closed separately.

## Finding

The declaration-comparison adapter `src/rlt_rv/backends/engines.py` does not apply all report admission checks used by the stronger OxiLean single-proof adapter in `oxilean.py`. Controlled synthetic process results on the unchanged source demonstrate false PASS for target `simple_add` and its dependency closure. These are tests of RLT-RV's adapter, not evidence of a defect in either upstream proof checker.

| ID | Synthetic process result | Observed local / closure | Required |
|---|---|---|---|
| O1-P01 | Captured valid OxiLean report, exit 0 | PASS / PASS | retain |
| O1-P02 | Synthetic Nanoda known verified cells, exit 0 | PASS / PASS | retain mapping |
| O1-N01 | OxiLean input.sha256 does not match actual export | PASS / PASS | no PASS from unbound report; ERROR with diagnostic |
| O1-N02 | duplicate/conflicting verdict for target, later verified | PASS / PASS | no PASS from ambiguous report; ERROR with diagnostic |
| O1-N03 | valid-looking complete report but process exit 99 | PASS / PASS | no PASS from inconsistent execution; ERROR with diagnostic |
| O1-N04 | Nanoda unknown verdict text, all records | PASS / PASS | unknown is never verified; ERROR with native diagnostic |

Reproduction: `PYTHONPATH=src python3 PATH_TO/o1-diagnostic.py` from clean accepted source root. Script and exact output: [o1-diagnostic.py](evidence/rlt-oxi-001-integration/o1/o1-diagnostic.py), [o1-diagnostic.jsonl](evidence/rlt-oxi-001-integration/o1/o1-diagnostic.jsonl). Uses unittest.mock.patch to replace the subprocess response. The source checkout remained clean. Export digest `22744c602b038410155898c13fbacb9fa90a190bc7251ac57827a81c0277d6be`.

## Bounded implementation direction

- Register and test report identity, schema/shape, declaration uniqueness, known native verdict, and compatible process exit before issuing a PASS. Use existing strict report validation where appropriate, without coupling comparison to statement acceptance.
- Preserve missing-evidence behavior, timeouts, coverage differences, actual rejection, and valid Nanoda partial-abort prefix semantics where established by the existing contract. Malformed report/record is not evidence of proof rejection or an unsupported mathematical feature; retain diagnostics. Specify each negative-control expected outcome/subkind before changing code; wrong export identity is a report-admission failure, distinct from exporter incompatibility.
- Extend controls to malformed/duplicate Nanoda records, contradictory exit, malformed OxiLean shapes, and valid supported/refused/timeout/partial cases. Test changes against the exact pinned case plus relevant existing live/captured fixtures.
- Scope initially comparison reporting and tests only; if another path or interface needs a change, register the blast radius first. No modifications to native kernels, sandbox, old outcome spec, statement verification, version labels or SDK-004C evidence. Keep native source evidence distinct from same-export replay; no process exit alone as declaration PASS.
- Stop before O2 corpus expansion until O1 candidate is diagnosed, fixed, regression-tested, and independently accepted. No implementation change is made in this registration.
