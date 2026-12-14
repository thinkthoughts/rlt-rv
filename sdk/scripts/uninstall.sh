#!/bin/sh
# Remove an RLT SDK installation: the links its install.json lists (only links into it) and its prefix.
#
#   sh PREFIX/uninstall.sh            (installed copy)
#   sh sdk/scripts/uninstall.sh [PREFIX]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
if [ $# -gt 0 ]; then PREFIX=$1
elif [ -f "$HERE/install.json" ]; then PREFIX=$HERE
else PREFIX=${RLT_SDK_HOME:-$HOME/.local/share/rlt-sdk}; fi
[ -f "$PREFIX/install.json" ] || { echo "uninstall: no install.json in $PREFIX" >&2; exit 1; }
PREFIX=$(cd "$PREFIX" && pwd)
grep -q '"format": "rlt-sdk/install/1"' "$PREFIX/install.json" || { echo "uninstall: $PREFIX/install.json is not an rlt-sdk manifest" >&2; exit 1; }
for l in $(sed -n '/"links"/,/]/p' "$PREFIX/install.json" | grep -o '"/[^"]*"' | tr -d '"'); do
  if [ -L "$l" ]; then
    case "$(readlink "$l")" in
      "$PREFIX"/*) rm -f "$l"; echo "removed link $l" ;;
      *) echo "kept $l (points elsewhere)" ;;
    esac
  fi
done
rm -rf "$PREFIX"
echo "removed $PREFIX"
