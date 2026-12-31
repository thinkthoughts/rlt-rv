#!/usr/bin/env bash
# Control-flow tests for build.sh with STUB compilers. Builds nothing, proves nothing.
# Usage: runner_controls.sh NEW_WORK_DIR CARGO_HOME ACQUIRED_DIR
#   CARGO_HOME: filled by `cargo fetch --locked`; ACQUIRED_DIR: from acquire.sh.
# Real here: SP1 source, crates, git objects, Ubuntu packages, protoc, and both schemas.
# Changed in the tested copy: root path, guest archive digest, RAM and disk thresholds, time path.
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir "$1" || exit 2
X=$(cd "$1" && pwd)
CH=$(cd "$2" && pwd)
IN=$(cd "$3" && pwd)
mkdir -p "$X"/{bin,roots,g/bin,h/bin,badpkg/packages}
for t in riscv64im-succinct-zkvm-elf x86_64-unknown-linux-gnu; do
  mkdir -p "$X/g/lib/rustlib/$t/lib"; echo "$t" > "$X/g/lib/rustlib/$t/lib/libstd-1.rlib"
done
echo launcher > "$X/g/bin/rustc"; echo driver > "$X/g/lib/librustc_driver-1.so"
echo lld > "$X/g/lib/rust-lld"; echo host > "$X/h/bin/rustc"
tar czf "$X/guest.tgz" -C "$X/g" .
cp -a "$X/g" "$X/g-bad"; echo changed > "$X/g-bad/lib/librustc_driver-1.so"
cp "$IN"/packages/* "$X/badpkg/packages/"; echo x >> "$X"/badpkg/packages/libprotoc23_*.deb

# Each stub reads its fault from ROOT.fault, where ROOT is the parent of the private HOME.
cat > "$X/bin/rustup" <<S
#!/bin/bash
f=\$(cat "\${HOME%/home}.fault" 2>/dev/null)
g=$X/g; [ "\$f" = sysroot ] && g=$X/g-bad
[ "\$f" = toolchain-after-fetch ] && [ -e "\$HOME/../evidence/fetch.status" ] && g=$X/g-bad
case "\$1" in --version) echo stub; exit;; esac
t=\$2; shift 2
if [ "\$*" = "rustc --print sysroot" ]; then [ "\$t" = succinct ] && echo "\$g" || echo $X/h
elif [ "\$1" = cargo ]; then echo "cargo 1.100.0 (3acc79c0c 2026-11-05)"
else echo "commit-hash: 0ef1bc386059596dada8fb65b50425aab2ea637a"; fi
S
cat > "$X/bin/cargo" <<S
#!/bin/bash
f=\$(cat "\${HOME%/home}.fault"); shift; env | cut -d= -f1 | sort > "\${HOME%/home}.env"
swap() { mv "\$1" "\$1.orig-\$\$"; echo bad > "\$1"; mv "\$1.orig-\$\$" "\$HOME/"; }
if [ "\$1" = fetch ]; then
  [ -d "\$CARGO_HOME/registry" ] && exit 0
  cp -as $CH/registry "\$CARGO_HOME/"; mkdir -p "\$CARGO_HOME/git/checkouts"
  [ "\$f" = git ] && mkdir "\$CARGO_HOME/git/db" || ln -s $CH/git/db "\$CARGO_HOME/git/db"
  [ "\$f" = crate ] && swap "\$(ls "\$CARGO_HOME"/registry/cache/*/anyhow-1.0.100.crate)"
  [ "\$f" = zmij ] && swap "\$(ls "\$CARGO_HOME"/registry/cache/*/zmij-1.0.12.crate)"
  exit 0
fi
[ "\$f" = compile ] && { echo 'Could not find protoc'; exit 101; }
[ "\$f" = mutate ] && echo x >> ../Cargo.lock
for c in "\$CARGO_HOME"/registry/cache/*/zmij-1.0.{12,21}.crate; do
  n=\$(basename "\$c" .crate); d=\$(dirname "\${c/cache/src}"); [ -d "\$d/\$n" ] || { mkdir -p "\$d"; tar xzf "\$c" -C "\$d"; }
  [ "\$f" = unpacked ] && echo '// x' >> "\$d/\$n/src/lib.rs"
done
b="\${@: -1}"; T=\$CARGO_TARGET_DIR; E=\$T/elf-compilation/riscv64im-succinct-zkvm-elf/release
[ "\$f" = protoc-late ] && [ \$b = rlt_verify ] && echo x >> "\$HOME/../protoc/usr/bin/protoc"
mkdir -p \$T/release \$T/sp1-native-bins/release \$E
echo runner > \$T/sp1-native-bins/release/sp1-core-executor-runner-binary; echo ELF > \$E/fibonacci-program
w=ELF; [ "\$f" = elf ] && w=OTHER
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
chmod +x "$X"/bin/*
export PATH="$X/bin:$PATH" SP1_ZKVM_MAX_MEMORY=12345 SP1_PROVER=mock   # must not reach cargo

between() { # changes made after a passing fetch, before build
  local root=$1 c
  case "$2" in
    protoc-changed) echo x >> "$root/protoc/usr/bin/protoc" ;;
    protoc-extra) echo x > "$root/protoc/usr/include/google/protobuf/extra.proto" ;;
    wrapper-changed) echo '# x' >> "$root/bin/protoc" ;;
    package-changed) echo x >> "$(ls "$root"/evidence/packages/protobuf-compiler_*.deb)" ;;
    crate-after-fetch) c=$(ls "$root"/cargo-home/registry/cache/*/zmij-1.0.12.crate)
      mv "$c" "$root/home/"; echo bad > "$c" ;;
    source-planted) mkdir -p "$root/cargo-home/registry/src/x/zmij-1.0.12" ;;
    source-after-fetch) echo "// x" >> "$root/source/crates/sdk/src/lib.rs" ;;
    runner-edited) echo '# x' >> "$root.c4/candidate-004/check_inputs.py" ;;
  esac
}
scenario() { # NAME STAGES WANT_STATUS WANT_LAST_GATE
  local name=$1 stages=$2 want=$3 last=$4 root="$X/roots/$1" stage got sealed ok=OK inputs=$IN s
  mkdir -p "$root.c4/candidate-004"
  cp "$HERE"/../sp1_local_fib.rs "$HERE"/../sp1_locked_build.rs "$root.c4/"
  cp "$HERE"/{check_inputs.py,apply_changes.py,packages.txt,rlt_verify.rs} "$root.c4/candidate-004/"
  s="$root.c4/candidate-004/build.sh"
  sed -e "s#^ROOT=.*#ROOT=$root#" -e "s#/usr/bin/time#$X/bin/gtime#g" -e 's/22\*1024\*1024/1024*1024/' \
    -e 's/55\*1024\*1024/10*1024*1024/' -e 's/20\*1024\*1024/2*1024*1024/' \
    -e "s/3177f1ad[0-9a-f]*/$(sha256sum < "$X/guest.tgz" | cut -c1-64)/" "$HERE/build.sh" > "$s"
  echo "$name" > "$root.fault"
  [ "$name" = deb ] && inputs="$X/badpkg"
  for stage in $stages; do
    if [ "$stage" = fetch ]; then bash "$s" fetch "$inputs" "$X/guest.tgz" > "$root.fetch.log" 2>&1
    else between "$root" "$name"; bash "$s" build > "$root.build.log" 2>&1; fi
  done
  got=$(cat "$root/evidence/$stage.status" 2>/dev/null); sealed=no
  (cd "$root/evidence" && sha256sum --quiet -c "$stage.sha256") > /dev/null 2>&1 && sealed=yes
  if [ "$want" = BLOCKED ]; then   # evidence no longer matches its seal: build never starts
    [ ! -e "$root/evidence/build.status" ] && [ ! -e "$root/target" ] && got=BLOCKED && sealed=yes
  fi
  g=$(tail -1 "$root/evidence/$stage.gates" 2>/dev/null)
  case "$g" in *"$last"*) ;; *) ok=BAD ;; esac
  [ "$got" = "$want" ] && [ "$sealed" = yes ] || ok=BAD
  if [ "$name" = honest ]; then
    grep -E '^(SP1_|USER)' "$root.env" && ok=BAD
    bash "$s" build > /dev/null 2>&1 && ok=BAD
    bash "$s" fetch "$inputs" "$X/guest.tgz" > /dev/null 2>&1 && ok=BAD
    (cd "$root/evidence" && sha256sum --quiet -c build.sha256) || ok=BAD
  fi
  echo "$ok $name stage=$stage status=${got:-none} sealed=$sealed last=[${g#GATE }]" | tee "$root.result"
}
ENVI='environment and toolchain identities'
run_all() {
  while IFS='|' read -r n s w l; do
    scenario "$n" "$s" "$w" "$l" &
    while [ "$(jobs -rp | wc -l)" -ge 2 ]; do sleep 1; done
  done
  wait
}
run_all <<L
honest|fetch build|PASS|rlt_verify built
sysroot|fetch|REFUSED|$ENVI
deb|fetch|REFUSED|guest sysroot equals pinned archive
crate|fetch|REFUSED|fetch-root exit=0
zmij|fetch|REFUSED|fetch-root exit=0
git|fetch|REFUSED|fetch-root exit=0
protoc-changed|fetch build|REFUSED|$ENVI
protoc-extra|fetch build|REFUSED|$ENVI
wrapper-changed|fetch build|REFUSED|$ENVI
crate-after-fetch|fetch build|REFUSED|$ENVI
source-planted|fetch build|REFUSED|$ENVI
runner-edited|fetch build|REFUSED|$ENVI
toolchain-after-fetch|fetch build|REFUSED|$ENVI
source-after-fetch|fetch build|REFUSED|$ENVI
package-changed|fetch build|BLOCKED|
compile|fetch build|FAIL|build-fib exit=101
mutate|fetch build|FAIL|build-fib exit=0
elf|fetch build|FAIL|rlt_fib built; source tree unchanged
unpacked|fetch build|FAIL|embedded guest ELF equals compiled guest ELF
protoc-late|fetch build|FAIL|build-verify exit=0
L
n=$(ls "$X"/roots/*.result | wc -l); good=$(cat "$X"/roots/*.result | grep -c '^OK ')
echo "runner controls: $good/$n as expected (20 registered)"
[ "$n" -eq 20 ] && [ "$good" -eq 20 ]
