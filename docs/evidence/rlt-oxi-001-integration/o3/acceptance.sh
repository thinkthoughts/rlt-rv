#!/bin/sh
# RLT-OXI-001 O3 acceptance: the O3 study, then the accepted O1 and O2 gates and the RLT-RV suite on the same tree.
#
#   O3_CANDIDATE=<40-hex commit> O3_LEAN=<Lean 4.35.0 bin directory> sh acceptance.sh OUT_DIR
#
# Also needs RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED,
# Rust 1.97.0 on PATH, git, Python 3.10+, and network for pip and the pinned kernels. Run as an ordinary user.
# O3_KERNELS=DIR reuses kernels already built by `o2.py kernels`.
# The O3 study exits 1 by design: Q03, U01 and V05 are recorded deviations. S03 passes only on exactly those three
# and on verdicts equal to the developer record.
set -u
[ $# = 1 ] && [ ! -e "$1" ] || { sed -n '2,13p' "$0"; exit 64; }
O3=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$O3/../../../.." && pwd); O1=$O3/../o1; O2=$O3/../o2
mkdir -p "$1/logs"; OUT=$(cd "$1" && pwd); K=${O3_KERNELS:-$OUT/kernels}; T=$OUT/stages.tsv; : > "$T"
V=$OUT/venv/bin/python; ACCEPTED="src sdk studio spec backends formal examples tests scripts"; BASE=5b8a95e3541be478cee18e3a52305681daa41641
export PYTHONDONTWRITEBYTECODE=1
stage() { n=$1; shift; "$@" > "$OUT/logs/$n.txt" 2>&1; c=$?; [ $c = 0 ] && s=PASS || s=FAIL; printf '%s\t%s\t%s\n' "$n" "$s" "$c" | tee -a "$T"; }
identity() {
  [ "$(git -C "$ROOT" rev-parse HEAD)" = "$O3_CANDIDATE" ] && [ -z "$(git -C "$ROOT" status --porcelain)" ] || { echo "HEAD or worktree"; return 1; }
  git -C "$ROOT" merge-base --is-ancestor 0926e4f8c13dad0fc5257cbf58953a148a84d626 HEAD || { echo "registration"; return 1; }
  git -C "$ROOT" diff --exit-code --stat 1ce59ddcb6811c83fde614ace26968620033bde8 HEAD -- $ACCEPTED || return 1
  git -C "$ROOT" diff --exit-code --stat "$BASE" HEAD -- "docs/evidence/rlt-oxi-001-integration/o0" "docs/evidence/rlt-oxi-001-integration/o1" "docs/evidence/rlt-oxi-001-integration/o2" || return 1
  [ -z "$(git -C "$ROOT" diff --name-only --diff-filter=MDRT "$BASE" HEAD)" ] || { echo "an existing file changed"; return 1; }
  echo "candidate $O3_CANDIDATE, accepted source and O0-O2 evidence unchanged"; }
install() { python3 -m venv "$OUT/venv" && "$V" -m pip install -q "$ROOT" "$ROOT/sdk" "$ROOT/studio" && "$V" -m pip check; }
study() {
  "$V" -I "$O3/o3.py" run --out "$OUT/study" --lean "$O3_LEAN"; [ $? = 1 ] || { echo "unexpected exit"; return 1; }
  "$V" -I "$O3/o3.py" verify "$OUT/study" && cmp "$OUT/study/results.json" "$O3/developer/results.json" && echo "verdicts equal the developer record"; }
suite() { cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit "$V" -m unittest discover -s tests -t .; }
stage S00-IDENTITY identity
stage S01-INSTALL install
[ -n "${O3_KERNELS:-}" ] && stage S02-KERNELS test -d "$K/rlt" || stage S02-KERNELS "$V" -I "$O2/o2.py" kernels "$K"
stage S03-O3-STUDY study
stage S04-O1-CONTROLS "$V" -I "$O1/controls.py" --src "$ROOT/src" --controls "$ROOT" --out "$OUT/logs/o1.jsonl"
stage S05-O1-MUTANTS "$V" -I "$O1/mutants.py" --src "$ROOT/src" --controls "$ROOT" --out "$OUT/logs/o1-mutants.json"
stage S06-O1-M11 "$V" -I "$O1/f01/reverse-mutant.py" --src "$ROOT/src" --controls "$ROOT" --out "$OUT/logs/o1-m11.json"
stage S07-O2-CONTROLS "$V" -I "$O2/controls.py" --out "$OUT/logs/o2.jsonl" --rlt-root "$K/rlt"
stage S08-O2-TESTS "$V" -m unittest discover -s "$O2/tests"
stage S09-RV-SUITE suite
if grep -qv 'PASS' "$T"; then echo "O3_ACCEPTANCE=FAIL"; r=1; else echo "O3_ACCEPTANCE=PASS"; r=0; fi | tee "$OUT/verdict.txt"
rm -rf "$OUT/venv"; [ -n "${O3_KERNELS:-}" ] || rm -rf "$OUT/kernels"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum SHA256SUMS)
grep -q PASS "$OUT/verdict.txt"
