"""Pinned identities of the software this SDK drives (RLT-SDK-001).

Changing a pin is a deliberate act: it requires re-running the consolidated
acceptance (sdk/scripts/acceptance.sh) and recording the result.
"""

SDK_VERSION = "0.1.0.dev1"

# thinkthoughts/rlt, branch rlt-agent-001: the registered RLT-SDK-001 baseline.
# Rust sources are identical to 5b89f97 (the RLT-RV-004 audit pin); 06763c7 adds
# only the AG-F02 acceptance-script fix and documentation.
RLT_REPOSITORY = "https://github.com/thinkthoughts/rlt"
RLT_COMMIT = "06763c72114953a9b1f2251b8e7d993aae9674a6"
RLT_TOOLCHAIN = "1.97.0"

# rlt-rv distribution this SDK release is tested with (installed from the same checkout).
RLT_RV_VERSION = "0.4.0"

# Versioned interchange formats the SDK reads and writes.
CLAIM_FORMAT = "rlt-claim/1"
AUDIT_FORMAT = "rlt-audit/1"
EXPERIMENT_FORMAT = "rlt-rv/experiment/v1"
SDK_RESULT_FORMAT = "rlt-sdk/result/1"
INSTALL_FORMAT = "rlt-sdk/install/1"

# Prover ceilings published by the rlt-claim/1 schema (discovery bounds).
DISCOVERY_CEILINGS = {"depth": 12, "rounds": 1000, "nodes": 200000, "witnesses": 1000, "budget": 10000000}
