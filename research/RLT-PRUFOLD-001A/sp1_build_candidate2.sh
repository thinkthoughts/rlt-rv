#!/usr/bin/env bash
set -euo pipefail
umask 077

# B02-C2: two separately invoked stages. No proof execution.
MODE=${1:-}
case "$MODE" in
  fetch) test "$#" -eq 1 ;;
  build) test "$#" -eq 2; F=$(realpath "$2"); test "$(cat "$F/fetch-status.txt")" = "PASS: B02-C2 locked metadata"; test -s "$F/metadata.json"; sha256sum -c "$F/metadata.sha256"; echo "78d8363d9fe8748e3bbfe53d9b0c3f772b834d23adcb46fb0f178b06194e115d  $F/source/examples/Cargo.lock" | sha256sum -c - ;;
  *) echo "Usage: $0 fetch | build FETCH_WORKSPACE"; exit 2 ;;
esac

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PIN=7534b7c89e2747b42a2b989abc9c2a7518118ab8
COMPILER="$HOME/rlt-sp1-toolchain.04ROBw/compiler/bin/rustc"
RESERVE=$((20*1024*1024))
START_FREE=$((55*1024*1024))
MIN_MEM=$((22*1024*1024))
HOST_BEFORE=$(cd "$HOME" && rustup show active-toolchain)
W=$(mktemp -d "$HOME/rlt-prufold-sp1-b02-c2.XXXXXX")
UNIT="rlt-sp1-b02-c2-$.scope"
echo "Evidence workspace: $W"
trap 'echo "B02 stopped; retained workspace: $W"' ERR
df_avail() { df -Pk "$W" | awk 'NR==2{print $4}'; }

test "$(df_avail)" -ge "$START_FREE" || { echo "BLOCKED: insufficient starting disk"; exit 1; }
test "$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)" -ge "$MIN_MEM" || { echo "BLOCKED: insufficient available RAM"; exit 1; }
echo "80f78d3ecb030d476a823d0db39d07b8cce8ff3148ea87b4f101c4d4febcaa2c  $COMPILER" | sha256sum -c -
test "$(realpath "$(rustup run succinct rustc --print sysroot)")" = "$(realpath "$(dirname "$(dirname "$COMPILER")")")"
rustup run succinct rustc -Vv | tee "$W/guest-rustc.txt"
rustup run succinct rustc --print target-list | grep -Fx riscv64im-succinct-zkvm-elf
rustup run stable rustc -Vv | tee "$W/host-rustc.txt"
rustup run stable cargo -V | tee "$W/host-cargo.txt"
grep -Fx 'release: 1.100.0' "$W/host-rustc.txt"
grep -E '^commit-hash: 0ef1bc386' "$W/host-rustc.txt"
grep -E '^cargo 1[.]100[.]0 [(]3acc79c0c' "$W/host-cargo.txt"
sha256sum "$(rustup which --toolchain stable rustc)" "$(rustup which --toolchain stable cargo)" > "$W/host-executables.sha256"
rustup component list --installed --toolchain stable > "$W/host-components.txt"

# Refuse a build if the aggregate resource boundary is unavailable.
systemd-run --user --scope --quiet -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% true

export GIT_TERMINAL_PROMPT=0
git clone --no-checkout --filter=blob:none --single-branch --branch main https://github.com/thinkthoughts/sp1.git "$W/source"
git -C "$W/source" checkout --detach "$PIN"
test "$(git -C "$W/source" rev-parse HEAD)" = "$PIN"
cd "$W/source/examples"
test "$(git hash-object Cargo.lock)" = fda31999ef0fbde28303d3a57cda2e63ba181df3
test "$(git hash-object fibonacci/program/src/main.rs)" = 9d5dd74e69580c1e4a54849f8b5f5777e7ff6776
sha256sum Cargo.lock fibonacci/program/src/main.rs > "$W/upstream-before.sha256"
cp Cargo.lock "$W/original.lock"
python3 -I - <<'PY'
import hashlib
from pathlib import Path
p = Path("Cargo.lock")
b = p.read_bytes()
assert hashlib.sha256(b).hexdigest() == "acfac936abe1ae9db763ebf7fb5c0eff344a41d83e7073d616edeadae33866d8"
old = b'name = "slop-merkle-tree"\nversion = "6.10.0"\ndependencies = [\n "itertools 0.14.0",\n "p3-merkle-tree",\n "serde",'
new = old.replace(b' "serde",', b' "rayon",\n "serde",')
assert b.count(old) == 1
result = b.replace(old, new)
assert hashlib.sha256(result).hexdigest() == "78d8363d9fe8748e3bbfe53d9b0c3f772b834d23adcb46fb0f178b06194e115d"
p.write_bytes(result)
PY
test "$(git hash-object Cargo.lock)" = a1bbfa4cc3fd985468d3d5d45de92fc56f31f69c
git diff -- Cargo.lock > "$W/lock.diff"
sha256sum Cargo.lock fibonacci/program/src/main.rs > "$W/source-before.sha256"

mkdir -p fibonacci/script/src/bin
test ! -e fibonacci/script/src/bin/rlt_fib.rs
cp "$HERE/sp1_local_fib.rs" fibonacci/script/src/bin/rlt_fib.rs
cp "$HERE/sp1_locked_build.rs" fibonacci/script/build.rs
sha256sum fibonacci/script/src/bin/rlt_fib.rs fibonacci/script/build.rs > "$W/wrapper.sha256"
git status --short > "$W/source-changes.txt"

export CARGO_BUILD_JOBS=2
export CARGO_TARGET_DIR="$W/target"
unset RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC SP1_SKIP_PROGRAM_BUILD SP1_PROVER
# Fetch mode: resolve/download only with --locked; no compilation, no proof.
# Build mode: rely on Cargo's offline cache, including nested Cargo.
if [ "$MODE" = fetch ]; then
  systemd-run --user --scope --quiet --unit="$UNIT" -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% \
    timeout --kill-after=30s 30m /usr/bin/time -v cargo +stable metadata --locked --format-version 1 \
    > "$W/metadata.json" 2> "$W/build.log" &
else
  export CARGO_NET_OFFLINE=true
  systemd-run --user --scope --quiet --unit="$UNIT" -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% \
    timeout --kill-after=30s 90m /usr/bin/time -v cargo +stable build --offline --release --locked -p fibonacci-script --bin rlt_fib \
    > "$W/build.log" 2>&1 &
fi
PID=$!
ABORT=0
while kill -0 "$PID" 2>/dev/null; do
  if [ "$(df_avail)" -lt "$RESERVE" ]; then
    echo "BLOCKED: disk reserve guard triggered"
    systemctl --user stop "$UNIT" || true
    kill "$PID" 2>/dev/null || true
    ABORT=1
    break
  fi
  sleep 5
done
RC=0
wait "$PID" || RC=$?
printf 'build_exit=%s disk_abort=%s\n' "$RC" "$ABORT" | tee "$W/build-status.txt"
tail -60 "$W/build.log"
test "$ABORT" -eq 0
test "$RC" -eq 0
sha256sum -c "$W/source-before.sha256"
sha256sum -c "$W/wrapper.sha256"
test "$(git -C "$W/source" rev-parse HEAD)" = "$PIN"
test "$(cd "$HOME" && rustup show active-toolchain)" = "$HOST_BEFORE"
if [ "$MODE" = fetch ]; then
  # Confirm the completed metadata is valid JSON, from this exact workspace.
  python3 -I - "$W/metadata.json" "$W/source/examples" <<'PY'
import json, sys
from pathlib import Path
m = json.loads(Path(sys.argv[1]).read_text())
assert m["resolve"] is not None
assert Path(m["workspace_root"]).resolve() == Path(sys.argv[2]).resolve()
print("Resolved packages:", len(m["packages"]))
PY
  sha256sum "$W/metadata.json" | tee "$W/metadata.sha256"
  echo "PASS: B02-C2 locked metadata" | tee "$W/fetch-status.txt"
  echo "Evidence workspace: $W"
  exit 0
fi
BIN="$W/target/release/rlt_fib"
test -x "$BIN"
# ELF export only -- the wrapper returns before initializing the prover.
"$BIN" elf "$W/fibonacci-program.elf"
sha256sum "$BIN" "$W/fibonacci-program.elf" | tee "$W/build-artifacts.sha256"
git -C "$W/source" status --short
echo "PASS: B02 build and ELF export only; proof gates NOT_RUN"
echo "Evidence workspace: $W"
