#!/bin/sh
# RLT-RV consolidated independent replay.
#
#   sh scripts/replay.sh
#
# 1. installs the package into a fresh virtual environment (no runtime dependencies);
# 2. obtains the RLT kernel at the pinned commit (fresh shallow fetch + cargo build),
#    or uses RLT_RV_RLT_ROOT when set (must be that commit, tracked files unmodified);
# 3. runs every regression test, including the tests that execute the RLT kernel;
# 4. regenerates the formal artifacts (byte comparison with formal/rlt/) and has the
#    RLT kernel check every theorem (comparison with formal/rlt/kernel-check.json);
# 5. builds the rlt-semantics workspace: rlt-rv verifies its own semantics through the
#    RLT engine and must reach overall VERIFIED;
# 6. rebuilds the Euler 1747 example and compares it byte for byte with the committed copy;
# 7. rebuilds it again (determinism) and prints report digests;
# 8. RLT-RV-004: obtains RLT at the `rlt audit` commit (RLT_AUDIT_COMMIT; or RLT_RV_AUDIT_ROOT),
#    runs the synthetic comparative demonstration inside the isolation sandbox and requires an
#    assessment digest identical to examples/rv004-synthetic/expected/.
#
# Environment: PYTHON (default python3, >= 3.10); RLT_RV_RLT_ROOT (optional RLT checkout);
# RLT_RV_REPLAY_SOURCE=1 runs from ./src without installing;
# RLT_RV_AUDIT_ROOT (optional RLT checkout at RLT_AUDIT_COMMIT, built);
# RLT_RV_SKIP_KERNEL=1 skips steps 2, 4 and 5 and the RLT audits of step 8, and says so in the final line.
# Step 8 needs Linux user namespaces (no unisolated fallback exists).
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=${PYTHON:-python3}
WORK=$(mktemp -d)
# Marks nested runs: tests that invoke this script skip themselves inside a replay.
export RLT_RV_IN_REPLAY=1
trap 'rm -rf "$WORK"' EXIT
cd "$ROOT"

say() { printf '\n== %s\n' "$*"; }
fail() { echo "replay: $*" >&2; exit 1; }

"$PY" -c 'import sys; assert sys.version_info >= (3, 10), sys.version' || { echo "Python >= 3.10 required" >&2; exit 2; }

if [ "${RLT_RV_REPLAY_SOURCE:-0}" = "1" ]; then
  say "1/8 mode: source tree (RLT_RV_REPLAY_SOURCE=1)"
  VPY=$PY
  RV="$WORK/rlt-rv"
  printf '#!/bin/sh\nPYTHONPATH="%s/src${PYTHONPATH:+:$PYTHONPATH}" exec "%s" -m rlt_rv "$@"\n' "$ROOT" "$PY" > "$RV"
  chmod +x "$RV"
  export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
else
  say "1/8 install into a fresh virtual environment"
  "$PY" -m venv "$WORK/venv"
  "$WORK/venv/bin/python" -m pip install -q --disable-pip-version-check "$ROOT"
  VPY="$WORK/venv/bin/python"
  RV="$WORK/venv/bin/rlt-rv"
  "$RV" --version
fi

KERNEL=1
[ "${RLT_RV_SKIP_KERNEL:-0}" = "1" ] && KERNEL=0
PIN=$("$VPY" -c 'from rlt_rv.formal import RLT_COMMIT; print(RLT_COMMIT)')

if [ "$KERNEL" = "1" ]; then
  say "2/8 RLT kernel at pinned commit $PIN"
  if [ -z "${RLT_RV_RLT_ROOT:-}" ]; then
    command -v cargo > /dev/null || fail "cargo not found (install Rust, set RLT_RV_RLT_ROOT, or RLT_RV_SKIP_KERNEL=1)"
    git init -q "$WORK/rlt"
    git -C "$WORK/rlt" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$PIN"
    git -C "$WORK/rlt" checkout -q FETCH_HEAD
    (cd "$WORK/rlt" && cargo build -q --release --locked) || fail "RLT build failed"
    export RLT_RV_RLT_ROOT="$WORK/rlt"
  fi
  HEAD=$(git -C "$RLT_RV_RLT_ROOT" rev-parse HEAD)
  [ "$HEAD" = "$PIN" ] || fail "RLT checkout at $HEAD, pinned $PIN"
  [ -z "$(git -C "$RLT_RV_RLT_ROOT" status --porcelain --untracked-files=no)" ] || fail "RLT checkout has modified tracked files"
  echo "RLT $HEAD (tracked files unmodified)"
else
  say "2/8 RLT kernel: SKIPPED (RLT_RV_SKIP_KERNEL=1)"
  unset RLT_RV_RLT_ROOT || true
fi

APIN=$("$VPY" -c 'from rlt_rv.compare import RLT_AUDIT_COMMIT; print(RLT_AUDIT_COMMIT)')
if [ "$KERNEL" = "1" ]; then
  say "2b/8 RLT with rlt audit at $APIN"
  if [ -z "${RLT_RV_AUDIT_ROOT:-}" ]; then
    command -v cargo > /dev/null || fail "cargo not found"
    git init -q "$WORK/rlt-audit"
    git -C "$WORK/rlt-audit" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$APIN"
    git -C "$WORK/rlt-audit" checkout -q FETCH_HEAD
    (cd "$WORK/rlt-audit" && cargo build -q --release --locked) || fail "RLT (audit) build failed"
    export RLT_RV_AUDIT_ROOT="$WORK/rlt-audit"
  fi
  AHEAD=$(git -C "$RLT_RV_AUDIT_ROOT" rev-parse HEAD)
  [ "$AHEAD" = "$APIN" ] || fail "RLT audit checkout at $AHEAD, pinned $APIN"
  [ -z "$(git -C "$RLT_RV_AUDIT_ROOT" status --porcelain --untracked-files=no)" ] || fail "RLT audit checkout has modified tracked files"
  echo "RLT (audit) $AHEAD (tracked files unmodified)"
else
  unset RLT_RV_AUDIT_ROOT || true
fi

say "3/8 regression tests"
if "$VPY" -m unittest discover -s tests -t . -v > "$WORK/tests.log" 2>&1; then
  tail -n 4 "$WORK/tests.log"
else
  cat "$WORK/tests.log" >&2
  fail "regression tests failed"
fi
if [ "$KERNEL" = "1" ]; then
  n=$(grep -c '^test_.*(tests\.test_rlt_kernel\..*) \.\.\. ok$' "$WORK/tests.log" || true)
  [ "$n" -ge 10 ] || fail "RLT kernel tests did not all run ($n ran ok)"
  echo "RLT kernel tests run: $n"
fi

if [ "$KERNEL" = "1" ]; then
  say "4/8 formal artifacts: regenerate and kernel-check"
  "$VPY" -m rlt_rv.formal generate "$WORK/formal" > /dev/null
  for f in "$WORK"/formal/*; do
    cmp -s "$f" "formal/rlt/$(basename "$f")" || fail "formal artifact $(basename "$f") differs from the committed copy"
  done
  "$VPY" -m rlt_rv.formal check "$WORK/formal" || fail "RLT kernel did not accept every theorem"
  cmp -s "$WORK/formal/kernel-check.json" formal/rlt/kernel-check.json || fail "kernel-check.json differs from the committed record"
  echo "formal artifacts and kernel-check record: IDENTICAL"

  say "5/8 rlt-semantics workspace (rlt-rv verifies its own semantics through the RLT engine)"
  RLT_RV="$RV" PYTHON="$VPY" sh examples/rlt-semantics/build.sh "$WORK/sem" > "$WORK/sem.log" 2>&1 || { cat "$WORK/sem.log"; fail "rlt-semantics workspace is not VERIFIED"; }
  grep -E '^(reconciled|overall)' "$WORK/sem.log" | sort -u
else
  say "4/8 formal kernel check: SKIPPED"
  say "5/8 rlt-semantics workspace: SKIPPED"
fi

say "6/8 rebuild Euler example workspace and compare with the committed copy"
RLT_RV="$RV" PYTHON="$VPY" sh examples/euler1747/build.sh "$WORK/ws1" > "$WORK/build1.log" 2>&1 || { cat "$WORK/build1.log"; fail "Euler example build failed"; }
if diff -r "$WORK/ws1" examples/euler1747/workspace > "$WORK/diff.txt"; then
  echo "committed workspace: IDENTICAL"
else
  cat "$WORK/diff.txt"; echo "committed workspace: DIFFERS" >&2; exit 1
fi

say "7/8 second rebuild (determinism) and digests"
RLT_RV="$RV" PYTHON="$VPY" sh examples/euler1747/build.sh "$WORK/ws2" > "$WORK/build2.log" 2>&1 || { cat "$WORK/build2.log"; fail "second build failed"; }
diff -r "$WORK/ws1" "$WORK/ws2" > /dev/null || fail "rebuild differs"
echo "rebuild: IDENTICAL"
(cd "$WORK/ws1/reports" && sha256sum assessment.md assessment.json matrix.tsv reconciliation.json 2>/dev/null || shasum -a 256 assessment.md assessment.json matrix.tsv reconciliation.json)

say "8/8 RLT-RV-004 comparative demonstration (isolated execution)"
EXP=examples/rv004-synthetic/experiment.json
if [ "$KERNEL" = "1" ]; then
  "$RV" compare replay "$EXP" --against examples/rv004-synthetic/expected --allow-exec \
      --rlt-root "$RLT_RV_AUDIT_ROOT" || fail "RLT-RV-004 assessment differs from the committed reference"
  "$RV" compare run "$EXP" --out "$WORK/rv004" --allow-exec --rlt-root "$RLT_RV_AUDIT_ROOT" > /dev/null \
      || fail "RLT-RV-004 demonstration is not SUPPORTED"
  "$RV" compare verify "$WORK/rv004"
else
  set +e
  "$RV" compare run "$EXP" --out "$WORK/rv004" --allow-exec --skip-rlt > /dev/null
  code=$?
  set -e
  [ "$code" -eq 3 ] || fail "RLT-RV-004 without RLT: expected INCONCLUSIVE (3), got $code"
  "$VPY" -c 'import json,sys
a=json.load(open(sys.argv[1])); r=json.load(open(sys.argv[2]))
pick=lambda d:[(c["id"],c["baseline"]["observed"],c["candidate"]["observed"],c["baseline"]["observed_sha256"],c["candidate"]["observed_sha256"]) for c in d["cases"]]
assert pick(a)==pick(r), "case observations differ from the committed reference"
print("case observations: IDENTICAL to the committed reference (RLT audits skipped)")' "$WORK/rv004/assessment.json" examples/rv004-synthetic/expected/assessment.json
fi

if [ "$KERNEL" = "1" ]; then
  say "REPLAY PASS"
else
  say "REPLAY PASS (RLT kernel steps skipped)"
fi
