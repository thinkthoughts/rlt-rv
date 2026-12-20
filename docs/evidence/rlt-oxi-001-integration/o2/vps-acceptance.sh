#!/bin/sh
# RLT-OXI-001 O2 VPS acceptance (docs/RLT-OXI-001-O2-REGISTRATION.md §4.4, docs/RLT-OXI-001-O2-CONTROLS.md).
#
#   sh docs/evidence/rlt-oxi-001-integration/o2/vps-acceptance.sh OUT_DIR
#
# Run from a fresh, clean checkout of the pinned developer candidate, as a non-root user. Two passes:
#   pass 1 (RLT_O2_NATIVE_SUPPLEMENT_SHA256 unset): every stage except the native source observation, which is
#           NOT_RUN; the native identity supplement (OUT_DIR/native-supplement/supplement.json) goes to the
#           reviewer. Result at best INCOMPLETE (native companion gate open).
#   pass 2 (RLT_O2_NATIVE_SUPPLEMENT_SHA256 = the reviewer-verified digest, RLT_O2_NATIVE_SUPPLEMENT = that file):
#           the full gate, native observation included.
#
# Environment (required unless marked optional)
#   RLT_O2_CANDIDATE                 expected 40-hex candidate commit (the checkout HEAD must equal it)
#   PYTHON                           base interpreter >= 3.10 (default python3)
#   RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED
#                                    the O1-accepted VPS artifacts (registration 001 §2); never discovered on PATH
#   RLT_O2_KERNELS                   directory with built RLT checkouts rlt/ (06763c7), rv/ (58f1d40), audit/ (5b89f97)
#   RLT_O2_LEAN                      official Lean 4.37.0-rc1 bin/lean (optional: absent = native companion NOT_RUN)
#   RLT_O2_LEANEXPORT                its bin/leanexport (optional, identity only)
#   RLT_O2_LEAN_ARCHIVE              the release archive lean-4.37.0-rc1-linux.tar.zst (optional, identity only)
#   RLT_O2_NATIVE_SUPPLEMENT, RLT_O2_NATIVE_SUPPLEMENT_SHA256   pass 2 only (see above)
#
# Exit status: 0 PASS (every stage PASS); 1 FAIL; 2 usage; 3 INCOMPLETE (a stage NOT_RUN, e.g. pass 1).
set -u
[ $# -eq 1 ] || { sed -n '2,26p' "$0" >&2; exit 2; }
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
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd)
[ -z "$(ls -A "$OUT")" ] || { echo "o2: $OUT must be empty" >&2; exit 2; }
K=$(cd "$RLT_O2_KERNELS" && pwd)
L=$OUT/logs; R=$OUT/records; mkdir -p "$L" "$R"
STAGES=$OUT/stages.tsv; printf 'stage\texpected\tobserved\tstatus\tdetail\n' > "$STAGES"
export PIP_DISABLE_PIP_VERSION_CHECK=1
unset RLT_RV_IN_REPLAY 2>/dev/null || :  # the replay-propagation tests must run (O1: all six passed)
unset RLT_O2_SYNTH_PLAN 2>/dev/null || :
rec() { printf '%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" "$5" >> "$STAGES"; printf '%-22s %-10s %s\n' "$1" "$4" "$5"; }
stage() { # ID EXPECTED_EXIT LOG CMD...   (runs CMD, compares its exit with EXPECTED_EXIT)
  id=$1; want=$2; log=$3; shift 3
  "$@" > "$log" 2>&1; c=$?
  if [ "$c" = "$want" ]; then rec "$id" "$want" "$c" PASS "$(tail -n 1 "$log" | cut -c1-160)"; else rec "$id" "$want" "$c" FAIL "$(tail -n 3 "$log" | tr '\n' ' ' | cut -c1-200)"; fi
}
notrun() { rec "$1" - - NOT_RUN "$2"; }

echo "== RLT-OXI-001 O2 VPS acceptance of $(git -C "$ROOT" rev-parse HEAD) into $OUT"
# ---------------------------------------------------------------- S00 checkout identity
{
  echo "head $(git -C "$ROOT" rev-parse HEAD)"; echo "tree $(git -C "$ROOT" rev-parse 'HEAD^{tree}')"
  echo "expected $RLT_O2_CANDIDATE"; git -C "$ROOT" status --porcelain --untracked-files=all | head -20
  git -C "$ROOT" merge-base --is-ancestor 7fb2dbfb4ce95f982d5a5981879d74f1c71f649f HEAD && echo "registration 001 is an ancestor"
  git -C "$ROOT" merge-base --is-ancestor 78994f16ce1ffbb26d8a5c61d90b39fd3791c509 HEAD && echo "registration 002 is an ancestor"
  git -C "$ROOT" diff --stat 593b31d80ad12a246043ac2abe80a32040ee0778 HEAD -- src sdk studio spec backends formal examples tests scripts
  hostname; uname -a; "$PY" --version; date -u
} > "$L/S00-identity.txt" 2>&1
s00=0
[ "$(git -C "$ROOT" rev-parse HEAD)" = "$RLT_O2_CANDIDATE" ] || s00=1
[ -z "$(git -C "$ROOT" status --porcelain --untracked-files=all)" ] || s00=1
git -C "$ROOT" merge-base --is-ancestor 78994f16ce1ffbb26d8a5c61d90b39fd3791c509 HEAD || s00=1
[ -z "$(git -C "$ROOT" diff --name-only 593b31d80ad12a246043ac2abe80a32040ee0778 HEAD -- src sdk studio spec backends formal examples tests scripts)" ] || s00=1
if [ $s00 = 0 ]; then rec S00-IDENTITY 0 0 PASS "HEAD = candidate, clean, registrations ancestors, code byte-identical to 593b31d"
else rec S00-IDENTITY 0 1 FAIL "checkout identity (logs/S00-identity.txt)"; fi

# ---------------------------------------------------------------- S01 installation
V=$OUT/venv; VPY=$V/bin/python
stage S01-INSTALL 0 "$L/S01-install.txt" sh -c "'$PY' -m venv '$V' && '$VPY' -m pip install '$ROOT' '$ROOT/sdk' '$ROOT/studio' && '$VPY' -m pip check"
stage S01-INSTALLED-FILES 0 "$L/S01-installed-files.txt" "$VPY" -I -c "
import sys; sys.path.insert(0, '$O2')
from o2study.identity import installed_files
f, p = installed_files()
for k, v in sorted(f.items()): print(v['sha256'], k, v['path'])
print('problems', p); sys.exit(1 if p else 0)"

# ---------------------------------------------------------------- S02-S04 the registered comparison
stage S02-PREFLIGHT 0 "$L/S02-preflight.txt" "$VPY" -I "$O2/o2.py" preflight
stage S03-COMPARISON 0 "$L/S03-comparison.txt" "$VPY" -I "$O2/o2.py" run --out "$OUT/comparison"
stage S04-VALIDATE 0 "$L/S04-validate.txt" "$VPY" -I "$O2/o2.py" validate "$OUT/comparison" --report "$R/S04-validate.json"

# ---------------------------------------------------------------- S05-S06 native-source companion (module-scoped)
if [ -n "${RLT_O2_LEAN:-}" ]; then
  stage S05-NATIVE-SUPPLEMENT 0 "$L/S05-native-supplement.txt" "$VPY" -I "$O2/o2.py" native-supplement --out "$OUT/native-supplement" \
    --lean "$RLT_O2_LEAN" ${RLT_O2_LEANEXPORT:+--leanexport "$RLT_O2_LEANEXPORT"} ${RLT_O2_LEAN_ARCHIVE:+--release-archive "$RLT_O2_LEAN_ARCHIVE"} \
    --rlt-root "$K/rlt"
else notrun S05-NATIVE-SUPPLEMENT "RLT_O2_LEAN not set: native companion gate open"; fi
if [ -n "${RLT_O2_NATIVE_SUPPLEMENT_SHA256:-}" ] && [ -n "${RLT_O2_NATIVE_SUPPLEMENT:-}" ]; then
  stage S06-NATIVE-OBSERVE 0 "$L/S06-native-observe.txt" "$VPY" -I "$O2/o2.py" native-observe --out "$OUT/native" \
    --supplement "$RLT_O2_NATIVE_SUPPLEMENT" --supplement-sha256 "$RLT_O2_NATIVE_SUPPLEMENT_SHA256"
else notrun S06-NATIVE-OBSERVE "no reviewer-verified supplement digest yet (pass 1): native companion gate open"; fi

# ---------------------------------------------------------------- S07-S08 O2 controls and tests (synthetic engines)
stage S07-O2-CONTROLS 0 "$L/S07-o2-controls.txt" "$VPY" -I "$O2/controls.py" --out "$R/S07-o2-controls.jsonl" --rlt-root "$K/rlt"
stage S08-O2-TESTS 0 "$L/S08-o2-tests.txt" "$VPY" -m unittest discover -s "$O2/tests" -v

# ---------------------------------------------------------------- S09-S13 incumbent O1/F01/Nanoda gates
stage S09-O1-CONTROLS 0 "$L/S09-o1-controls.txt" sh -c "cd /tmp && '$VPY' -I '$O1/controls.py' --src '$ROOT/src' --controls '$ROOT' --out '$R/S09-o1-controls.jsonl'"
stage S10-O1-M01-M10 0 "$L/S10-o1-mutants.txt" sh -c "cd /tmp && '$VPY' -I '$O1/mutants.py' --src '$ROOT/src' --controls '$ROOT' --out '$R/S10-o1-mutants.json'"
stage S11-O1-M11 0 "$L/S11-o1-m11.txt" sh -c "cd /tmp && '$VPY' -I '$O1/f01/reverse-mutant.py' --src '$ROOT/src' --controls '$ROOT' --out '$R/S11-o1-m11.json'"
stage S12-F01-TESTS 0 "$L/S12-f01.txt" sh -c "cd '$ROOT' && '$VPY' -m unittest tests.test_o1_f01_duplicates -v"
stage S13-NANODA-CASES 0 "$L/S13-nanoda-cases.txt" "$VPY" -I -c "
import json, os, sys
from rlt_rv.backends import nanoda
bad = 0
for variant, var in (('pinned', 'RLT_SDK_NANODA_PINNED'), ('patched-candidate', 'RLT_SDK_NANODA_PATCHED')):
    d = nanoda.run_regression(os.environ[var], variant=variant, oxilean=os.environ['RLT_SDK_OXILEAN_VERIFY'])
    json.dump(d, open('$R/S13-nanoda-' + variant + '.json', 'w'), indent=1, sort_keys=True)
    print(variant, d['status'], d['reason'], d['result_sha256']); bad |= d['status'] != 'AS_REGISTERED'
sys.exit(1 if bad else 0)"

# ---------------------------------------------------------------- S14-S16 incumbent suites, backends and kernels present
export RLT_STUDIO_TEST_OXILEAN=$RLT_SDK_OXILEAN_VERIFY RLT_STUDIO_TEST_NANODA=$RLT_SDK_NANODA_PINNED RLT_STUDIO_TEST_NANODA_PATCHED=$RLT_SDK_NANODA_PATCHED
c1=0; (cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit "$VPY" -m unittest discover -s tests -t . -v) > "$L/suite-rltrv.txt" 2>&1 || c1=$?
c2=0; (cd /tmp && RLT_SDK_RLT_ROOT=$K/rlt "$VPY" -m unittest discover -s "$ROOT/sdk/tests" -t "$ROOT/sdk/tests" -v) > "$L/suite-sdk.txt" 2>&1 || c2=$?
c3=0; (cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$VPY RLT_SDK_RLT_ROOT=$K/rlt "$VPY" -m unittest test_server test_workflows test_backends test_sdk004c -v) > "$L/suite-studio.txt" 2>&1 || c3=$?
echo "suite exits: rltrv $c1 sdk $c2 studio $c3" > "$L/suite-exits.txt"
stage S14-RLTRV-SUITE 0 "$L/S14-check.txt" "$VPY" -I "$O2/suite_check.py" "$L/suite-rltrv.txt" --ran 285 --allow-skip "RLT_RV_EXTRA_PYTHONS not set" --record "$R/S14-rltrv.json"
stage S15-SDK-SUITE 0 "$L/S15-check.txt" "$VPY" -I "$O2/suite_check.py" "$L/suite-sdk.txt" --ran 139 --record "$R/S15-sdk.json"
stage S16-STUDIO-SUITE 0 "$L/S16-check.txt" "$VPY" -I "$O2/suite_check.py" "$L/suite-studio.txt" --ran 60 --record "$R/S16-studio.json"

# ---------------------------------------------------------------- S17 one-page summary (only from verified evidence)
NAT=; [ -f "$OUT/native/native.json" ] && NAT="--native $OUT/native"
stage S17-SUMMARY 0 "$L/S17-summary.txt" "$VPY" -I "$O2/o2.py" report "$OUT/comparison" --out "$OUT/O2-SUMMARY.md" $NAT

# ---------------------------------------------------------------- result, manifest, archive
rm -rf "$V"
fails=$(awk -F'\t' 'NR>1 && $4=="FAIL"' "$STAGES" | wc -l); nr=$(awk -F'\t' 'NR>1 && $4=="NOT_RUN"' "$STAGES" | wc -l)
if [ "$fails" -gt 0 ]; then res=FAIL; code=1; elif [ "$nr" -gt 0 ]; then res=INCOMPLETE; code=3; else res=PASS; code=0; fi
echo "$res" > "$OUT/result.txt"
(cd "$OUT" && find . -type f ! -name SHA256SUMS | sed 's|^\./||' | LC_ALL=C sort | xargs -d '\n' sha256sum > SHA256SUMS && sha256sum -c --quiet SHA256SUMS) \
  || { echo "o2: manifest verification failed" >&2; res=FAIL; code=1; echo FAIL > "$OUT/result.txt"; }
A=$(dirname "$OUT")/rlt-oxi-001-o2-vps-$(date -u +%Y%m%d%H%M).tar.gz
tar -czf "$A" -C "$OUT" .
echo "O2_ACCEPTANCE=$res"; echo "archive $A"; sha256sum "$A"
exit $code
