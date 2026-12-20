#!/bin/sh
# RLT-SDK-004C: negative controls for scripts/sdk004c-acceptance.sh (the SDK-004B Correction 001 controls ported to
# the C0-C7 stage roster, plus refusal, partial-run, change-boundary and kernel-identity controls).
#
#   sh docs/evidence/rlt-sdk-004c/correction-001/procedure-controls.sh WORKDIR KERNELS CANDIDATE_PYTHON BASELINE_PYTHON
#
# KERNELS            verified RLT checkouts rlt/ rv/ audit/ (as the procedure builds them)
# CANDIDATE_PYTHON   interpreter holding the candidate's three packages installed from this commit
# BASELINE_PYTHON    interpreter holding the baseline's three packages installed from d620b0b
# FAKE_SRC_CONTROLS, FAKE_SRC_PROBES, FAKE_SRC_VERSIONED, FAKE_SRC_MUTANTS, FAKE_SRC_B1B5 (environment)
#                    candidate results of a full run of this commit (004C controls, original probes, versioned
#                    probes, mutants, 004B controls); substitute interpreters replay them with an injected exit status
#                    or record fault instead of re-running the harnesses
#
# Writes WORKDIR/controls.tsv; exit 0 only if every control observes its expected exit status.
set -eu
[ $# -eq 4 ] || { sed -n '2,16p' "$0" >&2; exit 2; }
: "${FAKE_SRC_CONTROLS:?}" "${FAKE_SRC_PROBES:?}" "${FAKE_SRC_VERSIONED:?}" "${FAKE_SRC_MUTANTS:?}" "${FAKE_SRC_B1B5:?}"
export FAKE_SRC_CONTROLS FAKE_SRC_PROBES FAKE_SRC_VERSIONED FAKE_SRC_MUTANTS FAKE_SRC_B1B5
W=$1; KERNELS=$(cd "$2" && pwd); REALPY=$3; REALBPY=$4
mkdir -p "$W"; W=$(cd "$W" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=$(cd "$HERE/../../../.." && pwd)
PY=${PYTHON:-python3}
OUT=$W/controls.tsv
printf 'id\tdescription\texpected\tobserved\tresult\n' > "$OUT"
FAILED=0
[ -z "$(git -C "$SRC" status --porcelain)" ] || { echo "controls: $SRC must be a clean checkout" >&2; exit 2; }

expect() { # ID EXPECTED DESCRIPTION -- command...
  id=$1 want=$2 desc=$3; shift 4
  got=0; "$@" > "$W/$id.log" 2>&1 || got=$?
  if [ "$got" -eq "$want" ]; then r=PASS; else r=FAIL; FAILED=1; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$desc" "$want" "$got" "$r" >> "$OUT"
  printf '%-5s %-4s expected %s observed %s  %s\n' "$id" "$r" "$want" "$got" "$desc"
}
proc() { # ONLY [VAR=VALUE ...]
  only=$1; shift
  rm -rf "$W/out-$id"
  env PYTHON="$PY" RLT_004C_KERNELS="$KERNELS" RLT_004C_ONLY="$only" RLT_004C_CANDIDATE_PYTHON="$W/fake-cand" \
    RLT_004C_BASELINE_PYTHON="$W/fake-base" "$@" sh "$SRC/scripts/sdk004c-acceptance.sh" "$W/out-$id"
}

# ------------------------------------------------------------------ substitute interpreters
cat > "$W/mutate.py" <<'EOF'
import json, sys
mode, src, out = sys.argv[1:4]
d = json.load(open(src))
def resum(d):
    d["summary"] = {k: sum(x["outcome"] == k for x in d["probes"]) for k in d["summary"]}
if mode == "p003-signature":
    p = next(x for x in d["probes"] if x["id"] == "P-003"); p["observed"]["traceback"] = "Traceback ...\nKeyError: 'other'\n"
elif mode == "extra-error":
    p = next(x for x in d["probes"] if x["id"] == "P-002"); p["outcome"] = "PROBE_ERROR"; p["observed"] = {"traceback": "Traceback ...\nRuntimeError\n"}; resum(d)
elif mode == "incomplete":
    del next(x for x in d["probes"] if x["id"] == "P-010")["hypothesis"]
open(out, "w").write(json.dumps(d, indent=1))
EOF
# FAKE_EXIT: exit status to report; FAKE_RECORD: replay a recorded result (mutated by FAKE_MUTATE) instead of running;
# otherwise the real command runs and its status is replaced by FAKE_EXIT. FAKE_ON selects which harness is faked.
for kind in cand base; do
  real=$REALPY; [ "$kind" = base ] && real=$REALBPY
  cat > "$W/fake-$kind" <<EOF
#!/bin/sh
[ "\${FAKE_TARGET:-}" = "$kind" ] || exec "$real" "\$@"
case "\$*" in *"\${FAKE_ON:-@none@}"*) ;; *) exec "$real" "\$@" ;; esac
if [ -n "\${FAKE_RECORD:-}" ]; then
  out=""; prev=""; for a in "\$@"; do [ "\$prev" = "--out" ] && out=\$a; prev=\$a; done
  "$real" -I "$W/mutate.py" "\${FAKE_MUTATE:-none}" "\$FAKE_RECORD" "\$out" || exit 99
else
  "$real" "\$@"
fi
exit "\${FAKE_EXIT:-0}"
EOF
  chmod +x "$W/fake-$kind"
done

# ------------------------------------------------------------------ C: producer exit statuses (partial runs)
id=C-01; expect C-01 1 "candidate control harness exits 1 while its records read all PASS" -- \
  proc C1-C4-CANDIDATE-CONTROLS FAKE_TARGET=cand FAKE_ON=rlt-sdk-004c/correction-001/controls.py FAKE_RECORD="$FAKE_SRC_CONTROLS" FAKE_EXIT=1
id=C-02; expect C-02 1 "baseline probe harness exits 2 (its exit 1 is the registered P-003 exception on this baseline)" -- proc C0-BASELINE-PROBES FAKE_TARGET=base FAKE_ON=probes.py FAKE_EXIT=2
id=C-03; expect C-03 3 "candidate probes exit 1 with only P-003 erroring, registered signature (partial run)" -- \
  proc C2-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_EXIT=1
id=C-04; expect C-04 1 "candidate probes exit 1, P-003 error with another signature" -- \
  proc C2-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_MUTATE=p003-signature FAKE_EXIT=1
id=C-05; expect C-05 1 "candidate probes exit 1, a further probe also errors" -- \
  proc C2-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_MUTATE=extra-error FAKE_EXIT=1
id=C-06; expect C-06 1 "candidate probe records hold the P-003 error, harness exits 0" -- \
  proc C2-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_EXIT=0
id=C-07; expect C-07 1 "candidate probe harness exits 2" -- \
  proc C2-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_EXIT=2
id=C-08; expect C-08 1 "candidate probes exit 1, records incomplete (a probe lacks a field)" -- \
  proc C2-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_MUTATE=incomplete FAKE_EXIT=1
id=C-09; expect C-09 1 "versioned probe harness exits 1 with records as registered" -- \
  proc C3-VERSIONED-PROBES FAKE_TARGET=cand FAKE_ON=probes-004c.py FAKE_RECORD="$FAKE_SRC_VERSIONED" FAKE_EXIT=1
id=C-10; expect C-10 1 "workspace verification exits 1 while its record reads identical" -- \
  proc C4-LEGACY-WORKSPACES FAKE_TARGET=cand FAKE_ON=verify-workspaces FAKE_EXIT=1
id=C-11; expect C-11 1 "backend discovery exits 1" -- proc C6-BACKENDS-ABSENT FAKE_TARGET=cand FAKE_ON=backend_discovery.py FAKE_EXIT=1
id=C-12; expect C-12 1 "mutation runner exits 1 while its record reads every mutant detected" -- \
  proc C5-MUTANTS FAKE_TARGET=cand FAKE_ON=mutants.py FAKE_RECORD="$FAKE_SRC_MUTANTS" FAKE_EXIT=1
id=C-13; expect C-13 1 "the 004B B1-B5 harness exits 1 while its records read PASS" -- \
  proc C4-B1-B5 FAKE_TARGET=cand FAKE_ON=rlt-sdk-004b/controls.py FAKE_RECORD="$FAKE_SRC_B1B5" FAKE_EXIT=1
id=C-14; expect C-14 3 "candidate controls replayed with their recorded results and exit 0 (partial run)" -- \
  proc C1-C4-CANDIDATE-CONTROLS FAKE_TARGET=cand FAKE_ON=rlt-sdk-004c/correction-001/controls.py FAKE_RECORD="$FAKE_SRC_CONTROLS" FAKE_EXIT=0

# ------------------------------------------------------------------ R: refusal, partial run, change boundary, kernel identity
clone() {
  rm -rf "$W/$1"; git clone -q --no-hardlinks "$SRC" "$W/$1" 2>/dev/null
  git -C "$W/$1" -c advice.detachedHead=false checkout -q "$(git -C "$SRC" rev-parse HEAD)"
  git -C "$W/$1" config user.email controls@example.invalid; git -C "$W/$1" config user.name controls
  echo "$W/$1"
}
procin() { # CLONE ONLY [VAR=VALUE ...]
  c=$1 only=$2; shift 2
  rm -rf "$W/out-$id"
  env PYTHON="$PY" RLT_004C_KERNELS="$KERNELS" RLT_004C_ONLY="$only" "$@" sh "$c/scripts/sdk004c-acceptance.sh" "$W/out-$id"
}
id=R-01; expect R-01 2 "no output directory (usage)" -- env PYTHON="$PY" sh "$SRC/scripts/sdk004c-acceptance.sh"
id=R-02; mkdir -p "$W/nonempty"; touch "$W/nonempty/x"
expect R-02 2 "non-empty output directory refused" -- env PYTHON="$PY" sh "$SRC/scripts/sdk004c-acceptance.sh" "$W/nonempty"
id=R-03; expect R-03 3 "clean partial run is INCOMPLETE, never PASS" -- procin "$SRC" "C0-IDENTITY C6-CHANGED-FILES"
id=R-04; CR4=$(clone dirty); [ -n "$CR4" ] && printf '\n' >> "$CR4/sdk/src/rlt_sdk/workspace/semantic.py"
expect R-04 1 "uncommitted change in the candidate checkout" -- procin "$CR4" "C0-IDENTITY"
id=R-05; CR5=$(clone roster); [ -n "$CR5" ] && "$PY" -I -c '
import json, sys
p = sys.argv[1]; d = json.load(open(p))
next(f for f in d["fixtures"] if f["id"] == "F05")["expected"]["verdict"] = "DIFFERENT"
open(p, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")' "$CR5/docs/evidence/rlt-sdk-004c/correction-001/controls-roster.json" && git -C "$CR5" commit -qam "registered expectation edited"
expect R-05 1 "a registered fixture expectation edited after registration" -- procin "$CR5" "C0-IDENTITY"
id=R-06; CR6=$(clone policy); [ -n "$CR6" ] && printf ' ' >> "$CR6/docs/evidence/rlt-sdk-004c/registered/policies/rlt-sdk.stable.op-005@1.0.0.json" && git -C "$CR6" commit -qam "registered policy edited"
expect R-06 1 "a registered policy file edited after registration" -- procin "$CR6" "C0-IDENTITY"
id=R-07; CR7=$(clone unchanged); [ -n "$CR7" ] && printf '\n# altered\n' >> "$CR7/sdk/src/rlt_sdk/workspace/ops.py" && git -C "$CR7" commit -qam "alter a registered-unchanged file"
expect R-07 1 "a registered-unchanged file altered (ops.py)" -- procin "$CR7" "C4-UNCHANGED"
id=R-08; CR8=$(clone outside); [ -n "$CR8" ] && printf 'x = 1\n' > "$CR8/sdk/src/rlt_sdk/extra.py" && git -C "$CR8" add -A && git -C "$CR8" commit -qm "file outside the boundary"
expect R-08 1 "a changed file outside the registered change boundary" -- procin "$CR8" "C6-CHANGED-FILES"
id=R-09; CR9=$(clone rltrv); [ -n "$CR9" ] && printf '\n# altered\n' >> "$CR9/src/rlt_rv/strictjson.py" && git -C "$CR9" commit -qam "alter a B1 file"
expect R-09 1 "an SDK-004B correction file altered (src/rlt_rv)" -- procin "$CR9" "C4-UNCHANGED"
id=R-10; KW=$W/k-wrong; rm -rf "$KW"; mkdir -p "$KW"; ln -s "$KERNELS/rv" "$KW/rlt"; ln -s "$KERNELS/rv" "$KW/rv"; ln -s "$KERNELS/audit" "$KW/audit"
expect R-10 1 "reused kernel at the wrong commit" -- env PYTHON="$PY" RLT_004C_KERNELS="$KW" RLT_004C_ONLY=C0-KERNELS sh "$SRC/scripts/sdk004c-acceptance.sh" "$W/out-R-10"
id=R-11; expect R-11 1 "independently supplied executable digest differs" -- procin "$SRC" "C0-KERNELS" RLT_004C_EXPECT_SHA256_RLT=$(printf '0%.0s' $(seq 64))

# ------------------------------------------------------------------ S: summarizer (synthetic stage tables)
CHK="$PY -I $SRC/docs/evidence/rlt-sdk-004c/correction-001/check.py"
S=$W/sum
mkrun() { # DIR: a stage table where every registered stage has an established PASS record
  rm -rf "$1"; mkdir -p "$1/records"
  "$PY" -I - "$SRC/docs/evidence/rlt-sdk-004c/correction-001" "$1" <<'EOF'
import json, sys
sys.path.insert(0, sys.argv[1]); import check
out = sys.argv[2]
rows = [check.HEADER]
for sid, (chk, passing) in check.STAGE_CHECKS.items():
    json.dump({"stage": sid, "check": chk, "status": passing[0], "failures": []}, open(f"{out}/records/{sid}.json", "w"))
    rows.append(f"{sid}\tPASS\trecords/{sid}.json\tsynthetic")
open(f"{out}/stages.tsv", "w").write("\n".join(rows) + "\n")
open(f"{out}/identities.json", "w").write("{}\n")
EOF
}
sumx() { $CHK summarize "$1/stages.tsv" --record "$1/summary.json"; }
edit() { "$PY" -I -c "import sys,re; p=sys.argv[1]; s=open(p).read(); n=re.sub(sys.argv[2], sys.argv[3], s, count=1, flags=re.M); assert n != s, 'no edit'; open(p,'w').write(n)" "$@"; }
mkrun "$S/01"; edit "$S/01/stages.tsv" '^C4-REPLAY\tPASS' 'C4-REPLAY\tPASSED'
expect S-01 1 "summarizer: unknown status" -- sumx "$S/01"
mkrun "$S/02"; edit "$S/02/stages.tsv" '^(C4-REPLAY\tPASS\t[^\t]*)\t.*$' '\1'
expect S-02 1 "summarizer: three-field row" -- sumx "$S/02"
mkrun "$S/03"; edit "$S/03/stages.tsv" '^stage\tstatus\trecord\tdetail$' 'stage\tresult\trecord\tdetail'
expect S-03 1 "summarizer: altered header" -- sumx "$S/03"
mkrun "$S/04"; edit "$S/04/stages.tsv" '^C0-KERNELS\tPASS\t[^\t]*' 'C0-KERNELS\tPASS\t-'
expect S-04 1 "summarizer: PASS with no record (-)" -- sumx "$S/04"
mkrun "$S/05"; rm "$S/05/records/C6-CLI.json"
expect S-05 1 "summarizer: PASS whose record is absent" -- sumx "$S/05"
mkrun "$S/06"; edit "$S/06/records/C4-REPLAY.json" '"check": "replay"' '"check": "suite"'
expect S-06 1 "summarizer: record of another check" -- sumx "$S/06"
mkrun "$S/07"; edit "$S/07/records/C4-UNCHANGED.json" '"status": "UNCHANGED"' '"status": "CHANGED"'
expect S-07 1 "summarizer: record status not passing" -- sumx "$S/07"
mkrun "$S/08"; edit "$S/08/stages.tsv" '^C6-SDK-SUITE\tPASS\trecords/C6-SDK-SUITE.json' 'C6-SDK-SUITE\tPASS\trecords/C6-RLTRV-SUITE.json'
expect S-08 1 "summarizer: record of another stage" -- sumx "$S/08"
mkrun "$S/09"; cp "$S/09/records/C4-REPLAY.json" "$S/outside.json"; edit "$S/09/stages.tsv" '^C4-REPLAY\tPASS\trecords/C4-REPLAY.json' 'C4-REPLAY\tPASS\t../outside.json'
expect S-09 1 "summarizer: record path outside the run" -- sumx "$S/09"
mkrun "$S/10"; edit "$S/10/stages.tsv" '^C4-REPLAY\tPASS' 'C4-REPLAY\tUNAVAILABLE'
expect S-10 1 "summarizer: UNAVAILABLE for a non-optional stage" -- sumx "$S/10"
mkrun "$S/11"; edit "$S/11/stages.tsv" '^C6-BROWSER\tPASS' 'C6-BROWSER\tUNAVAILABLE'
expect S-11 3 "summarizer: UNAVAILABLE for C6-BROWSER (registered optional) gives INCOMPLETE" -- sumx "$S/11"
mkrun "$S/12"; expect S-12 0 "summarizer: every stage with an established PASS" -- sumx "$S/12"
mkrun "$S/13"; edit "$S/13/stages.tsv" '^C7-IDENTITIES\t.*\n' ''
expect S-13 3 "summarizer: C7-IDENTITIES absent gives INCOMPLETE" -- sumx "$S/13"

# ------------------------------------------------------------------ I: identity evidence
id=I-01; expect I-01 1 "identity stage run without kernel records (partial run)" -- proc C7-IDENTITIES
I=$W/ids; rm -rf "$I"; mkdir -p "$I/records"; printf 'stage\tstatus\trecord\tdetail\n' > "$I/stages.tsv"
printf '{"check": "identity", "stage": "C0-IDENTITY", "status": "PASS", "failures": [], "head": "%s", "tree": "%s"}\n' \
  "$(printf '0%.0s' $(seq 40))" "$(git -C "$SRC" rev-parse 'HEAD^{tree}')" > "$I/records/C0-IDENTITY.json"
for n in rlt rv audit; do cp "$W/out-C-03/records/kernel-$n.json" "$I/records/" 2>/dev/null || :; done
expect I-02 1 "identities: candidate head differs from the identity stage's record" -- \
  $CHK identities "$I" "$SRC" --python "$PY" --stage C7-IDENTITIES --record "$I/identities-check.json"

# ------------------------------------------------------------------ E: seal and finalize
E=$W/seal
mkseal() { mkrun "$1"; mkdir -p "$1/logs"; echo log > "$1/logs/x.txt"; sumx "$1" > /dev/null; $CHK seal "$1" --record "$1/seal.json" > /dev/null; }
fin() { $CHK finalize "$1" --record "$1/final.json"; }
mkseal "$E/01"; printf 'x' >> "$E/01/records/C4-REPLAY.json"
expect E-01 1 "finalize: a sealed file altered" -- fin "$E/01"
mkseal "$E/02"; echo extra > "$E/02/logs/unlisted.txt"
expect E-02 1 "finalize: an unlisted file added" -- fin "$E/02"
mkseal "$E/03"; rm "$E/03/SHA256SUMS"
expect E-03 1 "finalize: manifest absent" -- fin "$E/03"
mkseal "$E/04"; edit "$E/04/SHA256SUMS" '^[0-9a-f]{64}  records/C4-REPLAY.json\n' ''
expect E-04 1 "finalize: a stage record omitted from the manifest" -- fin "$E/04"
mkseal "$E/05"; expect E-05 0 "finalize: valid seal of a passing run" -- fin "$E/05"
mkseal "$E/06"; edit "$E/06/summary.json" '"overall": "PASS"' '"overall": "INCOMPLETE"'; $CHK seal "$E/06" --record "$E/06/seal.json" > /dev/null
expect E-06 1 "finalize: summary edited (and resealed) to contradict the stage table" -- fin "$E/06"

echo
if [ "$FAILED" -eq 0 ]; then echo "correction-001 controls: all $(($(wc -l < "$OUT") - 1)) passed"; exit 0; fi
echo "correction-001 controls: FAILED (see $OUT)"; exit 1
