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
# Exit status (derived by docs/evidence/rlt-sdk-004b/check.py from the stage records, never from printed labels)
#   0 PASS        every registered stage ran and passed
#   1 FAIL        a stage failed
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
set -eu
[ $# -eq 1 ] || { sed -n '2,33p' "$0" >&2; exit 2; }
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
chk() { "$PY" -I "$E/check.py" "$@"; }
stage() { # stage ID CHECK-ARGS...   (the check writes records/ID.json; status follows its exit status)
  id=$1; shift
  if chk "$@" --record "$R/$id.json" > "$L/$id.check.txt" 2>&1; then record "$id" PASS "records/$id.json" "$(tail -n 1 "$L/$id.check.txt")"
  else record "$id" FAIL "records/$id.json" "$(grep '^FAIL' "$L/$id.check.txt" | head -n 2 | tr '\n' ' ')"; fi
}
failed() { record "$1" FAIL - "$2"; }
unavailable() { record "$1" UNAVAILABLE - "$2"; }

echo "== RLT-SDK-004B acceptance of $(git -C "$ROOT" rev-parse HEAD) into $OUT"

# ------------------------------------------------------------------ B0 identity, inventories, kernels
want B0-IDENTITY && stage B0-IDENTITY identity "$ROOT"
if want B0-INVENTORIES; then
  A=$ROOT/docs/evidence/rlt-sdk-004a
  if "$PY" -I "$A/addendum-001/verify.py" inventory "$ROOT" docs/evidence/rlt-sdk-004a/SHA256SUMS --pin 2f5474d88c4ff0af29bde3bd92019810ce1ec232d75e03d75ad02f046882cc0c \
       --cover docs/RLT-SDK-004A-AUDIT.md docs/RLT-SDK-004A-REMEDIATION-PLAN.md docs/RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md docs/evidence/rlt-sdk-004a \
       --exclude docs/evidence/rlt-sdk-004a/addendum-001 > "$L/inv-004a.txt" 2>&1 \
     && "$PY" -I "$A/addendum-001/verify.py" inventory "$ROOT" docs/evidence/rlt-sdk-004a/addendum-001/SHA256SUMS \
       --cover docs/RLT-SDK-004A-ADDENDUM-001.md docs/RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md docs/evidence/rlt-sdk-004a/addendum-001 > "$L/inv-addendum.txt" 2>&1
  then record B0-INVENTORIES PASS - "004A 18/18 (pinned) and addendum inventories verified"
  else failed B0-INVENTORIES "an audit or addendum inventory does not verify (logs/inv-*.txt)"; fi
fi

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
  if want B0-KERNELS; then
    if [ "$kernels_ok" = 1 ]; then record B0-KERNELS PASS - "rlt, rv, audit: pinned commits, clean trees, digests recorded (records/kernel-*.json)"
    else failed B0-KERNELS "a kernel checkout or build does not verify (logs/kernel-*.txt)"; fi
  fi
fi

# ------------------------------------------------------------------ baseline installation (accepted code at the registration commit)
BPY=$OUT/baseline-venv/bin/python
baseline_ok=0
ensure_baseline() {
  [ "$baseline_ok" = 1 ] && return 0
  [ -x "$BPY" ] && return 1
  git -C "$ROOT" cat-file -e "$BASE_COMMIT^{commit}" 2>/dev/null || git -C "$ROOT" fetch -q --depth=1 origin "$BASE_COMMIT" > "$L/baseline-fetch.txt" 2>&1 || return 1
  git -C "$ROOT" archive --format=tar "$BASE_COMMIT" | { mkdir -p "$OUT/baseline-src" && tar -x -C "$OUT/baseline-src"; } || return 1
  "$PY" -m venv "$OUT/baseline-venv" && "$BPY" -m pip install -q "$OUT/baseline-src" "$OUT/baseline-src/sdk" "$OUT/baseline-src/studio" > "$L/baseline-pip.txt" 2>&1 || return 1
  chk installed "$BPY" "$OUT/baseline-src" --expect-dist 0.4.0+sdk003 0.1.0.dev3 0.1.0.dev1 --record "$R/baseline-installed.json" > "$L/baseline-installed.txt" 2>&1 || return 1
  baseline_ok=1
}
if want B0-BASELINE-INSTALL || want B0-BASELINE-PROBES || want B0-BASELINE-CONTROLS || want B1-B5-CANDIDATE-CONTROLS || want B6-02-VERSIONED-PROBES \
   || want B6-05-FORMAT1-WORKSPACES || want B6-06-LEGACY-CLI || want B6-08-INTERFACES; then
  ensure_baseline || true
  want B0-BASELINE-INSTALL && { [ "$baseline_ok" = 1 ] && record B0-BASELINE-INSTALL PASS records/baseline-installed.json "rlt-rv 0.4.0+sdk003, rlt-sdk 0.1.0.dev3, rlt-studio 0.1.0.dev1 from $BASE_COMMIT" \
                                || failed B0-BASELINE-INSTALL "baseline installation (logs/baseline-*.txt)"; }
fi
if want B0-BASELINE-PROBES; then
  if [ "$baseline_ok" = 1 ] && [ "$kernels_ok" = 1 ]; then
    (cd /tmp && "$BPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$OUT/probes-baseline.json" --rlt-root "$K/rlt") > "$L/probes-baseline.txt" 2>&1 || true
    stage B0-BASELINE-PROBES probes "$OUT/probes-baseline.json" "$ROOT/docs/evidence/rlt-sdk-004a/results/probe-results.json" --target baseline --roster "$ROSTER"
  else failed B0-BASELINE-PROBES "prerequisite failed (baseline installation or kernels)"; fi
fi
if want B0-BASELINE-CONTROLS; then
  if [ "$baseline_ok" = 1 ] && [ "$kernels_ok" = 1 ]; then
    (cd /tmp && "$BPY" -I "$E/controls.py" --target baseline --roster "$ROSTER" --out "$OUT/controls-baseline.json" --rlt-root "$K/rlt" --repo "$OUT/baseline-src") > "$L/controls-baseline.txt" 2>&1 || true
    stage B0-BASELINE-CONTROLS controls "$OUT/controls-baseline.json" "$ROSTER" --target baseline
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
    if "$PY" -m venv "$OUT/candidate-venv" && "$CPY" -m pip install -q --no-index --find-links "$OUT/wheels-1/all" rlt-studio > "$L/candidate-pip.txt" 2>&1 \
       && "$CPY" -m pip check > "$L/candidate-pip-check.txt" 2>&1 \
       && chk installed "$CPY" "$ROOT" --expect-dist 0.4.0+sdk004b 0.1.0.dev4 0.1.0.dev2 --record "$R/candidate-installed.json" > "$L/candidate-installed.txt" 2>&1; then
      cand_ok=1
    fi
  else want B7-05-WHEELS && failed B7-05-WHEELS "wheel build (wheels-*.log)"; fi
  want B7-05-OFFLINE-INSTALL && { [ "$cand_ok" = 1 ] && record B7-05-OFFLINE-INSTALL PASS records/candidate-installed.json "fresh venv, --no-index from the built wheels, pip check clean, files equal the checkout" \
                                  || failed B7-05-OFFLINE-INSTALL "offline installation, pip check or installed-file comparison (logs/candidate-*.txt)"; }
fi
if [ -n "${RLT_004B_CANDIDATE_PYTHON:-}" ]; then
  CPY=$RLT_004B_CANDIDATE_PYTHON
  chk installed "$CPY" "$ROOT" --expect-dist 0.4.0+sdk004b 0.1.0.dev4 0.1.0.dev2 --record "$R/candidate-installed-override.json" > "$L/candidate-installed-override.txt" 2>&1 && cand_ok=1 || cand_ok=0
fi
CBIN=$(dirname "$CPY")
if want B7-06-CLI; then
  if [ "$cand_ok" = 1 ] && { "$CBIN/rlt-rv" --version; "$CBIN/rlt-sdk" --version; "$CBIN/rlt-studio" --help; } > "$L/cli.txt" 2>&1 \
     && grep -q '^rlt-rv 0.4.0$' "$L/cli.txt" && grep -q '^rlt-sdk 0.1.0.dev4 ' "$L/cli.txt" \
     && "$CPY" -I -c 'import rlt_studio, sys; sys.exit(rlt_studio.__version__ != "0.1.0.dev2")'; then
    record B7-06-CLI PASS - "rlt-rv 0.4.0 (distribution 0.4.0+sdk004b), rlt-sdk 0.1.0.dev4, rlt-studio 0.1.0.dev2 run from the offline install"
  else failed B7-06-CLI "candidate CLIs (logs/cli.txt)"; fi
fi

ready() { [ "$cand_ok" = 1 ] && [ "$kernels_ok" = 1 ]; }
# ------------------------------------------------------------------ B1-B5 controls, probes
if want B1-B5-CANDIDATE-CONTROLS; then
  if ready && [ "$baseline_ok" = 1 ]; then
    (cd /tmp && "$CPY" -I "$E/controls.py" --target candidate --roster "$ROSTER" --out "$OUT/controls-candidate.json" --rlt-root "$K/rlt" --repo "$ROOT" \
      --peer-bin "$(dirname "$BPY")") > "$L/controls-candidate.txt" 2>&1 || true
    stage B1-B5-CANDIDATE-CONTROLS controls "$OUT/controls-candidate.json" "$ROSTER" --target candidate
  else failed B1-B5-CANDIDATE-CONTROLS "prerequisite failed (candidate, baseline or kernels)"; fi
fi
if want B6-01-ORIGINAL-PROBES; then
  if ready; then
    (cd /tmp && "$CPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$OUT/probes-candidate.json" --rlt-root "$K/rlt") > "$L/probes-candidate.txt" 2>&1 || true
    stage B6-01-ORIGINAL-PROBES probes "$OUT/probes-candidate.json" "$ROOT/docs/evidence/rlt-sdk-004a/results/probe-results.json" --target candidate --roster "$ROSTER"
  else failed B6-01-ORIGINAL-PROBES "prerequisite failed (candidate or kernels)"; fi
fi
if want B6-02-VERSIONED-PROBES; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ]; then
    (cd /tmp && "$BPY" -I "$E/probes-004b.py" --out "$OUT/versioned-baseline.json"; "$CPY" -I "$E/probes-004b.py" --out "$OUT/versioned-candidate.json") > "$L/versioned.txt" 2>&1 || true
    if chk versioned "$OUT/versioned-baseline.json" --target baseline --roster "$ROSTER" --record "$R/versioned-baseline.json" > "$L/versioned-baseline.check.txt" 2>&1; then
      stage B6-02-VERSIONED-PROBES versioned "$OUT/versioned-candidate.json" --target candidate --roster "$ROSTER"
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
  if ready && [ "$baseline_ok" = 1 ] && (cd /tmp && "$BPY" -I "$E/preserve.py" make-workspaces "$OUT/format1" --rlt-root "$K/rlt") > "$L/format1-make.txt" 2>&1; then
    (cd /tmp && "$CPY" -I "$E/preserve.py" verify-workspaces "$OUT/format1" --rlt-root "$K/rlt") > "$L/format1-verify.txt" 2>&1 || true
    stage B6-05-FORMAT1-WORKSPACES workspaces "$OUT/format1/verified.json"
  else failed B6-05-FORMAT1-WORKSPACES "prerequisite or baseline workspace creation failed (logs/format1-make.txt)"; fi
fi
if want B6-06-LEGACY-CLI; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ] && (cd /tmp && "$BPY" -I "$E/preserve.py" legacy "$OUT/legacy-baseline.json" && "$CPY" -I "$E/preserve.py" legacy "$OUT/legacy-candidate.json") > "$L/legacy.txt" 2>&1; then
    stage B6-06-LEGACY-CLI legacy "$OUT/legacy-baseline.json" "$OUT/legacy-candidate.json"
  else failed B6-06-LEGACY-CLI "prerequisite failed or legacy run errored (logs/legacy.txt)"; fi
fi
if want B6-08-INTERFACES; then
  if [ "$cand_ok" = 1 ] && [ "$baseline_ok" = 1 ] && (cd /tmp && "$BPY" -I "$E/preserve.py" interfaces "$OUT/interfaces-baseline.json" && "$CPY" -I "$E/preserve.py" interfaces "$OUT/interfaces-candidate.json") > "$L/interfaces.txt" 2>&1; then
    stage B6-08-INTERFACES interfaces "$OUT/interfaces-baseline.json" "$OUT/interfaces-candidate.json"
  else failed B6-08-INTERFACES "prerequisite failed or interface dump errored (logs/interfaces.txt)"; fi
fi

# ------------------------------------------------------------------ suites: backends absent, then named-present
KSKIP='pinned RLT|RLT_RV_RLT_ROOT|RLT_RV_AUDIT_ROOT|RLT is not installed'
BSKIP='[Oo]xi[Ll]ean|[Nn]anoda|RLT_SDK_OXILEAN|RLT_SDK_NANODA|RLT_STUDIO_TEST'
suites() { # TAG RAN_RV RAN_SDK RAN_STUDIO FORBID...   (env prepared by the caller)
  tag=$1 nrv=$2 nsdk=$3 nst=$4; shift 4
  set +e
  (cd "$ROOT" && RLT_RV_RLT_ROOT=$K/rv RLT_RV_AUDIT_ROOT=$K/audit "$CPY" -m unittest discover -s tests -t . -v) > "$L/suite-rltrv-$tag.txt" 2>&1; c1=$?
  (cd /tmp && RLT_SDK_RLT_ROOT=$K/rlt "$CPY" -m unittest discover -s "$ROOT/sdk/tests" -t "$ROOT/sdk/tests" -v) > "$L/suite-sdk-$tag.txt" 2>&1; c2=$?
  (cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$CPY RLT_SDK_RLT_ROOT=$K/rlt "$CPY" -m unittest test_server test_workflows test_backends -v) > "$L/suite-studio-$tag.txt" 2>&1; c3=$?
  set -e
  chk suite "$L/suite-rltrv-$tag.txt" "$c1" "$nrv" --forbid-skip "$@" --record "$R/suite-rltrv-$tag.json" > "$L/suite-rltrv-$tag.check.txt" 2>&1; s1=$?
  chk suite "$L/suite-sdk-$tag.txt" "$c2" "$nsdk" --forbid-skip "$@" --record "$R/suite-sdk-$tag.json" > "$L/suite-sdk-$tag.check.txt" 2>&1; s2=$?
  chk suite "$L/suite-studio-$tag.txt" "$c3" "$nst" --forbid-skip "$@" --record "$R/suite-studio-$tag.json" > "$L/suite-studio-$tag.check.txt" 2>&1; s3=$?
  echo "$s1 $s2 $s3"
}
if want B7-01-RLTRV-SUITE || want B7-02-SDK-SUITE || want B7-03-STUDIO-SUITES || want B7-07-BACKENDS-ABSENT; then
  if ready; then
    res=$(PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e '^$' | while read -r d; do [ -e "$d/oxilean-verify" ] || [ -e "$d/rlt-oxi-nanoda-perdecl" ] || printf '%s:' "$d"; done | sed 's/:$//') \
          suites absent 278 120 52 "$KSKIP" || true)
    s=0; for x in $res; do s=$((s + 1)); v=$x
      case $s in 1) id=B7-01-RLTRV-SUITE; n=rltrv ;; 2) id=B7-02-SDK-SUITE; n=sdk ;; 3) id=B7-03-STUDIO-SUITES; n=studio ;; esac
      want "$id" && { [ "$v" = 0 ] && record "$id" PASS "records/suite-$n-absent.json" "$(tail -n 1 "$L/suite-$n-absent.check.txt")" || record "$id" FAIL "records/suite-$n-absent.json" "$(grep '^FAIL' "$L/suite-$n-absent.check.txt" | head -n 2 | tr '\n' ' ')"; }
    done
    if want B7-07-BACKENDS-ABSENT; then
      (cd /tmp && "$CPY" -I "$ROOT/scripts/backend_discovery.py" discover "$R/discovery-absent.json" --phase absent --expect absent) > "$L/discovery-absent.txt" 2>&1 \
        && record B7-07-BACKENDS-ABSENT PASS records/discovery-absent.json "SDK discovery reports both optional backends absent; suites ran without them" \
        || failed B7-07-BACKENDS-ABSENT "backend discovery did not prove absence (logs/discovery-absent.txt)"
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
    res=$(present_env; if (cd /tmp && "$CPY" -I "$ROOT/scripts/backend_discovery.py" discover "$R/discovery-present.json" --phase present --expect present \
            --oxilean "$OXI" --nanoda "$NPIN") > "$L/discovery-present.txt" 2>&1; then printf 'D0 '; else printf 'D1 '; fi; suites present 278 120 58 "$KSKIP" "$BSKIP" || true)
    case "$res" in "D0 0 0 0") record B7-08-BACKENDS-PRESENT PASS - "identities proven by discovery; RLT-RV 278, SDK 120, Studio 58 tests with no backend or kernel skip" ;;
                   *) failed B7-08-BACKENDS-PRESENT "discovery or suites with backends present: $res (logs/*-present*)" ;; esac
  fi
fi
if want B7-04-BROWSER; then
  BENV=${RLT_004B_BROWSER_ENV:-}
  if [ -z "$BENV" ] && sh "$ROOT/studio/tests/browser-setup.sh" "$OUT/browser" "$PY" > "$L/browser-setup.txt" 2>&1; then BENV=$OUT/browser/environment; fi
  if [ -z "$BENV" ] || [ ! -f "$BENV" ]; then unavailable B7-04-BROWSER "no test browser (logs/browser-setup.txt)"
  elif ! ready; then failed B7-04-BROWSER "prerequisite failed (candidate or kernels)"
  else
    set +e
    (. "$BENV"; [ -n "$OXI" ] && present_env; cd "$ROOT/studio/tests" && RLT_STUDIO_PYTHON=$CPY RLT_SDK_RLT_ROOT=$K/rlt RLT_STUDIO_SCREENSHOTS=$OUT/screenshots \
      "$RLT_STUDIO_TEST_PYTHON" -m unittest test_browser -v) > "$L/suite-browser.txt" 2>&1; c=$?
    set -e
    if [ -n "$OXI" ]; then stage B7-04-BROWSER suite "$L/suite-browser.txt" "$c" 11 --forbid-skip "$KSKIP" "$BSKIP" '.'
    else stage B7-04-BROWSER suite "$L/suite-browser.txt" "$c" 11 --forbid-skip "$KSKIP"; fi
  fi
fi

# ------------------------------------------------------------------ B8 identities, summary, manifest
"$PY" - "$OUT" "$ROOT" "$K" <<'EOF' > "$L/identities.txt" 2>&1 || true
import hashlib, json, platform, subprocess, sys
from pathlib import Path
out, root, k = map(Path, sys.argv[1:4])
def run(*a):
    try: return subprocess.run(list(a), capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e: return f"unavailable: {e}"
def sha(p):
    p = Path(p); return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
ids = {"candidate": {"commit": run("git", "-C", str(root), "rev-parse", "HEAD"), "tree": run("git", "-C", str(root), "rev-parse", "HEAD^{tree}")},
       "host": {"platform": platform.platform(), "python": platform.python_version(), "uname": run("uname", "-srm")},
       "tools": {"git": run("git", "--version"), "rustc": run("rustc", "--version"), "cargo": run("cargo", "--version"), "pip": run(sys.executable, "-m", "pip", "--version")},
       "kernels": {n: json.loads((out / "records" / f"kernel-{n}.json").read_text()) if (out / "records" / f"kernel-{n}.json").is_file() else None for n in ("rlt", "rv", "audit")},
       "wheels": json.loads((out / "records" / "B7-05-WHEELS.json").read_text()).get("wheels") if (out / "records" / "B7-05-WHEELS.json").is_file() else None}
(out / "identities.json").write_text(json.dumps(ids, indent=1, sort_keys=True) + "\n")
EOF
"$PY" - "$OUT" "$OXI" "$OXIP" "$NPIN" "$NPAT" <<'EOF' >> "$L/identities.txt" 2>&1 || true
import hashlib, json, sys
from pathlib import Path
out = Path(sys.argv[1]); d = json.loads((out / "identities.json").read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest() if p and Path(p).is_file() else None
names = ("oxilean_verify", "oxilean_provenance", "nanoda_pinned", "nanoda_patched")
d["backends"] = {n: {"path": p or None, "sha256": sha(p)} for n, p in zip(names, sys.argv[2:6])}
for n, p in (("nanoda_pinned", sys.argv[4]), ("nanoda_patched", sys.argv[5])):
    prov = Path(p).parent / "nanoda-provenance.json" if p else None
    d["backends"][n]["provenance_sha256"] = sha(prov) if prov else None
(out / "identities.json").write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
EOF
set +e
chk summarize "$STAGES" ${ONLY:+--partial} --record "$OUT/summary.json" > "$L/summary.txt" 2>&1; code=$?
set -e
(cd "$OUT" && find . -type f ! -name SHA256SUMS ! -path './baseline-venv/*' ! -path './candidate-venv/*' ! -path './browser/*' ! -path './baseline-src/*' \
   ! -path './kernel/*' ! -path './format1/ws/*' ! -path './format1/materials/*' | LC_ALL=C sort | xargs sha256sum > SHA256SUMS)
cat "$L/summary.txt"
echo "records: $OUT/stages.tsv, $OUT/summary.json, $OUT/identities.json, $OUT/SHA256SUMS"
exit "$code"
