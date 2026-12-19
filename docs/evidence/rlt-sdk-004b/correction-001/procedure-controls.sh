#!/bin/sh
# RLT-SDK-004B correction 001: targeted negative controls for producer exit statuses, the stage summarizer, identity
# evidence and the seal (registered in docs/RLT-SDK-004B-CORRECTION-001.md before implementation).
#
#   sh docs/evidence/rlt-sdk-004b/correction-001/procedure-controls.sh WORKDIR KERNELS CANDIDATE_PYTHON BASELINE_PYTHON
#
# KERNELS            verified RLT checkouts rlt/ rv/ audit/ (as the procedure builds them)
# CANDIDATE_PYTHON   interpreter holding the candidate's three packages installed from this commit
# BASELINE_PYTHON    interpreter holding the baseline's three packages installed from c3034f0
# FAKE_SRC_CONTROLS, FAKE_SRC_PROBES, FAKE_SRC_VERSIONED (environment)  candidate control, original-probe and
#                    versioned-probe results of a full run of this commit; substitute interpreters replay them with an
#                    injected exit status or record fault instead of re-running the harnesses
#
# Writes WORKDIR/controls.tsv; exit 0 only if every control observes its registered exit status.
set -eu
[ $# -eq 4 ] || { sed -n '2,15p' "$0" >&2; exit 2; }
: "${FAKE_SRC_CONTROLS:?}" "${FAKE_SRC_PROBES:?}" "${FAKE_SRC_VERSIONED:?}"
export FAKE_SRC_CONTROLS FAKE_SRC_PROBES FAKE_SRC_VERSIONED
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
  env PYTHON="$PY" RLT_004B_KERNELS="$KERNELS" RLT_004B_ONLY="$only" RLT_004B_CANDIDATE_PYTHON="$W/fake-cand" \
    RLT_004B_BASELINE_PYTHON="$W/fake-base" "$@" sh "$SRC/scripts/sdk004b-acceptance.sh" "$W/out-$id"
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
  proc B1-B5-CANDIDATE-CONTROLS FAKE_TARGET=cand FAKE_ON=controls.py FAKE_RECORD="$FAKE_SRC_CONTROLS" FAKE_EXIT=1
id=C-02; expect C-02 1 "baseline probe harness exits 1" -- proc B0-BASELINE-PROBES FAKE_TARGET=base FAKE_ON=probes.py FAKE_EXIT=1
id=C-03; expect C-03 3 "candidate probes exit 1 with only P-003 erroring, registered signature (partial run)" -- \
  proc B6-01-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_EXIT=1
id=C-04; expect C-04 1 "candidate probes exit 1, P-003 error with another signature" -- \
  proc B6-01-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_MUTATE=p003-signature FAKE_EXIT=1
id=C-05; expect C-05 1 "candidate probes exit 1, a further probe also errors" -- \
  proc B6-01-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_MUTATE=extra-error FAKE_EXIT=1
id=C-06; expect C-06 1 "candidate probe records hold the P-003 error, harness exits 0" -- \
  proc B6-01-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_EXIT=0
id=C-07; expect C-07 1 "candidate probe harness exits 2" -- \
  proc B6-01-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_EXIT=2
id=C-08; expect C-08 1 "candidate probes exit 1, records incomplete (a probe lacks a field)" -- \
  proc B6-01-ORIGINAL-PROBES FAKE_TARGET=cand FAKE_ON=probes/probes.py FAKE_RECORD="$FAKE_SRC_PROBES" FAKE_MUTATE=incomplete FAKE_EXIT=1
id=C-09; expect C-09 1 "versioned probe harness exits 1 with records as registered" -- \
  proc B6-02-VERSIONED-PROBES FAKE_TARGET=cand FAKE_ON=probes-004b.py FAKE_RECORD="$FAKE_SRC_VERSIONED" FAKE_EXIT=1
id=C-10; expect C-10 1 "workspace verification exits 1 while its record reads identical" -- \
  proc B6-05-FORMAT1-WORKSPACES FAKE_TARGET=cand FAKE_ON=verify-workspaces FAKE_EXIT=1
id=C-11; expect C-11 1 "backend discovery exits 1" -- proc B7-07-BACKENDS-ABSENT FAKE_TARGET=cand FAKE_ON=backend_discovery.py FAKE_EXIT=1

# ------------------------------------------------------------------ S: summarizer (synthetic stage tables)
CHK="$PY -I $SRC/docs/evidence/rlt-sdk-004b/correction-001/check.py"
S=$W/sum
mkrun() { # DIR: a stage table where every registered stage has an established PASS record
  rm -rf "$1"; mkdir -p "$1/records"
  "$PY" -I - "$SRC/docs/evidence/rlt-sdk-004b/correction-001" "$1" <<'EOF'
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
mkrun "$S/01"; edit "$S/01/stages.tsv" '^B6-03-REPLAY\tPASS' 'B6-03-REPLAY\tPASSED'
expect S-01 1 "summarizer: unknown status" -- sumx "$S/01"
mkrun "$S/02"; edit "$S/02/stages.tsv" '^(B6-03-REPLAY\tPASS\t[^\t]*)\t.*$' '\1'
expect S-02 1 "summarizer: three-field row" -- sumx "$S/02"
mkrun "$S/03"; edit "$S/03/stages.tsv" '^stage\tstatus\trecord\tdetail$' 'stage\tresult\trecord\tdetail'
expect S-03 1 "summarizer: altered header" -- sumx "$S/03"
mkrun "$S/04"; edit "$S/04/stages.tsv" '^B0-KERNELS\tPASS\t[^\t]*' 'B0-KERNELS\tPASS\t-'
expect S-04 1 "summarizer: PASS with no record (-)" -- sumx "$S/04"
mkrun "$S/05"; rm "$S/05/records/B7-06-CLI.json"
expect S-05 1 "summarizer: PASS whose record is absent" -- sumx "$S/05"
mkrun "$S/06"; edit "$S/06/records/B6-03-REPLAY.json" '"check": "replay"' '"check": "suite"'
expect S-06 1 "summarizer: record of another check" -- sumx "$S/06"
mkrun "$S/07"; edit "$S/07/records/B6-04-UNCHANGED.json" '"status": "UNCHANGED"' '"status": "CHANGED"'
expect S-07 1 "summarizer: record status not passing" -- sumx "$S/07"
mkrun "$S/08"; edit "$S/08/stages.tsv" '^B7-02-SDK-SUITE\tPASS\trecords/B7-02-SDK-SUITE.json' 'B7-02-SDK-SUITE\tPASS\trecords/B7-01-RLTRV-SUITE.json'
expect S-08 1 "summarizer: record of another stage" -- sumx "$S/08"
mkrun "$S/09"; cp "$S/09/records/B6-03-REPLAY.json" "$S/outside.json"; edit "$S/09/stages.tsv" '^B6-03-REPLAY\tPASS\trecords/B6-03-REPLAY.json' 'B6-03-REPLAY\tPASS\t../outside.json'
expect S-09 1 "summarizer: record path outside the run" -- sumx "$S/09"
mkrun "$S/10"; edit "$S/10/stages.tsv" '^B6-03-REPLAY\tPASS' 'B6-03-REPLAY\tUNAVAILABLE'
expect S-10 1 "summarizer: UNAVAILABLE for a non-optional stage" -- sumx "$S/10"
mkrun "$S/11"; edit "$S/11/stages.tsv" '^B7-04-BROWSER\tPASS' 'B7-04-BROWSER\tUNAVAILABLE'
expect S-11 3 "summarizer: UNAVAILABLE for B7-04 (registered optional) gives INCOMPLETE" -- sumx "$S/11"
mkrun "$S/12"; expect S-12 0 "summarizer: every stage with an established PASS" -- sumx "$S/12"
mkrun "$S/13"; edit "$S/13/stages.tsv" '^B8-IDENTITIES\t.*\n' ''
expect S-13 3 "summarizer: B8-IDENTITIES absent gives INCOMPLETE" -- sumx "$S/13"

# ------------------------------------------------------------------ I: identity evidence
id=I-01; expect I-01 1 "identity stage run without kernel records (partial run)" -- proc B8-IDENTITIES
I=$W/ids; rm -rf "$I"; mkdir -p "$I/records"; printf 'stage\tstatus\trecord\tdetail\n' > "$I/stages.tsv"
printf '{"check": "identity", "stage": "B0-IDENTITY", "status": "PASS", "failures": [], "head": "%s", "tree": "%s"}\n' \
  "$(printf '0%.0s' $(seq 40))" "$(git -C "$SRC" rev-parse 'HEAD^{tree}')" > "$I/records/B0-IDENTITY.json"
for n in rlt rv audit; do cp "$W/out-C-03/records/kernel-$n.json" "$I/records/" 2>/dev/null || :; done
expect I-02 1 "identities: candidate head differs from the identity stage's record" -- \
  $CHK identities "$I" "$SRC" --python "$PY" --stage B8-IDENTITIES --record "$I/identities-check.json"

# ------------------------------------------------------------------ E: seal and finalize
E=$W/seal
mkseal() { mkrun "$1"; mkdir -p "$1/logs"; echo log > "$1/logs/x.txt"; sumx "$1" > /dev/null; $CHK seal "$1" --record "$1/seal.json" > /dev/null; }
fin() { $CHK finalize "$1" --record "$1/final.json"; }
mkseal "$E/01"; printf 'x' >> "$E/01/records/B6-03-REPLAY.json"
expect E-01 1 "finalize: a sealed file altered" -- fin "$E/01"
mkseal "$E/02"; echo extra > "$E/02/logs/unlisted.txt"
expect E-02 1 "finalize: an unlisted file added" -- fin "$E/02"
mkseal "$E/03"; rm "$E/03/SHA256SUMS"
expect E-03 1 "finalize: manifest absent" -- fin "$E/03"
mkseal "$E/04"; edit "$E/04/SHA256SUMS" '^[0-9a-f]{64}  records/B6-03-REPLAY.json\n' ''
expect E-04 1 "finalize: a stage record omitted from the manifest" -- fin "$E/04"
mkseal "$E/05"; expect E-05 0 "finalize: valid seal of a passing run" -- fin "$E/05"
mkseal "$E/06"; edit "$E/06/summary.json" '"overall": "PASS"' '"overall": "INCOMPLETE"'; $CHK seal "$E/06" --record "$E/06/seal.json" > /dev/null
expect E-06 1 "finalize: summary edited (and resealed) to contradict the stage table" -- fin "$E/06"

echo
if [ "$FAILED" -eq 0 ]; then echo "correction-001 controls: all $(($(wc -l < "$OUT") - 1)) passed"; exit 0; fi
echo "correction-001 controls: FAILED (see $OUT)"; exit 1
