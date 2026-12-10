#!/bin/sh
# Rebuild the example verification workspace from the committed inputs.
# Usage: build.sh [OUTDIR]     (default: ./workspace next to this script)
# Environment: RLT_RV (command, default "rlt-rv"), PYTHON (default "python3").
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${1:-$HERE/workspace}
RV=${RLT_RV:-rlt-rv}
PY=${PYTHON:-python3}

if [ -e "$OUT" ]; then
  if [ -f "$OUT/rlt-rv.json" ]; then rm -rf "$OUT"; else echo "refusing to overwrite $OUT (not an rlt-rv workspace)" >&2; exit 2; fi
fi
ARCH=$(mktemp -d)
trap 'rm -rf "$ARCH"' EXIT
"$PY" -I "$HERE/make_archives.py" "$ARCH"

$RV init "$OUT" --title "Euler 1747 reciprocal verification pilot (synthetic fixture)"
$RV -w "$OUT" import requirements "$ARCH/B-REVIEWER-INPUT.zip" --adapter euler1747
$RV -w "$OUT" import checks "$HERE/checks.json"
$RV -w "$OUT" import submission "$ARCH/reviewer-a-review.zip" --reviewer reviewer-a --adapter euler1747 \
    --sha256 "$(cat "$HERE/reviewer-a.sha256")"
$RV -w "$OUT" import submission "$ARCH/reviewer-b-review.tar" --reviewer reviewer-b --adapter euler1747
# The fixture contains deliberate defects, so validate is expected to exit 1.
set +e
$RV -w "$OUT" validate
code=$?
set -e
[ "$code" -eq 1 ] || { echo "expected validate exit 1, got $code" >&2; exit 1; }
$RV -w "$OUT" reconcile --allow-exec
$RV -w "$OUT" report
