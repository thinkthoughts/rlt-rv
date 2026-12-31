#!/usr/bin/env bash
# RLT-PRUFOLD-001B Candidate 4, stage A: acquire pinned inputs. Compiles nothing. No sudo, no apt.
# Usage: acquire.sh NEW_DIRECTORY --authorized [--guest]
#   --guest also downloads the succinct compiler archive and links it if `succinct` is missing.
set -euo pipefail
umask 077
test "$#" -ge 2 -a "$#" -le 3 && test "$2" = "--authorized" && test "${3:---guest}" = "--guest" ||
  { echo "Usage: $0 NEW_DIRECTORY --authorized [--guest]"; exit 2; }
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir "$1"
D=$(cd "$1" && pwd)
get() { curl --proto '=https' --retry 3 -fsSL -o "$1" "$2"; }

# Ubuntu's dated snapshot: the same bytes for everyone, with the signature chain kept beside them.
S=https://snapshot.ubuntu.com/ubuntu/20261231T200000Z
mkdir "$D/packages"
get "$D/packages/InRelease" "$S/dists/jammy-updates/InRelease"
for c in main universe; do
  get "$D/packages/Packages-$c.gz" "$S/dists/jammy-updates/$c/binary-amd64/Packages.gz"
done
while read -r _ _ path; do get "$D/packages/${path##*/}" "$S/$path"; done < "$HERE/packages.txt"
python3 -I "$HERE/check_inputs.py" provenance "$HERE/packages.txt" "$D/packages" | tee "$D/provenance.txt"

# A dated toolchain beside the existing ones; `stable` already means 1.101.0 upstream.
M="$D/channel-rust-1.100.0.toml"
get "$M" https://static.rust-lang.org/dist/channel-rust-1.100.0.toml
echo "3051e859570f64a8c5acb9d09e87425db52c7d97287c67e8f6d57d7d34ef9258  $M" | sha256sum -c -
BEFORE=$(cd / && rustup show active-toolchain)
rustup toolchain install 1.100.0 --profile minimal --no-self-update
test "$(cd / && rustup show active-toolchain)" = "$BEFORE"
rustup run 1.100.0 rustc -Vv | tee "$D/host-rustc.txt"
grep -qFx 'commit-hash: 0ef1bc386059596dada8fb65b50425aab2ea637a' "$D/host-rustc.txt"

if [ "${3:-}" = "--guest" ]; then
  G="$D/succinct-toolchain.tar.gz"
  get "$G" https://github.com/succinctlabs/rust/releases/download/succinct-1.100.1-64bit/rust-toolchain-x86_64-unknown-linux-gnu.tar.gz
  test "$(stat -c %s "$G")" -eq 400826032
  echo "3177f1ad2f5d8fe2e6191a89f5d2a7e34086454a044e4bc0a522214381057dd6  $G" | sha256sum -c -
  if ! rustup toolchain list | grep -q '^succinct'; then
    mkdir "$D/succinct"
    tar --no-same-owner -xzf "$G" -C "$D/succinct"
    rustup toolchain link succinct "$D/succinct"
  fi
fi
(cd "$D" && find . -maxdepth 2 -type f ! -name receipt.sha256 -print0 | sort -z | xargs -0 sha256sum) > "$D/receipt.sha256"
echo "PASS: C4 acquisition. Inputs: $D"
