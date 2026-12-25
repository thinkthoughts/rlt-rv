#!/bin/sh
# RLT-OXI-003 replay. Usage, from a fresh clone at the candidate, as an ordinary user:
#   OXI3_CANDIDATE=<40-hex commit> sh docs/evidence/rlt-oxi-003/acceptance.sh OUT_DIR
# Real kernels: RLT_SDK_OXILEAN_VERIFY, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED (each with its build record beside it).
# Without them the kernel stages are NOT_RUN and the result is INCOMPLETE, never PASS.
# Exit: 0 PASS, 1 FAIL, 3 INCOMPLETE, 64 usage.
set -u
BASE=5b8a95e3541be478cee18e3a52305681daa41641
OUT=${1:?usage: acceptance.sh OUT_DIR}; PY=${PYTHON:-python3}
[ "$(id -u)" -ne 0 ] || { echo "run as an ordinary user"; exit 64; }
[ ! -e "$OUT" ] || { echo "$OUT exists"; exit 64; }
mkdir -p "$OUT/logs"; OUT=$(cd "$OUT" && pwd); ROOT=$(cd "$(dirname "$0")/../../.." && pwd); cd "$ROOT" || exit 64
E=docs/evidence/rlt-oxi-003
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$ROOT/src:$ROOT/sdk/src"
stage() { n=$1; shift; "$@" > "$OUT/logs/$n.log" 2>&1; c=$?; [ $c -eq 0 ] && s=PASS || s=FAIL; printf '%s\t%s\t%s\n' "$n" "$s" "$c" >> "$OUT/stages.tsv"; echo "$n $s"; }
skip() { printf '%s\tNOT_RUN\t-\n' "$1" >> "$OUT/stages.tsv"; echo "$1 NOT_RUN: $2"; }
identity() {
  [ "$(git rev-parse HEAD)" = "${OXI3_CANDIDATE:?set OXI3_CANDIDATE to the published commit}" ] && [ -z "$(git status --porcelain)" ] || return 1
  git diff --name-status "$BASE" HEAD | grep -v '^A' | cut -f2 | sort > "$OUT/changed.txt"
  if [ -f sdk/tests/test_oxi003.py ]; then printf 'sdk/src/rlt_sdk/cli.py\nsdk/src/rlt_sdk/lean_cli.py\nsdk/src/rlt_sdk/workspace/ops.py\n'; fi | cmp - "$OUT/changed.txt"
}
order() { # registered before implemented
  r=$(git log --format=%H --diff-filter=A -- $E/controls.json) && i=$(git log --format=%H --diff-filter=A -- src/rlt_rv/crosskernel/core.py) && [ "$r" != "$i" ] && git merge-base --is-ancestor "$r" "$i" && git diff --quiet "$r" HEAD -- $E/controls.json $E/corpus.json
}
unit() { "$PY" -m unittest discover "$@"; }
stage S01-identity identity
stage S02-registered-first order
stage S03-controls "$PY" $E/verify.py controls "$OUT/controls.json"
stage S04-mutants "$PY" $E/verify.py mutants "$OUT/mutants.json"
stage S05-unit unit -s tests -t . -p 'test_crosskernel.py'
if [ -f sdk/tests/test_oxi003.py ]; then stage S06-sdk-correction unit -s sdk/tests -p test_oxi003.py; fi
if [ -n "${RLT_SDK_OXILEAN_VERIFY:-}" ] && [ -n "${RLT_SDK_NANODA_PINNED:-}" ] && [ -n "${RLT_SDK_NANODA_PATCHED:-}" ]; then
  O=oxilean=$RLT_SDK_OXILEAN_VERIFY; N=nanoda=$RLT_SDK_NANODA_PINNED; P=nanoda-patched-candidate=$RLT_SDK_NANODA_PATCHED
  stage S07-corpus "$PY" -m rlt_rv.crosskernel corpus $E/corpus.json --root . --engine "$O" --engine "$N" --engine "$P" --out "$OUT/corpus.json"
  stage S08-live "$PY" $E/verify.py live "$OUT/live" "$O" "$N" "$P"
else skip S07-corpus "no kernels given"; skip S08-live "no kernels given"; fi
stage S09-rlt-rv-suite unit -s tests -t .
stage S10-sdk-suite unit -s sdk/tests -p 'test_*.py'
if cut -f2 "$OUT/stages.tsv" | grep -q FAIL; then V=FAIL; X=1; elif grep -q NOT_RUN "$OUT/stages.tsv"; then V=INCOMPLETE; X=3; else V=PASS; X=0; fi
echo "OXI3_REPLAY=$V candidate=$(git rev-parse HEAD)" | tee "$OUT/verdict.txt"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS)
exit $X
