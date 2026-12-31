#!/usr/bin/env bash
# RLT-PRUFOLD-001B Candidate 4: `fetch`, then `build`. No proof execution in either stage.
# See PROPOSAL.md. Sealed revision and digests: SEAL.md.
set -Eeuo pipefail
umask 077
PIN=7534b7c89e2747b42a2b989abc9c2a7518118ab8
TREE=2bb4e7b7a039466e624b9e78a19544bc15781f16
TC=1.100.0
ROOT=/var/tmp/rlt-prufold-001b-c4      # fixed: absolute paths can enter the guest ELF
EV="$ROOT/evidence"
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
usage() { echo "Usage: $0 fetch ACQUIRED_DIR GUEST_ARCHIVE | $0 build"; exit 2; }
case "${1:-}" in
  fetch) test "$#" -eq 3 || usage; INPUTS=$(realpath "$2"); ARCHIVE=$(realpath "$3") ;;
  build) test "$#" -eq 1 || usage ;;
  *) usage ;;
esac
STAGE=$1
STATUS=REFUSED
SHOW=
exec 3>&1 4>&2                          # seal reports here even if a redirected step stops

if [ "$STAGE" = fetch ]; then
  mkdir "$ROOT"                         # refuses if a previous attempt is still here
  mkdir "$EV" "$ROOT/home" "$ROOT/tmp" "$ROOT/cargo-home" "$ROOT/protoc" "$ROOT/bin"
else
  test "$(cat "$EV/fetch.status")" = "PASS"
  (cd "$EV" && sha256sum --quiet -c fetch.sha256)
  test ! -e "$ROOT/target" -a ! -e "$EV/build.status"
fi
seal() {                                # runs on success, failure and interruption
  local rc=$?
  trap - EXIT
  exec >&3 2>&4
  if [ -n "$SHOW" ]; then tail -20 "$SHOW"; fi
  echo "$STATUS" > "$EV/$STAGE.status"
  (cd "$EV" && find . -type f ! -name "$STAGE.sha256" -print0 | sort -z | xargs -0 sha256sum) > "$EV/$STAGE.sha256"
  echo "$STATUS: C4 $STAGE (exit $rc). Evidence: $EV"
  sha256sum "$EV/$STAGE.sha256"
  exit "$rc"
}
trap seal EXIT
CHECK=(python3 -I "$HERE/check_inputs.py")
PKG="$EV/packages"                      # packages and their signature chain stay with the evidence
runner_files() { (cd "$HERE" && sha256sum build.sh check_inputs.py apply_changes.py packages.txt rlt_verify.rs); }
protoc_wrapper() {
  printf '#!/bin/sh\nLD_LIBRARY_PATH=%s exec %s "$@"\n' \
    "$ROOT/protoc/usr/lib/x86_64-linux-gnu" "$ROOT/protoc/usr/bin/protoc"
}
gate() { echo "GATE $*" | tee -a "$EV/$STAGE.gates"; }

# Everything Cargo and the build scripts see. Nothing else is inherited.
RUSTUP_BIN=$(dirname "$(command -v rustup)")
CLEAN=(PATH="$RUSTUP_BIN:/usr/bin:/bin" HOME="$ROOT/home" RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
  RUSTUP_AUTO_INSTALL=0 CARGO_HOME="$ROOT/cargo-home" CARGO_TARGET_DIR="$ROOT/target" CARGO_INCREMENTAL=0
  CARGO_BUILD_JOBS=2 TMPDIR="$ROOT/tmp" LANG=C.UTF-8 TZ=UTC GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0
  BUILD_GIT_SHA="$PIN" PROTOC="$ROOT/bin/protoc" PROTOC_INCLUDE="$ROOT/protoc/usr/include")
clean() { env -i "${CLEAN[@]}" "$@"; }
df_avail() { df -Pk "$ROOT" | awk 'NR==2{print $4}'; }
source_tree() {
  local index
  index="$(mktemp -d "$ROOT/tmp/index.XXXXXX")/index"
  (cd "$ROOT/source" && clean GIT_INDEX_FILE="$index" git read-tree HEAD &&
    clean GIT_INDEX_FILE="$index" git add -A -f && clean GIT_INDEX_FILE="$index" git write-tree)
}
# scoped NAME MINUTES DIR command...  -> output in evidence/NAME.log, returns the command's status
scoped() {
  local name=$1 minutes=$2 dir=$3 unit="rlt-sp1-b02-c4-$1-$$.scope" pid rc=0
  shift 3
  (cd "$dir" && exec systemd-run --user --scope --quiet --unit="$unit" \
    -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% \
    timeout --kill-after=30s "${minutes}m" /usr/bin/time -v -o "$EV/$name.time" \
    env -i "${CLEAN[@]}" "$@") > "$EV/$name.log" 2>&1 &
  pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$(df_avail)" -lt $((20*1024*1024)) ]; then
      gate "disk reserve reached; stopping $name"
      systemctl --user stop "$unit" || true
      break
    fi
    sleep 5
  done
  wait "$pid" || rc=$?
  gate "$name exit=$rc"
  return "$rc"
}

stop() { gate "stopped: $1"; exit 1; }

locks() {   # digests of every cached crate and git object, with the package counts pinned
  "${CHECK[@]}" crates "$ROOT/source/examples/Cargo.lock" "$ROOT/cargo-home" | tee "$ROOT/tmp/examples.txt"
  grep -q '^packages=811 registry=648 git=45 path=118 ' "$ROOT/tmp/examples.txt"
  "${CHECK[@]}" crates "$ROOT/source/Cargo.lock" "$ROOT/cargo-home" | tee "$ROOT/tmp/root.txt"
  grep -q '^packages=894 registry=805 git=9 path=80 ' "$ROOT/tmp/root.txt"
}
# recheck LABEL clean|unpacked: everything a compilation reads, from the pinned originals.
# Call it as a plain command: Bash ignores `set -e` inside anything joined with && or ||.
recheck() {
  SHOW="$EV/$1.inputs"
  {
    runner_files | cmp - "$EV/runner.sha256"
    "${CHECK[@]}" packages "$HERE/packages.txt" "$PKG" "$ROOT/protoc"
    protoc_wrapper | cmp - "$ROOT/bin/protoc"
    locks
    if [ "$2" = clean ]; then
      test ! -e "$ROOT/cargo-home/registry/src" -a ! -e "$ROOT/cargo-home/git/checkouts"
      echo "no unpacked dependency sources present"
    else
      "${CHECK[@]}" unpacked "$ROOT/source/examples/Cargo.lock" "$ROOT/cargo-home"
      "${CHECK[@]}" unpacked "$ROOT/source/Cargo.lock" "$ROOT/cargo-home"
    fi
    "${CHECK[@]}" tree "$HOST_ROOT" | cmp - "$EV/host-sysroot.tree"
    "${CHECK[@]}" tree "$GUEST_ROOT" | cmp - "$EV/guest-sysroot.tree"
    source_tree | cmp - "$EV/source.tree"
  } > "$SHOW" 2>&1
  SHOW=
  gate "$1: protoc, crates, git commits, toolchains, source and runner match their pins"
}

for t in cc ar ld git python3 tar dpkg-deb gpgv timeout systemd-run /usr/bin/time; do
  command -v "$t" >/dev/null || stop "missing tool $t"
done
for c in /var/tmp /var ""; do   # Cargo reads config from parent folders
  test ! -e "$c/.cargo" || stop "Cargo configuration folder $c/.cargo"
done
test "$(df_avail)" -ge $((55*1024*1024)) || stop "less than 55 GiB free at $ROOT"
test "$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)" -ge $((22*1024*1024)) || stop "less than 22 GiB memory available"
systemd-run --user --scope --quiet -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% true ||
  stop "user systemd scope with resource limits unavailable"
{ cat /etc/os-release; uname -srm; cc --version; ld --version | head -1; git --version; rustup --version 2>&1
  dpkg-query -W -f '${Package} ${Version}\n' gcc gcc-11 binutils libc6 libc6-dev zlib1g git python3 systemd time 2>/dev/null || true
} > "$EV/$STAGE.environment"
clean rustup run "$TC" rustc -Vv > "$EV/$STAGE.host-rustc"
clean rustup run "$TC" cargo -Vv > "$EV/$STAGE.host-cargo"
clean rustup run succinct rustc -Vv > "$EV/$STAGE.guest-rustc"
grep -qFx 'commit-hash: 0ef1bc386059596dada8fb65b50425aab2ea637a' "$EV/$STAGE.host-rustc"
grep -qF 'cargo 1.100.0 (3acc79c0c' "$EV/$STAGE.host-cargo"
HOST_ROOT=$(clean rustup run "$TC" rustc --print sysroot)
GUEST_ROOT=$(realpath "$(clean rustup run succinct rustc --print sysroot)")
gate "environment and toolchain identities"

if [ "$STAGE" = fetch ]; then
  # Whole-sysroot check: bin/rustc is a small launcher; the compiler is lib/librustc_driver-*.so.
  "${CHECK[@]}" sysroot "$ARCHIVE" \
    3177f1ad2f5d8fe2e6191a89f5d2a7e34086454a044e4bc0a522214381057dd6 "$GUEST_ROOT" | tee "$EV/guest-sysroot.txt"
  compgen -G "$GUEST_ROOT/lib/rustlib/riscv64im-succinct-zkvm-elf/lib/libstd-*.rlib" >/dev/null
  compgen -G "$GUEST_ROOT/lib/rustlib/x86_64-unknown-linux-gnu/lib/libstd-*.rlib" >/dev/null
  test -n "$(find "$GUEST_ROOT" "$HOST_ROOT" -name rust-lld -print -quit)"
  "${CHECK[@]}" tree "$GUEST_ROOT" > "$EV/guest-sysroot.tree"
  "${CHECK[@]}" tree "$HOST_ROOT" > "$EV/host-sysroot.tree"
  gate "guest sysroot equals pinned archive"

  runner_files > "$EV/runner.sha256"
  mkdir "$PKG"
  cp "$INPUTS"/packages/{InRelease,Packages-main.gz,Packages-universe.gz} "$PKG/"
  while read -r _ _ path; do cp "$INPUTS/packages/${path##*/}" "$PKG/"; done < "$HERE/packages.txt"
  "${CHECK[@]}" provenance "$HERE/packages.txt" "$PKG" | tee "$EV/packages.provenance"
  while read -r _ _ path; do dpkg-deb -x "$PKG/${path##*/}" "$ROOT/protoc"; done < "$HERE/packages.txt"
  "${CHECK[@]}" packages "$HERE/packages.txt" "$PKG" "$ROOT/protoc"
  protoc_wrapper > "$ROOT/bin/protoc"
  chmod 700 "$ROOT/bin/protoc"
  clean "$ROOT/bin/protoc" --version | tee "$EV/protoc.version"
  grep -qFx 'libprotoc 3.12.4' "$EV/protoc.version"
  gate "protoc 3.12.4 from pinned packages"

  clean git init -q "$ROOT/source"
  clean git -C "$ROOT/source" fetch -q --depth 1 https://github.com/thinkthoughts/sp1.git "$PIN"
  clean git -C "$ROOT/source" checkout -q --detach "$PIN"
  python3 -I "$HERE/apply_changes.py" "$ROOT/source" "$HERE"
  git -C "$ROOT/source" diff > "$EV/source.diff"
  source_tree | tee "$EV/source.tree"
  test "$(cat "$EV/source.tree")" = "$TREE"
  gate "source tree $TREE"

  # The real schemas, before a long build depends on them.
  (cd "$ROOT/source/crates/prover-types" && clean "$ROOT/bin/protoc" --include_imports --include_source_info \
    -o "$EV/schemas.fds" -I proto/ -I "$ROOT/protoc/usr/include" --experimental_allow_proto3_optional \
    proto/worker.proto proto/cluster.proto)
  test -s "$EV/schemas.fds"
  gate "both protobuf schemas compile"

  scoped fetch-examples 30 "$ROOT/source/examples" cargo "+$TC" fetch --locked
  scoped fetch-root 30 "$ROOT/source" cargo "+$TC" fetch --locked
  locks | tee "$EV/crates.txt"
  # Unpacked copies are not covered by the lock digests. Set them aside; the build re-unpacks offline.
  mkdir "$ROOT/set-aside"
  for p in registry/src git/checkouts; do
    if [ -e "$ROOT/cargo-home/$p" ]; then mv "$ROOT/cargo-home/$p" "$ROOT/set-aside/${p%/*}"; fi
  done
  test "$(source_tree)" = "$TREE"
  gate "locked dependencies match; source tree unchanged"
  STATUS=PASS
  exit 0
fi

CLEAN+=(CARGO_NET_OFFLINE=true)
recheck before-build-fib clean
STATUS=FAIL                             # from here on, a stop is a failed build, not a refusal
RC=0
scoped build-fib 90 "$ROOT/source/examples" \
  cargo "+$TC" build --offline --release --locked -p fibonacci-script --bin rlt_fib || RC=$?
AFTER=$(source_tree)
echo "$AFTER" > "$EV/source-after-build.tree"
RUNNER="$ROOT/target/sp1-native-bins/release/sp1-core-executor-runner-binary"
if [ -f "$RUNNER" ]; then sha256sum "$RUNNER" > "$EV/native-runner.sha256"; fi   # kept even on failure
test "$RC" -eq 0
test "$AFTER" = "$TREE"
gate "rlt_fib built; source tree unchanged"

ELF="$ROOT/target/elf-compilation/riscv64im-succinct-zkvm-elf/release/fibonacci-program"
clean "$ROOT/target/release/rlt_fib" elf "$ROOT/fibonacci-program.elf"   # returns before any prover starts
cmp "$ELF" "$ROOT/fibonacci-program.elf"
(cd "$ROOT" && sha256sum target/release/rlt_fib fibonacci-program.elf) > "$EV/artifacts.sha256"
gate "embedded guest ELF equals compiled guest ELF"

recheck before-build-verify unpacked
RC=0
scoped build-verify 90 "$ROOT/source/examples" \
  cargo "+$TC" build --offline --release --locked -p fibonacci-script --bin rlt_verify || RC=$?
test "$RC" -eq 0
(cd "$ROOT" && sha256sum target/release/rlt_verify) >> "$EV/artifacts.sha256"
recheck after-build unpacked
cat "$EV/artifacts.sha256"
gate "rlt_verify built. Proof gates B03-B05 NOT_RUN"
STATUS=PASS
