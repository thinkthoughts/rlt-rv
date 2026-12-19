#!/bin/sh
# RLT-SDK-004B: negative controls for scripts/sdk004b-acceptance.sh's own failure, partial-run and roster-mismatch paths.
#
#   sh docs/evidence/rlt-sdk-004b/procedure-controls.sh WORKDIR KERNELS CANDIDATE_PYTHON
#
# KERNELS           verified RLT checkouts rlt/ rv/ audit/ (as the procedure builds them)
# CANDIDATE_PYTHON  an interpreter with the candidate's three packages installed from this commit
# FAKE_SRC_CONTROLS, FAKE_SRC_PROBES (environment)  candidate control and probe results of a full run of this commit; the
#                   substitute interpreter derives its faulty results from them instead of re-running the harnesses
#
# Each control injects one fault into a fresh clone of this commit, a substitute interpreter, a kernel directory or
# a stage record, runs the procedure (or its summarizer), and requires the registered exit status: 1 for a fault,
# 2 for a refusal, 3 for an incomplete or partial run. Writes WORKDIR/controls.tsv; exit 0 only if all pass.
set -eu
[ $# -eq 3 ] || { sed -n '2,13p' "$0" >&2; exit 2; }
: "${FAKE_SRC_CONTROLS:?}" "${FAKE_SRC_PROBES:?}"
export FAKE_SRC_CONTROLS FAKE_SRC_PROBES
W=$1; KERNELS=$(cd "$2" && pwd); REALPY=$3
mkdir -p "$W"; W=$(cd "$W" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=$(cd "$HERE/../../.." && pwd)
PY=${PYTHON:-python3}
OUT=$W/controls.tsv
printf 'id\tdescription\texpected\tobserved\tresult\n' > "$OUT"
FAILED=0

clone() {
  rm -rf "$W/$1"; git clone -q --no-hardlinks "$SRC" "$W/$1" 2>/dev/null
  git -C "$W/$1" -c advice.detachedHead=false checkout -q "$(git -C "$SRC" rev-parse HEAD)"
  git -C "$W/$1" config user.email controls@example.invalid; git -C "$W/$1" config user.name controls
  echo "$W/$1"
}
expect() { # ID EXPECTED DESCRIPTION -- command...
  id=$1 want=$2 desc=$3; shift 4
  set +e; "$@" > "$W/$id.log" 2>&1; got=$?; set -e
  if [ "$got" -eq "$want" ]; then r=PASS; else r=FAIL; FAILED=1; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$desc" "$want" "$got" "$r" >> "$OUT"
  printf '%-6s %-4s expected %s observed %s  %s\n' "$id" "$r" "$want" "$got" "$desc"
}
proc() { # CLONE ONLY [VAR=VALUE ...]
  c=$1 only=$2; shift 2
  rm -rf "$W/out-$id"
  env PYTHON="$PY" RLT_004B_KERNELS="$KERNELS" RLT_004B_ONLY="$only" "$@" sh "$c/scripts/sdk004b-acceptance.sh" "$W/out-$id"
}

# substitute candidate interpreter: forwards to the real one except the behaviour named by FAKE_MODE
cat > "$W/mutate.py" <<'EOF'
import json, sys
mode, src, out = sys.argv[1:4]
d = json.load(open(src))
if mode == "control-fail":
    c = next(x for x in d["controls"] if x["id"] == "B1-03"); c["result"], c["token"] = "FAIL", "ACCEPTED_LAST_WINS"
elif mode == "control-missing":
    d["controls"] = [x for x in d["controls"] if x["id"] != "B5-04"]
elif mode == "probe-class":
    next(x for x in d["probes"] if x["id"] == "P-002")["outcome"] = "DEFECT_REPRODUCED"
open(out, "w").write(json.dumps(d, indent=1))
EOF
FAKE=$W/fake-python
cat > "$FAKE" <<EOF
#!/bin/sh
case "\$*" in
  *"-m unittest"*)
    case "\${FAKE_MODE:-}" in
      suite-exit) echo "Ran 278 tests in 1.0s"; echo "FAILED (failures=1)"; exit 1 ;;
      suite-zero) echo "Ran 0 tests in 0.0s"; echo "OK"; exit 0 ;;
    esac ;;
  *controls.py*|*probes.py*)
    if [ -n "\${FAKE_MODE:-}" ]; then
      out=""; prev=""; for a in "\$@"; do [ "\$prev" = "--out" ] && out=\$a; prev=\$a; done
      case "\$*" in *controls.py*) src=\$FAKE_SRC_CONTROLS ;; *) src=\$FAKE_SRC_PROBES ;; esac
      exec "$REALPY" -I "$W/mutate.py" "\$FAKE_MODE" "\$src" "\$out"
    fi ;;
esac
exec "$REALPY" "\$@"
EOF
chmod +x "$FAKE"
C=$(clone base)
SUM="$PY -I $C/docs/evidence/rlt-sdk-004b/check.py summarize"

# -------------------------------------------------------------- usage, refusal, partial
id=PC-00; expect PC-00 2 "no output directory (usage)" -- env PYTHON="$PY" sh "$C/scripts/sdk004b-acceptance.sh"
id=PC-01; mkdir -p "$W/nonempty"; touch "$W/nonempty/x"
expect PC-01 2 "non-empty output directory refused" -- env PYTHON="$PY" sh "$C/scripts/sdk004b-acceptance.sh" "$W/nonempty"
id=PC-02; expect PC-02 3 "clean partial run is INCOMPLETE, never PASS" -- proc "$C" "B0-IDENTITY B6-07-CHANGED-FILES"

# -------------------------------------------------------------- roster mismatch
id=PC-03; C3=$(clone roster-added)
"$PY" - "$C3/docs/evidence/rlt-sdk-004b/controls-roster.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); d["controls"].append(dict(d["controls"][0], id="B1-99")); json.dump(d, open(sys.argv[1], "w"), indent=1)
EOF
git -C "$C3" commit -qam "control added without an amendment"
expect PC-03 1 "roster gains a control outside any recorded amendment" -- proc "$C3" "B0-IDENTITY"
id=PC-04; C4=$(clone roster-weakened)
"$PY" - "$C4/docs/evidence/rlt-sdk-004b/controls-roster.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); next(c for c in d["controls"] if c["id"] == "B1-03")["expected"]["candidate"] = "ACCEPTED_LAST_WINS"
json.dump(d, open(sys.argv[1], "w"), indent=1)
EOF
git -C "$C4" commit -qam "registered expectation weakened"
expect PC-04 1 "a registered expectation edited after registration" -- proc "$C4" "B0-IDENTITY"
id=PC-05; expect PC-05 1 "control results missing a registered control (harness/roster mismatch)" -- \
  proc "$C" "B1-B5-CANDIDATE-CONTROLS" RLT_004B_CANDIDATE_PYTHON="$FAKE" FAKE_MODE=control-missing
id=PC-06; expect PC-06 1 "a registered control fails" -- proc "$C" "B1-B5-CANDIDATE-CONTROLS" RLT_004B_CANDIDATE_PYTHON="$FAKE" FAKE_MODE=control-fail

# -------------------------------------------------------------- failure propagation
id=PC-07; expect PC-07 1 "a test suite exits nonzero" -- proc "$C" "B7-01-RLTRV-SUITE" RLT_004B_CANDIDATE_PYTHON="$FAKE" FAKE_MODE=suite-exit
id=PC-08; expect PC-08 1 "a test suite runs zero tests and prints OK" -- proc "$C" "B7-01-RLTRV-SUITE" RLT_004B_CANDIDATE_PYTHON="$FAKE" FAKE_MODE=suite-zero
id=PC-09; expect PC-09 1 "an original audit probe changes class beyond the registered changes" -- \
  proc "$C" "B6-01-ORIGINAL-PROBES" RLT_004B_CANDIDATE_PYTHON="$FAKE" FAKE_MODE=probe-class
id=PC-10; C10=$(clone accepted-altered); printf '\n# altered\n' >> "$C10/src/rlt_rv/semantics.py"; git -C "$C10" commit -qam "alter a registered-unchanged file"
expect PC-10 1 "a registered-unchanged file altered" -- proc "$C10" "B6-04-UNCHANGED"
id=PC-11; C11=$(clone unregistered); printf 'x = 1\n' > "$C11/src/rlt_rv/extra.py"; git -C "$C11" add -A; git -C "$C11" commit -qm "unregistered file"
expect PC-11 1 "an unregistered file changed" -- proc "$C11" "B6-07-CHANGED-FILES"
id=PC-12; C12=$(clone dirty); printf '\n' >> "$C12/src/rlt_rv/cli.py"
expect PC-12 1 "uncommitted change in the candidate checkout" -- proc "$C12" "B0-IDENTITY"
id=PC-13; C13=$(clone evidence-altered); printf 'x' >> "$C13/docs/evidence/rlt-sdk-004a/baseline/baseline-sdk.txt"; git -C "$C13" commit -qam "alter 004A evidence"
expect PC-13 1 "004A audit evidence altered" -- proc "$C13" "B0-INVENTORIES"

# -------------------------------------------------------------- kernel identity
id=PC-14; K=$W/k-wrong; rm -rf "$K"; mkdir -p "$K"; ln -s "$KERNELS/rv" "$K/rlt"; ln -s "$KERNELS/rv" "$K/rv"; ln -s "$KERNELS/audit" "$K/audit"
expect PC-14 1 "reused kernel at the wrong commit" -- env PYTHON="$PY" RLT_004B_KERNELS="$K" RLT_004B_ONLY=B0-KERNELS sh "$C/scripts/sdk004b-acceptance.sh" "$W/out-PC-14"
id=PC-15; expect PC-15 1 "independently supplied executable digest differs" -- proc "$C" "B0-KERNELS" RLT_004B_EXPECT_SHA256_RLT=$(printf '0%.0s' $(seq 64))
id=PC-16; expect PC-16 3 "independently supplied executable digests match (partial run)" -- proc "$C" "B0-KERNELS" \
  RLT_004B_EXPECT_SHA256_RLT=$(sha256sum "$KERNELS/rlt/target/release/rlt" | cut -d' ' -f1)

# -------------------------------------------------------------- the summarizer derives status from records
S=$W/stages; mkdir -p "$S/records"
all() { "$PY" -I -c "import sys; sys.path.insert(0, '$C/docs/evidence/rlt-sdk-004b'); import check; print('\n'.join(check.STAGES))"; }
mk() { printf 'stage\tstatus\trecord\tdetail\n' > "$S/$1.tsv"; all | while read -r s; do printf '%s\tPASS\t-\tx\n' "$s"; done >> "$S/$1.tsv"; }
mk ok; expect PC-17 0 "summarizer: every registered stage PASS gives PASS" -- $SUM "$S/ok.tsv" --record "$S/ok.json"
mk unavail; sed -i 's/^B7-04-BROWSER\tPASS/B7-04-BROWSER\tUNAVAILABLE/' "$S/unavail.tsv"
expect PC-18 3 "summarizer: an UNAVAILABLE stage gives INCOMPLETE" -- $SUM "$S/unavail.tsv" --record "$S/unavail.json"
mk missing; sed -i '/^B6-03-REPLAY/d' "$S/missing.tsv"
expect PC-19 3 "summarizer: a missing stage gives INCOMPLETE" -- $SUM "$S/missing.tsv" --record "$S/missing.json"
mk dup; grep '^B0-IDENTITY' "$S/dup.tsv" > "$S/dup.row"; cat "$S/dup.row" >> "$S/dup.tsv"
expect PC-20 1 "summarizer: a stage recorded twice" -- $SUM "$S/dup.tsv" --record "$S/dup.json"
mk extra; printf 'B9-INVENTED\tPASS\t-\tx\n' >> "$S/extra.tsv"
expect PC-21 1 "summarizer: an unregistered stage" -- $SUM "$S/extra.tsv" --record "$S/extra.json"
mk lie; printf '{"failures": ["x"], "status": "FAIL"}\n' > "$S/records/lie.json"; sed -i 's|^B6-03-REPLAY\tPASS\t-|B6-03-REPLAY\tPASS\trecords/lie.json|' "$S/lie.tsv"
expect PC-22 1 "summarizer: a PASS label whose record holds failures" -- $SUM "$S/lie.tsv" --record "$S/lie.json"
mk part; expect PC-23 3 "summarizer: a partial run cannot PASS" -- $SUM "$S/part.tsv" --partial --record "$S/part.json"

echo
if [ "$FAILED" -eq 0 ]; then echo "procedure controls: all $(($(wc -l < "$OUT") - 1)) passed"; exit 0; fi
echo "procedure controls: FAILED (see $OUT)"; exit 1
