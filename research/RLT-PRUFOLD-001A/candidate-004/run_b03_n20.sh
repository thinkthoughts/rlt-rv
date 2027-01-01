#!/usr/bin/env bash
# B03 first registered local CPU proof, n=20 only. No reader controls here.
set -Eeuo pipefail
umask 077
R=/var/tmp/rlt-prufold-001b-c4
E="$R/evidence"
test "$(cat "$E/build.status")" = PASS
(
  cd "$E"
  echo 'a41fdb5a0e3a755770bd77d0d8108659a89ebe6fce029834da5de2df9264939e  build.sha256' | sha256sum -c -
  sha256sum --quiet -c build.sha256
)
(
  cd "$R"
  echo '7560f100ee85008ff90b1442c900636a285c67dfd500fc3dbf16885ebe9a2224  target/release/rlt_fib' | sha256sum -c -
  echo 'f6cba944e23d0dcce69cf82c4443e3853c627912252cdba1db6709086a86b3ea  fibonacci-program.elf' | sha256sum -c -
  echo '679ee2449cbe0eb8938c3ca9ea31b468afff149987e604e154636fd5474b513f  target/release/rlt_verify' | sha256sum -c -
  echo 'b017eac2d0a48887d5a546df5f8d7450a768598d08d033c40ae8a13b3073cf4c  target/sp1-native-bins/release/sp1-core-executor-runner-binary' | sha256sum -c -
)
W=$(mktemp -d "$HOME/rlt-prufold-sp1-b03-n20.XXXXXX")
echo "Evidence workspace: $W"
STATUS=BLOCKED
seal() {
  local rc=$?
  trap - EXIT
  echo "$STATUS" > "$W/status"
  (cd "$W" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum) > "$W/SHA256SUMS"
  echo "$STATUS: B03 n=20 (exit $rc)"
  sha256sum "$W/SHA256SUMS"
  echo "Evidence workspace: $W"
  exit "$rc"
}
trap seal EXIT
mkdir "$W/home" "$W/tmp"
avail() { df -Pk "$1" | awk 'NR==2{print $4}'; }
{ free -h; df -h /dev/shm "$W"; nproc; uname -m; } | tee "$W/environment.txt"
test "$(avail "$W")" -ge $((30*1024*1024))
test "$(avail /dev/shm)" -ge $((12*1024*1024))
test "$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)" -ge $((22*1024*1024))
systemd-run --user --scope --quiet -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% true
CLEAN=(PATH=/usr/bin:/bin HOME="$W/home" TMPDIR="$W/tmp" LANG=C.UTF-8 TZ=UTC
 MEMORY_LIMIT=8589934592 RAYON_NUM_THREADS=2 TOKIO_WORKER_THREADS=2
 SP1_WORKER_NUM_CORE_WORKERS=1 SP1_WORKER_NUM_RECORD_SLOTS=1
 SP1_WORKER_NUM_SPLICING_WORKERS=1 SP1_WORKER_NUM_SETUP_WORKERS=1)
printf '%s\n' "${CLEAN[@]}" > "$W/explicit-environment.txt"
UNIT="rlt-prufold-b03-n20-$$.scope"
STATUS=INCOMPLETE
(
 cd "$W"
 exec systemd-run --user --scope --quiet --unit="$UNIT" \
  -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% \
  timeout --kill-after=30s 60m /usr/bin/time -v -o "$W/prove.time" \
  env -i "${CLEAN[@]}" "$R/target/release/rlt_fib" prove 20 "$W/E20.bin"
) > "$W/prove.log" 2>&1 &
PID=$!
ABORT=0
while kill -0 "$PID" 2>/dev/null; do
  if [ "$(avail "$W")" -lt $((20*1024*1024)) ] || [ "$(avail /dev/shm)" -lt $((1024*1024)) ]; then
    echo "Resource reserve guard triggered" | tee "$W/resource-stop.txt"
    systemctl --user stop "$UNIT" || true
    ABORT=1
    break
  fi
  sleep 5
done
RC=0
wait "$PID" || RC=$?
printf 'exit=%s reserve_abort=%s\n' "$RC" "$ABORT" | tee "$W/prove.exit"
tail -40 "$W/prove.log"
test "$ABORT" -eq 0 && test "$RC" -eq 0
STATUS=FAIL
grep -Fx 'BACKEND=explicit-local-cpu' "$W/prove.log"
grep -Fx 'EXECUTION_MATCH' "$W/prove.log"
grep -Fx 'CRYPTO_ACCEPT REQUEST_MATCH' "$W/prove.log"
grep -Fx 'PUBLIC_VALUES_HEX=140000006d1a0000d30b0000' "$W/prove.log"
grep -E '^CIRCUIT_VERSION=.+$' "$W/prove.log"
grep -E '^VKEY_HASH_BN254=[0-9]+$' "$W/prove.log"
test -s "$W/E20.bin"
python3 -I - "$W/E20.public.bin" <<'PY'
import sys
from pathlib import Path
assert Path(sys.argv[1]).read_bytes() == bytes.fromhex("140000006d1a0000d30b0000")
PY
(
 cd "$W"
 sha256sum E20.bin E20.public.bin > proof.sha256
 cat proof.sha256
)
STATUS=PASS
echo "B03 n=20 local prover and same-process verifier accepted; B04 NOT_RUN"
