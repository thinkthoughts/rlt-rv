# RLT-OXI-HTT-001 — first increment checkpoint

User-operated VPS transcript, evidence `/home/dan/rlt-oxi-htt-001-vps.KuHjOU`. Executed the SHA-256-verified stage-1 script at commit `45edc5933b3ae8f45deafb5efb936618273ce5e0`. Evidence archive has not yet been received or independently inspected.

- Sealed reproducer and checker binary digests matched; tracked checkout diff exit 0.
- Cross-version non-strict replay exit 1; exact 554 verified / 1 rejected / 0 unsupported and direct TypeMismatch diagnostic SHA-256 `9cb88af25396d80896c26739024b1bda55863a295cbaf2030fa2cdb62690a0cc` reproduced.
- Strict cross-version replay exit 2, explicitly identifying Lean version and githash mismatch: PASS for the registered input-policy control.
- Exact installed Lean 4.37.0-rc1 binary version and commit confirmed; matched native fixture compilation exit 0.
- Matched export exit 1, with an incompatible Init.olean header at the installed Lean 4.37.1 path. The replay stopped as expected. No matched checker execution occurred. This is a toolchain-resolution block, not an independent proof rejection. The initial harness selected the absolute pinned executable but did not bind the subordinate Lean lookup or sysroot to that same toolchain.

Retry only the matched fixture in a new disposable evidence directory. Verify the initial evidence seal; preserve its bytes and do not modify its logs. Explicitly set ELAN_TOOLCHAIN to leanprover/lean4:v4.37.0-rc1, prepend the exact toolchain bin directory to PATH, set LEAN_SYSROOT to the corresponding prefix, and verify lean --print-prefix before rebuilding and exporting unchanged fixture source. Confirm the genuine export header before strict checker verification. No modifications to the checker, original NDJSON, pinned toolchains, HTT, or registered gates. No upstream report authorized. Final adjudication remains open.
