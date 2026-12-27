#!/usr/bin/env bash
# First bounded increment only. Run on the VPS as dan, not root.
set -euo pipefail
umask 077
export PATH="$HOME/.elan/bin:/usr/local/bin:/usr/bin:/bin"
unset LEAN_PATH LEAN_SYSROOT ELAN_TOOLCHAIN || true
test "$(id -u)" != 0
W="$HOME/rlt-htt-001a-vps.zbegFL"
S="$HOME/rlt-sdk-004b-c1.PxNnz7/oxilean"
OXI="$S/target/release/oxilean-verify"
A="$W/RLT-HTT-001A-mathlib-reproducer.tar.gz"
T="$HOME/.elan/toolchains/leanprover--lean4---v4.37.0-rc1/bin"
E=$(mktemp -d "$HOME/rlt-oxi-htt-001-vps.XXXXXX")
echo "EVIDENCE=$E"
cd "$E"
seal() {
  rc=$?
  trap - EXIT
  printf '%s\n' "$rc" > session.exit
  find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 |
    sort -z | xargs -0 sha256sum > SHA256SUMS
  echo "EVIDENCE=$E REPLAY_EXIT=$rc"
  exit "$rc"
}
trap seal EXIT
run() {
  local label=$1 rc=0
  shift
  printf '%q ' "$@" > "$label.command"
  echo >> "$label.command"
  "$@" > "$label.log" 2>&1 || rc=$?
  printf '%s\t%s\n' "$label" "$rc" | tee -a exits.tsv
  printf '%s\n' "$rc" > "$label.exit"
}
expect() {
  if [[ "$(cat "$1.exit")" != "$2" ]]; then
    echo "STOP: $1 expected $2, actual $(cat "$1.exit")"
    tail -20 "$1.log"
    exit 2
  fi
}
{ date -u; uname -a; df -h .; free -h; } > environment.txt
test -f "$A"
test -x "$OXI"
printf '%s  %s\n' \
  045f7a150ec7bf2a9b47818f307b3ad5a552f0494cb085d8d6d57a7ae9221c0e "$A" \
  47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575 "$OXI" \
  | tee input-pins.sha256 | sha256sum -c -
git -C "$S" rev-parse HEAD > checker-source.txt
test "$(cat checker-source.txt)" = 201c32c46c40b1ba6addfac17a3ed7800316254c
git -C "$S" status --short > checker-source-status.txt
run checker-tracked-diff git -C "$S" diff --exit-code HEAD --
expect checker-tracked-diff 0
run checker-version "$OXI" --version
expect checker-version 0
grep -F 'v4.37.0-rc1' checker-version.log
tar -xOzf "$A" mathlib-root.ndjson > mathlib-root.ndjson
printf '%s  %s\n' \
  c7637e7f0c5716d54196ebfa5504b57482df7446ce79c8dea96c06382e169db6 mathlib-root.ndjson \
  | sha256sum -c -
run cross-version timeout 600 "$OXI" --limits corpus --quiet --no-color \
  --json-full --json root-replay.json mathlib-root.ndjson
expect cross-version 1
python3 - <<'PY' | tee root-compare.txt
import hashlib, json
d = json.load(open("root-replay.json"))
assert {k:d["totals"][k] for k in ("verified","unsupported","rejected")} == {
    "verified":554,"unsupported":0,"rejected":1}
r, = d["rejected"]
assert r["name"] == "CategoryTheory.Limits.coprod.functor._proof_8"
h = hashlib.sha256(r["reason"].encode()).hexdigest()
print("Direct diagnostic SHA256:", h)
assert h == "9cb88af25396d80896c26739024b1bda55863a295cbaf2030fa2cdb62690a0cc"
print("Exact rejection REPRODUCED; not proof PASS")
PY
run cross-strict timeout 120 "$OXI" --require-pinned-header --quiet --no-color mathlib-root.ndjson
expect cross-strict 2
cat cross-strict.log
# Check that exit 2 identifies the header/toolchain mismatch, not a malformed input.
grep -Ei 'lean\.version|lean\.githash|pinned header|header mismatch' cross-strict.log
# No auto-install: stop if the exact pre-existing toolchain is missing.
test -x "$T/lean"
test -x "$T/leanexport"
sha256sum "$T/lean" "$T/leanexport" > matched-toolchain.sha256
run matched-version "$T/lean" --version
expect matched-version 0
cat matched-version.log
grep -F '0b77e12952ad39077d80d8bd6b66d601f225c321' matched-version.log
cat > RLTFixture.lean <<'LEAN'
import Init
namespace RLTFixture
theorem swap_and (p q : Prop) (h : p ∧ q) : q ∧ p := ⟨h.2, h.1⟩
end RLTFixture
LEAN
run matched-native timeout 120 "$T/lean" -o RLTFixture.olean RLTFixture.lean
expect matched-native 0
# Export stdout is NDJSON; keep stderr separate.
printf '%q ' timeout 120 env "LEAN_PATH=$E" "$T/leanexport" RLTFixture -- RLTFixture.swap_and > matched-export.command
echo >> matched-export.command
rc=0
timeout 120 env "LEAN_PATH=$E" "$T/leanexport" \
  RLTFixture -- RLTFixture.swap_and > matched.ndjson 2> matched-export.log || rc=$?
printf 'matched-export\t%s\n' "$rc" | tee -a exits.tsv
printf '%s\n' "$rc" > matched-export.exit
expect matched-export 0
head -1 matched.ndjson
python3 - <<'PY'
import json
with open("matched.ndjson") as f:
    m=json.loads(f.readline())["meta"]
assert m["lean"]["version"] == "4.37.0-rc1"
assert m["lean"]["githash"] == "0b77e12952ad39077d80d8bd6b66d601f225c321"
assert m["exporter"] == {"name":"lean4export","version":"3.1.0"}
assert m["format"]["version"] == "3.1.0"
PY
run matched-strict timeout 120 "$OXI" --require-pinned-header --quiet --no-color \
  --json-full --json matched.json matched.ndjson
expect matched-strict 0
cat matched-strict.log
python3 - <<'PY'
import json
d=json.load(open("matched.json"))
assert d["totals"]["rejected"] == d["totals"]["unsupported"] == 0
x, = [r for r in d["decls"] if r["name"] == "RLTFixture.swap_and"]
assert x["verdict"] == "verified"
print("Matched-toolchain positive fixture: verified")
PY
echo "First increment complete; Mathlib matched-version and minimization gates remain open."
