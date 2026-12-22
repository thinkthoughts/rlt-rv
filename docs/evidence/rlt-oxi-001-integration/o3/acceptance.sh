#!/bin/sh
# RLT-OXI-001 O3 acceptance: the O3 study, then the accepted O1 and O2 gates and the RLT-RV suite on the same tree.
#
#   O3_CANDIDATE=<40-hex commit> O3_LEAN=<Lean 4.35.0 bin directory> sh acceptance.sh OUT_DIR
#
# Also needs RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED,
# Rust 1.97.0 on PATH, git, Python 3.10+, and network for pip and the pinned kernels. Run as an ordinary user.
# O3_KERNELS=DIR reuses the three pinned RLT kernels (rlt, rv, audit) of the O2 acceptance; otherwise they are built here.
# Keep OUT_DIR and the checkout outside /srv: the suite's sandbox tests mount over /srv and would hide them.
# The O3 study exits 1 by design: Q03, U01 and V05 are recorded deviations. S03 passes only on exactly those three
# and on verdicts equal to the developer record.
set -u
[ $# = 1 ] && [ ! -e "$1" ] || { sed -n '2,14p' "$0"; exit 64; }
case $(realpath -m "$1") in /srv/*) echo "OUT_DIR must be outside /srv"; exit 64 ;; esac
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
kernels() {  # the three pins the accepted gates use
  mkdir -p "$K" || return 1
  for row in rlt:06763c72114953a9b1f2251b8e7d993aae9674a6 rv:58f1d40b3e07fb0e2681e5208da319a1f388a7ce audit:5b89f97a32f0628e5a810e3e47eb049352535107; do
    d=$K/${row%%:*}; c=${row#*:}
    if [ ! -e "$d" ]; then
      git init -q "$d" && git -C "$d" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$c" && git -C "$d" -c advice.detachedHead=false checkout -q FETCH_HEAD \
        && (cd "$d" && cargo build -q --release --locked) || return 1
    fi
    [ "$(git -C "$d" rev-parse HEAD)" = "$c" ] && [ -x "$d/target/release/rlt" ] || { echo "$d is not a built $c"; return 1; }
    echo "$d $c $(sha256sum "$d/target/release/rlt" | cut -c1-64)"
  done; }
study() {
  "$V" -I "$O3/o3.py" run --out "$OUT/study" --lean "$O3_LEAN"; [ $? = 1 ] || { echo "unexpected exit"; return 1; }
  "$V" -I "$O3/o3.py" verify "$OUT/study" && cmp "$OUT/study/results.json" "$O3/developer/results.json" && echo "verdicts equal the developer record"; }
suite() { cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit "$V" -m unittest discover -s tests -t .; }
stage S00-IDENTITY identity
stage S01-INSTALL install
stage S02-KERNELS kernels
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
