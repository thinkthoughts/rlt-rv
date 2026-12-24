#!/bin/sh
# RLT-RV-006B3 independent acceptance. Run as an ordinary user, from a full clone at the pinned candidate.
#
#   C006B3=<40-hex candidate> sh docs/evidence/rlt-rv-006b3/acceptance.sh OUT_DIR
#
# Needs Linux, git, Python 3.10+ with venv, and network for pip only. Lean, OxiLean, Nanoda and the RLT kernel are optional;
# suites skip what is absent. Keep OUT_DIR and the clone outside /srv.
# Every stage must PASS. S07 takes about 18 minutes, the rest about 9. Exit 0 only if all pass.
set -u
[ $# = 1 ] && [ ! -e "$1" ] && [ -n "${C006B3:-}" ] || { sed -n '2,10p' "$0"; exit 64; }
case $(realpath -m "$1") in /srv/*) echo "OUT_DIR must be outside /srv"; exit 64 ;; esac
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd); mkdir -p "$1/logs"; OUT=$(cd "$1" && pwd)
T=$OUT/stages.tsv; : > "$T"; V=$OUT/venv/bin/python; export PYTHONDONTWRITEBYTECODE=1; unset PYTHONPATH
BASE=5b8a95e3541be478cee18e3a52305681daa41641; B2=3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba; REG=2c116d0a1f0960ac94c60d5042dca6ee8682f4d5
stage() { name=$1; shift; "$@" > "$OUT/logs/$name.txt" 2>&1; c=$?; [ $c = 0 ] && s=PASS || s=FAIL; printf '%s\t%s\t%s\n' "$name" "$s" "$c" | tee -a "$T"; }
g() { git -C "$ROOT" "$@"; }
identity() {
  [ "$(g rev-parse HEAD)" = "$C006B3" ] && [ -z "$(g status --porcelain)" ] || { echo "HEAD or worktree"; return 1; }
  g merge-base --is-ancestor $BASE HEAD && g merge-base --is-ancestor $B2 HEAD && g merge-base --is-ancestor $REG HEAD || return 1; echo "candidate $C006B3"; }
boundary() {  # the accepted base, 006A, 006B and 006B2 stay byte-identical, apart from the command module
  [ -z "$(g diff --name-only --diff-filter=a $BASE HEAD)" ] || { g diff --name-status --diff-filter=a $BASE HEAD; return 1; }
  bad=$(g diff --name-only --diff-filter=a $REG HEAD | grep -vxF src/rlt_rv/execution/__main__.py)
  new=$(g diff --name-only --diff-filter=A $REG HEAD | grep -vE '^(src/rlt_rv/execution/caller\.py|(src/rlt_rv/data|spec)/execution-report-1\.schema\.json|tests/test_execution_caller\.py|docs/RLT-RV-006B3-EVIDENCE\.md|docs/evidence/rlt-rv-006b3/.+)$')
  [ -z "$bad$new" ] || { echo "$bad"; echo "$new"; return 1; }
  [ -z "$(g diff --name-only $B2 $REG -- src sdk studio spec tests)" ] || { echo "code came before the registration"; return 1; }
  lines=$(cat "$ROOT"/src/rlt_rv/execution/*.py | wc -l); echo "source lines $lines"; [ "$lines" -le 850 ]; }
install() { python3 -m venv "$OUT/venv" && "$V" -m pip install -q "$ROOT" "$ROOT/sdk" && "$V" -m pip check; }
registration() {  # registered before the code, unchanged since, and consistent with itself
  g diff --exit-code $REG HEAD -- docs/RLT-RV-006B3-REGISTRATION.md docs/RLT-RV-006B3-AMENDMENT-001.md docs/evidence/rlt-rv-006b3/controls.json docs/evidence/rlt-rv-006b3/amendment-001 || return 1
  "$V" -I "$HERE/check_registration.py" && "$V" -I "$HERE/amendment-001/check_amendment.py"; }
fixtures() { for d in . b2 b2-found; do (cd "$ROOT/tests/data/execution/$d" && sha256sum -c --quiet SHA256SUMS) || return 1; done; echo "three fixture sets intact"; }
controls() { cd "$ROOT" && "$V" -m tests.test_execution_caller "$OUT/results.json" && cmp "$OUT/results.json" "$HERE/results.json" && echo "equal to the developer record"; }
stage S00-IDENTITY identity
stage S01-BOUNDARY boundary
stage S02-INSTALL install
stage S03-REGISTRATION registration
stage S04-FIXTURES fixtures
stage S05-CONTROLS-AND-MUTANTS controls
stage S06-CHECKER-TESTS sh -c "cd '$ROOT' && '$V' -m unittest tests.test_execution_correspondence tests.test_execution_returned_results tests.test_execution_caller"
stage S07-RV-SUITE sh -c "cd '$ROOT' && '$V' -m unittest discover -s tests -t ."
stage S08-SDK-SUITE sh -c "cd '$ROOT/sdk' && '$V' -m unittest discover -s tests"
if grep -qv 'PASS' "$T"; then echo "RLT_RV_006B3_ACCEPTANCE=FAIL"; else echo "RLT_RV_006B3_ACCEPTANCE=PASS"; fi | tee "$OUT/verdict.txt"
"$V" -V > "$OUT/python.txt" 2>&1; rm -rf "$OUT/venv"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum SHA256SUMS)
grep -q PASS "$OUT/verdict.txt"
