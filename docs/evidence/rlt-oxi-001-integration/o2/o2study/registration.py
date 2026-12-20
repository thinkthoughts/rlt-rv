"""Registered constants of RLT-OXI-001 O2 (docs/RLT-OXI-001-O2-REGISTRATION.md, docs/RLT-OXI-001-O2-CONTROLS.md).

Nothing here is computed from a run: every value is copied from the two registrations or from the accepted
source candidate 593b31d80ad12a246043ac2abe80a32040ee0778.
"""

from __future__ import annotations

REGISTRATION_COMMIT = "7fb2dbfb4ce95f982d5a5981879d74f1c71f649f"
CONTROLS_COMMIT = "78994f16ce1ffbb26d8a5c61d90b39fd3791c509"  # registration 002 (harness and control expectations), before any harness code
ACCEPTED_SOURCE = "593b31d80ad12a246043ac2abe80a32040ee0778"
ACCEPTED_TREE = "f1caba4cb1d55a52ba8be5ecd2e59f9649043902"

ROSTER_PATH = "docs/evidence/rlt-oxi-001-integration/o2/corpus.json"
ROSTER_SHA256 = "25d16ba3d59b2e349752c4674465e344d7d5f2e7ed01b3e4a3a0984f1bb4359c"
ROSTER_FORMAT = "rlt-rv/oxi-001-o2-corpus/1"
SPEC = {"spec": "rlt-rv/verification-outcomes", "version": "1.0.0",
        "sha256": "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c"}

COUNTS = {"exports": 15, "aliases": 2, "records": 263, "members": 432}
# (group, path prefix or exact path, unique exports, records)
GROUPS = (("sdk_simple_add", "sdk/src/rlt_sdk/demos/data/lean/simple_add.", 5, 118),
          ("sdk_upstream", "sdk/src/rlt_sdk/demos/data/lean/upstream.", 3, 41),
          ("nanoda_indexed_projection", "src/rlt_rv/data/nanoda/", 6, 23),
          ("rlt001", "tests/data/correspondence/RLT001.ndjson", 1, 81))
FORMAT_VERSION = "3.1.0"
LEAN_VERSIONS = ("4.32.0-rc1", "4.37.0-rc1")

# Accepted adapter and specification files, byte-identical to the accepted source (checked before execution
# and recorded with every observation).
ADAPTER_SHA256 = {
    "rlt_rv/backends/engines.py": "8dbbacecc0c2ad506f2babf995b016858bcdf8e61903d35a1a2d2a6b8a0ac30f",
    "rlt_rv/backends/oxilean.py": "f83ef5bc7b0d37a747e52955cabae7f1cfc683d7eaf4a53afb184ec51e6155aa",
    "rlt_rv/backends/nanoda.py": "d1b12968c39310b69c92c5c62c04ffffbae04f78f6e2b201aafa209c1231fcc1",
    "rlt_rv/backends/lean_export.py": "10c06370c9f5402802b0358322453445a96d209de19bb29907adc506cfca6064",
    "rlt_rv/outcomes.py": "d3e83606bfe5a6c6253dc4c75f01ecb6448203c5a90c904e9bfa48c38f80b772",
    "rlt_rv/strictjson.py": "f6df7d17bb4058b69ae6c65394696a093f8ed323941e94cbb465ef1285f1ded0",
    "rlt_rv/data/verification-outcomes-1.0.0.json": "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c",
}
SDK_SHA256 = {
    "rlt_sdk/lean_backends.py": "92d627524ac65e4ffaf28892067890771943d92a5bd0aae83ae7933035e8c252",
    "rlt_sdk/_pins.py": "35bde60c28e9a26253b607fbee31256cd04f17585e19893e1cfc4ed4ffd968bd",
}

OXILEAN, NANODA, NANODA_PATCHED = "oxilean", "nanoda", "nanoda-patched-candidate"
ENGINES = (OXILEAN, NANODA, NANODA_PATCHED)
MATRICES = {"primary": (OXILEAN, NANODA), "sensitivity": (OXILEAN, NANODA_PATCHED)}
CASE_WHO = {OXILEAN: "oxilean", NANODA: "pinned", NANODA_PATCHED: "patched-candidate"}  # nanoda.CASES expectation keys
ENV = {OXILEAN: "RLT_SDK_OXILEAN_VERIFY", NANODA: "RLT_SDK_NANODA_PINNED", NANODA_PATCHED: "RLT_SDK_NANODA_PATCHED"}
OXILEAN_PROVENANCE_ENV = "RLT_SDK_OXILEAN_PROVENANCE"

IDENTITIES = {
    OXILEAN: {"executable_sha256": "47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575",
              "provenance_sha256": "2fad284e4e2e36cdd783f9eefc81559b47ae578ddb7a301cdefc871e1e4e74d6",
              "version": "0.1.7", "source_commit": "906967a92fe89636fbf6c03b4baba748c0d30345",
              "lean4export_commit": "0b77e12952ad39077d80d8bd6b66d601f225c321", "rust_toolchain": "1.97.0"},
    NANODA: {"executable_sha256": "ddd38910c8291cd495b416665e4abfb320fe56761473ebe3c8309250be1ecd1c",
             "variant": "pinned", "nanoda_commit": "7aa17cf6d5aca6a298db935f5a317076db2d1e25",
             "nanoda_tree": "cf94c44954e71bc4085c49337491d23f49513b08", "rust_toolchain": "1.97.0"},
    NANODA_PATCHED: {"executable_sha256": "73161a30ff6177f45d79160519a14c1e8e1b929f3c4c3c3aae760814d2b3823c",
                     "variant": "patched-candidate", "nanoda_commit": "7aa17cf6d5aca6a298db935f5a317076db2d1e25",
                     "nanoda_tree": "7fa75d0c7ee002e5c472e831088308d71f6d14aa", "rust_toolchain": "1.97.0"},
}

# Execution parameters, fixed in live mode.
LIMITS = {"timeout_s": 900, "memory_mib": 4096, "stack_bytes": 512 * 1024 * 1024}
OXILEAN_EXTRA_ARGS: tuple[str, ...] = ()

# Native-source companion (module-scoped observation, never a third export replay).
LEAN_VERSION = "4.37.0-rc1"
LEAN_COMMIT = "0b77e12952ad39077d80d8bd6b66d601f225c321"
LEAN_RELEASE_ARCHIVE = "lean-4.37.0-rc1-linux.tar.zst"
LEAN_RELEASE_SHA256 = "2e1bbb832870bb81b7131cb70b13aec2cc7ed9f22e2bdbb236b86076ae20382d"
RLT_ROOT_COMMIT = "06763c72114953a9b1f2251b8e7d993aae9674a6"
NATIVE_SOURCES = (
    {"id": "RLT001", "root": "rlt", "path": "lean/RLT001.lean",
     "sha256": "fe9c38866d93187c269bcfde6ec1481155d474f35d8afe93a89e789436a18d0a",
     "export": "tests/data/correspondence/RLT001.ndjson"},
    {"id": "IndexedProj", "root": "checkout", "path": "src/rlt_rv/data/nanoda/IndexedProj.lean",
     "sha256": "83fac00f17c046929dfcfc76e9f44b824ca0da11d1d60f745729fed11d51a55e",
     "export": "src/rlt_rv/data/nanoda/IndexedProj.ndjson"},
    {"id": "IndexedProjParam", "root": "checkout", "path": "src/rlt_rv/data/nanoda/IndexedProjParam.lean",
     "sha256": "f8a0a87732139aeccc9ea1b606c1949a560ad606180edafc67bc8bcf5fd600e8",
     "export": "src/rlt_rv/data/nanoda/IndexedProjParam.ndjson"},
)

RUN_FORMAT = "rlt-rv/oxi-001-o2-run/1"
OBSERVATION_FORMAT = "rlt-rv/oxi-001-o2-observation/1"
MATRIX_FORMAT = "rlt-rv/oxi-001-o2-matrix/1"
SUMMARY_FORMAT = "rlt-rv/oxi-001-o2-summary/1"
SUPPLEMENT_FORMAT = "rlt-rv/oxi-001-o2-native-supplement/1"
NATIVE_FORMAT = "rlt-rv/oxi-001-o2-native-observation/1"

STATUSES = ("COMPLETE", "UNEXPECTED", "INCOMPLETE", "INVALID")  # precedence: INVALID > INCOMPLETE > UNEXPECTED
EXIT = {"COMPLETE": 0, "INVALID": 1, "USAGE": 2, "INCOMPLETE": 3, "UNEXPECTED": 3}

# ---- Correction 001 (docs/RLT-OXI-001-O2-CORRECTION-001-CONTROLS.md, registration 003) ----
CORRECTION_001_COMMIT = "8d49b04cd889cf84038b41368fe22314fc6b9590"
# Inherited RLT roots and their executables, as accepted in O1 (docs/RLT-OXI-001-O1-ACCEPTANCE.md).
KERNELS = {"rlt": {"commit": "06763c72114953a9b1f2251b8e7d993aae9674a6",
                   "executable_sha256": "cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87"},
           "rv": {"commit": "58f1d40b3e07fb0e2681e5208da319a1f388a7ce",
                  "executable_sha256": "1513390b2c03e9f06f1e70d9480da2a256e7cb6e2e5e362824445e6129c0ebc8"},
           "audit": {"commit": "5b89f97a32f0628e5a810e3e47eb049352535107",
                     "executable_sha256": "cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87"}}
KERNEL_EXECUTABLE = "target/release/rlt"
PROCEDURE_STAGES = ("S00-IDENTITY", "S01-INSTALL", "S01-INSTALLED-FILES", "S01-KERNELS", "S02-PREFLIGHT", "S03-COMPARISON",
                    "S04-VALIDATE", "S05-NATIVE-SUPPLEMENT", "S06-NATIVE-OBSERVE", "S06-NATIVE-VALIDATE", "S07-O2-CONTROLS",
                    "S07-PROCEDURE-CONTROLS", "S08-O2-TESTS", "S09-O1-CONTROLS", "S10-O1-M01-M10", "S11-O1-M11", "S12-F01-TESTS",
                    "S13-NANODA-CASES", "S14-RLTRV-SUITE", "S15-SDK-SUITE", "S16-STUDIO-SUITE", "S17-SUMMARY")
STAGE_STATUSES = ("PASS", "FAIL", "NOT_RUN", "BLOCKED")
# Stages that may be NOT_RUN by design (native companion inputs absent; pass 1). Any NOT_RUN makes the result INCOMPLETE.
NOT_RUN_ALLOWED = ("S05-NATIVE-SUPPLEMENT", "S06-NATIVE-OBSERVE", "S06-NATIVE-VALIDATE")
SUITES = {"S14-RLTRV-SUITE": {"ran": 285, "allow_skip": ("RLT_RV_EXTRA_PYTHONS not set",)},
          "S15-SDK-SUITE": {"ran": 139, "allow_skip": ()}, "S16-STUDIO-SUITE": {"ran": 60, "allow_skip": ()}}
O2_CONTROLS, PROCEDURE_CONTROLS, O1_CONTROLS = 45, 42, 46
NATIVE_RESOURCE_QUALIFICATION = ("native source checks run with the 900 s wall deadline and process-group kill only; "
                                 "registration 001 applies the 4096 MiB address-space bound to the replay engines, and "
                                 "Lean 4.37.0-rc1 cannot start its threads under that bound (developer host)")
