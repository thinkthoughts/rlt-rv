#!/bin/sh
# RLT-RV-006B2 independent acceptance. Run as an ordinary user, from a full clone at the pinned candidate.
#
#   C006B2=<40-hex candidate> sh docs/evidence/rlt-rv-006b2/acceptance.sh OUT_DIR
#
# Needs git, Python 3.10+ with venv, and network for pip only. Lean, OxiLean, Nanoda and the RLT kernel are optional;
# suites skip what is absent. Keep OUT_DIR and the clone outside /srv.
# Every stage must PASS. S07 takes about 14 minutes, the rest about 4. Exit 0 only if all pass.
set -u
[ $# = 1 ] && [ ! -e "$1" ] && [ -n "${C006B2:-}" ] || { sed -n '2,10p' "$0"; exit 64; }
case $(realpath -m "$1") in /srv/*) echo "OUT_DIR must be outside /srv"; exit 64 ;; esac
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd); mkdir -p "$1/logs"; OUT=$(cd "$1" && pwd)
T=$OUT/stages.tsv; : > "$T"; V=$OUT/venv/bin/python; export PYTHONDONTWRITEBYTECODE=1; unset PYTHONPATH
BASE=5b8a95e3541be478cee18e3a52305681daa41641; OLD=ab05d2cf383a54a3d17563340f76de0b4b136120; REG=1a5658e55f5b12652517ad2b1f3ae7dbb06a4ab0
stage() { name=$1; shift; "$@" > "$OUT/logs/$name.txt" 2>&1; c=$?; [ $c = 0 ] && s=PASS || s=FAIL; printf '%s\t%s\t%s\n' "$name" "$s" "$c" | tee -a "$T"; }
g() { git -C "$ROOT" "$@"; }
identity() {
  [ "$(g rev-parse HEAD)" = "$C006B2" ] && [ -z "$(g status --porcelain)" ] || { echo "HEAD or worktree"; return 1; }
  g merge-base --is-ancestor $BASE HEAD && g merge-base --is-ancestor $OLD HEAD && g merge-base --is-ancestor $REG HEAD || return 1; echo "candidate $C006B2"; }
boundary() {  # the accepted base and all of 006A and 006B stay byte-identical, apart from the checker and its test file
  [ -z "$(g diff --name-only --diff-filter=a $BASE HEAD)" ] || { g diff --name-status --diff-filter=a $BASE HEAD; return 1; }
  bad=$(g diff --name-only --diff-filter=a $OLD HEAD | grep -vE '^(src/rlt_rv/execution/(__init__|__main__|record)\.py|tests/test_execution_correspondence\.py)$')
  new=$(g diff --name-only --diff-filter=A $OLD HEAD | grep -vE '^(src/rlt_rv/execution/statement\.py|(src/rlt_rv/data|spec)/execution-(claim|correspondence)-2\.schema\.json|tests/test_execution_returned_results\.py|tests/data/execution/b2(-found)?/.+|docs/RLT-RV-006B2-[A-Z]+\.md|docs/evidence/rlt-rv-006b2/.+)$')
  [ -z "$bad$new" ] || { echo "$bad"; echo "$new"; return 1; }
  lines=$(cat "$ROOT"/src/rlt_rv/execution/*.py | wc -l); echo "source lines $lines"; [ "$lines" -le 600 ]; }
install() { python3 -m venv "$OUT/venv" && "$V" -m pip install -q "$ROOT" "$ROOT/sdk" && "$V" -m pip check; }
registration() {  # registered before the code, unchanged since, and consistent with itself
  E=docs/evidence/rlt-rv-006b2
  g diff --exit-code $REG HEAD -- docs/RLT-RV-006B2-REGISTRATION.md $E/controls.json $E/check_registration.py $E/check-result.json tests/data/execution/b2 || return 1
  [ -z "$(g diff --name-only $OLD $REG -- src sdk studio tests/test_execution_correspondence.py)" ] || { echo "code came before the registration"; return 1; }
  "$V" -I "$HERE/check_registration.py"; }
fixtures() { for d in . b2 b2-found; do (cd "$ROOT/tests/data/execution/$d" && sha256sum -c --quiet SHA256SUMS) || return 1; done; echo "three fixture sets intact"; }
controls() { cd "$ROOT" && "$V" -m tests.test_execution_returned_results "$OUT/results.json" && cmp "$OUT/results.json" "$HERE/results.json" &&
  "$V" -m tests.test_execution_correspondence "$OUT/results-006b-controls.json" && cmp "$OUT/results-006b-controls.json" "$HERE/results-006b-controls.json" && echo "equal to the developer record"; }
stage S00-IDENTITY identity
stage S01-BOUNDARY boundary
stage S02-INSTALL install
stage S03-REGISTRATION registration
stage S04-FIXTURES fixtures
stage S05-CONTROLS-AND-MUTANTS controls
stage S06-CHECKER-TESTS sh -c "cd '$ROOT' && '$V' -m unittest tests.test_execution_correspondence tests.test_execution_returned_results"
stage S07-RV-SUITE sh -c "cd '$ROOT' && '$V' -m unittest discover -s tests -t ."
stage S08-SDK-SUITE sh -c "cd '$ROOT/sdk' && '$V' -m unittest discover -s tests"
if grep -qv 'PASS' "$T"; then echo "RLT_RV_006B2_ACCEPTANCE=FAIL"; else echo "RLT_RV_006B2_ACCEPTANCE=PASS"; fi | tee "$OUT/verdict.txt"
"$V" -V > "$OUT/python.txt" 2>&1; rm -rf "$OUT/venv"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum SHA256SUMS)
grep -q PASS "$OUT/verdict.txt"
