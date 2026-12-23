#!/bin/sh
# RLT-STUDIO-002 — independent acceptance of the current Studio (gates S01-S08), docs/RLT-STUDIO-002-REGISTRATION.md.
#
#   git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv && git checkout --detach <candidate commit>
#   RLT_SDK_OXILEAN_VERIFY=/path/to/oxilean-verify sh scripts/studio002-acceptance.sh OUT_DIR --candidate COMMIT
#
# Derived from scripts/studio001-acceptance.sh, which stays unchanged with its dev1 result. Only S07 and the source of the
# builds differ; the test suites and the closing part are the original's text, compared on every run. Run as an ordinary
# user. It writes to OUT_DIR (new or empty) and temporary directories only. Permanent installations are listed before and
# after, and compared. Needs git, Python 3.10+, cargo, and network access while it builds and prepares a test browser; every
# Studio check runs without network, on a private loopback interface.
#
#   --candidate COMMIT   refuse any other commit
#   --nanoda PINNED PATCHED   use these two built executables (each beside its provenance record) instead of building them
#   --rlt-source SRC     git repository holding the pinned RLT commit (default: GitHub)
#   --skip-browser       leave the browser stages NOT_RUN (result at best INCOMPLETE)
#
#   S07 first: accepted commits are ancestors; every accepted file, the dev1 script and the dev1 record are unchanged; the
#       seals of the SDK-004C, O1 and O2 records verify; the SDK is the accepted one (scripts/studio-sdk-pin.py)
#   S01 clean install from wheels, start and stop on loopback, offline    S05 consent, trust, HTTP, path and archive checks
#   S02 proof cases against the SDK's own results                          S06 readings, registers, layout, keyboard
#   S03 the workspace cycle and independent replay                         S08 record, screenshots, permanent files, uninstall
#   S04 checker absence, PATH-only exposure, selection, wrong identities
#
# Result and exit: PASS 0; FAIL 1; INCOMPLETE 3 (nothing failed, some stage NOT_RUN); 64 usage. Record: steps.tsv, skips.tsv,
# identities.txt, storage.txt, blast-radius.txt, summary.json, SHA256SUMS, screenshots/ and logs/.
set -u
BASE=5b8a95e3541be478cee18e3a52305681daa41641        # accepted O2 code 1ce59dd with its acceptance records
DEV1=241163b5f8a4fb061cb9563ab1cac1ae757a6087        # Studio 0.1.0.dev1, accepted 2026-12-16
ACCEPTED="$DEV1 59a69fb58921a924491b4fefa4c448f4a4f4c8ed 1ce59ddcb6811c83fde614ace26968620033bde8 $BASE"
NEED_MIB=3072
usage() { sed -n '2,31p' "$0" >&2; exit 64; }
[ $# -ge 1 ] || usage
case $1 in -*) usage ;; esac
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$1; shift
CANDIDATE=""; NP_EXE=""; NC_EXE=""; RLTSRC=https://github.com/thinkthoughts/rlt; SKIPB=0
while [ $# -gt 0 ]; do
  case $1 in
    --candidate) CANDIDATE=${2:-}; [ -n "$CANDIDATE" ] || usage; shift 2 ;;
    --nanoda) [ -x "${2:-}" ] && [ -x "${3:-}" ] || usage; NP_EXE=$(readlink -f "$2"); NC_EXE=$(readlink -f "$3"); shift 3 ;;
    --rlt-source) RLTSRC=${2:-}; [ -n "$RLTSRC" ] || usage; shift 2 ;;
    --skip-browser) SKIPB=1; shift ;;
    *) usage ;;
  esac
done
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd) || exit 64
[ -z "$(ls -A "$OUT")" ] || { echo "studio002: $OUT is not empty" >&2; exit 64; }
[ "$(id -u)" -ne 0 ] || { echo "studio002: run this as an ordinary user" >&2; exit 64; }
cd "$ROOT"
PY=$(command -v "${PYTHON:-python3}") || { echo "studio002: no ${PYTHON:-python3}" >&2; exit 64; }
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
doc = {"format": "rlt-studio-002/acceptance/1", "candidate": head, "result": result, "gates": gates, "stages": rows, "skipped_tests": skips,
       "counts": {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "NOT_RUN")}}
(out / "summary.json").write_text(json.dumps(doc, indent=1) + "\n")
keep = [p for p in [*out.glob("*.*"), *(out / "logs").iterdir(), *(out / "screenshots").glob("*"), *(out / "wheels").glob("*")] if p.is_file() and p != out / "SHA256SUMS"]
(out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}\n" for p in sorted(keep)))
print("\ngates: " + "  ".join(f"{k} {v}" for k, v in gates.items()))
print(f"stages: {doc['counts']}; skipped tests: {len(skips)} (skips.tsv)")
print(f"RLT-STUDIO-002 ACCEPTANCE: {result} ({head})")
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
WANT=$NEED_MIB
F=$(free "$OUT"); echo "before: $F MiB free at $OUT; $WANT MiB wanted" | tee "$OUT/storage.txt"
if [ "$F" -ge "$WANT" ]; then step S08 storage-preflight PASS "$F MiB free, $WANT MiB wanted"
else step S08 storage-preflight FAIL "$F MiB free, $WANT MiB wanted; nothing was built"; finish; exit $?; fi

# ---- S07: preservation -------------------------------------------------------------------------------------
ancestry() { for c in $ACCEPTED; do git merge-base --is-ancestor "$c" HEAD || { echo "$c is not an ancestor (or the clone is shallow)"; return 1; }; done; }
check S07 ancestry "descends from Studio dev1 241163b, SDK-004C 59a69fb, O2 1ce59dd and the base 5b8a95e" ancestry
OWN="docs/RLT-STUDIO-002 docs/evidence/rlt-studio-002/ scripts/studio002-acceptance.sh scripts/studio-sdk-pin.py"
additive() { # every file of the base is byte-identical, Studio's own included; only this procedure's files were added
  git diff --name-status --no-renames $BASE HEAD > "$L/changed-files.txt"; cat "$L/changed-files.txt"
  bad=0
  while IFS="$(printf '\t')" read -r s f; do
    own=0; for o in $OWN; do case $f in "$o"*) own=1 ;; esac; done
    [ "$s$own" = A1 ] || { echo "accepted file touched, or a file outside this procedure: $s $f"; bad=1; }
  done < "$L/changed-files.txt"
  return $bad
}
check S07 accepted-files-unchanged "every file of 5b8a95e is byte-identical: Studio, SDK, RLT-RV, schemas, pins, outcome specification, records" additive
dev1() { # the first procedure and its result, by the identities they had when recorded
  [ "$(git rev-parse HEAD:scripts/studio001-acceptance.sh)" = 5c63a3e158dbaedfe60c3d2b90587c0608554340 ]
  [ "$(git rev-parse HEAD:docs/RLT-STUDIO-001-INDEPENDENT-ACCEPTANCE.md)" = 9cb023186bd8809c8f2a0b07b093265f20f90d61 ]
  (cd docs/evidence/rlt-studio-001 && sha256sum -c --quiet SHA256SUMS); echo "script, acceptance record and evidence of dev1 are as recorded"
}
check S07 dev1-record-preserved "the dev1 procedure, acceptance record and sealed evidence are as they were" dev1
records() { # what later acceptance rests on
  E=docs/evidence
  for d in rlt-sdk-004c rlt-sdk-004c/correction-001; do sha256sum -c --quiet $E/$d/SHA256SUMS; echo "seal verified: $d"; done   # paths from the root
  for d in rlt-oxi-001-integration/o1 rlt-oxi-001-integration/o1/f01 rlt-oxi-001-integration/o2/correction-001/candidate-1ce59dd; do
    (cd $E/$d && sha256sum -c --quiet SHA256SUMS); echo "seal verified: $d"
  done
  A=$(cat $E/rlt-oxi-001-integration/o2/vps-pass2-20261221003207/archive.part-0[0-4].b64 | base64 -d | sha256sum | cut -c1-64)
  [ "$A" = a75ce7b309d89381c7913ad54a99a35312150386ff428861f06b8e0a3665a454 ]; echo "O2 VPS archive $A"
  while read -r h f; do [ "$(git rev-parse "HEAD:$f")" = "$h" ]; echo "as accepted: $f"; done <<X
c98ad01462c870735faee338c687e65348b4ab47 docs/RLT-SDK-004C-INDEPENDENT-ACCEPTANCE.md
35dcbb9e3293d7929f42863e385acc39e3e111ac docs/RLT-OXI-001-O1-ACCEPTANCE.md
cfcd789024a0d99c45510f25bf5e549887edc42d docs/RLT-OXI-001-O2-ACCEPTANCE.md
X
}
check S07 accepted-records "seals of the SDK-004C, O1 and O2 evidence, the O2 archive, and the three acceptance records" records
section() { sed -n '/^# ---- the test suites, by gate/,/^else step S08 screenshots NOT_RUN/p; /^uninstall() {/,$p' "$1"; }
same_text() { section scripts/studio001-acceptance.sh > "$L/section-001.txt"; section "$ROOT/scripts/studio002-acceptance.sh" > "$L/section-002.txt"
  [ "$(wc -l < "$L/section-001.txt")" = 48 ]; cmp "$L/section-001.txt" "$L/section-002.txt"; wc -l "$L/section-002.txt"; }
check S07 original-stages "the test suites and the closing stages are the text of the dev1 procedure" same_text
pin() { "$PY" -I scripts/studio-sdk-pin.py "$@"; }
check S07 sdk-pin-checkout "the SDK and RLT-RV in this checkout are the accepted ones" pin
{ echo "Compared with the base $BASE"; git diff --shortstat $BASE HEAD -- .
  echo "Studio: $(git ls-files studio/src | wc -l) files, $(git ls-files studio/src | xargs cat | wc -l) lines, tree $(git rev-parse HEAD:studio)"; } > "$OUT/blast-radius.txt"
unset RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PERDECL RLT_SDK_NANODA_PINNED RLT_SDK_NANODA_PATCHED RLT_SDK_HOME RLT_SDK_RLT_ROOT RLT_SDK_RLT_BIN RLT_STUDIO_ROOT PYTHONPATH 2>/dev/null || true

# ---- what Studio is tested with ------------------------------------------------------------------------------
W="$OUT/wheels"; mkdir "$W"
wheels() { # in an environment of its own: the system interpreter may lack pip
  "$PY" -m venv "$OUT/build-venv"; BPY="$OUT/build-venv/bin/python"
  PYTHON="$BPY" sh sdk/scripts/build-dist.sh "$W"; rm -f "$W/SHA256SUMS"
  T=$(mktemp -d); git archive HEAD studio | tar -x -C "$T"
  SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) PYTHONHASHSEED=0 "$BPY" -m pip wheel -q --disable-pip-version-check --no-deps -w "$W" "$T/studio"; rm -rf "$T"
  ls "$W"; [ "$(ls "$W"/rlt_studio-*.whl | wc -l)" = 1 ]
}
check S01 wheels "rlt-studio built from this commit, beside the accepted rlt-sdk and rlt-rv" wheels
check S07 sdk-pin-wheels "every file inside the rlt-sdk and rlt-rv wheels is the accepted one" pin --wheels "$W"
NP="$OUT/nanoda-pinned"; NC="$OUT/nanoda-patched"
nanoda() {
  if [ -n "$NP_EXE" ]; then for x in "$NP=$NP_EXE" "$NC=$NC_EXE"; do cp -r "$(dirname "${x#*=}")" "${x%%=*}"; done
  else sh backends/nanoda/build.sh pinned "$NP"; sh backends/nanoda/build.sh patched-candidate "$NC"; fi
  sha256sum "$NP/rlt-oxi-nanoda-perdecl" "$NC/rlt-oxi-nanoda-perdecl"
}
check S04 nanoda-builds "pinned and patched Nanoda, $([ -n "$NP_EXE" ] && echo supplied || echo built here)" nanoda
RLTGIT="$OUT/rlt.git"
kernel_source() { git clone -q --bare "$RLTSRC" "$RLTGIT"; git -C "$RLTGIT" cat-file -t 06763c72114953a9b1f2251b8e7d993aae9674a6; }
check S01 kernel-source "the RLT repository holds the pinned kernel commit 06763c7" kernel_source
I="$OUT/install"; B="$OUT/bin"
install() {
  mkdir "$B"
  sh sdk/scripts/install.sh --prefix "$I" --bin-dir "$B" --python "$PY" --wheels "$W" --rlt-source "$RLTGIT" --skip-lib
  "$I/venv/bin/python" -m pip install -q --disable-pip-version-check --no-index --find-links "$W" rlt-studio
  "$I/venv/bin/python" -m pip check
  "$I/venv/bin/python" -m pip list --format=freeze | grep -v -E '^(pip|setuptools|wheel)=' | LC_ALL=C sort | tee "$OUT/installed.txt"
  [ "$(wc -l < "$OUT/installed.txt")" = 3 ]   # rlt-rv, rlt-sdk, rlt-studio: nothing else
}
check S01 clean-install "SDK by its accepted installer, Studio from its wheel with no package index: three distributions and nothing else" install
check S07 sdk-pin-installed "every installed file of rlt-sdk and rlt-rv is the accepted one" pin --python "$I/venv/bin/python"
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
$(sed -n '/^cycle() {/,/^}/p' "$ROOT/scripts/studio002-acceptance.sh")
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

# ---- S07 again: the SDK that was tested, after the tests --------------------------------------------------------
suite S07 sdk004c-in-studio "$IPY" test_sdk004c
check S07 sdk-pin-after-tests "the installed SDK is still the accepted one" pin --python "$IPY"
check S07 sdk-pin-controls "the SDK pin check accepts the accepted SDK and refuses 14 altered ones" "$PY" docs/evidence/rlt-studio-002/pin-controls.py "$W" "$IPY" "$OUT/pin-controls.json"

# ---- S08: leave nothing behind ------------------------------------------------------------------------------
uninstall() { sh "$I/uninstall.sh"; [ ! -e "$I" ]; [ -z "$(ls -A "$B")" ]; }
check S08 uninstall "the temporary installation is removed by the accepted uninstaller, Studio with it" uninstall
left() { ! pgrep -u "$(id -u)" -af "$I/venv/bin/"; }
check S08 no-process-left "no Studio process is left" left
unchanged() { permanent > "$L/permanent-after.txt"; diff "$L/permanent-before.txt" "$L/permanent-after.txt"; }
check S08 permanent-installations "$(wc -l < "$L/permanent-before.txt") installed files and links below ~/.local unchanged: names, sizes, times, targets" unchanged
echo "after: $(free "$OUT") MiB free; OUT_DIR holds $(used) MiB" | tee -a "$OUT/storage.txt"
finish
