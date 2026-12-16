#!/bin/sh
# RLT-STUDIO-001 — the one consolidated independent acceptance procedure (gates S01-S08).
#
#   git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv && git checkout --detach <candidate commit>
#   RLT_SDK_OXILEAN_VERIFY=/path/to/oxilean-verify sh scripts/studio001-acceptance.sh OUT_DIR --candidate COMMIT
#
# Run as an ordinary user. It writes to OUT_DIR (new or empty) and temporary directories only. Permanent installations
# are listed before and after, and compared. Needs what scripts/sdk002-acceptance.sh needs, and network access while it
# builds and prepares a test browser; every Studio check runs without network, on a private loopback interface.
#
#   --candidate COMMIT   refuse any other commit
#   --sdk002 DIR         use the finished output of scripts/sdk002-acceptance.sh for this same commit instead of running it
#   --skip-sdk002        build what Studio needs, leave the preservation replay NOT_RUN (result at best INCOMPLETE)
#   --skip-browser       leave the browser stages NOT_RUN (result at best INCOMPLETE)
#
#   S07 first: accepted commits are ancestors, nothing outside Studio's own files differs from d432ab1, and the accepted
#       SDK-002 correction procedure passes on this commit, unchanged (W01-W08, with the nested SDK-003 gates)
#   S01 clean install from wheels, start and stop on loopback, offline    S05 consent, trust, HTTP, path and archive checks
#   S02 proof cases against the SDK's own results                          S06 readings, registers, layout, keyboard
#   S03 the workspace cycle and independent replay                         S08 record, screenshots, permanent files, uninstall
#   S04 checker absence, PATH-only exposure, selection, wrong identities
#
# Result and exit: PASS 0; FAIL 1; INCOMPLETE 3 (nothing failed, some stage NOT_RUN); 64 usage. Record: steps.tsv, skips.tsv,
# identities.txt, storage.txt, blast-radius.txt, summary.json, SHA256SUMS, screenshots/ and logs/.
set -u
BASE=d432ab1b250b84db3f0033a0c0691091ea18a1a0
ACCEPTED="2fb24b8c2b3150ac612f8886c04bb2c77f4a9919 39de61b944f96163b225ef99ac7800e5e8da59dc 9556eed0c7b9939d0cae9e6d1c70b4ad9963c939 $BASE"
NEED_MIB=6144
usage() { sed -n '2,29p' "$0" >&2; exit 64; }
[ $# -ge 1 ] || usage
case $1 in -*) usage ;; esac
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$1; shift
CANDIDATE=""; SDK002=""; SKIP2=0; SKIPB=0
while [ $# -gt 0 ]; do
  case $1 in
    --candidate) CANDIDATE=${2:-}; [ -n "$CANDIDATE" ] || usage; shift 2 ;;
    --sdk002) SDK002=$(cd "${2:-/nonexistent}" 2>/dev/null && pwd) || usage; shift 2 ;;
    --skip-sdk002) SKIP2=1; shift ;;
    --skip-browser) SKIPB=1; shift ;;
    *) usage ;;
  esac
done
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd) || exit 64
[ -z "$(ls -A "$OUT")" ] || { echo "studio001: $OUT is not empty" >&2; exit 64; }
[ "$(id -u)" -ne 0 ] || { echo "studio001: run this as an ordinary user" >&2; exit 64; }
cd "$ROOT"
PY=$(command -v "${PYTHON:-python3}") || { echo "studio001: no ${PYTHON:-python3}" >&2; exit 64; }
export PYTHON="$PY" PYTHONDONTWRITEBYTECODE=1
OXI=${RLT_SDK_OXILEAN_VERIFY:-}; [ -z "$OXI" ] || OXI=$(readlink -f "$OXI")
L="$OUT/logs"; mkdir -p "$L"
printf 'gate\tstage\tstatus\tdetail\n' > "$OUT/steps.tsv"
printf 'stage\ttest\treason\n' > "$OUT/skips.tsv"
step() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" >> "$OUT/steps.tsv"; echo "$1 $2: $3 — $4"; }
check() { # GATE STAGE DETAIL COMMAND...
  g=$1; n=$2; d=$3; shift 3
  ( set -e; "$@" ) > "$L/$n.log" 2>&1; c=$?
  if [ $c -eq 0 ]; then step "$g" "$n" PASS "$d"; return 0; fi
  step "$g" "$n" FAIL "exit $c; see logs/$n.log"; return 1
}
free() { df -Pm "$1" | awk 'NR==2 {print $4}'; }
used() { du -sm "$OUT" 2>/dev/null | cut -f1; }

finish() {
"$PY" - "$OUT" "$HEAD" <<'PY'
import csv, hashlib, json, sys
from pathlib import Path
out, head = Path(sys.argv[1]), sys.argv[2]
rows = list(csv.DictReader(open(out / "steps.tsv"), delimiter="\t"))
skips = list(csv.DictReader(open(out / "skips.tsv"), delimiter="\t"))
verdict = lambda s: "FAIL" if "FAIL" in s or not s else "INCOMPLETE" if "NOT_RUN" in s else "PASS"
gates = {k: verdict([r["status"] for r in rows if r["gate"] == k]) for k in (f"S0{i}" for i in range(1, 9))}
result = "FAIL" if "FAIL" in gates.values() else "INCOMPLETE" if "INCOMPLETE" in gates.values() else "PASS"
s2 = out / "sdk002-summary.json"
doc = {"format": "rlt-studio-001/acceptance/1", "candidate": head, "result": result, "gates": gates, "stages": rows, "skipped_tests": skips,
       "sdk002": {k: json.loads(s2.read_text())[k] for k in ("candidate", "result", "gates", "sdk003_gates", "counts")} if s2.is_file() else None,
       "counts": {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "NOT_RUN")}}
(out / "summary.json").write_text(json.dumps(doc, indent=1) + "\n")
keep = [p for p in [*out.glob("*.*"), *(out / "logs").iterdir(), *(out / "screenshots").glob("*"), *(out / "wheels").glob("*")] if p.is_file() and p != out / "SHA256SUMS"]
(out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}\n" for p in sorted(keep)))
print("\ngates: " + "  ".join(f"{k} {v}" for k, v in gates.items()))
print(f"stages: {doc['counts']}; skipped tests: {len(skips)} (skips.tsv)")
print(f"RLT-STUDIO-001 ACCEPTANCE: {result} ({head})")
sys.exit({"PASS": 0, "FAIL": 1, "INCOMPLETE": 3}[result])
PY
}

# ---- preflight ---------------------------------------------------------------------------------------------
HEAD=$(git rev-parse HEAD)
{ echo "rlt-rv $HEAD"; echo "tree $(git rev-parse 'HEAD^{tree}')"; echo "user $(id -un) uid $(id -u)"; uname -srm; sed -n 's/^PRETTY_NAME=//p' /etc/os-release
  "$PY" --version; git --version; rustc --version; cargo --version; } > "$OUT/identities.txt" 2>&1
cat "$OUT/identities.txt"
permanent() { # what is installed for this user: names, sizes, times, link targets (contents are not read)
  for d in "$HOME"/.local/bin "$HOME"/.local/share/rlt-*; do [ ! -e "$d" ] || find "$d" \( -type f -o -type l \) -printf '%p\t%s\t%T@\t%l\n' 2>/dev/null; done | LC_ALL=C sort
}
permanent > "$L/permanent-before.txt"
candidate() {
  [ -z "$CANDIDATE" ] || [ "$HEAD" = "$CANDIDATE" ] || { echo "HEAD is $HEAD, expected $CANDIDATE"; return 1; }
  [ -z "$(git status --porcelain)" ] || { git status --short; echo "the checkout is not clean"; return 1; }
}
check S08 candidate "clean checkout of $HEAD" candidate || { finish; exit $?; }
WANT=$NEED_MIB; [ $SKIP2 = 0 ] && [ -z "$SDK002" ] || WANT=2048
F=$(free "$OUT"); echo "before: $F MiB free at $OUT; $WANT MiB wanted" | tee "$OUT/storage.txt"
if [ "$F" -ge "$WANT" ]; then step S08 storage-preflight PASS "$F MiB free, $WANT MiB wanted"
else step S08 storage-preflight FAIL "$F MiB free, $WANT MiB wanted; nothing was built"; finish; exit $?; fi

# ---- S07: preservation -------------------------------------------------------------------------------------
ancestry() { for c in $ACCEPTED; do git merge-base --is-ancestor "$c" HEAD || { echo "$c is not an ancestor (or the clone is shallow)"; return 1; }; done; }
check S07 ancestry "descends from candidate 2fb24b8, acceptance 39de61b, installation 9556eed and registration d432ab1" ancestry
OWN="studio/ docs/RLT-STUDIO-001 docs/evidence/rlt-studio-001/ scripts/studio001-acceptance.sh .github/workflows/studio.yml"
additive() { # every accepted file is byte-identical; only Studio's own files were added
  git diff --name-status --no-renames $BASE HEAD > "$L/changed-files.txt"
  for s in A M D T; do echo "$s $(grep -c "^$s" "$L/changed-files.txt" || true)"; done
  bad=0
  while IFS="$(printf '\t')" read -r s f; do
    own=0; for o in $OWN; do case $f in "$o"*) own=1 ;; esac; done
    [ $own = 1 ] && [ "$f" != docs/RLT-STUDIO-001-REGISTRATION.md ] || { echo "outside Studio: $s $f"; bad=1; }
  done < "$L/changed-files.txt"
  return $bad
}
check S07 accepted-files-unchanged "every file of d432ab1 is byte-identical: SDK, RLT-RV, schemas, pins, outcome specification, records, earlier CI" additive
{ echo "Compared with the registration commit $BASE"; git diff --shortstat $BASE HEAD -- . ; echo "outside Studio's own files: $(grep -c 'outside Studio' "$L/accepted-files-unchanged.log" || true) change(s)"
  echo "product code: $(git ls-files studio/src | wc -l) files, $(git ls-files studio/src | xargs cat | wc -l) lines"; echo "tests: $(git ls-files studio/tests | wc -l) files, $(git ls-files studio/tests | xargs cat | wc -l) lines"; } > "$OUT/blast-radius.txt"
if [ $SKIP2 = 1 ]; then step S07 sdk002-procedure NOT_RUN "skipped on request"
else
  if [ -z "$SDK002" ]; then
    SDK002="$OUT/sdk002"
    RLT_SDK_OXILEAN_VERIFY="$OXI" sh scripts/sdk002-acceptance.sh "$SDK002" --build-nanoda --candidate "$HEAD" > "$L/sdk002.log" 2>&1
  fi
  cp "$SDK002/summary.json" "$OUT/sdk002-summary.json" 2>/dev/null; cp "$SDK002/SHA256SUMS" "$OUT/sdk002-SHA256SUMS" 2>/dev/null
  S2=$("$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["result"] if d["candidate"]==sys.argv[2] else "OTHER_COMMIT", d["counts"], "nested", d["sdk003_gates"])' "$SDK002/summary.json" "$HEAD" 2>&1 | tail -n 1)
  case $S2 in PASS*) step S07 sdk002-procedure PASS "$S2" ;; INCOMPLETE*) step S07 sdk002-procedure NOT_RUN "$S2" ;; *) step S07 sdk002-procedure FAIL "$S2; see sdk002/" ;; esac
  check S07 sdk002-record "every file of the SDK-002 record matches its SHA256SUMS" sh -c 'cd "$1" && sha256sum -c --quiet SHA256SUMS' - "$SDK002"
fi
unset RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PERDECL RLT_SDK_NANODA_PINNED RLT_SDK_NANODA_PATCHED RLT_SDK_HOME RLT_SDK_RLT_ROOT RLT_SDK_RLT_BIN RLT_STUDIO_ROOT PYTHONPATH 2>/dev/null || true

# ---- what Studio is tested with: the wheels and builds that the preservation replay just used -----------------
W="$OUT/wheels"; mkdir "$W"
wheels() { # in an environment of its own: the system interpreter may lack pip
  "$PY" -m venv "$OUT/build-venv"; BPY="$OUT/build-venv/bin/python"
  if [ -n "$SDK002" ]; then cp "$SDK002"/sdk003/wheels/*.whl "$W/"; else PYTHON="$BPY" sh sdk/scripts/build-dist.sh "$W"; rm -f "$W/SHA256SUMS"; fi
  T=$(mktemp -d); git archive HEAD studio | tar -x -C "$T"
  SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) PYTHONHASHSEED=0 "$BPY" -m pip wheel -q --disable-pip-version-check --no-deps -w "$W" "$T/studio"; rm -rf "$T"
  ls "$W"; [ "$(ls "$W"/rlt_studio-*.whl | wc -l)" = 1 ]
}
check S01 wheels "rlt-studio built from this commit, beside the accepted rlt-sdk and rlt-rv" wheels
NP="$OUT/nanoda-pinned"; NC="$OUT/nanoda-patched"
if [ -n "$SDK002" ]; then RLTSRC="$SDK002/sdk003/rlt.git"; NP="$SDK002/sdk003/nanoda-pinned"; NC="$SDK002/sdk003/nanoda-patched-candidate"
else
  RLTSRC="$OUT/rlt.git"; git clone -q --bare https://github.com/thinkthoughts/rlt "$RLTSRC"
  sh backends/nanoda/build.sh pinned "$NP" > "$L/nanoda.log" 2>&1; sh backends/nanoda/build.sh patched-candidate "$NC" >> "$L/nanoda.log" 2>&1
fi
I="$OUT/install"; B="$OUT/bin"
install() {
  mkdir "$B"
  sh sdk/scripts/install.sh --prefix "$I" --bin-dir "$B" --python "$PY" --wheels "$W" --rlt-source "$RLTSRC" --skip-lib
  "$I/venv/bin/python" -m pip install -q --disable-pip-version-check --no-index --find-links "$W" rlt-studio
  "$I/venv/bin/python" -m pip check
  "$I/venv/bin/python" -m pip list --format=freeze | grep -v -E '^(pip|setuptools|wheel)=' | LC_ALL=C sort | tee "$OUT/installed.txt"
  [ "$(wc -l < "$OUT/installed.txt")" = 3 ]   # rlt-rv, rlt-sdk, rlt-studio: nothing else
}
check S01 clean-install "SDK by its accepted installer, Studio from its wheel with no package index: three distributions and nothing else" install
IPY="$I/venv/bin/python"; STUDIO="$I/venv/bin/rlt-studio"
if unshare -rn true 2>/dev/null; then NET="unshare -rn $PY $ROOT/studio/tests/offline.py"; step S01 network-removed PASS "every Studio check below runs with only a private loopback interface"
else NET=""; step S01 network-removed NOT_RUN "unshare -rn is unavailable on this host"; fi

cycle() { # start, look, stop, with the installed command alone
  R="$OUT/cycle-root"; "$STUDIO" --root "$R" start --detach --port 0; "$STUDIO" --root "$R" status
  U=$("$STUDIO" --root "$R" url)
  "$IPY" -c 'import sys,urllib.request as u
base,key=sys.argv[1].split("/#key=")
assert b"RLT Studio" in u.urlopen(base+"/").read()
import json; d=json.load(u.urlopen(u.Request(base+"/api/system",headers={"X-Studio-Key":key}))); assert d["kernel"]["status"]=="PINNED", d["kernel"]; print(d["kernel"]["commit"], d["kernel"]["binary_sha256"])' "$U"
  "$STUDIO" --root "$R" stop; ! "$STUDIO" --root "$R" status
  [ -z "$(find "$R/workspaces" "$R/records" -mindepth 1)" ]
}
cat > "$OUT/cycle.sh" <<SH
set -e
STUDIO="$STUDIO"; IPY="$IPY"; OUT="$OUT"
$(sed -n '/^cycle() {/,/^}/p' "$ROOT/scripts/studio001-acceptance.sh")
cycle
SH
check S01 start-and-stop "the installed command starts, answers on loopback and stops" $NET sh "$OUT/cycle.sh"

# ---- the test suites, by gate ------------------------------------------------------------------------------
export RLT_STUDIO_PYTHON="$IPY" RLT_STUDIO_TEST_OXILEAN="$OXI"
[ ! -x "$NP/rlt-oxi-nanoda-perdecl" ] || export RLT_STUDIO_TEST_NANODA="$NP/rlt-oxi-nanoda-perdecl"
[ ! -x "$NC/rlt-oxi-nanoda-perdecl" ] || export RLT_STUDIO_TEST_NANODA_PATCHED="$NC/rlt-oxi-nanoda-perdecl"
suite() { # GATE STAGE PYTHON TEST...
  g=$1; n=$2; p=$3; shift 3
  (cd "$ROOT/studio/tests" && $NET "$p" -m unittest "$@" -v) > "$L/$n.log" 2>&1; c=$?
  ran=$(sed -n 's/^Ran \([0-9]*\) tests\{0,1\} .*/\1/p' "$L/$n.log" | tail -n 1); sk=$(sed -n 's/^OK (skipped=\([0-9]*\)).*/\1/p' "$L/$n.log" | tail -n 1); sk=${sk:-0}
  grep -E "skipped ['\"]" "$L/$n.log" | sed "s/^\(.*\) \.\.\. skipped \(.*\)$/$n\t\1\t\2/" >> "$OUT/skips.tsv"
  if [ $c -ne 0 ] || { [ "${ran:-0}" -eq 0 ] && [ "$sk" -eq 0 ]; }; then step "$g" "$n" FAIL "exit $c, ${ran:-0} ran; see logs/$n.log"
  elif [ "$sk" -gt 0 ]; then step "$g" "$n" NOT_RUN "$ran ran, $sk skipped (skips.tsv)"
  else step "$g" "$n" PASS "$ran ran, 0 skipped"; fi
}
suite S01 server-process "$IPY" test_server.Process test_server.Storage
suite S02 proof-cases "$IPY" test_workflows.Proofs
suite S03 workspace-cycle "$IPY" test_workflows.Lifecycle
suite S04 backend-controls "$IPY" test_backends
suite S05 requests-paths-archives "$IPY" test_server.Requests
suite S05 consent "$IPY" test_workflows.Consent
suite S06 reading-records "$IPY" test_workflows.Readings
browser() { sh studio/tests/browser-setup.sh "$OUT/browser" "$PY"; }
if [ $SKIPB = 1 ]; then BR="skipped on request"
elif browser > "$L/browser-setup.log" 2>&1; then
  # shellcheck disable=SC1091
  BR=""; . "$OUT/browser/environment"; export RLT_STUDIO_SCREENSHOTS="$OUT/screenshots"; step S08 browser-ready PASS "$(tail -n 1 "$L/browser-setup.log")"
else BR="no usable test browser; see logs/browser-setup.log"; step S08 browser-ready NOT_RUN "$BR"; fi
face() { # GATE STAGE TEST...
  if [ -n "$BR" ]; then step "$1" "$2" NOT_RUN "$BR"; return; fi
  g=$1; n=$2; shift 2; suite "$g" "$n" "$RLT_STUDIO_TEST_PYTHON" "$@"
}
S=test_browser.Studies; V=test_browser.Views
face S02 browser-proofs $V.test_prove_cases
face S03 browser-study $S.test_arithmetic_from_registration_to_independent_replay
face S04 browser-checkers $S.test_lean_without_and_with_selected_checkers
face S05 browser-subject-trust $S.test_software_comparison_with_separate_subject_trust
face S06 browser-views $V.test_reading_points $V.test_audit $V.test_system_and_files $V.test_every_view_fits_reads_and_names_its_controls $V.test_theme_choice_is_kept $V.test_keyboard_only $V.test_phone_navigation_and_missing_key
if [ -z "$BR" ]; then
  shots() { n=$(ls "$OUT/screenshots" | wc -l); echo "$n"; [ "$n" -ge 16 ]; }
  check S08 screenshots "screenshots of the views, taken by these runs" shots
else step S08 screenshots NOT_RUN "$BR"; fi

# ---- S08: leave nothing behind ------------------------------------------------------------------------------
uninstall() { sh "$I/uninstall.sh"; [ ! -e "$I" ]; [ -z "$(ls -A "$B")" ]; }
check S08 uninstall "the temporary installation is removed by the accepted uninstaller, Studio with it" uninstall
left() { ! pgrep -u "$(id -u)" -af "$I/venv/bin/"; }
check S08 no-process-left "no Studio process is left" left
unchanged() { permanent > "$L/permanent-after.txt"; diff "$L/permanent-before.txt" "$L/permanent-after.txt"; }
check S08 permanent-installations "$(wc -l < "$L/permanent-before.txt") installed files and links below ~/.local unchanged: names, sizes, times, targets" unchanged
echo "after: $(free "$OUT") MiB free; OUT_DIR holds $(used) MiB" | tee -a "$OUT/storage.txt"
finish
