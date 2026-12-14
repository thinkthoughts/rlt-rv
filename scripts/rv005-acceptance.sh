#!/bin/sh
# RLT-RV-005 consolidated acceptance: sandbox mount handling, interpreter portability, full replay,
# SDK acceptance. Runs as an ordinary user from the root of an rlt-rv checkout (branch rlt-rv-005).
#
#   sh scripts/rv005-acceptance.sh
#
# 1  identities (commit, kernel, util-linux, Python, read-only SquashFS mounts on this host)
# 2  sandbox tests with system Python (simulated mount tables + actual namespaces)
# 3  virtual environments under $HOME and under /tmp: sandbox tests, the RV-004 comparison tests
#    and tests.test_replay.ReplayPropagation.test_clean_tree_passes (INCONCLUSIVE, exit 3, without RLT)
# 4  consolidated replay scripts/replay.sh (both RLT pins; RV-004 with the RLT audit engine)
# 5  SDK acceptance sdk/scripts/acceptance.sh
#
# Environment: PYTHON (default python3, the system interpreter); RLT_RV_RLT_ROOT / RLT_RV_AUDIT_ROOT
# (optional built RLT checkouts at the pins, otherwise fetched and built); RLT_SDK_OXILEAN_VERIFY
# (needed by step 5, as in RLT-OXI-001); RLT_RV_EXTRA_PYTHONS (more interpreters for step 2).
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=${PYTHON:-python3}
T=$(mktemp -d)
H=$(mktemp -d "$HOME/rv005-XXXXXX")
trap 'rm -rf "$T" "$H"' EXIT
cd "$ROOT"
say() { printf '\n== %s\n' "$*"; }
fail() { echo "RLT-RV-005 ACCEPTANCE: FAIL — $*" >&2; exit 1; }

say "1 identities"
echo "rlt-rv     $(git rev-parse HEAD) (tracked files clean: $([ -z "$(git status --porcelain --untracked-files=no)" ] && echo yes || echo NO))"
echo "host       $(id -un) (uid $(id -u)); $(uname -sr); $(mount --version 2>/dev/null | head -n 1)"
echo "python     $("$PY" -c 'import sys; print(sys.executable, sys.version.split()[0])')"
echo "squashfs   $(awk '$0 ~ / - squashfs / {n++; if ($6 ~ /(^|,)ro(,|$)/) r++} END {printf "%d mounts, %d read-only", n, r}' /proc/self/mountinfo)"
[ "$(id -u)" -ne 0 ] || echo "note: running as root; the registered acceptance runs as an ordinary user"

say "2 sandbox tests, system Python"
PYTHONPATH=src "$PY" -m unittest tests.test_sandbox_mounts tests.test_compare.TestSandbox \
    tests.test_compare.TestSandboxHardening > "$T/s2.log" 2>&1 || { cat "$T/s2.log"; fail "sandbox tests"; }
tail -n 1 "$T/s2.log"

say "3 virtual environments under $HOME and /tmp"
for parent in "$H" "$T"; do
  "$PY" -m venv "$parent/venv" || fail "cannot create a virtual environment under $parent"
  ( unset RLT_RV_RLT_ROOT RLT_RV_AUDIT_ROOT
    PYTHONPATH=src "$parent/venv/bin/python" -m unittest tests.test_sandbox_mounts tests.test_compare \
        tests.test_replay.ReplayPropagation.test_clean_tree_passes ) > "$T/s3.log" 2>&1 \
    || { cat "$T/s3.log"; fail "tests from a virtual environment under $parent"; }
  echo "venv under $parent: $(tail -n 1 "$T/s3.log")"
done

say "4 consolidated replay"
PYTHON="$PY" sh scripts/replay.sh > "$T/replay.log" 2>&1 || { tail -n 60 "$T/replay.log"; fail "replay"; }
grep -E '^== |IDENTICAL|^Ran |^OK' "$T/replay.log"

say "5 SDK acceptance"
sh sdk/scripts/acceptance.sh --python "$PY" > "$T/sdk.log" 2>&1 || { tail -n 60 "$T/sdk.log"; fail "SDK acceptance"; }
grep -E '  ok  |MATCH|ACCEPTANCE' "$T/sdk.log"

say "RLT-RV-005 ACCEPTANCE: PASS"
