#!/bin/sh
# RLT-RV-006B independent acceptance. Run as an ordinary user, from a full clone at the pinned candidate.
#
#   C006B=<40-hex candidate> sh docs/evidence/rlt-rv-006b/acceptance.sh OUT_DIR
#
# Needs git, Python 3.10+ with venv, and network for pip and one small fetch from thinkthoughts/velvet.
# Lean, OxiLean, Nanoda and the RLT kernel are optional; suites skip what is absent. Keep OUT_DIR and the clone outside /srv.
# Every stage must PASS. S07 takes about 12 minutes, the rest about 2. Exit 0 only if all pass.
set -u
[ $# = 1 ] && [ ! -e "$1" ] && [ -n "${C006B:-}" ] || { sed -n '2,10p' "$0"; exit 64; }
case $(realpath -m "$1") in /srv/*) echo "OUT_DIR must be outside /srv"; exit 64 ;; esac
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd); mkdir -p "$1/logs"; OUT=$(cd "$1" && pwd)
T=$OUT/stages.tsv; : > "$T"; V=$OUT/venv/bin/python; export PYTHONDONTWRITEBYTECODE=1; unset PYTHONPATH
BASE=5b8a95e3541be478cee18e3a52305681daa41641; REG=77f6467ddf69d265434fd85ff40c27e5620c1b44; AMD=7b18cebe82debd0beca3b3606fad6cba4fcdb7a9
O3=018f2148b21c1b20cedd353506b0706adef46b94; VELVET=ff041652e647fa088f84bde041e5508707eade4d
stage() { name=$1; shift; "$@" > "$OUT/logs/$name.txt" 2>&1; c=$?; [ $c = 0 ] && s=PASS || s=FAIL; printf '%s\t%s\t%s\n' "$name" "$s" "$c" | tee -a "$T"; }
g() { git -C "$ROOT" "$@"; }
identity() {
  [ "$(g rev-parse HEAD)" = "$C006B" ] && [ -z "$(g status --porcelain)" ] || { echo "HEAD or worktree"; return 1; }
  g merge-base --is-ancestor $BASE HEAD && g merge-base --is-ancestor $AMD HEAD || return 1; echo "candidate $C006B"; }
additions() {  # accepted files stay byte-identical; new files stay inside the registered paths
  [ -z "$(g diff --name-only --diff-filter=a $BASE HEAD)" ] || { g diff --name-status --diff-filter=a $BASE HEAD; return 1; }
  bad=$(g diff --name-only $BASE HEAD | grep -vE '^(src/rlt_rv/execution/[a-z_]+\.py|(src/rlt_rv/data|spec)/execution-[a-z]+-1\.schema\.json|tests/test_execution_correspondence\.py|tests/data/execution/.+|docs/.+)$')
  [ -z "$bad" ] || { echo "$bad"; return 1; }
  lines=$(cat "$ROOT"/src/rlt_rv/execution/*.py | wc -l); echo "source lines $lines"; [ "$lines" -le 400 ]; }
install() { python3 -m venv "$OUT/venv" && "$V" -m pip install -q "$ROOT" "$ROOT/sdk" && "$V" -m pip check; }
registration() {  # registered before the code, unchanged since, and consistent with itself
  g diff --exit-code $REG HEAD -- docs/evidence/rlt-rv-006b/controls.json docs/evidence/rlt-rv-006b/check_registration.py docs/RLT-RV-006B-REGISTRATION.md || return 1
  g diff --exit-code $AMD HEAD -- docs/evidence/rlt-rv-006b/amendment-001.json docs/RLT-RV-006B-AMENDMENT-001.md || return 1
  [ -z "$(g ls-tree -r --name-only $AMD -- src/rlt_rv/execution)" ] || { echo "code came before the amendment"; return 1; }
  "$V" -I "$HERE/check_registration.py"; }
fixtures() {  # copied files equal their sources
  D=$ROOT/tests/data/execution; (cd "$D" && sha256sum -c --quiet SHA256SUMS) || return 1
  g cat-file -e $O3 2>/dev/null || g fetch -q origin $O3 || return 1
  P=docs/evidence/rlt-oxi-001-integration/o3
  for r in fixtures/exports/Exec.ndjson fixtures/exports/VelvetC16.ndjson fixtures/exports/ChainBadProof.ndjson fixtures/exports/Axioms.ndjson fixtures/src/Exec.lean \
           fixtures/src/Chain.lean fixtures/velvet-c16/D1_velvet.lean fixtures/velvet-c16/D1_velvet_unused.log developer/observations/execution/unused.log \
           developer/observations/execution/used.log developer/observations/execution/count_five.log; do
    g show "$O3:$P/$r" | cmp - "$D/o3/$(basename $r)" || return 1; done
  W=$OUT/velvet; git init -q "$W" && git -C "$W" fetch -q --depth 1 https://github.com/thinkthoughts/velvet $VELVET || return 1
  R=research/rlt-velvet-001a
  for r in Velvet/Examples/StateT.lean $R/lean/Statements.lean $R/evidence/run-a/logs/S3_exec.log $R/evidence/run-a/logs/statements.log; do
    git -C "$W" show "$VELVET:$r" | cmp - "$D/velvet/$(basename $r)" || return 1; done
  rm -rf "$W"; echo "15 copied files equal their sources"; }
controls() { cd "$ROOT" && "$V" -m tests.test_execution_correspondence "$OUT/results.json" && cmp "$OUT/results.json" "$HERE/results.json" && echo "equal to the developer record"; }
stage S00-IDENTITY identity
stage S01-ADDITIONS-ONLY additions
stage S02-INSTALL install
stage S03-REGISTRATION registration
stage S04-FIXTURES fixtures
stage S05-CONTROLS-AND-MUTANTS controls
stage S06-CHECKER-TESTS sh -c "cd '$ROOT' && '$V' -m unittest tests.test_execution_correspondence"
stage S07-RV-SUITE sh -c "cd '$ROOT' && '$V' -m unittest discover -s tests -t ."
stage S08-SDK-SUITE sh -c "cd '$ROOT/sdk' && '$V' -m unittest discover -s tests"
if grep -qv 'PASS' "$T"; then echo "RLT_RV_006B_ACCEPTANCE=FAIL"; r=1; else echo "RLT_RV_006B_ACCEPTANCE=PASS"; r=0; fi | tee "$OUT/verdict.txt"
"$V" -V > "$OUT/python.txt" 2>&1; rm -rf "$OUT/venv"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum SHA256SUMS)
grep -q PASS "$OUT/verdict.txt"
