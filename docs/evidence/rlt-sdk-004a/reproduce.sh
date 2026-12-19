#!/bin/sh
# RLT-SDK-004A: reproduce the audit's baseline test runs and adversarial probes from a clean checkout.
#
#   sh docs/evidence/rlt-sdk-004a/reproduce.sh WORKDIR
#
# Needs: git, cargo with toolchain 1.97.0 (selected by RLT's rust-toolchain.toml), Python >= 3.10 with venv,
# network access to github.com and crates.io (or pre-fetched RLT checkouts in WORKDIR/kernel/{rlt,rv,audit}).
# Writes only below WORKDIR. Changes nothing in the checkout. Optional backends (OxiLean, Nanoda) are not
# built; their tests are skipped and recorded as skipped, which is not a PASS.
set -eu
W=${1:?usage: reproduce.sh WORKDIR}
mkdir -p "$W"
W=$(cd "$W" && pwd)
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
PY=${PYTHON:-python3}

echo "== identities"
git -C "$ROOT" rev-parse HEAD
for c in e3d413b0bd4d4abbc72105933d422541c6f5386c 241163b5f8a4fb061cb9563ab1cac1ae757a6087 2fb24b8c2b3150ac612f8886c04bb2c77f4a9919; do
  git -C "$ROOT" merge-base --is-ancestor "$c" HEAD && echo "$c is an ancestor of HEAD"
done
echo "non-audit changes since the accepted Studio record (expected: none):"
git -C "$ROOT" diff --name-only e3d413b0bd4d4abbc72105933d422541c6f5386c HEAD | grep -v -e '^docs/RLT-SDK-004A' -e '^docs/evidence/rlt-sdk-004a/' || true

echo "== RLT kernels (SDK pin, RLT-RV formal pin, RLT-RV-004 audit pin)"
mkdir -p "$W/kernel"
for pair in rlt:06763c72114953a9b1f2251b8e7d993aae9674a6 rv:58f1d40b3e07fb0e2681e5208da319a1f388a7ce audit:5b89f97a32f0628e5a810e3e47eb049352535107; do
  d=$W/kernel/${pair%%:*}; c=${pair#*:}
  if [ ! -x "$d/target/release/rlt" ]; then
    git init -q "$d"
    git -C "$d" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$c"
    git -C "$d" -c advice.detachedHead=false checkout -q FETCH_HEAD
    (cd "$d" && cargo build -q --release --locked)
  fi
  echo "$c $(sha256sum "$d/target/release/rlt" | cut -d' ' -f1)"
done

echo "== environment"
"$PY" -m venv "$W/venv"
"$W/venv/bin/python" -m pip install -q --disable-pip-version-check "$ROOT" "$ROOT/sdk" "$ROOT/studio"
VPY=$W/venv/bin/python
mkdir -p "$W/logs"
export RLT_RV_IN_REPLAY=1

echo "== baseline suites (with kernels)"
(cd "$ROOT" && RLT_RV_RLT_ROOT=$W/kernel/rv RLT_RV_AUDIT_ROOT=$W/kernel/audit "$VPY" -m unittest discover -s tests -t . -v) > "$W/logs/rltrv.txt" 2>&1 || echo "rlt-rv suite FAILED"
(cd /tmp && RLT_SDK_RLT_ROOT=$W/kernel/rlt "$VPY" -m unittest discover -s "$ROOT/sdk/tests" -t "$ROOT/sdk/tests" -v) > "$W/logs/sdk.txt" 2>&1 || echo "sdk suite FAILED"
(cd "$ROOT/studio/tests" && RLT_SDK_RLT_ROOT=$W/kernel/rlt "$VPY" -m unittest test_server test_workflows test_backends -v) > "$W/logs/studio.txt" 2>&1 || echo "studio suite FAILED"
for f in rltrv sdk studio; do printf '%s: ' "$f"; tail -1 "$W/logs/$f.txt"; done

echo "== adversarial probes"
(cd /tmp && "$VPY" -I "$ROOT/docs/evidence/rlt-sdk-004a/probes/probes.py" --out "$W/probe-results.json" --rlt-root "$W/kernel/rlt") || echo "probe harness reported PROBE_ERROR"
"$VPY" - "$W/probe-results.json" "$ROOT/docs/evidence/rlt-sdk-004a/results/probe-results.json" <<'EOF'
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
diff = [(x["id"], x["outcome"], y["outcome"]) for x, y in zip(a["probes"], b["probes"]) if x["outcome"] != y["outcome"]]
print("probe outcomes identical to the recorded audit run" if not diff else f"outcomes differ from the recorded run: {diff}")
EOF
