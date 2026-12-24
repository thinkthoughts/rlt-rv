#!/bin/sh
# RV-DEV-017 independent acceptance. Run as an ordinary user, from a full clone at the pinned candidate.
#
#   C017=<40-hex candidate> sh docs/evidence/rv-dev-017/acceptance.sh OUT_DIR
#
# Needs Linux, git, Python 3.10+ with venv, and network for pip only. Lean is not needed. With RLT_SDK_OXILEAN_VERIFY and
# RLT_SDK_OXILEAN_PROVENANCE set to the accepted build, S05 also runs the rule controls through OxiLean; without them it
# reports NOT_RUN. Keep OUT_DIR and the clone outside /srv. Every stage must PASS or, for S05, be NOT_RUN.
# PASS means that the recorded results reproduce, including the three recorded deviations with OxiLean.
set -u
[ $# = 1 ] && [ ! -e "$1" ] && [ -n "${C017:-}" ] || { sed -n '2,11p' "$0"; exit 64; }
case $(realpath -m "$1") in /srv/*) echo "OUT_DIR must be outside /srv"; exit 64 ;; esac
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd); mkdir -p "$1/logs"; OUT=$(cd "$1" && pwd)
T=$OUT/stages.tsv; : > "$T"; V=$OUT/venv/bin/python; export PYTHONDONTWRITEBYTECODE=1; unset PYTHONPATH
BASE=5b8a95e3541be478cee18e3a52305681daa41641; REG=0f57dd4eae6c880246a530a71ba0fc468b31f713
OXE=${RLT_SDK_OXILEAN_VERIFY:-}; OXP=${RLT_SDK_OXILEAN_PROVENANCE:-}; unset RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE
stage() { name=$1; shift; "$@" > "$OUT/logs/$name.txt" 2>&1; c=$?; case $c in 0) s=PASS ;; 77) s=NOT_RUN ;; *) s=FAIL ;; esac; printf '%s\t%s\t%s\n' "$name" "$s" "$c" | tee -a "$T"; }
g() { git -C "$ROOT" "$@"; }
identity() {
  [ "$(g rev-parse HEAD)" = "$C017" ] && [ -z "$(g status --porcelain)" ] || { echo "HEAD or worktree"; return 1; }
  g merge-base --is-ancestor $BASE HEAD && g merge-base --is-ancestor $REG HEAD || return 1; echo "candidate $C017"; }
boundary() {
  bad=$(g diff --name-only --no-renames $BASE HEAD | grep -vE '^(src/rlt_rv/backends/(axiom_identity|oxilean)\.py|tests/test_axiom_identity\.py|tests/data/axiom_identity/.+|docs/RV-DEV-017-[A-Z]+\.md|docs/evidence/rv-dev-017/.+)$')
  [ -z "$bad" ] || { echo "$bad"; return 1; }
  [ -z "$(g diff --name-only $BASE $REG -- src sdk studio spec tests/*.py)" ] || { echo "code came before the registration"; return 1; }
  n=$(g diff --numstat $BASE HEAD -- src | awk '{s+=$1} END {print s}'); echo "added source lines $n"; [ "$n" -le 260 ]; }
registration() {  # registered before the code, and unchanged since
  g diff --exit-code $REG HEAD -- docs/RV-DEV-017-REGISTRATION.md docs/evidence/rv-dev-017/controls.json docs/evidence/rv-dev-017/check_registration.py || return 1
  python3 -I "$HERE/check_registration.py" && (cd "$ROOT/tests/data/axiom_identity" && sha256sum -c --quiet SHA256SUMS); }
install() { cp -r "$ROOT" "$OUT/src" && python3 -m venv "$OUT/venv" && "$V" -m pip install -q "$OUT/src" "$OUT/src/sdk" && "$V" -m pip check; c=$?; rm -rf "$OUT/src"; return $c; }
controls() { cd "$ROOT" && "$V" -m tests.test_axiom_identity "$OUT/results.json" && cmp "$OUT/results.json" "$HERE/results.json" && echo "equal to the developer record"; }
oxilean() { [ -n "$OXE" ] && [ -n "$OXP" ] || { echo "OxiLean is not configured"; return 77; }
  cd "$ROOT" && RLT_SDK_OXILEAN_VERIFY=$OXE RLT_SDK_OXILEAN_PROVENANCE=$OXP "$V" -m tests.test_axiom_identity --oxilean "$OUT/results-oxilean.json"
  cmp "$OUT/results-oxilean.json" "$HERE/results-oxilean.json" && echo "equal to the developer record, three deviations included"; }
stage S00-IDENTITY identity
stage S01-BOUNDARY boundary
stage S02-REGISTRATION registration
stage S03-INSTALL install
stage S04-CONTROLS-AND-MUTANTS controls
stage S05-OXILEAN oxilean
stage S06-RV-SUITE sh -c "cd '$ROOT' && '$V' -m unittest discover -s tests -t ."
stage S07-SDK-SUITE sh -c "cd '$ROOT/sdk' && '$V' -m unittest discover -s tests"
if grep -q 'FAIL' "$T"; then r=FAIL; elif grep -q NOT_RUN "$T"; then r=PASS_WITHOUT_OXILEAN; else r=PASS; fi
echo "RV_DEV_017_ACCEPTANCE=$r" | tee "$OUT/verdict.txt"
"$V" -V > "$OUT/python.txt" 2>&1; rm -rf "$OUT/venv"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum SHA256SUMS)
[ $r != FAIL ]
