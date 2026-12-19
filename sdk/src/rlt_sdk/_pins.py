"""Pinned identities of the software this SDK drives (RLT-SDK-001).

Changing a pin is a deliberate act: it requires re-running the consolidated
acceptance (sdk/scripts/acceptance.sh) and recording the result.
"""

SDK_VERSION = "0.1.0.dev4"

# thinkthoughts/rlt, branch rlt-agent-001: the registered RLT-SDK-001 baseline.
# Rust sources are identical to 5b89f97 (the RLT-RV-004 audit pin); 06763c7 adds
# only the AG-F02 acceptance-script fix and documentation.
RLT_REPOSITORY = "https://github.com/thinkthoughts/rlt"
RLT_COMMIT = "06763c72114953a9b1f2251b8e7d993aae9674a6"
RLT_TOOLCHAIN = "1.97.0"

# rlt-rv distribution this SDK release is tested with (installed from the same checkout).
# rlt-rv keeps the evidence version 0.4.0 (rlt_rv.__version__): it is written into result bindings, and the
# committed Euler fixture and the RLT-RV-003/004 results must stay as they are. The distribution carries a
# local version label, so a wheel of this code is never mistaken for the 0.4.0 installed before it.
RLT_RV_VERSION = "0.4.0"
RLT_RV_DISTRIBUTION = "0.4.0+sdk004b"

# Versioned interchange formats the SDK reads and writes.
CLAIM_FORMAT = "rlt-claim/1"
AUDIT_FORMAT = "rlt-audit/1"
EXPERIMENT_FORMAT = "rlt-rv/experiment/v1"
SDK_RESULT_FORMAT = "rlt-sdk/result/1"
INSTALL_FORMAT = "rlt-sdk/install/1"
CORRESPONDENCE_FORMAT = "rlt-rv/correspondence-result/1"
OUTCOMES_FORMAT = "rlt-rv/declaration-outcomes/1"
WORKSPACE_FORMATS = "rlt-ws/*/1"  # RLT-SDK-002, one schema per format in rlt_sdk/workspace/schemas
NANODA_REGRESSION_FORMAT = "rlt-rv/nanoda-regression/1"
# The optional Nanoda comparison engine's pins (commit, tree, candidate patch) live in rlt_rv.backends.nanoda.

# Prover ceilings published by the rlt-claim/1 schema (discovery bounds).
DISCOVERY_CEILINGS = {"depth": 12, "rounds": 1000, "nodes": 200000, "witnesses": 1000, "budget": 10000000}

# ---- RLT-OXI-001: optional independent Lean-export verification backend (OxiLean) ----
# Optional: nothing above depends on it, and the SDK installs and verifies without it.
# Identity of the registered build (the executable digest is recorded per installation in
# its build provenance, written by rlt-oxi-001/baseline.sh of thinkthoughts/oxilean).
OXILEAN_REPOSITORY = "https://github.com/thinkthoughts/oxilean"
OXILEAN_SOURCE_COMMIT = "906967a92fe89636fbf6c03b4baba748c0d30345"  # = cool-japan/oxilean 0.1.7 tree
OXILEAN_HARNESS_BRANCH = "rlt-oxi-001"
OXILEAN_VERSION = "0.1.7"
OXILEAN_LEAN4EXPORT_COMMIT = "0b77e12952ad39077d80d8bd6b66d601f225c321"  # Lean v4.37.0-rc1 bin/leanexport
OXILEAN_CARGO_LOCK_SHA256 = "7a4e22b0d38ae539912aac04c33d82465f021f342ac673616ee5bc5e365c6a13"  # RLT-generated
OXILEAN_RUST_TOOLCHAIN = "1.97.0"
# Reference digest of the release executable built from the above with rustc 1.97.0 on
# Linux x86_64 (path-remapped). Informational: identity is enforced against the local
# build provenance, which must record the source, lockfile and toolchain above.
OXILEAN_REFERENCE_EXECUTABLE_SHA256 = "f6b543187edb1b40e02c5aaafc1b7cbf1d4f66ec239c33b861681e7103084ab0"
LEAN_BACKEND_REQUEST_FORMAT = "rlt-rv/lean-backend-request/1"
LEAN_BACKEND_REPORT_FORMAT = "rlt-rv/lean-backend-report/1"
LEAN_STANDARD_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
