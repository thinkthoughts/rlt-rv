# RLT-PRUFOLD-001B — guest compiler acquisition record

2026-12-30. B01 follow-up to a0df1efae402b82c5fab2f8234d4ddb223f4920a. Dan Hawkley supplied a VPS terminal transcript of the official GitHub release API. This is operator-reported metadata; no independent authentication or source reproducible-build check is claimed.

| Item | Reported |
|---|---|
| Repository | succinctlabs/rust |
| Release | succinct-1.100.1-64bit |
| Asset name | rust-toolchain-x86_64-unknown-linux-gnu.tar.gz |
| Asset ID | 902705209 |
| State | uploaded |
| Size | 400826032 bytes |
| SHA-256 | 3177f1ad2f5d8fe2e6191a89f5d2a7e34086454a044e4bc0a522214381057dd6 |
| Reported uploader | github-actions[bot] |
| Created | 2026-12-18T19:38:53Z |
| Updated | 2026-12-18T19:39:09Z |
| Metadata | https://api.github.com/repos/succinctlabs/rust/releases/assets/902705209 |
| Download URL | https://github.com/succinctlabs/rust/releases/download/succinct-1.100.1-64bit/rust-toolchain-x86_64-unknown-linux-gnu.tar.gz |

This matches the tag and target asset name selected by the pinned SP1 CLI source (7534b7c89e2747b42a2b989abc9c2a7518118ab8). The digest binds downloaded bytes to the operator-reported publisher metadata, not independently proven compiler correctness, provenance of its build dependencies, or absence of malicious code. No alternative version permitted without registered deviation.

## Staging

1. Download exact release asset into a fresh user-owned workspace, no sudo or execution of downloaded code. Verify exact byte size and SHA-256 against the values above; stop on either discrepancy.
2. List archive members and inspect entry layout, types, symlink/hardlink targets and path containment before extraction; no execution or installation at this point.
3. Obtain operator approval to extract the authenticated archive into a fresh dedicated directory and link the alias succinct only if it is not already installed. Do not change default host toolchain, install cargo-prove or use the general updater. Record compiler version, sysroot, target list and compiler executable SHA-256; these are compiler identity checks rather than a compiler correctness proof. If the archive structure does not match expectations, stop and inspect.
4. Before B02, resolve exact host compiler and dependencies, seal wrapper, commands, resource budget and lock evidence. No proof execution at this acquisition gate.

B01 metadata identified; binary download and install NOT_RUN. B02 onward NOT_RUN. Installation approval remains unresolved until Dan explicitly authorizes it or chooses to execute the installation step after the staging inspection.
