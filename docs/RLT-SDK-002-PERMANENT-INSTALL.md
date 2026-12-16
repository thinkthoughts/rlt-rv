# RLT-SDK-002 — permanent dev3 installation

December 15, 2026. Operator transcript-derived record.

Candidate 2fb24b8c2b3150ac612f8886c04bb2c77f4a9919; independent acceptance record 39de61b944f96163b225ef99ac7800e5e8da59dc. Both nested SDK-003 and SDK-002 SHA256SUMS verified after acceptance. 36 PASS, 0 FAIL, 0 NOT_RUN, 18 recorded skips. 12 GB available before installation.

Installed offline using accepted wheels and local RLT repository, cargo --offline, network namespace. Prefix ~/.local/share/rlt-sdk-dev3, private bin directory bin/. RLT pin 06763c72114953a9b1f2251b8e7d993aae9674a6, executable SHA256 cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87 (matches dev2), Rust 1.97.0, Python 3.10.12. All three generated certificate manifests matched. Doctor and doctor --verify-lib passed without failures or warnings. Default demo 23 MATCH, 0 MISMATCH, 0 SKIPPED; D5–D7 require --allow-exec and were not run in this activation check. Workspace help listed 14 commands. Public rlt-sdk and rlt-rv symlinks switched to dev3 venv/bin; final rlt-sdk --version confirmed dev3. Earlier prefixes retained for rollback. Installer log ~/rlt-sdk-002-install.log.

OxiLean identity established; ambient old Nanoda executable still lacks nanoda-provenance.json, so its identity remains unestablished. Accepted experiments used explicitly identified builds. Fresh login PATH and final disk space not checked. Restore public symlinks to dev2 before uninstalling dev3; installer manifest tracks private links only. No package publication or main merge.
