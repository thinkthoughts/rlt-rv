#!/bin/sh
# RLT-SDK-004B consolidated acceptance procedure for the developer candidate (bounded integrity and verdict corrections).
#
#   sh scripts/sdk004b-acceptance.sh OUT_DIR
#
# Runs on a clean checkout of the candidate. Historical acceptance procedures are not run here: they belong to their
# own pinned checkouts and stay unchanged. This procedure installs the accepted baseline (registration commit
# c3034f0, code identical to the accepted dev3/dev1 lineage) beside the candidate, reproduces the targeted defects on
# the baseline, demonstrates the registered corrections on the candidate, and checks preservation and integration.
#
# Correction 001 (docs/RLT-SDK-004B-CORRECTION-001.md): every producer's exit status is captured and validated by the
# stage check; every stage writes a record bound to its stage ID; identity evidence (B8-IDENTITIES) is a mandatory
# stage; the run is sealed (SHA256SUMS) and the final status comes from verifying the seal and the summary together.
#
# Exit status (derived by docs/evidence/rlt-sdk-004b/correction-001/check.py from the stage records and the seal)
#   0 PASS        every registered stage ran and has an established PASS, and the sealed run verifies
#   1 FAIL        a stage failed, a stage table row or record is malformed or inconsistent, or the seal does not verify
#   2 refusal     usage or environment error; nothing assessed
#   3 INCOMPLETE  a registered stage did not run (missing prerequisite, unavailable backend or browser, or a
#                 partial run selected with RLT_004B_ONLY)
#
# Environment
#   PYTHON                       base interpreter (default python3, >= 3.10)
#   RLT_004B_KERNELS             directory holding built RLT checkouts rlt/ (06763c7), rv/ (58f1d40), audit/ (5b89f97);
#                                default: fetched and built below OUT_DIR. Reused checkouts are verified like fresh ones.
#   RLT_004B_EXPECT_SHA256_RLT, _RV, _AUDIT
#                                independently supplied expected executable digests; without them the observed
#                                digests are recorded as host builds and cross-machine binary identity stays open
#   RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED
#                                optional backends for the named-present stage (B7-08); absent: UNAVAILABLE
#   RLT_004B_BROWSER_ENV         environment file from studio/tests/browser-setup.sh; default: prepared below OUT_DIR
#                                (network); no browser: UNAVAILABLE
#   RLT_004B_ONLY                space-separated stage IDs for a partial run (result at best INCOMPLETE)
#   RLT_004B_CANDIDATE_PYTHON    interpreter for candidate stages instead of the offline-installed venv (procedure
#                                controls only; it must still hold installations equal to the checkout)
#   RLT_004B_BASELINE_PYTHON     interpreter for baseline stages instead of a fresh baseline venv (procedure controls
#                                only; it must still hold installations equal to the baseline commit)
set -eu
[ $# -eq 1 ] || { sed -n '2,40p' "$0" >&2; exit 2; }
OUT=$1
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3, 10)' 2>/dev/null || { echo "sdk004b: Python >= 3.10 required" >&2; exit 2; }
for t in git sha256sum; do command -v $t > /dev/null || { echo "sdk004b: $t required" >&2; exit 2; }; done
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
[ -z "$(ls -A "$OUT")" ] || { echo "sdk004b: $OUT must be empty" >&2; exit 2; }
E=$ROOT/docs/evidence/rlt-sdk-004b
ROSTER=$E/controls-roster.json
ONLY=${RLT_004B_ONLY:-}
R=$OUT/records; L=$OUT/logs; mkdir -p "$R" "$L"
STAGES=$OUT/stages.tsv
printf 'stage\tstatus\trecord\tdetail\n' > "$STAGES"
BASE_COMMIT=c3034f0aee2d4fd2fa506dfbd8fed335ee3a81f8
export RLT_RV_IN_REPLAY=1 PIP_DISABLE_PIP_VERSION_CHECK=1
BACKEND_VARS="RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PERDECL RLT_SDK_NANODA_PINNED RLT_SDK_NANODA_PATCHED RLT_STUDIO_TEST_OXILEAN RLT_STUDIO_TEST_NANODA RLT_STUDIO_TEST_NANODA_PATCHED"
OXI=${RLT_SDK_OXILEAN_VERIFY:-}; OXIP=${RLT_SDK_OXILEAN_PROVENANCE:-}; NPIN=${RLT_SDK_NANODA_PINNED:-}; NPAT=${RLT_SDK_NANODA_PATCHED:-}
for v in $BACKEND_VARS; do unset "$v"; done

want() { [ -z "$ONLY" ] && return 0; case " $ONLY " in *" $1 "*) return 0 ;; esac; return 1; }
record() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" >> "$STAGES"; printf '%-28s %s  %s\n' "$1" "$2" "$4"; }
chk() { "$PY" -I "$E/correction-001/check.py" "$@"; }
stage() { # stage ID CHECK-ARGS...   (the check writes records/ID.json bound to ID; the summarizer re-establishes it)
  id=$1; shift
  if chk "$@" --stage "$id" --record "$R/$id.json" > "$L/$id.check.txt" 2>&1; then record "$id" PASS "records/$id.json" "$(tail -n 1 "$L/$id.check.txt")"
  else record "$id" FAIL "records/$id.json" "$(grep '^FAIL' "$L/$id.check.txt" | head -n 2 | tr '\n' ' ')"; fi
}
failed() { record "$1" FAIL - "$2"; }
unavailable() { record "$1" UNAVAILABLE - "$2"; }

echo "== RLT-SDK-004B acceptance of $(git -C "$ROOT" rev-parse HEAD) into $OUT"

# ------------------------------------------------------------------ B0 identity, inventories, kernels
want B0-IDENTITY && stage B0-IDENTITY identity "$ROOT"
want B0-INVENTORIES && stage B0-INVENTORIES inventories "$ROOT"

K=${RLT_004B_KERNELS:-$OUT/kernel}
kernels_ok=1
if want B0-KERNELS || want B0-BASELINE-PROBES || want B0-BASELINE-CONTROLS || want B1-B5-CANDIDATE-CONTROLS || want B6-01-ORIGINAL-PROBES \
   || want B6-03-REPLAY || want B6-05-FORMAT1-WORKSPACES || want B7-01-RLTRV-SUITE || want B7-02-SDK-SUITE || want B7-03-STUDIO-SUITES \
   || want B7-08-BACKENDS-PRESENT || want B7-04-BROWSER; then
  mkdir -p "$K"; K=$(cd "$K" && pwd)
  for row in rlt:06763c72114953a9b1f2251b8e7d993aae9674a6:${RLT_004B_EXPECT_SHA256_RLT:-} rv:58f1d40b3e07fb0e2681e5208da319a1f388a7ce:${RLT_004B_EXPECT_SHA256_RV:-} \
             audit:5b89f97a32f0628e5a810e3e47eb049352535107:${RLT_004B_EXPECT_SHA256_AUDIT:-}; do
    name=${row%%:*}; rest=${row#*:}; commit=${rest%%:*}; exp=${rest#*:}
    if [ ! -e "$K/$name" ]; then
      { git init -q "$K/$name" && git -C "$K/$name" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$commit" \
        && git -C "$K/$name" -c advice.detachedHead=false checkout -q FETCH_HEAD && (cd "$K/$name" && cargo build -q --release --locked); } \
        > "$L/kernel-$name-build.txt" 2>&1 || { kernels_ok=0; continue; }
    fi
    if chk kernel "$K/$name" "$commit" ${exp:+--expect "$exp"} --record "$R/kernel-$name.json" > "$L/kernel-$name.txt" 2>&1; then :; else kernels_ok=0; fi
  done
  want B0-KERNELS && stage B0-KERNELS kernels "$OUT"
fi

# ------------------------------------------------------------------ baseline installation (accepted code at the registration commit)
BPY=$OUT/baseline-venv/bin/python
baseline_ok=0
ensure_baseline() { # the installation's producers (fetch, archive, venv, pip) are validated by the installed check
  [ "$baseline_ok" = 1 ] && return 0
  [ -e "$OUT/baseline-src" ] && return 1
  c1=0; git -C "$ROOT" cat-file -e "$BASE_COMMIT^{commit}" 2>/dev/null || git -C "$ROOT" fetch -q --depth=1 origin "$BASE_COMMIT" > "$L/baseline-fetch.txt" 2>&1 || c1=$?
  mkdir -p "$OUT/baseline-src"; c2=0; git -C "$ROOT" archive --format=tar -o "$OUT/baseline-src.tar" "$BASE_COMMIT" 2> "$L/baseline-archive.txt" || c2=$?
  c3=0; tar -x -C "$OUT/baseline-src" -f "$OUT/baseline-src.tar" 2>> "$L/baseline-archive.txt" || c3=$?; rm -f "$OUT/baseline-src.tar"
  if [ -n "${RLT_004B_BASELINE_PYTHON:-}" ]; then BPY=$RLT_004B_BASELINE_PYTHON; c4=0; c5=0
  else c4=0; "$PY" -m venv "$OUT/baseline-venv" > "$L/baseline-venv.txt" 2>&1 || c4=$?
       c5=0; "$BPY" -m pip install -q "$OUT/baseline-src" "$OUT/baseline-src/sdk" "$OUT/baseline-src/studio" > "$L/baseline-pip.txt" 2>&1 || c5=$?; fi
  chk installed "$BPY" "$OUT/baseline-src" --expect-dist 0.4.0+sdk003 0.1.0.dev3 0.1.0.dev1 --producer-exit $c1 $c2 $c3 $c4 $c5 \
    --stage B0-BASELINE-INSTALL --record "$R/B0-BASELINE-INSTALL.json" > "$L/B0-BASELINE-INSTALL.check.txt" 2>&1 || return 1
  baseline_ok=1
}
if want B0-BASELINE-INSTALL || want B0-BASELINE-PROBES || want B0-BASELINE-CONTROLS || want B1-B5-CANDIDATE-CONTROLS || want B6-02-VERSIONED-PROBES \
   || want B6-05-FORMAT1-WORKSPACES || want B6-06-LEGACY-CLI || want B6-08-INTERFACES; then
  ensure_baseline || :
  BBIN=$(dirname "$BPY")
  want B0-BASELINE-INSTALL && { [ "$baseline_ok" = 1 ] && record B0-BASELINE-INSTALL PASS records/B0-BASELINE-INSTALL.json "rlt-rv 0.4.0+sdk003, rlt-sdk 0.1.0.dev3, rlt-studio 0.1.0.dev1 from $BASE_COMMIT" \
                                || record B0-BASELINE-INSTALL FAIL records/B0-BASELINE-INSTALL.json "baseline installation (logs/baseline-*.txt, logs/B0-BASELINE-INSTALL.check.txt)"; }
fi
if want B0-BASELINE-PROBES; then
  if [ "$baseline_ok" = 1 ] && [ "$kernels_ok" = 1 ]; then
    c=0; (cd /tmp && "$BPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$OUT/probes-baseline.json" --rlt-root "$K/rlt") > "$L/probes-baseline.txt" 2>&1 || c=$?
    stage B0-BASELINE-PROBES probes "$OUT/probes-baseline.json" "$ROOT/docs/evidence/rlt-sdk-004a/results/probe-results.json" --target baseline --roster "$ROSTER" --producer-exit $c
  else failed B0-BASELINE-PROBES "prerequisite failed (baseline installation or kernels)"; fi
fi
if want B0-BASELINE-CONTROLS; then
  if [ "$baseline_ok" = 1 ] && [ "$kernels_ok" = 1 ]; then
    c=0; (cd /tmp && "$BPY" -I "$E/controls.py" --target baseline --roster "$ROSTER" --out "$OUT/controls-baseline.json" --rlt-root "$K/rlt" --repo "$OUT/baseline-src") > "$L/controls-baseline.txt" 2>&1 || c=$?
    stage B0-BASELINE-CONTROLS controls "$OUT/controls-baseline.json" "$ROSTER" --target baseline --producer-exit $c
  else failed B0-BASELINE-CONTROLS "prerequisite failed (baseline installation or kernels)"; fi
fi

# ------------------------------------------------------------------ changed and unchanged files
want B6-07-CHANGED-FILES && stage B6-07-CHANGED-FILES changed-files "$ROOT" "$ROSTER"
want B6-04-UNCHANGED && stage B6-04-UNCHANGED unchanged "$ROOT"

# ------------------------------------------------------------------ candidate wheels and clean offline installation
CPY=$OUT/candidate-venv/bin/python
cand_ok=0
build_wheels() { # OUT_DIR: rlt-rv and rlt-sdk with the accepted build-dist.sh, rlt-studio the same way (SOURCE_DATE_EPOCH)
  d=$1; mkdir -p "$d"
  sh "$ROOT/sdk/scripts/build-dist.sh" "$d/rv-sdk" > "$d.log" 2>&1 || return 1
  epoch=$(git -C "$ROOT" log -1 --format=%ct); w=$(mktemp -d)
  (cd "$ROOT" && git ls-files -z studio | xargs -0 -I{} cp --parents {} "$w/") || return 1
  SOURCE_DATE_EPOCH=$epoch PYTHONHASHSEED=0 "$PY" -m pip wheel -q --no-deps -w "$d/studio" "$w/studio" >> "$d.log" 2>&1 || return 1
  rm -rf "$w"; mkdir -p "$d/all"; cp "$d"/rv-sdk/*.whl "$d"/studio/*.whl "$d/all/"
}
needw=0
if want B7-05-WHEELS || want B7-05-OFFLINE-INSTALL || want B7-06-CLI; then needw=1
elif [ -z "${RLT_004B_CANDIDATE_PYTHON:-}" ] && { want B1-B5-CANDIDATE-CONTROLS || want B6-01-ORIGINAL-PROBES || want B6-02-VERSIONED-PROBES \
   || want B6-05-FORMAT1-WORKSPACES || want B6-06-LEGACY-CLI || want B6-08-INTERFACES || want B7-01-RLTRV-SUITE || want B7-02-SDK-SUITE \
   || want B7-03-STUDIO-SUITES || want B7-07-BACKENDS-ABSENT || want B7-08-BACKENDS-PRESENT || want B7-04-BROWSER; }; then needw=1; fi
if [ "$needw" = 1 ]; then
  if build_wheels "$OUT/wheels-1" && build_wheels "$OUT/wheels-2"; then
    want B7-05-WHEELS && stage B7-05-WHEELS wheels "$OUT/wheels-1/all" "$OUT/wheels-2/all"
    c1=0; "$PY" -m venv "$OUT/candidate-venv" > "$L/candidate-venv.txt" 2>&1 || c1=$?
    c2=0; "$CPY" -m pip install -q --no-index --find-links "$OUT/wheels-1/all" rlt-studio > "$L/candidate-pip.txt" 2>&1 || c2=$?
    c3=0; "$CPY" -m pip check > "$L/candidate-pip-check.txt" 2>&1 || c3=$?
    chk installed "$CPY" "$ROOT" --expect-dist 0.4.0+sdk004b 0.1.0.dev4 0.1.0.dev2 --producer-exit $c1 $c2 $c3 --record "$R/candidate-installed.json" \
      > "$L/candidate-installed.txt" 2>&1 && cand_ok=1
    want B7-05-OFFLINE-INSTALL && stage B7-05-OFFLINE-INSTALL offline-install "$R/candidate-installed.json" --producer-exit $c1 $c2 $c3
  else want B7-05-WHEELS && failed B7-05-WHEELS "wheel build (wheels-*.log)"; want B7-05-OFFLINE-INSTALL && failed B7-05-OFFLINE-INSTALL "no wheels to install"; fi
fi
if [ -n "${RLT_004B_CANDIDATE_PYTHON:-}" ]; then
  CPY=$RLT_004B_CANDIDATE_PYTHON
  chk installed "$CPY" "$ROOT" --expect-dist 0.4.0+sdk004b 0.1.0.dev4 0.1.0.dev2 --producer-exit 0 --record "$R/candidate-installed-override.json" > "$L/candidate-installed-override.txt" 2>&1 && cand_ok=1 || cand_ok=0
fi
CBIN=$(dirname "$CPY")
if want B7-06-CLI; then
  if [ "$cand_ok" = 1 ]; then stage B7-06-CLI cli "$CBIN"; else failed B7-06-CLI "prerequisite failed (candidate installation)"; fi
fi

ready() { [ "$cand_ok" = 1 ] && [ "$kernels_ok" = 1 ]; }
# ------------------------------------------------------------------ B1-B5 controls, probes
if want B1-B5-CANDIDATE-CONTROLS; then
  if ready && [ "$baseline_ok" = 1 ]; then
    c=0; (cd /tmp && "$CPY" -I "$E/controls.py" --target candidate --roster "$ROSTER" --out "$OUT/controls-candidate.json" --rlt-root "$K/rlt" --repo "$ROOT" \
      --peer-bin "$BBIN") > "$L/controls-candidate.txt" 2>&1 || c=$?
    stage B1-B5-CANDIDATE-CONTROLS controls "$OUT/controls-candidate.json" "$ROSTER" --target candidate --producer-exit $c
  else failed B1-B5-CANDIDATE-CONTROLS "prerequisite failed (candidate, baseline or kernels)"; fi
fi
if want B6-01-ORIGINAL-PROBES; then
  if ready; then
    c=0; (cd /tmp && "$CPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$OUT/probes-candidate.json" --rlt-root "$K/rlt") > "$L/probes-candidate.txt" 2>&1 || c=$?
    # exit 1 is accepted only with the amendment-002 record (P-003 PROBE_ERROR, registered signature, complete records)
    stage B6-01-ORIGINAL-PROBES probes "$OUT/probes-candidate.json" "$ROOT/docs/evidence/rlt-sdk-004a/results/probe-results.json" --target candidate --roster "$ROSTER" --producer-exit $c
  else failed B6-01-ORIGINAL-PROBES "prerequisite failed (candidate or kernels)"; fi
fi
if want B6-02-VERSIONED-PROBES; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E/probes-004b.py" --out "$OUT/versioned-baseline.json") > "$L/versioned-baseline.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E/probes-004b.py" --out "$OUT/versioned-candidate.json") > "$L/versioned-candidate.txt" 2>&1 || c2=$?
    if chk versioned "$OUT/versioned-baseline.json" --target baseline --roster "$ROSTER" --producer-exit $c1 --record "$R/versioned-baseline.json" > "$L/versioned-baseline.check.txt" 2>&1; then
      stage B6-02-VERSIONED-PROBES versioned "$OUT/versioned-candidate.json" --target candidate --roster "$ROSTER" --producer-exit $c2
    else failed B6-02-VERSIONED-PROBES "baseline versioned probes (logs/versioned-baseline.check.txt)"; fi
  else failed B6-02-VERSIONED-PROBES "prerequisite failed (candidate or baseline)"; fi
fi

# ------------------------------------------------------------------ preservation
if want B6-03-REPLAY; then
  if [ "$kernels_ok" = 1 ]; then
    set +e; (cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit PYTHON=$PY env -u RLT_RV_IN_REPLAY sh scripts/replay.sh) > "$L/replay.txt" 2>&1; c=$?; set -e
    stage B6-03-REPLAY replay "$L/replay.txt" "$c"
  else failed B6-03-REPLAY "prerequisite failed (kernels)"; fi
fi
if want B6-05-FORMAT1-WORKSPACES; then
  if ready && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E/preserve.py" make-workspaces "$OUT/format1" --rlt-root "$K/rlt") > "$L/format1-make.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E/preserve.py" verify-workspaces "$OUT/format1" --rlt-root "$K/rlt") > "$L/format1-verify.txt" 2>&1 || c2=$?
    stage B6-05-FORMAT1-WORKSPACES workspaces "$OUT/format1/verified.json" --producer-exit $c1 $c2
  else failed B6-05-FORMAT1-WORKSPACES "prerequisite failed (candidate, baseline or kernels)"; fi
fi
if want B6-06-LEGACY-CLI; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E/preserve.py" legacy "$OUT/legacy-baseline.json") > "$L/legacy-baseline.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E/preserve.py" legacy "$OUT/legacy-candidate.json") > "$L/legacy-candidate.txt" 2>&1 || c2=$?
    stage B6-06-LEGACY-CLI legacy "$OUT/legacy-baseline.json" "$OUT/legacy-candidate.json" --producer-exit $c1 $c2
  else failed B6-06-LEGACY-CLI "prerequisite failed (candidate or baseline)"; fi
fi
if want B6-08-INTERFACES; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E/preserve.py" interfaces "$OUT/interfaces-baseline.json") > "$L/interfaces-baseline.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E/preserve.py" interfaces "$OUT/interfaces-candidate.json") > "$L/interfaces-candidate.txt" 2>&1 || c2=$?
    stage B6-08-INTERFACES interfaces "$OUT/interfaces-baseline.json" "$OUT/interfaces-candidate.json" --producer-exit $c1 $c2
  else failed B6-08-INTERFACES "prerequisite failed (candidate or baseline)"; fi
fi

# ------------------------------------------------------------------ suites: backends absent, then named-present
KSKIP='pinned RLT|RLT_RV_RLT_ROOT|RLT_RV_AUDIT_ROOT|RLT is not installed'
BSKIP='[Oo]xi[Ll]ean|[Nn]anoda|RLT_SDK_OXILEAN|RLT_SDK_NANODA|RLT_STUDIO_TEST'
suites() { # TAG RAN_RV RAN_SDK RAN_STUDIO FORBID   (env prepared by the caller; absent-phase records are the stage records)
  tag=$1 nrv=$2 nsdk=$3 nst=$4 forbid=$5 forbid2=${6:-}
  c1=0; (cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit "$CPY" -m unittest discover -s tests -t . -v) > "$L/suite-rltrv-$tag.txt" 2>&1 || c1=$?
  c2=0; (cd /tmp && RLT_SDK_RLT_ROOT=$K/rlt "$CPY" -m unittest discover -s "$ROOT/sdk/tests" -t "$ROOT/sdk/tests" -v) > "$L/suite-sdk-$tag.txt" 2>&1 || c2=$?
  c3=0; (cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$CPY RLT_SDK_RLT_ROOT=$K/rlt "$CPY" -m unittest test_server test_workflows test_backends -v) > "$L/suite-studio-$tag.txt" 2>&1 || c3=$?
  out=""
  for row in "rltrv:$c1:$nrv:B7-01-RLTRV-SUITE" "sdk:$c2:$nsdk:B7-02-SDK-SUITE" "studio:$c3:$nst:B7-03-STUDIO-SUITES"; do
    n=${row%%:*}; rest=${row#*:}; c=${rest%%:*}; rest=${rest#*:}; ran=${rest%%:*}; sid=${rest#*:}
    s=0
    if [ "$tag" = absent ]; then
      chk suite "$L/suite-$n-$tag.txt" "$c" "$ran" --forbid-skip "$forbid" --stage "$sid" --record "$R/$sid.json" > "$L/suite-$n-$tag.check.txt" 2>&1 || s=$?
    else
      chk suite "$L/suite-$n-$tag.txt" "$c" "$ran" --forbid-skip "$forbid" "$forbid2" --record "$R/suite-$n-$tag.json" > "$L/suite-$n-$tag.check.txt" 2>&1 || s=$?
    fi
    out="$out$s "
  done
  echo "${out% }"
}
nobackend_path() { printf '%s' "$PATH" | tr ':' '\n' | grep -v -e '^$' | while read -r d; do [ -e "$d/oxilean-verify" ] || [ -e "$d/rlt-oxi-nanoda-perdecl" ] || printf '%s:' "$d"; done | sed 's/:$//'; }
if want B7-01-RLTRV-SUITE || want B7-02-SDK-SUITE || want B7-03-STUDIO-SUITES || want B7-07-BACKENDS-ABSENT; then
  if ready; then
    res="1 1 1"
    if want B7-01-RLTRV-SUITE || want B7-02-SDK-SUITE || want B7-03-STUDIO-SUITES; then res=$(PATH=$(nobackend_path) suites absent 278 120 52 "$KSKIP"); fi
    case "$res" in [01]" "[01]" "[01]) : ;; *) res="1 1 1" ;; esac   # a malformed result is a failure, never a pass
    set -- $res
    for row in "B7-01-RLTRV-SUITE:rltrv:$1" "B7-02-SDK-SUITE:sdk:$2" "B7-03-STUDIO-SUITES:studio:$3"; do
      id=${row%%:*}; rest=${row#*:}; n=${rest%%:*}; v=${rest#*:}
      want "$id" || continue
      if [ "$v" = 0 ]; then record "$id" PASS "records/$id.json" "$(tail -n 1 "$L/suite-$n-absent.check.txt")"
      else record "$id" FAIL "records/$id.json" "$(grep '^FAIL' "$L/suite-$n-absent.check.txt" | head -n 2 | tr '\n' ' ')"; fi
    done
    if want B7-07-BACKENDS-ABSENT; then
      c=0; (cd /tmp && PATH=$(nobackend_path) "$CPY" -I "$ROOT/scripts/backend_discovery.py" discover "$OUT/discovery-absent.json" --phase absent --expect absent) > "$L/discovery-absent.txt" 2>&1 || c=$?
      stage B7-07-BACKENDS-ABSENT discovery "$OUT/discovery-absent.json" --phase absent --producer-exit $c
    fi
  else for id in B7-01-RLTRV-SUITE B7-02-SDK-SUITE B7-03-STUDIO-SUITES B7-07-BACKENDS-ABSENT; do want $id && failed $id "prerequisite failed (candidate or kernels)"; done; fi
fi
present_env() {
  export RLT_SDK_OXILEAN_VERIFY="$OXI" RLT_SDK_OXILEAN_PROVENANCE="$OXIP" RLT_SDK_NANODA_PINNED="$NPIN" RLT_SDK_NANODA_PATCHED="$NPAT" \
         RLT_SDK_NANODA_PERDECL="$NPIN" RLT_STUDIO_TEST_OXILEAN="$OXI" RLT_STUDIO_TEST_NANODA="$NPIN" RLT_STUDIO_TEST_NANODA_PATCHED="$NPAT"
}
if want B7-08-BACKENDS-PRESENT; then
  if [ -z "$OXI" ] || [ -z "$NPIN" ] || [ -z "$NPAT" ]; then unavailable B7-08-BACKENDS-PRESENT "optional backends not supplied (RLT_SDK_OXILEAN_VERIFY, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED)"
  elif ! ready; then failed B7-08-BACKENDS-PRESENT "prerequisite failed (candidate or kernels)"
  else
    res=$(present_env; d=0; (cd /tmp && "$CPY" -I "$ROOT/scripts/backend_discovery.py" discover "$OUT/discovery-present.json" --phase present --expect present \
            --oxilean "$OXI" --nanoda "$NPIN") > "$L/discovery-present.txt" 2>&1 || d=$?; printf '%s ' "$d"; suites present 278 120 58 "$KSKIP" "$BSKIP")
    set -- $res
    # the suites' records are checked by the stage; the discovery producer's exit status is validated there too
    stage B7-08-BACKENDS-PRESENT present "$OUT/discovery-present.json" "$R/suite-rltrv-present.json" "$R/suite-sdk-present.json" "$R/suite-studio-present.json" \
      --producer-exit "${1:-99}"
  fi
fi
BENV=${RLT_004B_BROWSER_ENV:-}
if want B7-04-BROWSER; then
  if [ -z "$BENV" ] && sh "$ROOT/studio/tests/browser-setup.sh" "$OUT/browser" "$PY" > "$L/browser-setup.txt" 2>&1; then BENV=$OUT/browser/environment; fi
  if [ -z "$BENV" ] || [ ! -f "$BENV" ]; then unavailable B7-04-BROWSER "no test browser (logs/browser-setup.txt)"
  elif ! ready; then failed B7-04-BROWSER "prerequisite failed (candidate or kernels)"
  else
    c=0; (. "$BENV"; [ -n "$OXI" ] && present_env; cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$CPY RLT_SDK_RLT_ROOT=$K/rlt RLT_STUDIO_SCREENSHOTS=$OUT/screenshots \
      "$RLT_STUDIO_TEST_PYTHON" -m unittest test_browser -v) > "$L/suite-browser.txt" 2>&1 || c=$?
    if [ -n "$OXI" ]; then stage B7-04-BROWSER suite "$L/suite-browser.txt" "$c" 11 --forbid-skip "$KSKIP" "$BSKIP" '.'
    else stage B7-04-BROWSER suite "$L/suite-browser.txt" "$c" 11 --forbid-skip "$KSKIP"; fi
  fi
fi

# ------------------------------------------------------------------ B8 identities (mandatory), summary, seal
if want B8-IDENTITIES; then
  stage B8-IDENTITIES identities "$OUT" "$ROOT" --python "$PY" --oxilean "$OXI" --oxilean-provenance "$OXIP" --nanoda-pinned "$NPIN" \
    --nanoda-patched "$NPAT" --browser-env "$BENV"
fi
code=0; chk summarize "$STAGES" ${ONLY:+--partial} --record "$OUT/summary.json" > "$L/summary.txt" 2>&1 || code=$?
cat "$L/summary.txt"
# seal every record, producer output and log; then verify the seal and the summary together: the final status
s=0; chk seal "$OUT" --record "$OUT/seal.json" || s=$?
f=0; chk finalize "$OUT" --record "$OUT/final.json" || f=$?
[ "$s" = 0 ] || f=1
echo "records: $OUT/stages.tsv, $OUT/summary.json, $OUT/identities.json, $OUT/SHA256SUMS, $OUT/final.json (summary exit $code)"
exit "$f"
