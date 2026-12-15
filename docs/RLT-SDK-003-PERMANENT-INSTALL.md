# RLT-SDK-003 — permanent installation

December 15, 2026. Summary of operator-provided terminal transcript, not authenticated raw log.

Accepted candidate f4669d152f37c38148eb3c63d69d9adda66cc3c5. Independent acceptance record 67d12bd90b437d4f88d1dc9d1217390bc51b6423.

## Operational state

SDK 0.1.0.dev2 active via ~/.local/bin/rlt-sdk and rlt-rv. Installed prefix ~/.local/share/rlt-sdk-dev2; previous dev1 prefix ~/.local/share/rlt-sdk retained intact. Offline install using accepted wheels and local RLT repository, cached crates, Rust 1.97.0, Python 3.10.12. Kernel pin 06763c72114953a9b1f2251b8e7d993aae9674a6; installed executable SHA256 cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87. Manifest source commit f4669d152f37c38148eb3c63d69d9adda66cc3c5, tracked clean, generated certificates true. RV runtime evidence label remains 0.4.0; distribution 0.4.0+sdk003.

All acceptance manifest entries checked before installation. Three generated certificate manifests match. Doctor --verify-lib before and after activation: 15 OK, zero failures/warnings. 35 demonstration matches, no mismatch or skip. RV004 digest unchanged.

Strict self-correspondence fixture: 38 declarations identical, result SHA256 e539a3c2ebfaa06c5c33d32f172c9fa0287d41794056e0b27b3968c1ab7f0699. Saved-result check establishes schema/digest/status consistency only, not export replay or proof validity.

Both explicit Nanoda variants AS_REGISTERED on seven fixtures. Pinned result e43e633a94594d3a2b5a634c395d487f21518005c714cd764ca4ef90a2056a57; patched-candidate result a03a79d5971eaa4186b63e150c3d3d42ca7f66c11c8d5b0cd836e62b8c5b5005. OxiLean available at accepted provenance. Existing default Nanoda harness lacks nanoda-provenance.json; identity not established despite doctor reporting OK. Explicit tested builds remain in ~/rlt-sdk-003-acceptance.Oedt2K. Patched candidate not selected by default.

## Rollback and limitations

Restore command links to ~/.local/share/rlt-sdk/venv/bin/{rlt-sdk,rlt-rv} if needed. Neither prefix moved. Public command links were switched separately from installer's recorded private dev2/bin links; restore public links before uninstalling dev2. Fresh-login PATH not verified by this transcript. Raw log ~/rlt-sdk-003-install.log. Dev1 219M, dev2 220M, 13G free at completion. No default branch merge or package publication.

Next: SDK-002 research workspaces on accepted SDK-003 ancestry. Preserve structural correspondence and proof replay as distinct evidence.
