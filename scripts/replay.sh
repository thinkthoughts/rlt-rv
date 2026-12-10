#!/bin/sh
# RLT-RV consolidated independent replay.
#
#   sh scripts/replay.sh
#
# 1. installs the package into a fresh virtual environment (no runtime dependencies);
# 2. runs the automated regression tests against the installed package;
# 3. rebuilds the Euler 1747 example workspace from its committed inputs with the
#    installed `rlt-rv` CLI and compares it byte for byte with examples/euler1747/workspace;
# 4. rebuilds it a second time and confirms the two builds are identical (determinism);
# 5. prints the sha256 of the generated assessment and matrix.
#
# Environment: PYTHON (default python3, needs >= 3.10).
# RLT_RV_REPLAY_SOURCE=1 skips step 1 and runs from ./src (offline machines).
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=${PYTHON:-python3}
WORK=$(mktemp -d)
# Marks nested runs: tests that invoke this script skip themselves inside a replay.
export RLT_RV_IN_REPLAY=1
trap 'rm -rf "$WORK"' EXIT
cd "$ROOT"

say() { printf '\n== %s\n' "$*"; }

"$PY" -c 'import sys; assert sys.version_info >= (3, 10), sys.version' || { echo "Python >= 3.10 required" >&2; exit 2; }

if [ "${RLT_RV_REPLAY_SOURCE:-0}" = "1" ]; then
  say "mode: source tree (RLT_RV_REPLAY_SOURCE=1)"
  VPY=$PY
  RV="$WORK/rlt-rv"
  printf '#!/bin/sh\nPYTHONPATH="%s/src${PYTHONPATH:+:$PYTHONPATH}" exec "%s" -m rlt_rv "$@"\n' "$ROOT" "$PY" > "$RV"
  chmod +x "$RV"
  export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
else
  say "1/5 install into a fresh virtual environment"
  "$PY" -m venv "$WORK/venv"
  "$WORK/venv/bin/python" -m pip install -q --disable-pip-version-check "$ROOT"
  VPY="$WORK/venv/bin/python"
  RV="$WORK/venv/bin/rlt-rv"
  "$RV" --version
fi

say "2/5 regression tests"
if "$VPY" -m unittest discover -s tests -t . -v > "$WORK/tests.log" 2>&1; then
  tail -n 4 "$WORK/tests.log"
else
  cat "$WORK/tests.log" >&2
  exit 1
fi

say "3/5 rebuild example workspace and compare with the committed copy"
RLT_RV="$RV" PYTHON="$VPY" sh examples/euler1747/build.sh "$WORK/ws1" > "$WORK/build1.log" 2>&1 || { cat "$WORK/build1.log"; exit 1; }
sed -n '/^P-01/,$p' "$WORK/build1.log"
if diff -r "$WORK/ws1" examples/euler1747/workspace > "$WORK/diff.txt"; then
  echo "committed workspace: IDENTICAL"
else
  cat "$WORK/diff.txt"; echo "committed workspace: DIFFERS" >&2; exit 1
fi

say "4/5 second rebuild (determinism)"
RLT_RV="$RV" PYTHON="$VPY" sh examples/euler1747/build.sh "$WORK/ws2" > "$WORK/build2.log" 2>&1 || { cat "$WORK/build2.log"; exit 1; }
diff -r "$WORK/ws1" "$WORK/ws2" && echo "rebuild: IDENTICAL"

say "5/5 digests"
(cd "$WORK/ws1/reports" && sha256sum assessment.md assessment.json matrix.tsv reconciliation.json 2>/dev/null || shasum -a 256 assessment.md assessment.json matrix.tsv reconciliation.json)

say "REPLAY PASS"
