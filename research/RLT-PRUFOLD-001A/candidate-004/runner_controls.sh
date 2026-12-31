#!/usr/bin/env bash
# Control-flow tests for build.sh with STUB compilers. Builds nothing, proves nothing.
# Usage: runner_controls.sh NEW_WORK_DIR CARGO_HOME   (CARGO_HOME: filled by `cargo fetch --locked`)
# Changes made to the tested copy: root path, stub digests, RAM and disk thresholds, /usr/bin/time path.
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir "$1" || exit 2
X=$(cd "$1" && pwd)
CH=$(cd "$2" && pwd)
mkdir -p "$X"/{bin,debs,pkg,c4,roots,g/bin,h/bin}
for t in riscv64im-succinct-zkvm-elf x86_64-unknown-linux-gnu; do
  mkdir -p "$X/g/lib/rustlib/$t/lib"; echo "$t" > "$X/g/lib/rustlib/$t/lib/libstd-1.rlib"
done
echo launcher > "$X/g/bin/rustc"; echo driver > "$X/g/lib/librustc_driver-1.so"
echo lld > "$X/g/lib/rust-lld"; echo host > "$X/h/bin/rustc"
tar czf "$X/guest.tgz" -C "$X/g" .
cp -a "$X/g" "$X/g-bad"; echo changed > "$X/g-bad/lib/librustc_driver-1.so"

cat > "$X/bin/rustup" <<S
#!/bin/bash
g=$X/g; [ -e "$X/FAULT.sysroot" ] && g=$X/g-bad
case "\$1" in --version) echo stub; exit;; esac
t=\$2; shift 2
if [ "\$*" = "rustc --print sysroot" ]; then [ "\$t" = succinct ] && echo "\$g" || echo $X/h
elif [ "\$1" = cargo ]; then echo "cargo 1.100.0 (3acc79c0c 2026-11-05)"
else echo "commit-hash: 0ef1bc386059596dada8fb65b50425aab2ea637a"; fi
S
cat > "$X/bin/cargo" <<S
#!/bin/bash
shift; env | cut -d= -f1 | sort > $X/env.seen
if [ "\$1" = fetch ]; then
  [ -d "\$CARGO_HOME/registry" ] && exit 0
  cp -as $CH/registry "\$CARGO_HOME/"; mkdir -p "\$CARGO_HOME/git/checkouts"
  [ -e $X/FAULT.git ] && mkdir "\$CARGO_HOME/git/db" || ln -s $CH/git/db "\$CARGO_HOME/git/db"
  if [ -e $X/FAULT.crate ]; then
    c=\$(ls "\$CARGO_HOME"/registry/cache/*/anyhow-1.0.100.crate); mv "\$c" "\$c.orig"; echo bad > "\$c"; fi
  exit 0
fi
[ -e $X/FAULT.compile ] && { echo 'Could not find protoc'; exit 101; }
[ -e $X/FAULT.mutate ] && echo x >> ../Cargo.lock
b="\${@: -1}"; T=\$CARGO_TARGET_DIR; E=\$T/elf-compilation/riscv64im-succinct-zkvm-elf/release
mkdir -p \$T/release \$T/sp1-native-bins/release \$E
echo runner > \$T/sp1-native-bins/release/sp1-core-executor-runner-binary; echo ELF > \$E/fibonacci-program
w=ELF; [ -e $X/FAULT.elf ] && w=OTHER
printf '#!/bin/sh\necho %s > "\$2"\n' \$w > \$T/release/\$b; chmod +x \$T/release/\$b
S
cat > "$X/bin/systemd-run" <<'S'
#!/bin/bash
while [[ "$1" == -* ]]; do [ "$1" = -p ] && shift; shift; done
exec "$@"
S
cat > "$X/bin/gtime" <<'S'
#!/bin/bash
o=$3; shift 3; "$@"; r=$?; echo "stub rc=$r" > "$o"; exit $r
S
for d in protobuf-compiler libprotoc23 libprotobuf23 libprotobuf-dev; do
  p="$X/pkg/$d"; mkdir -p "$p"/{DEBIAN,usr/bin,usr/include/google/protobuf}
  printf 'Package: stub\nVersion: 1\nArchitecture: amd64\nMaintainer: x\nDescription: x\n' > "$p/DEBIAN/control"
  if [ "$d" = protobuf-compiler ]; then
    printf '%s\n' '#!/bin/bash' '[ "$1" = --version ] && { echo libprotoc 3.12.4; exit; }' \
      'while [ $# -gt 0 ]; do [ "$1" = -o ] && echo fds > "$2"; shift; done' > "$p/usr/bin/protoc"
    chmod 755 "$p/usr/bin/protoc"
  fi
  chmod 755 "$p" "$p/DEBIAN"
  dpkg-deb -b "$p" "$X/debs/${d}_3.12.4-1ubuntu7.22.04.6_amd64.deb" >/dev/null
done
chmod +x "$X"/bin/*
cp "$HERE"/{apply_changes.py,check_inputs.py,rlt_verify.rs} "$X/c4/"
cp "$HERE"/../sp1_local_fib.rs "$HERE"/../sp1_locked_build.rs "$X/"
export PATH="$X/bin:$PATH" SP1_ZKVM_MAX_MEMORY=12345 SP1_PROVER=mock   # must not reach cargo
BAD=0
scenario() { # NAME FAULT STAGES WANT_STATUS
  local name=$1 fault=$2 stages=$3 want=$4 s="$X/c4/$1.sh" ev="$X/roots/$1/evidence" stage got sealed d
  sed -e "s#^ROOT=.*#ROOT=$X/roots/$name#" -e "s#/usr/bin/time#$X/bin/gtime#g" -e 's/22\*1024\*1024/1024*1024/' -e 's/55\*1024\*1024/25*1024*1024/' \
    -e "s/3177f1ad[0-9a-f]*/$(sha256sum < "$X/guest.tgz" | cut -c1-64)/" "$HERE/build.sh" > "$s"
  for d in "$X"/debs/*.deb; do
    sed -i -E "s/^[0-9a-f]{64} ($(basename "$d"))/$(sha256sum < "$d" | cut -c1-64) \1/" "$s"
  done
  [ "$fault" = none ] || touch "$X/FAULT.$fault"
  for stage in $stages; do
    if [ "$stage" = fetch ]; then bash "$s" fetch "$X/debs" "$X/guest.tgz"; else bash "$s" build; fi > "$X/$name.$stage.log" 2>&1
  done
  [ "$fault" = none ] || mv "$X/FAULT.$fault" "$X/$name.fault"
  got=$(cat "$ev/$stage.status"); sealed=no
  (cd "$ev" && sha256sum --quiet -c "$stage.sha256") && sealed=yes
  [ "$got" = "$want" ] && [ "$sealed" = yes ] || BAD=1
  echo "$name stage=$stage status=$got want=$want evidence_sealed=$sealed last_gate=$(tail -1 "$ev/$stage.gates")"
}
scenario honest none "fetch build" PASS
grep -E '^(SP1_|USER)' "$X/env.seen" && { echo "environment leak"; BAD=1; }
bash "$X/c4/honest.sh" build >/dev/null 2>&1 && { echo "rebuild over evidence accepted"; BAD=1; }
bash "$X/c4/honest.sh" fetch "$X/debs" "$X/guest.tgz" >/dev/null 2>&1 && { echo "refetch over evidence accepted"; BAD=1; }
(cd "$X/roots/honest/evidence" && sha256sum --quiet -c build.sha256) || BAD=1
scenario changed-compiler-library sysroot fetch REFUSED
scenario changed-crate crate fetch REFUSED
scenario missing-git-dependency git fetch REFUSED
scenario compile-failure compile "fetch build" FAIL
scenario source-changed-by-build mutate "fetch build" FAIL
scenario embedded-elf-differs elf "fetch build" FAIL
[ "$BAD" = 0 ] && echo "PASS: runner controls" || { echo "FAIL: runner controls"; exit 1; }
