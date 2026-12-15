#!/bin/sh
# RLT-SDK-001 consolidated acceptance: one procedure for installation, diagnostics, mathematical
# verification, comparative verification and negative controls. No AI model is involved.
#
#   sh sdk/scripts/acceptance.sh [--rlt-source SRC] [--wheels DIR] [--cargo-offline] [--no-skips] [--keep]
#
# The optional Lean backends take part when RLT_SDK_OXILEAN_VERIFY, RLT_SDK_NANODA_PINNED or
# RLT_SDK_NANODA_PATCHED name them. A test that needs an absent one is skipped and counted apart from the
# passes; any other skip fails, and --no-skips makes every skip fail.
#
# Runs as an ordinary user. Installs into a fresh temporary prefix (never touches ~/.local),
# from pinned sources (SRC defaults to https://github.com/thinkthoughts/rlt). After installation
# every step runs without network access when `unshare -rn` is available (otherwise it says so).
#
#   1  install from pinned sources              (install.sh; build, generated certificates, venv)
#   2  diagnostics                              (rlt-sdk doctor, offline)
#   3  SDK test suite against the installation  (unit + integration)
#   4  mathematical demonstrations D1-D4, D8    (proof, rejection, mismatch, exhaustion, evidence)
#   5  comparative demonstrations D5-D7         (isolated execution; RLT-RV-004 reference digest)
#   6  determinism                              (identical result_sha256 across runs)
#   7  negative controls                        (unpinned RLT refused; missing binary diagnosed;
#                                                forged audit digest rejected; comparison refuses to
#                                                run without authorization)
#   8  structural correspondence                (RLT-SDK-003: status, refusal and altered-result exits; installed
#                                                SDK, offline, no backend)
#   9  uninstall leaves nothing behind
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SDK=$(cd "$HERE/.." && pwd)
RV=$(cd "$SDK/.." && pwd)
INSTALL_ARGS=""
KEEP=0
NO_SKIPS=0
while [ $# -gt 0 ]; do
  case $1 in
    --rlt-source|--wheels|--python) INSTALL_ARGS="$INSTALL_ARGS $1 $2"; shift 2 ;;
    --cargo-offline) INSTALL_ARGS="$INSTALL_ARGS $1"; shift ;;
    --no-skips) NO_SKIPS=1; shift ;;
    --keep) KEEP=1; shift ;;
    *) echo "acceptance: unknown option $1" >&2; exit 64 ;;
  esac
done
T=$(mktemp -d)
P="$T/prefix"
B="$T/bin"
cleanup() { [ "$KEEP" = 1 ] || rm -rf "$T"; }
trap cleanup EXIT
say() { printf '\n== %s\n' "$*"; }
fail() { echo "SDK ACCEPTANCE: FAIL — $*" >&2; exit 1; }
PASSED=0
ok() { PASSED=$((PASSED + 1)); echo "  ok  $*"; }

OFFLINE=""
if unshare -rn true 2>/dev/null; then OFFLINE="unshare -rn"; fi

say "identities"
echo "rlt-rv checkout  $(git -C "$RV" rev-parse HEAD 2>/dev/null || echo unknown)" \
     "(tracked files clean: $([ -z "$(git -C "$RV" status --porcelain --untracked-files=no 2>/dev/null)" ] && echo yes || echo NO))"
echo "RLT pin          $(sed -n 's/^RLT_COMMIT = "\(.*\)"$/\1/p' "$SDK/src/rlt_sdk/_pins.py")"
echo "user             $(id -un) (uid $(id -u)); $(uname -s) $(uname -m); $(python3 --version)"

say "1 install from pinned sources"
# shellcheck disable=SC2086
sh "$SDK/scripts/install.sh" --prefix "$P" --bin-dir "$B" $INSTALL_ARGS > "$T/install.log" 2>&1 \
  || { cat "$T/install.log"; fail "installation"; }
grep -E '^(RLT [0-9a-f]{40}|rlt executable sha256|tests/.*: matches manifest|rlt-sdk [0-9])' "$T/install.log" | sed 's/^/  /'
[ -x "$B/rlt-sdk" ] || fail "rlt-sdk command not linked"
ok "installed into $P without root"
export RLT_SDK_HOME="$P"
unset RLT_SDK_RLT_ROOT RLT_SDK_RLT_BIN || true
SDKBIN="$B/rlt-sdk"
VPY="$P/venv/bin/python"

say "2 diagnostics (offline: ${OFFLINE:-network NOT removed, unshare -rn unavailable})"
$OFFLINE "$SDKBIN" doctor > "$T/doctor.log" 2>&1 || { cat "$T/doctor.log"; fail "doctor"; }
sed 's/^/  /' "$T/doctor.log"
ok "doctor: no failing check"

say "3 SDK test suite against the installation"
(cd "$T" && $OFFLINE "$VPY" -m unittest discover -s "$SDK/tests" -t "$SDK/tests" -v) > "$T/tests.log" 2>&1 \
  || { cat "$T/tests.log"; fail "SDK tests"; }
n=$(sed -n 's/^Ran \([0-9]*\) tests\{0,1\} .*/\1/p' "$T/tests.log")
s=$(grep -c ' \.\.\. skipped' "$T/tests.log" || true)
o=$(grep ' \.\.\. skipped' "$T/tests.log" | grep -cE "\((OxiLean|Nanoda) is optional\)" || true)
grep ' \.\.\. skipped' "$T/tests.log" | sed 's/^/  SKIP /' || true
[ "$s" -eq "$o" ] || fail "SDK tests skipped for another reason than an absent optional backend ($((s - o)))"
[ "$s" -eq 0 ] || [ "$NO_SKIPS" = 0 ] || fail "SDK tests skipped ($s) with --no-skips"
ok "SDK tests: $n ran, $((n - s)) passed, 0 failed, $s skipped$([ "$s" -eq 0 ] || echo " (optional backend absent)")"

say "4 mathematical demonstrations D1-D4, D8 (offline)"
$OFFLINE "$SDKBIN" --json demo all > "$T/demo-math.json" || { cat "$T/demo-math.json"; fail "mathematical demonstrations"; }
"$VPY" -c 'import json,sys; r=json.load(open(sys.argv[1]))["rows"]; m=sum(x["result"]=="MATCH" for x in r)
assert m==len(r), [x for x in r if x["result"]!="MATCH"]; print(f"  {m}/{len(r)} checks MATCH")' "$T/demo-math.json"
ok "mathematical demonstrations"

say "5 comparative demonstrations D5-D7 (isolated execution, offline)"
diff -r "$RV/examples/rv004-synthetic" "$SDK/src/rlt_sdk/demos/data/rv004-synthetic" > /dev/null \
  || fail "the SDK's copy of examples/rv004-synthetic differs from the registered example"
ok "demonstration data identical to examples/rv004-synthetic"
for d in 5 6 7; do
  $OFFLINE "$SDKBIN" --json demo "$d" --allow-exec > "$T/demo-$d.json" || { cat "$T/demo-$d.json"; fail "D$d"; }
  "$VPY" -c 'import json,sys; r=json.load(open(sys.argv[1]))["rows"]; bad=[x for x in r if x["result"]!="MATCH"]
assert not bad, bad; print(f"  D{sys.argv[2]}: {len(r)}/{len(r)} checks MATCH")' "$T/demo-$d.json" "$d" \
    || fail "D$d: mismatch or skipped (isolation unavailable?)"
done
ok "comparative demonstrations (assessment digest equals the RLT-RV-004 reference)"

say "6 determinism"
a=$($OFFLINE "$SDKBIN" --json prove "30 = 2 × 3 × 5" --id DET | "$VPY" -c 'import json,sys; print(json.load(sys.stdin)["result_sha256"])')
b=$($OFFLINE "$SDKBIN" --json prove "30 = 2 × 3 × 5" --id DET | "$VPY" -c 'import json,sys; print(json.load(sys.stdin)["result_sha256"])')
[ "$a" = "$b" ] || fail "result_sha256 differs between runs: $a $b"
echo "  result_sha256 $a (twice)"
ok "deterministic results"

say "7 negative controls"
cp -r "$P/rlt" "$T/rlt-modified"
printf '\n' >> "$T/rlt-modified/README.md"
set +e
"$SDKBIN" --rlt-root "$T/rlt-modified" prove "30 = 2 × 3 × 5" > "$T/n1.log" 2>&1; c1=$?
"$SDKBIN" --rlt-root "$T/rlt-modified" --allow-unpinned --json prove "30 = 2 × 3 × 5" > "$T/n1b.json" 2>&1; c1b=$?
mv "$P/rlt/target/release/rlt" "$T/rlt.moved"
"$SDKBIN" doctor > "$T/n2.log" 2>&1; c2=$?
"$SDKBIN" prove "1 = 1" > "$T/n2b.log" 2>&1; c2b=$?
mv "$T/rlt.moved" "$P/rlt/target/release/rlt"
set -e
[ "$c1" -eq 6 ] && grep -q "modified tracked files" "$T/n1.log" || { cat "$T/n1.log"; fail "modified RLT not refused (exit $c1)"; }
ok "modified RLT checkout refused (exit 6)"
[ "$c1b" -eq 0 ] && grep -q '"status": "UNPINNED"' "$T/n1b.json" || fail "--allow-unpinned result does not carry UNPINNED"
ok "--allow-unpinned runs and reports identity UNPINNED"
[ "$c2" -eq 1 ] && grep -q "FAIL rlt executable" "$T/n2.log" || { cat "$T/n2.log"; fail "doctor did not diagnose the missing executable"; }
[ "$c2b" -eq 6 ] && grep -q "cargo build --release --locked" "$T/n2b.log" || { cat "$T/n2b.log"; fail "missing executable message"; }
ok "missing executable: doctor FAIL with remedy; commands exit 6 with a build instruction"
"$SDKBIN" audit "$SDK/src/rlt_sdk/demos/data/rv004-synthetic/claims/thirty.json" --out "$T/audit.json" > /dev/null
"$SDKBIN" verify-result "$T/audit.json" > /dev/null || fail "genuine audit digest not verified"
sed 's/"status": "VERIFIED"/"status": "NOT_VERIFIED"/' "$T/audit.json" > "$T/forged.json"
if "$SDKBIN" verify-result "$T/forged.json" > /dev/null; then fail "forged audit accepted"; fi
ok "genuine audit digest verified; forged status rejected"
set +e
"$SDKBIN" compare "$SDK/src/rlt_sdk/demos/data/rv004-synthetic/experiment.json" > "$T/n4.log" 2>&1; c4=$?
set -e
[ "$c4" -ne 0 ] && grep -q "^INVALID" "$T/n4.log" || { cat "$T/n4.log"; fail "comparison ran without --allow-exec"; }
ok "comparison without --allow-exec: INVALID, nothing executed"

say "8 structural correspondence (installed SDK, offline; checks no proof)"
D="$SDK/src/rlt_sdk/demos/data/lean"
corr() { # EXPECTED_EXIT EXPECTED_STATUS ARGS...
  want=$1; st=$2; shift 2
  set +e
  $OFFLINE env -u RLT_SDK_OXILEAN_VERIFY -u RLT_SDK_NANODA_PERDECL "$SDKBIN" --json correspond "$@" > "$T/corr.json" 2> "$T/corr.err"; c=$?
  set -e
  [ "$c" -eq "$want" ] && { [ -z "$st" ] || grep -q "^  \"status\": \"$st\"" "$T/corr.json"; } \
    || { cat "$T/corr.json" "$T/corr.err"; fail "correspond: exit $c, expected $want $st"; }
}
corr 0 CORRESPONDS "$D/simple_add.solution.ndjson" "$D/simple_add.solution.ndjson" --profile strict
corr 1 DIFFERS "$D/simple_add.solution.ndjson" "$D/simple_add.invalid-term.ndjson" --profile kernel --target simple_add
corr 0 CORRESPONDS "$D/simple_add.invalid-term.ndjson" "$D/simple_add.invalid-term.ndjson" --profile strict
grep -q '"proof_replay": "NOT_RUN"' "$T/corr.json" || fail "an invalid proof's correspondence does not state that no proof was replayed"
corr 2 REFUSED "$D/simple_add.solution.ndjson" "$RV/README.md" --profile kernel
corr 64 "" "$D/simple_add.solution.ndjson" "$D/simple_add.solution.ndjson"
ok "correspondence: 0 CORRESPONDS, 1 DIFFERS, 2 REFUSED, 64 without a profile; an invalid proof corresponds to itself and stays unchecked"
"$SDKBIN" correspond "$D/simple_add.solution.ndjson" "$D/simple_add.invalid-term.ndjson" --profile strict --out "$T/corr-out.json" > /dev/null || true
"$SDKBIN" verify-correspondence "$T/corr-out.json" > /dev/null || fail "genuine correspondence result refused"
sed 's/"status": "DIFFERS"/"status": "CORRESPONDS"/' "$T/corr-out.json" > "$T/corr-forged.json"
if "$SDKBIN" verify-correspondence "$T/corr-forged.json" > /dev/null 2>&1; then fail "altered correspondence result accepted"; fi
ok "saved result validated; altered status rejected"

say "9 uninstall"
sh "$P/uninstall.sh" > "$T/uninstall.log" 2>&1 || { cat "$T/uninstall.log"; fail "uninstall"; }
[ ! -e "$P" ] && [ ! -e "$B/rlt-sdk" ] && [ ! -e "$B/rlt-rv" ] || fail "uninstall left files behind"
ok "uninstall removed the prefix and its links"

say "SDK ACCEPTANCE: PASS ($PASSED checks)"
