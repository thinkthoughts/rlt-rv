#!/bin/sh
# RV-DEV-018 preparation replay. From a full clone of this branch:   sh docs/evidence/rv-dev-018/preparation/replay.sh OUT_DIR
# Needs git and Python 3.10+; standard library only, no network, no Lean, no OxiLean. PYTHON names another interpreter.
# PASS means that the baseline records reproduce: the defect is present in both trees, and nothing is implemented.
set -eu
[ $# = 1 ] && [ ! -e "$1" ] || { sed -n '2,4p' "$0"; exit 64; }
H=$(cd "$(dirname "$0")" && pwd); ROOT=$(git -C "$H" rev-parse --show-toplevel); P=${PYTHON:-python3}; mkdir -p "$1"; OUT=$(cd "$1" && pwd)
export PYTHONDONTWRITEBYTECODE=1; unset PYTHONPATH || true
(cd "$H/.." && sha256sum -c --quiet SHA256SUMS); (cd "$H" && sha256sum -c --quiet SHA256SUMS); echo "manifests: OK"
[ -z "$(git -C "$ROOT" diff --name-only 5b8a95e3541be478cee18e3a52305681daa41641 HEAD -- src sdk studio spec tests scripts)" ]; echo "source unchanged from the accepted base: OK"
git -C "$ROOT" diff --exit-code 439270a731ed931c8a0c77dd614ebce3a5acedeb HEAD -- docs/evidence/rv-dev-018/preparation/expected.json docs/RV-DEV-018-AMENDMENT-001.md docs/RV-DEV-018-PLAN.md docs/evidence/rv-dev-018/amendment-001
git -C "$ROOT" diff --exit-code 6e07ebea516165b0c1a298c616eb5fc35df7f40f HEAD -- docs/RV-DEV-018-REGISTRATION.md docs/evidence/rv-dev-018/controls.json docs/evidence/rv-dev-018/probe; echo "registered files unchanged: OK"
for c in 5b8a95e3541be478cee18e3a52305681daa41641 1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a; do
  s=$(echo $c | cut -c1-7); git clone -q --no-checkout "$ROOT" "$OUT/$s"
  git -C "$OUT/$s" checkout -q $c 2>/dev/null || { git -C "$OUT/$s" fetch -q https://github.com/thinkthoughts/rlt-rv $c; git -C "$OUT/$s" checkout -q $c; }
  r=0; "$P" "$H/literal_controls.py" "$OUT/$s" "$OUT/baseline-$s.json" > /dev/null || r=$?
  [ $r = 1 ] || { echo "exit $r on $s; 1 is registered for a tree without the rule"; exit 1; }
  cmp "$OUT/baseline-$s.json" "$H/baseline-$s.json"; echo "baseline $s: identical"; rm -rf "${OUT:?}/$s"
done
echo "RV_DEV_018_PREPARATION=PASS" | tee "$OUT/verdict.txt"
