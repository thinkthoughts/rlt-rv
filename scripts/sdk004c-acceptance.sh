#!/bin/sh
# RLT-SDK-004C consolidated acceptance procedure for the developer candidate (versioned semantic comparison and
# current-attempt coverage, docs/RLT-SDK-004C-SUPPLEMENT.md).
#
#   sh scripts/sdk004c-acceptance.sh OUT_DIR
#
# Runs on a clean checkout of the candidate. Historical acceptance procedures are not run here: they belong to their
# own pinned checkouts and stay unchanged. This procedure installs the accepted SDK-004B candidate (d620b0b) beside
# the candidate, records the baseline's behaviour, demonstrates the registered contract on the candidate (controls,
# versioned probes, mutants), and checks legacy preservation and integration. It keeps the SDK-004B Correction 001
# rules: every producer's exit status is validated by its stage check; every stage writes a record bound to its stage
# ID; identity evidence (C7-IDENTITIES) is mandatory; the run is sealed and the final status comes from verifying the
# seal and the summary together.
#
# Exit status (derived by docs/evidence/rlt-sdk-004c/check.py from the stage records and the seal)
#   0 PASS        every registered stage ran and has an established PASS, and the sealed run verifies
#   1 FAIL        a stage failed, a stage table row or record is malformed or inconsistent, or the seal does not verify
#   2 refusal     usage or environment error; nothing assessed
#   3 INCOMPLETE  a registered stage did not run (missing prerequisite, unavailable backend or browser, or a
#                 partial run selected with RLT_004C_ONLY)
#
# Environment
#   PYTHON                       base interpreter (default python3, >= 3.10)
#   RLT_004C_KERNELS             directory holding built RLT checkouts rlt/ (06763c7), rv/ (58f1d40), audit/ (5b89f97);
#                                default: fetched and built below OUT_DIR. Reused checkouts are verified like fresh ones.
#   RLT_004C_EXPECT_SHA256_RLT, _RV, _AUDIT
#                                independently supplied expected executable digests; without them the observed
#                                digests are recorded as host builds and cross-machine binary identity stays open
#   RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED
#                                optional backends for the named-present stage (C6-BACKENDS-PRESENT); absent: UNAVAILABLE
#   RLT_004C_BROWSER_ENV         environment file from studio/tests/browser-setup.sh; default: prepared below OUT_DIR
#                                (network); no browser: UNAVAILABLE
#   RLT_004C_ONLY                space-separated stage IDs for a partial run (result at best INCOMPLETE)
#   RLT_004C_CANDIDATE_PYTHON    interpreter for candidate stages instead of the offline-installed venv (procedure
#                                controls only; it must still hold installations equal to the checkout)
#   RLT_004C_BASELINE_PYTHON     interpreter for baseline stages instead of a fresh baseline venv (procedure controls
#                                only; it must still hold installations equal to the baseline commit)
set -eu
[ $# -eq 1 ] || { sed -n '2,42p' "$0" >&2; exit 2; }
OUT=$1
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3, 10)' 2>/dev/null || { echo "sdk004c: Python >= 3.10 required" >&2; exit 2; }
for t in git sha256sum; do command -v $t > /dev/null || { echo "sdk004c: $t required" >&2; exit 2; }; done
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
[ -z "$(ls -A "$OUT")" ] || { echo "sdk004c: $OUT must be empty" >&2; exit 2; }
E0=$ROOT/docs/evidence/rlt-sdk-004c                  # registered helpers (versioned probes)
E=$E0/correction-001                                  # correction 001: roster with N01-N07 and M09, harness, checker, mutants
E4B=$ROOT/docs/evidence/rlt-sdk-004b
ROSTER=$E/controls-roster.json
ROSTER4B=$E4B/controls-roster.json
REFPROBES=$E4B/runs/run-4-d620b0b/probes-candidate.json
ONLY=${RLT_004C_ONLY:-}
R=$OUT/records; L=$OUT/logs; mkdir -p "$R" "$L"
STAGES=$OUT/stages.tsv
printf 'stage\tstatus\trecord\tdetail\n' > "$STAGES"
BASE_COMMIT=d620b0badf15be5f614a8456dcaad881ba2bc4e8
export RLT_RV_IN_REPLAY=1 PIP_DISABLE_PIP_VERSION_CHECK=1
BACKEND_VARS="RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PERDECL RLT_SDK_NANODA_PINNED RLT_SDK_NANODA_PATCHED RLT_STUDIO_TEST_OXILEAN RLT_STUDIO_TEST_NANODA RLT_STUDIO_TEST_NANODA_PATCHED"
OXI=${RLT_SDK_OXILEAN_VERIFY:-}; OXIP=${RLT_SDK_OXILEAN_PROVENANCE:-}; NPIN=${RLT_SDK_NANODA_PINNED:-}; NPAT=${RLT_SDK_NANODA_PATCHED:-}
for v in $BACKEND_VARS; do unset "$v"; done

want() { [ -z "$ONLY" ] && return 0; case " $ONLY " in *" $1 "*) return 0 ;; esac; return 1; }
record() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" >> "$STAGES"; printf '%-28s %s  %s\n' "$1" "$2" "$4"; }
chk() { "$PY" -I "$E/check.py" "$@"; }
stage() { # stage ID CHECK-ARGS...   (the check writes records/ID.json bound to ID; the summarizer re-establishes it)
  id=$1; shift
  if chk "$@" --stage "$id" --record "$R/$id.json" > "$L/$id.check.txt" 2>&1; then record "$id" PASS "records/$id.json" "$(tail -n 1 "$L/$id.check.txt")"
  else record "$id" FAIL "records/$id.json" "$(grep '^FAIL' "$L/$id.check.txt" | head -n 2 | tr '\n' ' ')"; fi
}
failed() { record "$1" FAIL - "$2"; }
unavailable() { record "$1" UNAVAILABLE - "$2"; }

echo "== RLT-SDK-004C acceptance of $(git -C "$ROOT" rev-parse HEAD) into $OUT"

# ------------------------------------------------------------------ B0 identity, inventories, kernels
want C0-IDENTITY && stage C0-IDENTITY identity "$ROOT"
want C0-INVENTORIES && stage C0-INVENTORIES inventories "$ROOT"

K=${RLT_004C_KERNELS:-$OUT/kernel}
kernels_ok=1
if want C0-KERNELS || want C0-BASELINE-PROBES || want C0-BASELINE-CONTROLS || want C1-C4-CANDIDATE-CONTROLS || want C2-ORIGINAL-PROBES \
   || want C4-REPLAY || want C4-LEGACY-WORKSPACES || want C6-RLTRV-SUITE || want C6-SDK-SUITE || want C6-STUDIO-SUITES \
   || want C6-BACKENDS-PRESENT || want C6-BROWSER || want C4-B1-B5 || want C5-MUTANTS || want C3-VERSIONED-PROBES; then
  mkdir -p "$K"; K=$(cd "$K" && pwd)
  for row in rlt:06763c72114953a9b1f2251b8e7d993aae9674a6:${RLT_004C_EXPECT_SHA256_RLT:-} rv:58f1d40b3e07fb0e2681e5208da319a1f388a7ce:${RLT_004C_EXPECT_SHA256_RV:-} \
             audit:5b89f97a32f0628e5a810e3e47eb049352535107:${RLT_004C_EXPECT_SHA256_AUDIT:-}; do
    name=${row%%:*}; rest=${row#*:}; commit=${rest%%:*}; exp=${rest#*:}
    if [ ! -e "$K/$name" ]; then
      { git init -q "$K/$name" && git -C "$K/$name" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$commit" \
        && git -C "$K/$name" -c advice.detachedHead=false checkout -q FETCH_HEAD && (cd "$K/$name" && cargo build -q --release --locked); } \
        > "$L/kernel-$name-build.txt" 2>&1 || { kernels_ok=0; continue; }
    fi
    if chk kernel "$K/$name" "$commit" ${exp:+--expect "$exp"} --record "$R/kernel-$name.json" > "$L/kernel-$name.txt" 2>&1; then :; else kernels_ok=0; fi
  done
  want C0-KERNELS && stage C0-KERNELS kernels "$OUT"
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
  if [ -n "${RLT_004C_BASELINE_PYTHON:-}" ]; then BPY=$RLT_004C_BASELINE_PYTHON; c4=0; c5=0
  else c4=0; "$PY" -m venv "$OUT/baseline-venv" > "$L/baseline-venv.txt" 2>&1 || c4=$?
       c5=0; "$BPY" -m pip install -q "$OUT/baseline-src" "$OUT/baseline-src/sdk" "$OUT/baseline-src/studio" > "$L/baseline-pip.txt" 2>&1 || c5=$?; fi
  chk installed "$BPY" "$OUT/baseline-src" --expect-dist 0.4.0+sdk004b 0.1.0.dev4 0.1.0.dev2 --producer-exit $c1 $c2 $c3 $c4 $c5 \
    --stage C0-BASELINE-INSTALL --record "$R/C0-BASELINE-INSTALL.json" > "$L/C0-BASELINE-INSTALL.check.txt" 2>&1 || return 1
  baseline_ok=1
}
if want C0-BASELINE-INSTALL || want C0-BASELINE-PROBES || want C0-BASELINE-CONTROLS || want C1-C4-CANDIDATE-CONTROLS || want C3-VERSIONED-PROBES \
   || want C4-LEGACY-WORKSPACES || want C4-LEGACY-CLI || want C4-INTERFACES || want C4-B1-B5; then
  ensure_baseline || :
  BBIN=$(dirname "$BPY")
  want C0-BASELINE-INSTALL && { [ "$baseline_ok" = 1 ] && record C0-BASELINE-INSTALL PASS records/C0-BASELINE-INSTALL.json "rlt-rv 0.4.0+sdk004b, rlt-sdk 0.1.0.dev4, rlt-studio 0.1.0.dev2 from $BASE_COMMIT" \
                                || record C0-BASELINE-INSTALL FAIL records/C0-BASELINE-INSTALL.json "baseline installation (logs/baseline-*.txt, logs/C0-BASELINE-INSTALL.check.txt)"; }
fi
if want C0-BASELINE-PROBES; then
  if [ "$baseline_ok" = 1 ] && [ "$kernels_ok" = 1 ]; then
    c=0; (cd /tmp && "$BPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$OUT/probes-baseline.json" --rlt-root "$K/rlt") > "$L/probes-baseline.txt" 2>&1 || c=$?
    stage C0-BASELINE-PROBES probes "$OUT/probes-baseline.json" "$REFPROBES" --target baseline --roster "$ROSTER4B" --producer-exit $c
  else failed C0-BASELINE-PROBES "prerequisite failed (baseline installation or kernels)"; fi
fi
if want C0-BASELINE-CONTROLS; then
  if [ "$baseline_ok" = 1 ] && [ "$kernels_ok" = 1 ]; then
    c=0; (cd /tmp && "$BPY" -I "$E/controls.py" --target baseline --roster "$ROSTER" --out "$OUT/controls-baseline.json" --rlt-root "$K/rlt") > "$L/controls-baseline.txt" 2>&1 || c=$?
    stage C0-BASELINE-CONTROLS controls "$OUT/controls-baseline.json" "$ROSTER" --target baseline --producer-exit $c
  else failed C0-BASELINE-CONTROLS "prerequisite failed (baseline installation or kernels)"; fi
fi

# ------------------------------------------------------------------ changed and unchanged files
want C6-CHANGED-FILES && stage C6-CHANGED-FILES changed-files "$ROOT" "$ROSTER"
want C4-UNCHANGED && stage C4-UNCHANGED unchanged "$ROOT"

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
if want C6-WHEELS || want C6-OFFLINE-INSTALL || want C6-CLI; then needw=1
elif [ -z "${RLT_004C_CANDIDATE_PYTHON:-}" ] && { want C1-C4-CANDIDATE-CONTROLS || want C2-ORIGINAL-PROBES || want C3-VERSIONED-PROBES \
   || want C4-LEGACY-WORKSPACES || want C4-LEGACY-CLI || want C4-INTERFACES || want C6-RLTRV-SUITE || want C6-SDK-SUITE \
   || want C6-STUDIO-SUITES || want C6-BACKENDS-ABSENT || want C6-BACKENDS-PRESENT || want C6-BROWSER || want C0-REGISTERED-POLICIES \
   || want C4-B1-B5 || want C5-MUTANTS; }; then needw=1; fi
if [ "$needw" = 1 ]; then
  if build_wheels "$OUT/wheels-1" && build_wheels "$OUT/wheels-2"; then
    want C6-WHEELS && stage C6-WHEELS wheels "$OUT/wheels-1/all" "$OUT/wheels-2/all"
    c1=0; "$PY" -m venv "$OUT/candidate-venv" > "$L/candidate-venv.txt" 2>&1 || c1=$?
    c2=0; "$CPY" -m pip install -q --no-index --find-links "$OUT/wheels-1/all" rlt-studio > "$L/candidate-pip.txt" 2>&1 || c2=$?
    c3=0; "$CPY" -m pip check > "$L/candidate-pip-check.txt" 2>&1 || c3=$?
    chk installed "$CPY" "$ROOT" --expect-dist 0.4.0+sdk004c 0.1.0.dev5 0.1.0.dev3 --producer-exit $c1 $c2 $c3 --record "$R/candidate-installed.json" \
      > "$L/candidate-installed.txt" 2>&1 && cand_ok=1
    want C6-OFFLINE-INSTALL && stage C6-OFFLINE-INSTALL offline-install "$R/candidate-installed.json" --producer-exit $c1 $c2 $c3
  else want C6-WHEELS && failed C6-WHEELS "wheel build (wheels-*.log)"; want C6-OFFLINE-INSTALL && failed C6-OFFLINE-INSTALL "no wheels to install"; fi
fi
if [ -n "${RLT_004C_CANDIDATE_PYTHON:-}" ]; then
  CPY=$RLT_004C_CANDIDATE_PYTHON
  chk installed "$CPY" "$ROOT" --expect-dist 0.4.0+sdk004c 0.1.0.dev5 0.1.0.dev3 --producer-exit 0 --record "$R/candidate-installed-override.json" > "$L/candidate-installed-override.txt" 2>&1 && cand_ok=1 || cand_ok=0
fi
CBIN=$(dirname "$CPY")
if want C6-CLI; then
  if [ "$cand_ok" = 1 ]; then stage C6-CLI cli "$CBIN"; else failed C6-CLI "prerequisite failed (candidate installation)"; fi
fi

ready() { [ "$cand_ok" = 1 ] && [ "$kernels_ok" = 1 ]; }
# ------------------------------------------------------------------ C1-C4 controls, probes
if want C1-C4-CANDIDATE-CONTROLS; then
  if ready && [ "$baseline_ok" = 1 ]; then
    if [ ! -f "$OUT/controls-baseline.json" ]; then  # a partial run: the baseline's legacy observations are needed for comparison
      c=0; (cd /tmp && "$BPY" -I "$E/controls.py" --target baseline --roster "$ROSTER" --out "$OUT/controls-baseline.json" --rlt-root "$K/rlt") > "$L/controls-baseline.txt" 2>&1 || c=$?
      [ "$c" = 0 ] || rm -f "$OUT/controls-baseline.json"
    fi
    if [ ! -f "$OUT/controls-baseline.json" ]; then failed C1-C4-CANDIDATE-CONTROLS "no baseline control results to compare legacy observations with (logs/controls-baseline.txt)"
    else
      c=0; (cd /tmp && "$CPY" -I "$E/controls.py" --target candidate --roster "$ROSTER" --out "$OUT/controls-candidate.json" --rlt-root "$K/rlt") \
        > "$L/controls-candidate.txt" 2>&1 || c=$?
      stage C1-C4-CANDIDATE-CONTROLS controls "$OUT/controls-candidate.json" "$ROSTER" --target candidate --baseline-results "$OUT/controls-baseline.json" --producer-exit $c
    fi
  else failed C1-C4-CANDIDATE-CONTROLS "prerequisite failed (candidate, baseline or kernels)"; fi
fi
if want C2-ORIGINAL-PROBES; then
  if ready; then
    c=0; (cd /tmp && "$CPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$OUT/probes-candidate.json" --rlt-root "$K/rlt") > "$L/probes-candidate.txt" 2>&1 || c=$?
    # exit 1 is accepted only with the amendment-002 record (P-003 PROBE_ERROR, registered signature, complete records)
    stage C2-ORIGINAL-PROBES probes "$OUT/probes-candidate.json" "$REFPROBES" --target candidate --roster "$ROSTER4B" --producer-exit $c
  else failed C2-ORIGINAL-PROBES "prerequisite failed (candidate or kernels)"; fi
fi
if want C3-VERSIONED-PROBES; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E0/probes-004c.py" --out "$OUT/versioned-baseline.json") > "$L/versioned-baseline.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E0/probes-004c.py" --out "$OUT/versioned-candidate.json") > "$L/versioned-candidate.txt" 2>&1 || c2=$?
    if chk versioned "$OUT/versioned-baseline.json" --target baseline --roster "$ROSTER" --producer-exit $c1 --record "$R/versioned-baseline.json" > "$L/versioned-baseline.check.txt" 2>&1; then
      stage C3-VERSIONED-PROBES versioned "$OUT/versioned-candidate.json" --target candidate --roster "$ROSTER" --producer-exit $c2
    else failed C3-VERSIONED-PROBES "baseline versioned probes (logs/versioned-baseline.check.txt)"; fi
  else failed C3-VERSIONED-PROBES "prerequisite failed (candidate or baseline)"; fi
fi

# ------------------------------------------------------------------ preservation
if want C4-REPLAY; then
  if [ "$kernels_ok" = 1 ]; then
    set +e; (cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit PYTHON=$PY env -u RLT_RV_IN_REPLAY sh scripts/replay.sh) > "$L/replay.txt" 2>&1; c=$?; set -e
    stage C4-REPLAY replay "$L/replay.txt" "$c"
  else failed C4-REPLAY "prerequisite failed (kernels)"; fi
fi
if want C4-LEGACY-WORKSPACES; then
  if ready && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E4B/preserve.py" make-workspaces "$OUT/format1" --rlt-root "$K/rlt") > "$L/format1-make.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E4B/preserve.py" verify-workspaces "$OUT/format1" --rlt-root "$K/rlt") > "$L/format1-verify.txt" 2>&1 || c2=$?
    stage C4-LEGACY-WORKSPACES workspaces "$OUT/format1/verified.json" --producer-exit $c1 $c2
  else failed C4-LEGACY-WORKSPACES "prerequisite failed (candidate, baseline or kernels)"; fi
fi
if want C4-LEGACY-CLI; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E4B/preserve.py" legacy "$OUT/legacy-baseline.json") > "$L/legacy-baseline.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E4B/preserve.py" legacy "$OUT/legacy-candidate.json") > "$L/legacy-candidate.txt" 2>&1 || c2=$?
    stage C4-LEGACY-CLI legacy "$OUT/legacy-baseline.json" "$OUT/legacy-candidate.json" --producer-exit $c1 $c2
  else failed C4-LEGACY-CLI "prerequisite failed (candidate or baseline)"; fi
fi
if want C4-INTERFACES; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ]; then
    c1=0; (cd /tmp && "$BPY" -I "$E4B/preserve.py" interfaces "$OUT/interfaces-baseline.json") > "$L/interfaces-baseline.txt" 2>&1 || c1=$?
    c2=0; (cd /tmp && "$CPY" -I "$E4B/preserve.py" interfaces "$OUT/interfaces-candidate.json") > "$L/interfaces-candidate.txt" 2>&1 || c2=$?
    stage C4-INTERFACES interfaces "$OUT/interfaces-baseline.json" "$OUT/interfaces-candidate.json" --producer-exit $c1 $c2
  else failed C4-INTERFACES "prerequisite failed (candidate or baseline)"; fi
fi

# ------------------------------------------------------------------ registered policies, B1-B5 under the candidate, mutants
if want C0-REGISTERED-POLICIES; then
  if [ "$cand_ok" = 1 ]; then stage C0-REGISTERED-POLICIES policies "$ROOT" --python "$CPY"
  else failed C0-REGISTERED-POLICIES "prerequisite failed (candidate installation)"; fi
fi
if want C4-B1-B5; then
  if ready && [ "$baseline_ok" = 1 ]; then
    c=0; (cd /tmp && "$CPY" -I "$E4B/controls.py" --target candidate --roster "$ROSTER4B" --out "$OUT/controls-004b-candidate.json" --rlt-root "$K/rlt" \
      --repo "$ROOT" --peer-bin "$BBIN") > "$L/controls-004b-candidate.txt" 2>&1 || c=$?
    stage C4-B1-B5 b1b5 "$OUT/controls-004b-candidate.json" "$ROSTER4B" --producer-exit $c
  else failed C4-B1-B5 "prerequisite failed (candidate, baseline or kernels)"; fi
fi
if want C5-MUTANTS; then
  if ready; then
    c=0; (cd /tmp && "$CPY" -I "$E/mutants.py" --sdk-src "$ROOT/sdk/src" --roster "$ROSTER" --out "$OUT/mutants.json" --rlt-root "$K/rlt") \
      > "$L/mutants.txt" 2>&1 || c=$?
    stage C5-MUTANTS mutants "$OUT/mutants.json" "$ROSTER" --producer-exit $c
  else failed C5-MUTANTS "prerequisite failed (candidate or kernels)"; fi
fi

# ------------------------------------------------------------------ suites: backends absent, then named-present
KSKIP='pinned RLT|RLT_RV_RLT_ROOT|RLT_RV_AUDIT_ROOT|RLT is not installed'
BSKIP='[Oo]xi[Ll]ean|[Nn]anoda|RLT_SDK_OXILEAN|RLT_SDK_NANODA|RLT_STUDIO_TEST'
suites() { # TAG RAN_RV RAN_SDK RAN_STUDIO FORBID   (env prepared by the caller; absent-phase records are the stage records)
  tag=$1 nrv=$2 nsdk=$3 nst=$4 forbid=$5 forbid2=${6:-}
  c1=0; (cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit "$CPY" -m unittest discover -s tests -t . -v) > "$L/suite-rltrv-$tag.txt" 2>&1 || c1=$?
  c2=0; (cd /tmp && RLT_SDK_RLT_ROOT=$K/rlt "$CPY" -m unittest discover -s "$ROOT/sdk/tests" -t "$ROOT/sdk/tests" -v) > "$L/suite-sdk-$tag.txt" 2>&1 || c2=$?
  c3=0; (cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$CPY RLT_SDK_RLT_ROOT=$K/rlt "$CPY" -m unittest test_server test_workflows test_backends test_sdk004c -v) > "$L/suite-studio-$tag.txt" 2>&1 || c3=$?
  out=""
  for row in "rltrv:$c1:$nrv:C6-RLTRV-SUITE" "sdk:$c2:$nsdk:C6-SDK-SUITE" "studio:$c3:$nst:C6-STUDIO-SUITES"; do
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
if want C6-RLTRV-SUITE || want C6-SDK-SUITE || want C6-STUDIO-SUITES || want C6-BACKENDS-ABSENT; then
  if ready; then
    res="1 1 1"
    if want C6-RLTRV-SUITE || want C6-SDK-SUITE || want C6-STUDIO-SUITES; then res=$(PATH=$(nobackend_path) suites absent 278 139 54 "$KSKIP"); fi
    case "$res" in [01]" "[01]" "[01]) : ;; *) res="1 1 1" ;; esac   # a malformed result is a failure, never a pass
    set -- $res
    for row in "C6-RLTRV-SUITE:rltrv:$1" "C6-SDK-SUITE:sdk:$2" "C6-STUDIO-SUITES:studio:$3"; do
      id=${row%%:*}; rest=${row#*:}; n=${rest%%:*}; v=${rest#*:}
      want "$id" || continue
      if [ "$v" = 0 ]; then record "$id" PASS "records/$id.json" "$(tail -n 1 "$L/suite-$n-absent.check.txt")"
      else record "$id" FAIL "records/$id.json" "$(grep '^FAIL' "$L/suite-$n-absent.check.txt" | head -n 2 | tr '\n' ' ')"; fi
    done
    if want C6-BACKENDS-ABSENT; then
      c=0; (cd /tmp && PATH=$(nobackend_path) "$CPY" -I "$ROOT/scripts/backend_discovery.py" discover "$OUT/discovery-absent.json" --phase absent --expect absent) > "$L/discovery-absent.txt" 2>&1 || c=$?
      stage C6-BACKENDS-ABSENT discovery "$OUT/discovery-absent.json" --phase absent --producer-exit $c
    fi
  else for id in C6-RLTRV-SUITE C6-SDK-SUITE C6-STUDIO-SUITES C6-BACKENDS-ABSENT; do want $id && failed $id "prerequisite failed (candidate or kernels)"; done; fi
fi
present_env() {
  export RLT_SDK_OXILEAN_VERIFY="$OXI" RLT_SDK_OXILEAN_PROVENANCE="$OXIP" RLT_SDK_NANODA_PINNED="$NPIN" RLT_SDK_NANODA_PATCHED="$NPAT" \
         RLT_SDK_NANODA_PERDECL="$NPIN" RLT_STUDIO_TEST_OXILEAN="$OXI" RLT_STUDIO_TEST_NANODA="$NPIN" RLT_STUDIO_TEST_NANODA_PATCHED="$NPAT"
}
if want C6-BACKENDS-PRESENT; then
  if [ -z "$OXI" ] || [ -z "$NPIN" ] || [ -z "$NPAT" ]; then unavailable C6-BACKENDS-PRESENT "optional backends not supplied (RLT_SDK_OXILEAN_VERIFY, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED)"
  elif ! ready; then failed C6-BACKENDS-PRESENT "prerequisite failed (candidate or kernels)"
  else
    res=$(present_env; d=0; (cd /tmp && "$CPY" -I "$ROOT/scripts/backend_discovery.py" discover "$OUT/discovery-present.json" --phase present --expect present \
            --oxilean "$OXI" --nanoda "$NPIN") > "$L/discovery-present.txt" 2>&1 || d=$?; printf '%s ' "$d"; suites present 278 139 60 "$KSKIP" "$BSKIP")
    set -- $res
    # the suites' records are checked by the stage; the discovery producer's exit status is validated there too
    stage C6-BACKENDS-PRESENT present "$OUT/discovery-present.json" "$R/suite-rltrv-present.json" "$R/suite-sdk-present.json" "$R/suite-studio-present.json" \
      --producer-exit "${1:-99}"
  fi
fi
BENV=${RLT_004C_BROWSER_ENV:-}
if want C6-BROWSER; then
  if [ -z "$BENV" ] && sh "$ROOT/studio/tests/browser-setup.sh" "$OUT/browser" "$PY" > "$L/browser-setup.txt" 2>&1; then BENV=$OUT/browser/environment; fi
  if [ -z "$BENV" ] || [ ! -f "$BENV" ]; then unavailable C6-BROWSER "no test browser (logs/browser-setup.txt)"
  elif ! ready; then failed C6-BROWSER "prerequisite failed (candidate or kernels)"
  else
    c=0; (. "$BENV"; [ -n "$OXI" ] && present_env; cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$CPY RLT_SDK_RLT_ROOT=$K/rlt RLT_STUDIO_SCREENSHOTS=$OUT/screenshots \
      "$RLT_STUDIO_TEST_PYTHON" -m unittest test_browser -v) > "$L/suite-browser.txt" 2>&1 || c=$?
    if [ -n "$OXI" ]; then stage C6-BROWSER suite "$L/suite-browser.txt" "$c" 11 --forbid-skip "$KSKIP" "$BSKIP" '.'
    else stage C6-BROWSER suite "$L/suite-browser.txt" "$c" 11 --forbid-skip "$KSKIP"; fi
  fi
fi

# ------------------------------------------------------------------ B8 identities (mandatory), summary, seal
if want C7-IDENTITIES; then
  stage C7-IDENTITIES identities "$OUT" "$ROOT" --python "$PY" --oxilean "$OXI" --oxilean-provenance "$OXIP" --nanoda-pinned "$NPIN" \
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
