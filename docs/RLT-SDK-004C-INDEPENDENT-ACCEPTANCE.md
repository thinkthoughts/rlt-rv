# RLT-SDK-004C — Independent VPS acceptance (Correction 001)

Recorded 2026-12-20 from Dan Hawkley's supplied VPS terminal transcript. This is an operator-reported execution record, not a separately authenticated raw log. The sealed archive has not yet been retrieved or revalidated by the recording assistant.

- Candidate: `59a69fb58921a924491b4fefa4c448f4a4f4c8ed` (registered tree `4d5fc6bd1f74619908379237ed48744566dda67e`).
- Developer evidence head: `f18b116f2e34b3b189e054f7d18cfc65eca85ac6`.
- Registration: [Correction 001](RLT-SDK-004C-CORRECTION-001.md); [developer evidence](RLT-SDK-004C-CORRECTION-001-EVIDENCE.md).
- Operator/host: dan@srv838187.
- Fresh checkout and run directory: `/home/dan/rlt-sdk-004c-c1.0eotXH`, source `source/`, acceptance `acceptance/`, procedure controls `procedure-controls/`. Consoles: `acceptance.console`, `procedure-controls.console`.

## Reproduction

Detached checkout of the exact candidate from `rlt-sdk-004c-semantic`. Reused the SDK-004B VPS acceptance infrastructure at `$HOME/rlt-sdk-004b-c1.XcRgDj`: kernels in `acceptance/kernel`, browser environment in `acceptance/browser/environment`, explicit OxiLean executable/provenance in `oxi-build/`, pinned and patched Nanoda in their respective directories. Used the registered `scripts/backend-free-path.sh` helper to replace ambient `$HOME/.local/bin` with backend-free links. No changes to the candidate, its registered roster or gate criteria were reported.

Run the pinned `scripts/sdk004c-acceptance.sh OUT` with those environment variables and no partial-stage or interpreter overrides. Then run `docs/evidence/rlt-sdk-004c/correction-001/procedure-controls.sh WORKDIR KERNELS CANDIDATE_PYTHON BASELINE_PYTHON`, supplying the five FAKE_SRC_* variables from the new run's controls, probes, versioned probes, mutants and 004B controls as specified by that script.

## Reported independent result

**28/28 stages PASS; exit 0; 0 failed, open or missing; seal VERIFIED; 158 sealed files.** All C0-C7 stage records passed, including candidate controls, original/versioned probes, legacy replay/workspaces/CLI/interfaces, policy identity, B1-B5, mutants, wheels and offline install, RV/SDK/Studio suites, absent and named-present backends, browser and identities. The finalizer reported complete seal coverage and matching recomputed summary.

Manifest SHA-256: `4fc018bd712fa6895e215a2feca3cb754b5972d8cdfe2a92de5b6f110cf807ea`.

**46/46 procedure negative controls PASS; exit 0**: C-01–C-14, R-01–R-11, S-01–S-13, I-01–I-02, E-01–E-06. In particular the procedure refused dirty source, changed roster/policy/unchanged files, wrong kernel pins/digests, malformed or contradictory records and seals; partial runs remained INCOMPLETE.

## Disposition and limits

Registered execution acceptance satisfied on the basis of the independent operator report. Raw evidence transfer and independent archive verification are outstanding; no assertion of cross-host binary identity, universal correctness, or authenticated operator identity is made. The original developer evidence and earlier failures remain unchanged. SDK-004D and deployment remain out of scope. Main promotion is separate: the current main contains a distinct roadmap/backlog history and must not be overwritten or treated as a fast-forward. Next development priority is RLT-OXI-001 after the acceptance evidence is archived and the integration decision is resolved.
