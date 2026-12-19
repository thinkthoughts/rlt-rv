#!/bin/sh
# RLT-SDK-004A addendum 001: fail-closed reproduction of the audit's baseline runs and probes.
#
#   sh docs/evidence/rlt-sdk-004a/addendum-001/reproduce-hardened.sh WORKDIR
#
# Exit status
#   0  every stage ran and every check held (a full reproduction)
#   1  a check failed: ancestry, accepted files, inventories, kernel identity, installed packages,
#      a test suite, the probe harness, or the comparison with the recorded probe run
#   2  usage or environment error (nothing reproduced)
#   3  a partial run (RLT_004A_ONLY) whose selected stages held; never a full reproduction
#
# Environment
#   PYTHON                     interpreter for the venv and the checks (default python3, >= 3.10)
#   RLT_004A_VPY               use this interpreter for suites and probes instead of creating a venv;
#                              it must import rlt_rv, rlt_sdk and rlt_studio installed from this checkout
#   RLT_004A_ONLY              space-separated subset of: identity inventory kernels install suites probes
#   RLT_004A_ACCEPT_HOST_BUILD=1  accept an RLT executable digest that differs from the recorded one
#                              (reported in the summary; the commit and clean-tree checks still apply)
#
# WORKDIR/kernel/{rlt,rv,audit} are reused when present and verified like fresh builds: pinned commit,
# clean tracked files, executable digest. The original reproduce.sh is preserved unchanged beside this one.
set -eu
[ $# -eq 1 ] || { sed -n '2,24p' "$0" >&2; exit 2; }
W=$1
mkdir -p "$W"
W=$(cd "$W" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../../.." && pwd)
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3, 10)' 2>/dev/null || { echo "reproduce: Python >= 3.10 required" >&2; exit 2; }
command -v git > /dev/null || { echo "reproduce: git required" >&2; exit 2; }
ONLY=${RLT_004A_ONLY:-}
LOG=$W/logs
mkdir -p "$LOG"
SUMMARY=$W/summary.txt
: > "$SUMMARY"

fail() { echo "reproduce: FAILED at $*" | tee -a "$SUMMARY" >&2; exit 1; }
want() { [ -z "$ONLY" ] && return 0; case " $ONLY " in *" $1 "*) return 0 ;; esac; return 1; }
check() { # check LABEL verify-args...
  label=$1; shift
  if "$PY" -I "$HERE/verify.py" "$@" > "$LOG/check-$label.txt" 2>&1; then echo "pass  $label" >> "$SUMMARY"; else cat "$LOG/check-$label.txt" >&2; fail "$label"; fi
}
for s in $ONLY; do case $s in identity|inventory|kernels|install|suites|probes) ;; *) echo "reproduce: unknown stage $s" >&2; exit 2 ;; esac; done

if want identity; then
  echo "== identity: ancestry, planning records, accepted files"
  check ancestry ancestry "$ROOT"
  check accepted-files accepted-files "$ROOT"
fi

if want inventory; then
  echo "== inventory: original audit (pinned) and this addendum"
  check inventory-original inventory "$ROOT" docs/evidence/rlt-sdk-004a/SHA256SUMS \
    --pin 2f5474d88c4ff0af29bde3bd92019810ce1ec232d75e03d75ad02f046882cc0c \
    --cover docs/RLT-SDK-004A-AUDIT.md docs/RLT-SDK-004A-REMEDIATION-PLAN.md docs/RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md docs/evidence/rlt-sdk-004a \
    --exclude docs/evidence/rlt-sdk-004a/addendum-001
  check inventory-addendum inventory "$ROOT" docs/evidence/rlt-sdk-004a/addendum-001/SHA256SUMS \
    --cover docs/RLT-SDK-004A-ADDENDUM-001.md docs/RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md docs/evidence/rlt-sdk-004a/addendum-001
fi

KOPT=""
[ "${RLT_004A_ACCEPT_HOST_BUILD:-0}" = 1 ] && KOPT=--accept-host-build && echo "note  host build differences accepted by operator option" >> "$SUMMARY"
if want kernels; then
  echo "== kernels"
  command -v cargo > /dev/null || { echo "reproduce: cargo required" >&2; exit 2; }
  mkdir -p "$W/kernel"
  for row in rlt:06763c72114953a9b1f2251b8e7d993aae9674a6:e66a75a121cfd62a99bce5e5b656326c277be47ca75b201251b40bdff8ff183e \
             rv:58f1d40b3e07fb0e2681e5208da319a1f388a7ce:da49aee185bba74f5fe170aedeefe14d97ba6b7d6c62e641566cbfa78af9721d \
             audit:5b89f97a32f0628e5a810e3e47eb049352535107:e66a75a121cfd62a99bce5e5b656326c277be47ca75b201251b40bdff8ff183e; do
    name=${row%%:*}; rest=${row#*:}; commit=${rest%%:*}; digest=${rest#*:}
    d=$W/kernel/$name
    if [ ! -e "$d" ]; then
      git init -q "$d" || fail "kernel $name init"
      git -C "$d" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$commit" || fail "kernel $name fetch"
      git -C "$d" -c advice.detachedHead=false checkout -q FETCH_HEAD || fail "kernel $name checkout"
      (cd "$d" && cargo build -q --release --locked) || fail "kernel $name build"
    fi
    check "kernel-$name" kernel "$d" "$commit" "$digest" $KOPT
  done
fi

if want install || want suites || want probes; then
  if [ -n "${RLT_004A_VPY:-}" ]; then
    VPY=$RLT_004A_VPY
  else
    VPY=$W/venv/bin/python
    if [ ! -x "$VPY" ]; then
      "$PY" -m venv "$W/venv" || fail "venv"
      "$VPY" -m pip install -q --disable-pip-version-check "$ROOT" "$ROOT/sdk" "$ROOT/studio" > "$LOG/pip.txt" 2>&1 || fail "pip install"
    fi
  fi
  check installed installed "$VPY" "$ROOT"
fi

export RLT_RV_IN_REPLAY=1
suite() { # suite NAME EXPECTED_RAN DIR ENV... -- ARGS...
  name=$1 ran=$2 dir=$3; shift 3
  set +e
  (cd "$dir" && env "$@") > "$LOG/suite-$name.txt" 2>&1
  code=$?
  set -e
  check "suite-$name" suite "$LOG/suite-$name.txt" "$code" "$ran"
}
if want suites; then
  echo "== suites (expected: RLT-RV 262, SDK 116, Studio 52 tests run)"
  suite rltrv 262 "$ROOT" RLT_RV_RLT_ROOT="$W/kernel/rv" RLT_RV_AUDIT_ROOT="$W/kernel/audit" "$VPY" -m unittest discover -s tests -t . -v
  suite sdk 116 /tmp RLT_SDK_RLT_ROOT="$W/kernel/rlt" "$VPY" -m unittest discover -s "$ROOT/sdk/tests" -t "$ROOT/sdk/tests" -v
  suite studio 52 "$ROOT/studio/tests" RLT_SDK_RLT_ROOT="$W/kernel/rlt" "$VPY" -m unittest test_server test_workflows test_backends -v
fi

if want probes; then
  echo "== probes"
  rm -f "$W/probe-results.json"
  set +e
  (cd /tmp && "$VPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$W/probe-results.json" --rlt-root "$W/kernel/rlt") > "$LOG/probes.txt" 2>&1
  code=$?
  set -e
  cat "$LOG/probes.txt"
  [ "$code" -eq 0 ] || fail "probe harness (exit $code)"
  [ -s "$W/probe-results.json" ] || fail "probe harness wrote no results"
  check probes-compare probes "$W/probe-results.json" "$ROOT/docs/evidence/rlt-sdk-004a/results/probe-results.json" --no-skips
fi

if [ -n "$ONLY" ]; then
  echo "reproduce: PARTIAL ($ONLY): selected stages held; this is not a full reproduction" | tee -a "$SUMMARY"
  exit 3
fi
echo "reproduce: PASSED (every stage ran and every check held)" | tee -a "$SUMMARY"
exit 0
