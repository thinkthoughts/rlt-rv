#!/bin/sh
# RLT-SDK-002 — the one consolidated independent acceptance procedure (gates W01-W08).
#
#   git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv && git checkout --detach <candidate commit>
#   [RLT_SDK_OXILEAN_VERIFY=/path/to/oxilean-verify] sh scripts/sdk002-acceptance.sh OUT_DIR [--build-nanoda] [--candidate COMMIT]
#
# Run as an ordinary user. It writes to OUT_DIR (new or empty) and temporary directories; ~/.local is never touched
# and the permanent installation is not read. No AI model. Needs what scripts/sdk003-acceptance.sh needs: git,
# python3 >= 3.10 with venv, Rust (rustup), user namespaces, and network access while it builds. The workspace checks
# themselves run without network, from a fresh installation in OUT_DIR. PYTHON names the interpreter.
#
# Optional backends as for SDK-003: RLT_SDK_OXILEAN_VERIFY names an installed oxilean-verify (provenance beside it or in
# RLT_SDK_OXILEAN_PROVENANCE); --build-nanoda builds both Nanoda variants, or RLT_SDK_NANODA_PINNED and
# RLT_SDK_NANODA_PATCHED name existing builds. A stage without its backend is NOT_RUN.
#
#   W08 first: scripts/sdk003-acceptance.sh, unchanged, into OUT_DIR/sdk003 (gates G1-G7: ancestry, three kernel pins,
#       correspondence, outcomes, RV004 digest, Nanoda fixture, regressions, install and uninstall); then that the
#       accepted RLT-RV sources are byte-identical
#   W01 registration and schema controls      W05 integrity, staleness, frozen-record and failure controls
#   W02 arithmetic workspace and its replay    W06 package, hostile archives, replay by a separate installation
#   W03 Lean controls, backend absent/present  W07 the whole cycle with no network; no execution without consent
#   W04 RV004 digest through a workspace, refused unless the subject is named; measured blast radius
#
# Result and exit: PASS 0; FAIL 1; INCOMPLETE 3 (nothing failed, some stage NOT_RUN). Record: steps.tsv, skips.tsv,
# identities.txt, summary.json, SHA256SUMS, and each workspace, package and replay under workspaces/.
set -u
ACCEPTED=f4669d152f37c38148eb3c63d69d9adda66cc3c5
BASELINE=b7e811054c36274f631e32c4daa3eb5848a20cf5
START=d8463e8aad0436754ee8bfbdbaf029303657c1f4
RV004=7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63
usage() { sed -n '2,32p' "$0" >&2; exit 64; }
[ $# -ge 1 ] || usage
case $1 in -*) usage ;; esac
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$1; shift
PASS3=""; CANDIDATE=""; NANO=0
while [ $# -gt 0 ]; do
  case $1 in
    --build-nanoda) NANO=1; PASS3="$PASS3 --build-nanoda"; shift ;;
    --candidate) CANDIDATE=${2:-}; [ -n "$CANDIDATE" ] || usage; PASS3="$PASS3 --candidate $CANDIDATE"; shift 2 ;;
    *) usage ;;
  esac
done
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd) || exit 64
[ -z "$(ls -A "$OUT")" ] || { echo "sdk002: $OUT is not empty" >&2; exit 64; }
cd "$ROOT"
PY=${PYTHON:-python3}
OXI=${RLT_SDK_OXILEAN_VERIFY:-}; OXIP=${RLT_SDK_OXILEAN_PROVENANCE:-}
NPIN=${RLT_SDK_NANODA_PINNED:-}
[ -n "$OXI" ] && [ -z "$OXIP" ] && OXIP=$(dirname "$OXI")/build-provenance.json
L="$OUT/logs"; mkdir -p "$L" "$OUT/workspaces"
printf 'gate\tstage\tstatus\tdetail\n' > "$OUT/steps.tsv"
printf 'stage\ttest\treason\n' > "$OUT/skips.tsv"
step() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" >> "$OUT/steps.tsv"; echo "$1 $2: $3 — $4"; }
check() { # GATE STAGE DETAIL COMMAND...   (the command is a function run in its own shell, so `set -e` holds inside it)
  g=$1; n=$2; d=$3; shift 3
  ( set -e; "$@" ) > "$L/$n.log" 2>&1; c=$?
  if [ $c -eq 0 ]; then step "$g" "$n" PASS "$d"; else step "$g" "$n" FAIL "exit $c; see logs/$n.log"; fi
}

HEAD=$(git rev-parse HEAD)
{ echo "rlt-rv $HEAD"; echo "tree $(git rev-parse 'HEAD^{tree}')"; echo "user $(id -un) uid $(id -u)"; uname -srm
  sed -n 's/^PRETTY_NAME=//p' /etc/os-release; "$PY" --version; git --version; rustc --version; cargo --version; } > "$OUT/identities.txt" 2>&1
cat "$OUT/identities.txt"

# ---- W08: the accepted SDK-003 procedure, as it was accepted ------------------------------------------
a=1; for c in $ACCEPTED $BASELINE $START; do git merge-base --is-ancestor $c HEAD 2>/dev/null || a=0; done
[ $a = 1 ] && step W08 ancestry PASS "descends from accepted f4669d1, amendment b7e8110 and d8463e8" || step W08 ancestry FAIL "an accepted commit is not an ancestor (or the clone is shallow)"
same() { # RLT-RV's code and specifications, the SDK interfaces the workspace calls, the SDK-003 procedure and records
  git diff --exit-code --stat $ACCEPTED HEAD -- src tests examples formal backends pyproject.toml scripts/sdk003-acceptance.sh scripts/replay.sh \
    sdk/scripts/acceptance.sh sdk/scripts/install.sh sdk/scripts/uninstall.sh sdk/scripts/build-dist.sh spec/verification-outcomes.json spec/history \
    spec/correspondence-result-1.schema.json sdk/src/rlt_sdk/client.py sdk/src/rlt_sdk/discovery.py sdk/src/rlt_sdk/_process.py sdk/src/rlt_sdk/results.py \
    sdk/src/rlt_sdk/correspondence.py sdk/src/rlt_sdk/lean_backends.py sdk/src/rlt_sdk/lean_cli.py sdk/src/rlt_sdk/doctor.py sdk/src/rlt_sdk/demos \
    sdk/tests/test_sdk.py sdk/tests/test_correspondence.py sdk/tests/test_lean_backends.py
  git diff --exit-code --stat $START HEAD -- docs/RLT-SDK-002-REGISTRATION.md docs/RLT-SDK-002-IMPLEMENTATION-BASELINE.md docs/RLT-SDK-003-REGISTRATION.md \
    docs/RLT-SDK-003-INDEPENDENT-ACCEPTANCE.md docs/RLT-SDK-003-PERMANENT-INSTALL.md docs/RLT-SDK-003-EVIDENCE.md docs/evidence/rlt-sdk-003
}
check W08 accepted-code-unchanged "RLT-RV, the SDK interfaces in use, their tests, procedures and records: byte-identical to the accepted commits" same
# shellcheck disable=SC2086
sh scripts/sdk003-acceptance.sh "$OUT/sdk003" $PASS3 > "$L/sdk003.log" 2>&1; c=$?
line=$(tail -n 1 "$L/sdk003.log")
case $c in
  0) step W08 sdk003-acceptance PASS "$line" ;;
  3) step W08 sdk003-acceptance NOT_RUN "$line; NOT_RUN stages are in sdk003/steps.tsv" ;;
  *) step W08 sdk003-acceptance FAIL "exit $c: $line; see sdk003/steps.tsv" ;;
esac
if [ -f "$OUT/sdk003/skips.tsv" ]; then sed -n '2,$s/^/sdk003:/p' "$OUT/sdk003/skips.tsv" >> "$OUT/skips.tsv"; fi
[ $NANO = 1 ] && NPIN="$OUT/sdk003/nanoda-pinned/rlt-oxi-nanoda-perdecl"

# ---- two separate installations: one for the developer's workspaces, one for the reviewer's replays ----
unset RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PINNED RLT_SDK_NANODA_PATCHED RLT_SDK_NANODA_PERDECL \
      RLT_SDK_HOME RLT_SDK_RLT_ROOT RLT_SDK_RLT_BIN PYTHONPATH 2>/dev/null || true
install() {
  for who in developer reviewer; do
    sh sdk/scripts/install.sh --prefix "$OUT/$who" --bin-dir "$OUT/$who-bin" --python "$PY" --wheels "$OUT/sdk003/wheels" --rlt-source "$OUT/sdk003/rlt.git" --skip-lib
    grep -q "\"source_commit\": \"$HEAD\"" "$OUT/$who/install.json"
  done
}
check W07 installations "two separate installations from the wheels of this commit" install
NET=""; if unshare -rn true 2>/dev/null; then NET="unshare -rn"; step W07 network-removed PASS "every workspace command below runs in a namespace with no network"
else step W07 network-removed NOT_RUN "unshare -rn is unavailable on this host"; fi
DEV="$OUT/developer-bin/rlt-sdk"; REV="$OUT/reviewer-bin/rlt-sdk"; WS="$OUT/workspaces"; DPY="$OUT/developer/venv/bin/python"
dev() { RLT_SDK_HOME="$OUT/developer" $NET "$DEV" "$@"; }
rev() { RLT_SDK_HOME="$OUT/reviewer" $NET "$REV" "$@"; }

# ---- the registered test suite, by gate, against the developer installation -----------------------------
suite() { # GATE STAGE CLASS...
  g=$1; n=$2; shift 2; names=""; for k in "$@"; do names="$names test_workspace.$k"; done
  # shellcheck disable=SC2086
  (cd "$ROOT/sdk/tests" && RLT_SDK_HOME="$OUT/developer" PYTHONDONTWRITEBYTECODE=1 $NET "$DPY" -m unittest $names -v) > "$L/$n.log" 2>&1; c=$?
  ran=$(sed -n 's/^Ran \([0-9]*\) tests\{0,1\} .*/\1/p' "$L/$n.log" | tail -n 1)
  grep -E " \.\.\. skipped " "$L/$n.log" | sed "s/^\(.*\) \.\.\. skipped \(.*\)$/$n\t\1\t\2/" >> "$OUT/skips.tsv"
  sk=$(grep -cE " \.\.\. skipped " "$L/$n.log" || true)
  opt=$(grep -E " \.\.\. skipped " "$L/$n.log" | grep -cE "\((OxiLean|Nanoda) is optional\)" || true)
  if [ $c -eq 0 ] && [ "${ran:-0}" -gt 0 ] && [ "$sk" -eq "$opt" ]; then step "$g" "$n" PASS "$ran ran, $((ran - sk)) passed, 0 failed, $sk skipped"
  else step "$g" "$n" FAIL "exit $c, ${ran:-0} ran, $sk skipped ($opt for an absent optional backend); see logs/$n.log"; fi
}
suite W01 registration-controls Registration
suite W02 arithmetic-controls Arithmetic
suite W03 lean-controls-backend-absent Lean
suite W04 comparison-controls Comparison
suite W05 integrity-controls Integrity Frozen ProcessFailures
suite W06 package-controls Packages Amendments
suite W07 lifecycle-and-consent Lifecycle Interfaces

# ---- the four example workspaces, by command line, then replayed by the other installation ----------------
field() { "$DPY" -c 'import json,sys
d=json.load(open(sys.argv[1]))
for k in sys.argv[2].split("/"): d=d[int(k)] if isinstance(d,list) else d[k]
print(d if isinstance(d,str) else json.dumps(d))' "$1" "$2"; }
refuses() { # EXPECTED_EXIT TEXT COMMAND...
  want=$1; text=$2; shift 2; got=0
  "$@" > "$OUT/refusal.txt" 2>&1 || got=$?
  cat "$OUT/refusal.txt"; [ "$got" -eq "$want" ] && grep -q "$text" "$OUT/refusal.txt" || { echo "expected exit $want and '$text', got $got"; return 1; }
}
build() { # NAME [TRUST]: example -> register -> acquire -> refused without consent -> execute -> reconcile -> freeze -> report -> export
  d="$WS/$1"; t=${2:+--trust-subject $2}
  dev workspace example "$1" "$d/example"
  dev workspace validate "$d/example/registration.json"
  dev workspace register "$d/example/registration.json" "$d/developer" --operator "acceptance, developer installation"
  dev workspace acquire "$d/developer" --from "$d/example/materials"
  refuses 2 NOT_AUTHORIZED dev workspace execute "$d/developer"
  # shellcheck disable=SC2086
  dev workspace execute "$d/developer" --allow-exec $t
  dev workspace reconcile "$d/developer"
  dev workspace freeze "$d/developer"
  cut -c1-64 "$d/developer/freeze/manifest.sha256" > "$d/manifest-kept-elsewhere.txt"
  dev workspace report "$d/developer"
  dev workspace export "$d/developer" "$d/package.zip"
  dev workspace verify "$d/developer" --expect-manifest "$(cat "$d/manifest-kept-elsewhere.txt")"
}
review() { # NAME [TRUST]: another installation, another directory, its own consent
  d="$WS/$1"; t=${2:+--trust-subject $2}; m=$(cat "$d/manifest-kept-elsewhere.txt")
  rev workspace inspect "$d/package.zip" --expect-manifest "$m"
  refuses 2 NOT_AUTHORIZED rev workspace replay "$d/package.zip" --out "$d/reviewer" --expect-manifest "$m"
  # shellcheck disable=SC2086
  rev workspace replay "$d/package.zip" --out "$d/reviewer" --expect-manifest "$m" --operator "acceptance, reviewer installation" --allow-exec $t
  [ "$(field "$d/reviewer/replay.json" status)" = REPRODUCED ]
  [ "$(field "$d/reviewer/replay.json" reviewer/overall)" = OBLIGATIONS_SATISFIED ]
  rev workspace verify "$d/reviewer/workspace"
  dev workspace verify "$d/developer" --expect-manifest "$m"     # the original is untouched
}
check W02 arithmetic-workspace "30 = 2 × 3 × 5 proved, replayed separately; altered proof and wrong goal rejected; request, certificate, result kept" build arithmetic
check W06 arithmetic-replay "reproduced by the reviewer installation" review arithmetic
check W03 lean-workspace-backend-absent "structure established; every absent-backend obligation explicit and unresolved" build lean
absent() { r="$WS/lean/developer/reports/report.json"; [ "$(field "$r" overall/optional_not_satisfied)" = '["OX-PASS", "OX-WRONG", "OX-REDEFINED", "OX-INVALID", "OX-SORRY", "EN-COMPARE"]' ]; }
check W03 lean-absence-is-explicit "six optional obligations listed as not satisfied, none as passed" absent
check W06 lean-replay "reproduced by the reviewer installation; absent-backend rows are not comparable, and optional" review lean
check W05 evidence-workspace "missing artifact and forged saved result reported; digest checks replay no proof; physical record not established" build evidence
check W06 evidence-replay "reproduced by the reviewer installation" review evidence
if $NET sh -c 'unshare -rn true' 2>/dev/null; then
  EXP=$(sha256sum examples/rv004-synthetic/experiment.json | cut -c1-64)
  untrusted() { # consent to run checkers is not consent to run the subject
    d="$WS/comparison-untrusted"
    dev workspace example comparison "$d/example"; dev workspace register "$d/example/registration.json" "$d/developer"
    dev workspace acquire "$d/developer" --from "$d/example/materials"
    refuses 0 "subject code not authorized" dev workspace execute "$d/developer" --allow-exec
    refuses 3 OBLIGATIONS_UNRESOLVED dev workspace reconcile "$d/developer"
    [ ! -e "$d/developer/evidence/run-0001/OB-WHEEL30/raw" ]
  }
  check W04 subject-not-run-unless-named "with --allow-exec alone the subject is not run and the obligation stays unresolved" untrusted
  check W04 comparison-workspace "RV004 comparison through a workspace, subject named by digest" build comparison "$EXP"
  radius() {
    r="$WS/comparison/developer/reports/report.json"
    [ "$(field "$WS/comparison/developer/evidence/run-0001/OB-WHEEL30/assessment/assessment.json" assessment_sha256)" = $RV004 ]
    [ "$(field "$r" obligations/0/measurements/cases_regressed)" = '[]' ]
    [ "$(field "$r" obligations/0/measurements/unchanged_controls)" = '["RG-IS-SPOKE-7", "RG-NOT-SPOKE-25", "RG-RESIDUE-59", "RG-RESIDUE-NEG", "EC-TIMEOUT", "EC-CRASH"]' ]
    [ "$(field "$r" obligations/0/measurements/source/files_changed)" = '[{"lines_added": 1, "lines_removed": 1, "path": "wheel30.py"}]' ]
  }
  check W04 rv004-digest-and-blast-radius "assessment $RV004; 1 file +1 -1; 3 cases corrected, 0 regressed; 6 controls unchanged, 1 negative control with a changed observation" radius
  check W06 comparison-replay "reproduced by the reviewer installation, with the reviewer's own trust" review comparison "$EXP"
else
  for s in subject-not-run-unless-named comparison-workspace rv004-digest-and-blast-radius; do step W04 $s NOT_RUN "user namespaces are unavailable on this host"; done
  step W06 comparison-replay NOT_RUN "user namespaces are unavailable on this host"
fi
tamper() { # on the command line, against a copy
  d="$WS/arithmetic"; m=$(cat "$d/manifest-kept-elsewhere.txt"); t="$OUT/tampered"; rm -rf "$t"; cp -r "$d/developer" "$t"
  f="$t/evidence/run-0001/CT-ALTERED/native.json"; chmod u+w "$f"; sed -i 's/"NOT_VERIFIED"/"VERIFIED"/' "$f"
  refuses 2 FROZEN_FILE_ALTERED dev workspace verify "$t"
  rm -rf "$t"; cp -r "$d/developer" "$t"; rm -f "$t/proofs/thirty.rlt"
  refuses 2 FROZEN_FILE_MISSING dev workspace verify "$t"
  rm -rf "$t"; cp -r "$d/developer" "$t"
  refuses 2 FROZEN dev workspace execute "$t" --allow-exec
  refuses 2 MANIFEST_MISMATCH dev workspace verify "$t" --expect-manifest "$(cat "$WS/evidence/manifest-kept-elsewhere.txt")"
  rm -rf "$t"
}
check W05 frozen-record-controls "altered and removed frozen files, further execution and a foreign manifest digest refused" tamper

# ---- W03 with the backends ----------------------------------------------------------------------------------
if [ -n "$OXI" ] && [ -n "$NPIN" ] && [ -x "$OXI" ] && [ -x "$NPIN" ]; then
  export RLT_SDK_OXILEAN_VERIFY="$OXI" RLT_SDK_OXILEAN_PROVENANCE="$OXIP" RLT_SDK_NANODA_PERDECL="$NPIN"
  present() {
    mv "$WS/lean" "$WS/lean-backend-absent"; build lean
    [ "$(field "$WS/lean/developer/reports/report.json" overall/optional_not_satisfied)" = '[]' ]
  }
  check W03 lean-workspace-backends-present "pass, wrong statement, changed dependency, invalid proof, sorryAx and engine comparison: native and normalized outcomes as registered" present
  check W06 lean-replay-backends-present "reproduced by the reviewer installation" review lean
  suite W03 lean-controls-backend-present Lean
else
  for s in lean-workspace-backends-present lean-controls-backend-present; do step W03 $s NOT_RUN "needs OxiLean and the pinned Nanoda build"; done
  step W06 lean-replay-backends-present NOT_RUN "needs OxiLean and the pinned Nanoda build"
fi
remove() { for w in developer reviewer; do sh "$OUT/$w/uninstall.sh"; [ ! -e "$OUT/$w" ] && [ ! -e "$OUT/$w-bin/rlt-sdk" ]; done; }
check W07 uninstall "both installations removed; the workspaces stay" remove
rm -f "$OUT/refusal.txt"

"$PY" - "$OUT" "$HEAD" <<'PY'
import csv, hashlib, json, sys
from pathlib import Path
out, head = Path(sys.argv[1]), sys.argv[2]
rows = list(csv.DictReader(open(out / "steps.tsv"), delimiter="\t"))
skips = list(csv.DictReader(open(out / "skips.tsv"), delimiter="\t"))
verdict = lambda s: "FAIL" if "FAIL" in s or not s else "INCOMPLETE" if "NOT_RUN" in s else "PASS"
g = {k: verdict([r["status"] for r in rows if r["gate"] == k]) for k in (f"W0{i}" for i in range(1, 9))}
result = "FAIL" if "FAIL" in g.values() else "INCOMPLETE" if "INCOMPLETE" in g.values() else "PASS"
s3 = out / "sdk003" / "summary.json"
doc = {"format": "rlt-sdk-002/acceptance/1", "candidate": head, "result": result, "gates": g,
       "sdk003_gates": json.loads(s3.read_text())["gates"] if s3.is_file() else None, "stages": rows, "skipped_tests": skips,
       "counts": {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "NOT_RUN")},
       "manifests": {p.parent.name: p.read_text().strip() for p in sorted((out / "workspaces").glob("*/manifest-kept-elsewhere.txt"))}}
(out / "summary.json").write_text(json.dumps(doc, indent=1) + "\n")
keep = [p for p in [*out.glob("*.*"), *(out / "logs").iterdir(), *(out / "workspaces").rglob("*"), *(out / "sdk003").glob("*.*"), *(out / "sdk003" / "dist").glob("*")]
        if p.is_file() and not p.is_symlink() and p != out / "SHA256SUMS"]
(out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}\n" for p in sorted(keep)))
print("\ngates: " + "  ".join(f"{k} {v}" for k, v in g.items()))
print(f"stages: {doc['counts']}; skipped tests: {len(skips)} (skips.tsv)")
print(f"RLT-SDK-002 ACCEPTANCE: {result} ({head})")
sys.exit({"PASS": 0, "FAIL": 1, "INCOMPLETE": 3}[result])
PY
