# B03 n=20 proof-stage execution seal

Prospective registration following B02 operator build receipt 51d44a3ac681e215bc394b15a45f6822dd0cf71e. Candidate and thirteen control expectations unchanged. This first run is limited to n=20; n=21 and B04 controls remain NOT_RUN pending review.

Operator preflight: available RAM 30 GiB, 8 GiB unused swap, 8 logical CPUs, 16 GiB free /dev/shm, 92 GiB free on workspace filesystem. All three artifact checks OK. Reported native runner SHA-256 b017eac2d0a48887d5a546df5f8d7450a768598d08d033c40ae8a13b3073cf4c; runner rechecks actual file, all artifact digests, and recorded build evidence manifest.

Runner run_b03_n20.sh commit 3dfcdd3c65cc02c4445a16b177981e31511b14eb, Git blob c340f02fdd95ee9c110837f4e63514fc9532249e. Shell syntax checked locally only. No proof yet.

## Resource and environment bounds

20 GiB aggregate scope MemoryMax, MemorySwapMax=0, CPUQuota=200%, 60 minutes for n=20, kill-after 30 seconds. Start guard 22 GiB available RAM, 30 GiB disk, 12 GiB /dev/shm free. Stop if disk free below 20 GiB or /dev/shm free below 1 GiB. MEMORY_LIMIT=8589934592 (8 GiB, executor limit, not a global memory cap). Pinned crates/core/executor/src/opts.rs reads MEMORY_LIMIT as u64 bytes and defaults to 24 GiB. Four documented worker-count/record-slot variables set to 1; RAYON_NUM_THREADS and TOKIO_WORKER_THREADS set to 2. Other tuning environment absent; fresh private HOME and TMPDIR; explicit local CPU core mode from the sealed fixture. No credentials, mock, paid/cloud proving, GPU or remote prover substitution; clean environment is not a general network sandbox.

## Evidence and acceptance

Verify exact B02 inputs, record environment, log, time, exit or reserve stop. Wrapper must report explicit local CPU, compiled execution match, genuine nonempty core proof and same-process verification acceptance, correct public byte tuple (140000006d1a0000d30b0000), circuit and key identities. Save E20.bin and E20.public.bin, compare exact bytes, hash both, seal top-level evidence. PASS only on all exact guards and exit 0. Nonzero/timeout/oom/stop is INCOMPLETE (or BLOCKED before launch); mismatch after exit 0 is FAIL. No retry or resource escalation without adjudication. The separate reader and thirteen controls require separate later verdicts; n=20 success is not B04 acceptance or independent verifier implementation. Raw runtime temporary files are retained, not part of the top-level evidence manifest.
