#!/bin/sh
# RLT-OXI-001 O2 VPS acceptance (registration 001 §4.4; registration 002; Correction 001 / registration 003).
#
#   sh docs/evidence/rlt-oxi-001-integration/o2/vps-acceptance.sh OUT_DIR
#
# Run from a fresh, clean checkout of the pinned candidate, as a non-root user. Two passes:
#   pass 1 (RLT_O2_NATIVE_SUPPLEMENT / _SHA256 unset): every stage except the native observation and its
#           validation (NOT_RUN by design); result INCOMPLETE. Send OUT_DIR/native-supplement/supplement.json to
#           the reviewer, who verifies it (and, if the release archive was supplied, the extracted bin/lean and
#           bin/leanexport digests) and returns its SHA-256.
#   pass 2 (both set to the reviewer-approved file and digest): the full gate. Only pass 2 can PASS.
#
# Environment (required unless marked optional)
#   RLT_O2_CANDIDATE                 expected 40-hex candidate commit (the checkout HEAD must equal it)
#   PYTHON                           base interpreter >= 3.10 (default python3)
#   RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED
#                                    the O1-accepted VPS artifacts (registration 001 §2); never discovered on PATH
#   RLT_O2_KERNELS                   directory with built RLT roots rlt/ (06763c7), rv/ (58f1d40), audit/ (5b89f97);
#                                    commits and target/release/rlt digests are checked against O1 acceptance
#   RLT_O2_LEAN, RLT_O2_LEANEXPORT   official Lean 4.37.0-rc1 bin/lean and bin/leanexport (absent: native stages NOT_RUN)
#   RLT_O2_LEAN_ARCHIVE              optional: lean-4.37.0-rc1-linux.tar.zst (identity only)
#   RLT_O2_NATIVE_SUPPLEMENT, RLT_O2_NATIVE_SUPPLEMENT_SHA256   pass 2 only
#
# Stage statuses: PASS, FAIL, NOT_RUN (native input absent by design), BLOCKED (a prerequisite failed). The live
# comparison and the native observation run only after S00, the installation, the installed-file digests, the
# inherited RLT roots and the preflight all PASS. The result comes from procedure.py finish (stage set, exits and every stage record),
# the evidence is sealed by procedure.py seal (nested manifests included, no symlinks), and the archive is checked;
# O2_ACCEPTANCE=PASS is printed only after all three succeed.
# Exit status: 0 PASS; 1 FAIL (including seal or archive failure); 2 usage; 3 INCOMPLETE.
set -u
[ $# -eq 1 ] || { sed -n '2,33p' "$0" >&2; exit 2; }
OUT=$1
ROOT=$(cd "$(dirname "$0")/../../../.." && pwd)
O2=$ROOT/docs/evidence/rlt-oxi-001-integration/o2
O1=$ROOT/docs/evidence/rlt-oxi-001-integration/o1
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3, 10)' 2>/dev/null || { echo "o2: Python >= 3.10 required" >&2; exit 2; }
[ "$(id -u)" != 0 ] || { echo "o2: run as a non-root user" >&2; exit 2; }
for v in RLT_O2_CANDIDATE RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PINNED RLT_SDK_NANODA_PATCHED RLT_O2_KERNELS; do
  eval "x=\${$v:-}"; [ -n "$x" ] || { echo "o2: $v is required" >&2; exit 2; }
done
PASSNO=1
if [ -n "${RLT_O2_NATIVE_SUPPLEMENT:-}" ] && [ -n "${RLT_O2_NATIVE_SUPPLEMENT_SHA256:-}" ]; then PASSNO=2; fi
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd)
[ -z "$(ls -A "$OUT")" ] || { echo "o2: $OUT must be empty" >&2; exit 2; }
K=$(cd "$RLT_O2_KERNELS" && pwd)
L=$OUT/logs; R=$OUT/records; mkdir -p "$L" "$R"
STAGES=$OUT/stages.tsv; printf 'stage\texpected\tobserved\tstatus\tdetail\n' > "$STAGES"
export PIP_DISABLE_PIP_VERSION_CHECK=1
unset RLT_O2_SYNTH_PLAN 2>/dev/null || :
unset RLT_RV_IN_REPLAY 2>/dev/null || :  # the replay-propagation tests must run (O1: all six passed)
rec() { printf '%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" "$5" >> "$STAGES"; printf '%-24s %-8s %s\n' "$1" "$4" "$5"; }
stage() { # ID EXPECTED_EXIT LOG CMD...
  id=$1; want=$2; log=$3; shift 3
  "$@" > "$log" 2>&1; c=$?
  if [ "$c" = "$want" ]; then rec "$id" "$want" "$c" PASS "$(tail -n 1 "$log" | tr '\t' ' ' | cut -c1-160)"
  else rec "$id" "$want" "$c" FAIL "$(tail -n 3 "$log" | tr '\t\n' '  ' | cut -c1-200)"; fi
}
notrun() { rec "$1" - - NOT_RUN "$2"; }
blocked() { rec "$1" - - BLOCKED "$2"; }
ok() { awk -F'\t' -v s="$1" '$1==s && $4=="PASS" {f=1} END {exit !f}' "$STAGES"; }
status_of() { awk -F'\t' -v s="$1" '$1==s {print $4}' "$STAGES"; }

echo "== RLT-OXI-001 O2 VPS acceptance (pass $PASSNO) of $(git -C "$ROOT" rev-parse HEAD) into $OUT"
# ---------------------------------------------------------------- S00 checkout identity
{
  echo "head $(git -C "$ROOT" rev-parse HEAD)"; echo "tree $(git -C "$ROOT" rev-parse 'HEAD^{tree}')"; echo "expected $RLT_O2_CANDIDATE"
  git -C "$ROOT" status --porcelain --untracked-files=all | head -20
  for c in 7fb2dbfb4ce95f982d5a5981879d74f1c71f649f 78994f16ce1ffbb26d8a5c61d90b39fd3791c509 8d49b04cd889cf84038b41368fe22314fc6b9590; do
    git -C "$ROOT" merge-base --is-ancestor $c HEAD && echo "registration $c is an ancestor"; done
  git -C "$ROOT" diff --stat 593b31d80ad12a246043ac2abe80a32040ee0778 HEAD -- src sdk studio spec backends formal examples tests scripts
  hostname; uname -a; "$PY" --version; date -u
} > "$L/S00-identity.txt" 2>&1
s00=0
[ "$(git -C "$ROOT" rev-parse HEAD)" = "$RLT_O2_CANDIDATE" ] || s00=1
[ -z "$(git -C "$ROOT" status --porcelain --untracked-files=all)" ] || s00=1
for c in 78994f16ce1ffbb26d8a5c61d90b39fd3791c509 8d49b04cd889cf84038b41368fe22314fc6b9590; do git -C "$ROOT" merge-base --is-ancestor $c HEAD || s00=1; done
[ -z "$(git -C "$ROOT" diff --name-only 593b31d80ad12a246043ac2abe80a32040ee0778 HEAD -- src sdk studio spec backends formal examples tests scripts)" ] || s00=1
if [ $s00 = 0 ]; then rec S00-IDENTITY 0 0 PASS "HEAD = candidate, clean, registrations ancestors, code byte-identical to 593b31d"
else rec S00-IDENTITY 0 1 FAIL "checkout identity (logs/S00-identity.txt)"; fi

# ---------------------------------------------------------------- S01 installation, installed files, inherited RLT roots
V=$OUT/venv; VPY=$V/bin/python
stage S01-INSTALL 0 "$L/S01-install.txt" sh -c "'$PY' -m venv '$V' && '$VPY' -m pip install '$ROOT' '$ROOT/sdk' '$ROOT/studio' && '$VPY' -m pip check"
if ok S01-INSTALL; then
  stage S01-INSTALLED-FILES 0 "$L/S01-installed-files.txt" "$VPY" -I -c "
import sys; sys.path.insert(0, '$O2')
from o2study.identity import installed_files
f, p = installed_files()
for k, v in sorted(f.items()): print(v['sha256'], k, v['path'])
print('problems', p); sys.exit(1 if p else 0)"
  stage S01-KERNELS 0 "$L/S01-kernels.txt" "$VPY" -I "$O2/o2.py" kernels "$K" --record "$R/S01-kernels.json"
else blocked S01-INSTALLED-FILES "installation failed"; blocked S01-KERNELS "installation failed"; fi
GATE=0; ok S00-IDENTITY && ok S01-INSTALL && ok S01-INSTALLED-FILES && ok S01-KERNELS && GATE=1
WHY="prerequisite failed (S00 identity, installation, installed files or inherited RLT roots)"

# ---------------------------------------------------------------- S02-S04 the registered comparison
if [ $GATE = 1 ]; then stage S02-PREFLIGHT 0 "$L/S02-preflight.txt" "$VPY" -I "$O2/o2.py" preflight; else blocked S02-PREFLIGHT "$WHY"; fi
if [ $GATE = 1 ] && ok S02-PREFLIGHT; then stage S03-COMPARISON 0 "$L/S03-comparison.txt" "$VPY" -I "$O2/o2.py" run --out "$OUT/comparison"
else blocked S03-COMPARISON "$WHY or preflight failed"; fi
if [ -d "$OUT/comparison" ] && ok S01-INSTALLED-FILES; then
  stage S04-VALIDATE 0 "$L/S04-validate.txt" "$VPY" -I "$O2/o2.py" validate "$OUT/comparison" --report "$R/S04-validate.json"
else blocked S04-VALIDATE "no comparison evidence"; fi

# ---------------------------------------------------------------- S05-S06 native-source companion (module-scoped)
if [ $GATE != 1 ]; then blocked S05-NATIVE-SUPPLEMENT "$WHY"
elif [ -n "${RLT_O2_LEAN:-}" ]; then
  stage S05-NATIVE-SUPPLEMENT 0 "$L/S05-native-supplement.txt" "$VPY" -I "$O2/o2.py" native-supplement --out "$OUT/native-supplement" \
    --lean "$RLT_O2_LEAN" ${RLT_O2_LEANEXPORT:+--leanexport "$RLT_O2_LEANEXPORT"} ${RLT_O2_LEAN_ARCHIVE:+--release-archive "$RLT_O2_LEAN_ARCHIVE"} \
    --rlt-root "$K/rlt"
else notrun S05-NATIVE-SUPPLEMENT "RLT_O2_LEAN not set: native companion gate open"; fi
if [ $PASSNO = 1 ]; then notrun S06-NATIVE-OBSERVE "pass 1: no reviewer-approved supplement digest yet"
elif [ $GATE = 1 ] && ok S02-PREFLIGHT && ok S05-NATIVE-SUPPLEMENT; then
  stage S06-NATIVE-OBSERVE 0 "$L/S06-native-observe.txt" "$VPY" -I "$O2/o2.py" native-observe --out "$OUT/native" \
    --supplement "$RLT_O2_NATIVE_SUPPLEMENT" --supplement-sha256 "$RLT_O2_NATIVE_SUPPLEMENT_SHA256"
else blocked S06-NATIVE-OBSERVE "$WHY, preflight or native supplement not PASS"; fi
if ok S06-NATIVE-OBSERVE; then
  stage S06-NATIVE-VALIDATE 0 "$L/S06-native-validate.txt" "$VPY" -I "$O2/o2.py" native-validate "$OUT/native" \
    --supplement-sha256 "$RLT_O2_NATIVE_SUPPLEMENT_SHA256" --report "$R/S06-native-validate.json"
elif [ "$(status_of S06-NATIVE-OBSERVE)" = NOT_RUN ]; then notrun S06-NATIVE-VALIDATE "no native observation (pass 1)"
else blocked S06-NATIVE-VALIDATE "native observation not PASS"; fi

# ---------------------------------------------------------------- S07-S13 controls, tests and incumbent O1/F01/Nanoda gates
if ok S01-INSTALL && ok S01-INSTALLED-FILES; then
  stage S07-O2-CONTROLS 0 "$L/S07-o2-controls.txt" "$VPY" -I "$O2/controls.py" --out "$R/S07-o2-controls.jsonl" --rlt-root "$K/rlt"
  stage S07-PROCEDURE-CONTROLS 0 "$L/S07-procedure-controls.txt" "$VPY" -I "$O2/correction-001/procedure_controls.py" --tree "$ROOT" \
    --out "$R/S07-procedure-controls.jsonl" --rlt-root "$K/rlt"
  stage S08-O2-TESTS 0 "$L/S08-o2-tests.txt" "$VPY" -m unittest discover -s "$O2/tests" -v
  stage S09-O1-CONTROLS 0 "$L/S09-o1-controls.txt" sh -c "cd /tmp && '$VPY' -I '$O1/controls.py' --src '$ROOT/src' --controls '$ROOT' --out '$R/S09-o1-controls.jsonl'"
  stage S10-O1-M01-M10 0 "$L/S10-o1-mutants.txt" sh -c "cd /tmp && '$VPY' -I '$O1/mutants.py' --src '$ROOT/src' --controls '$ROOT' --out '$R/S10-o1-mutants.json'"
  stage S11-O1-M11 0 "$L/S11-o1-m11.txt" sh -c "cd /tmp && '$VPY' -I '$O1/f01/reverse-mutant.py' --src '$ROOT/src' --controls '$ROOT' --out '$R/S11-o1-m11.json'"
  stage S12-F01-TESTS 0 "$L/S12-f01.txt" sh -c "cd '$ROOT' && '$VPY' -m unittest tests.test_o1_f01_duplicates -v"
  stage S13-NANODA-CASES 0 "$L/S13-nanoda-cases.txt" "$VPY" -I "$O2/o2.py" nanoda-cases --out "$R"
else for s in S07-O2-CONTROLS S07-PROCEDURE-CONTROLS S08-O2-TESTS S09-O1-CONTROLS S10-O1-M01-M10 S11-O1-M11 S12-F01-TESTS S13-NANODA-CASES; do
  blocked $s "installation or installed files failed"; done; fi

# ---------------------------------------------------------------- S14-S16 incumbent suites; each producer exit bound to its check
if ok S01-INSTALL && ok S01-INSTALLED-FILES; then
  export RLT_STUDIO_TEST_OXILEAN=$RLT_SDK_OXILEAN_VERIFY RLT_STUDIO_TEST_NANODA=$RLT_SDK_NANODA_PINNED RLT_STUDIO_TEST_NANODA_PATCHED=$RLT_SDK_NANODA_PATCHED
  c1=0; (cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit "$VPY" -m unittest discover -s tests -t . -v) > "$L/suite-rltrv.txt" 2>&1 || c1=$?
  c2=0; (cd /tmp && RLT_SDK_RLT_ROOT=$K/rlt "$VPY" -m unittest discover -s "$ROOT/sdk/tests" -t "$ROOT/sdk/tests" -v) > "$L/suite-sdk.txt" 2>&1 || c2=$?
  c3=0; (cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$VPY RLT_SDK_RLT_ROOT=$K/rlt "$VPY" -m unittest test_server test_workflows test_backends test_sdk004c -v) > "$L/suite-studio.txt" 2>&1 || c3=$?
  printf 'rltrv %s\nsdk %s\nstudio %s\n' "$c1" "$c2" "$c3" > "$L/suite-exits.txt"
  stage S14-RLTRV-SUITE 0 "$L/S14-check.txt" "$VPY" -I "$O2/suite_check.py" "$L/suite-rltrv.txt" --producer-exit "$c1" --ran 285 \
    --allow-skip "RLT_RV_EXTRA_PYTHONS not set" --record "$R/S14-suite.json"
  stage S15-SDK-SUITE 0 "$L/S15-check.txt" "$VPY" -I "$O2/suite_check.py" "$L/suite-sdk.txt" --producer-exit "$c2" --ran 139 --record "$R/S15-suite.json"
  stage S16-STUDIO-SUITE 0 "$L/S16-check.txt" "$VPY" -I "$O2/suite_check.py" "$L/suite-studio.txt" --producer-exit "$c3" --ran 60 --record "$R/S16-suite.json"
else for s in S14-RLTRV-SUITE S15-SDK-SUITE S16-STUDIO-SUITE; do blocked $s "installation or installed files failed"; done; fi

# ---------------------------------------------------------------- S17 one-page summary (verified comparison; validated native only)
if ok S04-VALIDATE; then
  if ok S06-NATIVE-VALIDATE; then
    stage S17-SUMMARY 0 "$L/S17-summary.txt" "$VPY" -I "$O2/o2.py" report "$OUT/comparison" --out "$OUT/O2-SUMMARY.md" \
      --native "$OUT/native" --native-supplement-sha256 "$RLT_O2_NATIVE_SUPPLEMENT_SHA256"
  else stage S17-SUMMARY 0 "$L/S17-summary.txt" "$VPY" -I "$O2/o2.py" report "$OUT/comparison" --out "$OUT/O2-SUMMARY.md"; fi
else blocked S17-SUMMARY "comparison evidence not verified"; fi

# ---------------------------------------------------------------- result, seal, archive
rm -rf "$V"
"$PY" -I "$O2/procedure.py" finish "$OUT" --pass "$PASSNO"; fc=$?
res=$(cat "$OUT/result.txt" 2>/dev/null || echo FAIL)
case "$fc:$res" in 0:PASS|3:INCOMPLETE|1:FAIL) ;; *) echo "o2: result checker exit $fc disagrees with result '$res'"; res=FAIL ;; esac
if ! "$PY" -I "$O2/procedure.py" seal "$OUT"; then
  echo "o2: SEAL FAILED: the evidence directory could not be sealed and verified"
  echo "FAIL (seal)" > "$OUT.seal-failure.txt"; res=FAIL; echo FAIL > "$OUT/result.txt"
fi
A=$(dirname "$OUT")/rlt-oxi-001-o2-vps-pass$PASSNO-$(date -u +%Y%m%d%H%M%S).tar.gz
ac=0; tar -czf "$A" -C "$OUT" . || ac=$?
[ "$ac" = 0 ] && { tar -tzf "$A" > /dev/null || ac=$?; }
if [ "$ac" != 0 ]; then
  echo "o2: ARCHIVE FAILED (tar exit $ac); evidence left unarchived in $OUT"
  echo "FAIL (archive, tar exit $ac)" > "$OUT.archive-failure.txt"
  echo "O2_ACCEPTANCE=FAIL"; exit 1
fi
echo "archive $A"; sha256sum "$A"
echo "O2_ACCEPTANCE=$res"
case "$res" in PASS) exit 0 ;; INCOMPLETE) exit 3 ;; *) exit 1 ;; esac
