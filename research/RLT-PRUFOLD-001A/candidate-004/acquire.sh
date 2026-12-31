#!/usr/bin/env bash
# RLT-PRUFOLD-001B Candidate 4, stage A: acquire pinned inputs. NETWORK + ONE ROOTLESS INSTALL.
# Run only after the operator authorizes acquisition. Compiles nothing. No sudo, no apt changes.
set -euo pipefail
umask 077
test "$#" -eq 2 && test "$2" = "--authorized" || { echo "Usage: $0 NEW_DIRECTORY --authorized"; exit 2; }
mkdir "$1"
D=$(cd "$1" && pwd)

# Ubuntu 22.04 (jammy-updates / jammy-security), amd64. Digests from the signed package indexes.
while read -r sha size path; do
  f="$D/${path##*/}"
  # archive.ubuntu.com drops superseded versions; the dated snapshot service keeps them.
  curl --proto '=http,https' -fsSL -o "$f" "http://archive.ubuntu.com/ubuntu/$path" ||
    curl --proto '=https' -fsSL -o "$f" "https://snapshot.ubuntu.com/ubuntu/20261231T200000Z/$path"
  test "$(stat -c %s "$f")" -eq "$size"
  echo "$sha  $f" | sha256sum -c -
done <<'PINS'
a124cc30fadf8e83f86fd7e1b9c776befd336d092bb81f95de1dc39d79b61ce7 29196 pool/universe/p/protobuf/protobuf-compiler_3.12.4-1ubuntu7.22.04.6_amd64.deb
470ba9e90c9aeb788abf819c71f15a69605c47e6f510d56fba723e790365b6f1 662358 pool/main/p/protobuf/libprotoc23_3.12.4-1ubuntu7.22.04.6_amd64.deb
b3680d038ac8272d3793d7c3eda651b19522127e7679c9c504f7ac548bbdf2ce 877428 pool/main/p/protobuf/libprotobuf23_3.12.4-1ubuntu7.22.04.6_amd64.deb
1ac0147f49bc089cd57c8aabb78617211d950b3ba0df28ecd0f65e0515a5884a 1346664 pool/main/p/protobuf/libprotobuf-dev_3.12.4-1ubuntu7.22.04.6_amd64.deb
PINS

# A dated toolchain beside the existing ones. `stable` already means 1.101.0 upstream.
M="$D/channel-rust-1.100.0.toml"
curl --proto '=https' -fsSL -o "$M" https://static.rust-lang.org/dist/channel-rust-1.100.0.toml
echo "3051e859570f64a8c5acb9d09e87425db52c7d97287c67e8f6d57d7d34ef9258  $M" | sha256sum -c -
BEFORE=$(cd / && rustup show active-toolchain)
rustup toolchain install 1.100.0 --profile minimal --no-self-update
test "$(cd / && rustup show active-toolchain)" = "$BEFORE"
rustup run 1.100.0 rustc -Vv | grep -Fx 'commit-hash: 0ef1bc386059596dada8fb65b50425aab2ea637a'
echo "PASS: C4 acquisition. Inputs: $D"
