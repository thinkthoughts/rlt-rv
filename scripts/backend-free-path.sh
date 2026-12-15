#!/bin/sh
# Print a PATH on which the SDK's optional Lean backends cannot be discovered.
#
#   P=$(sh scripts/backend-free-path.sh DIR) && PATH=$P command ...
#
# The SDK falls back from its environment variables to PATH, so unsetting the variables alone leaves an installed
# backend in use (docs/RLT-SDK-002-CORRECTION-001.md). Each PATH directory holding a backend, under either of the two
# names the SDK looks up, is replaced by a directory of links to everything else in it, below DIR (absent or empty).
# Other tools there stay reachable. The original directories are only read. A relative or empty PATH entry is dropped:
# what it finds depends on the current directory. Exit 1 if a backend would still be found.
set -eu
[ $# -eq 1 ] || { echo "usage: backend-free-path.sh DIR" >&2; exit 64; }
mkdir -p "$1"; D=$(cd "$1" && pwd)
[ -z "$(ls -A "$D")" ] || { echo "backend-free-path: $D is not empty" >&2; exit 64; }
NAMES="oxilean-verify rlt-oxi-nanoda-perdecl"
out=""; n=0; rest="$PATH:"
while [ -n "$rest" ]; do
  d=${rest%%:*}; rest=${rest#*:}
  case $d in /*) ;; *) echo "backend-free-path: dropped relative PATH entry '$d'" >&2; continue ;; esac
  hit=0; for b in $NAMES; do [ ! -e "$d/$b" ] || hit=1; done
  if [ $hit = 1 ]; then
    n=$((n + 1)); mkdir "$D/$n"
    find "$d/" -mindepth 1 -maxdepth 1 ! -name oxilean-verify ! -name rlt-oxi-nanoda-perdecl -exec ln -s -t "$D/$n" {} +
    echo "backend-free-path: $d replaced by $D/$n" >&2
    d="$D/$n"
  fi
  out="$out${out:+:}$d"
done
for b in $NAMES; do
  if f=$(PATH=$out; command -v "$b"); then echo "backend-free-path: $b is still found at $f" >&2; exit 1; fi
done
printf '%s\n' "$out"
