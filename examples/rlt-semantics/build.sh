#!/bin/sh
# Verify rlt-rv's own reconciliation semantics with the RLT kernel, through rlt-rv.
# Usage: build.sh OUTDIR      Needs RLT_RV_RLT_ROOT (RLT checkout at the pinned commit, binary built).
# Exit 0 only when the overall assessment is VERIFIED.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$1
RV=${RLT_RV:-rlt-rv}
PY=${PYTHON:-python3}
: "${RLT_RV_RLT_ROOT:?set RLT_RV_RLT_ROOT to an RLT checkout at the pinned commit}"
[ ! -e "$OUT" ] || { echo "refusing to overwrite $OUT" >&2; exit 2; }
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
"$PY" -I "$HERE/make_inputs.py" "$STAGE"
$RV init "$OUT" --title "rlt-rv reconciliation semantics, verified with the RLT kernel" --requirements "$STAGE/requirements.json"
$RV -w "$OUT" import checks "$STAGE/checks.json"
$RV -w "$OUT" validate
$RV -w "$OUT" reconcile --allow-exec --strict
$RV -w "$OUT" report
grep -q '"status": "VERIFIED"' "$OUT/reports/assessment.json" || { echo "overall assessment is not VERIFIED" >&2; exit 1; }
