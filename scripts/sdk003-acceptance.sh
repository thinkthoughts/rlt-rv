#!/bin/sh
# RLT-SDK-003 — the one consolidated independent acceptance procedure (gates G1-G7).
#
#   git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv && git checkout --detach <candidate commit>
#   [RLT_SDK_OXILEAN_VERIFY=/path/to/oxilean-verify] sh scripts/sdk003-acceptance.sh OUT_DIR [--build-nanoda] [--candidate COMMIT]
#
# Run as an ordinary user. Everything it makes goes to OUT_DIR (new or empty) and temporary directories;
# ~/.local is never touched and the permanent installation is not read. No AI model.
#
# Needs git, python3 >= 3.10 with venv, Rust (rustup; RLT selects 1.97.0), user namespaces, and network access to
# github.com, crates.io and the Python package index while it builds; installed checks run without network.
# About 1 GB in OUT_DIR and temporary space, 15 to 30 minutes on two cores. PYTHON names the interpreter;
# RLT_SOURCE=PATH takes RLT from a local clone with the pins.
#
# Optional backends. RLT_SDK_OXILEAN_VERIFY: an installed oxilean-verify (its build-provenance.json beside it, or
# RLT_SDK_OXILEAN_PROVENANCE). --build-nanoda builds both Nanoda variants, pinned and patched-candidate, from pinned
# sources into OUT_DIR; or give existing builds as RLT_SDK_NANODA_PINNED and RLT_SDK_NANODA_PATCHED. Nothing is
# built or chosen unless asked for here. A stage without its backend is NOT_RUN.
#
#   G1  ancestry from the accepted baseline, the correspondence candidate and the registration; the three RLT pins;
#       files that carry historical evidence unchanged since the baseline
#   G2  correspondence: positive and negative controls, refusals, schema
#   G3  native and normalized outcomes: specification 1.0.0, evidence bases, shared-export scope
#   G4  RLT-RV-004 result digest, recomputed by running the comparison
#   G5  Nanoda fixture on each explicitly identified build
#   G6  full RLT-RV regression and kernel replay; SDK install, tests, offline checks, uninstall: backends absent, then
#       present; reproducible wheels; an installation with no network at all
#   G7  this record: OUT_DIR/steps.tsv, skips.tsv, identities.txt, summary.json, SHA256SUMS
#
# Result and exit: PASS 0 (every stage ran and passed); FAIL 1; INCOMPLETE 3 (nothing failed, some stage NOT_RUN).
set -u
BASE=a87d30e9c5ceb7bf4955def99468bbfeca50ec01
CORR=8af8d0f61dc127907b08998882cd81424cafaa5b
REG=1a93c6b401b3571b6b74074dde729cb4613bbadf
P3=58f1d40b3e07fb0e2681e5208da319a1f388a7ce
P4=5b89f97a32f0628e5a810e3e47eb049352535107
PS=06763c72114953a9b1f2251b8e7d993aae9674a6
RV004=7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63
usage() { sed -n '2,24p' "$0" >&2; exit 64; }
[ $# -ge 1 ] || usage
case $1 in -*) usage ;; esac
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$1; shift
BUILD_NANODA=0; CANDIDATE=""
while [ $# -gt 0 ]; do
  case $1 in
    --build-nanoda) BUILD_NANODA=1; shift ;;
    --candidate) CANDIDATE=${2:-}; [ -n "$CANDIDATE" ] || usage; shift 2 ;;
    *) usage ;;
  esac
done
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd) || exit 64
[ -z "$(ls -A "$OUT")" ] || { echo "sdk003: $OUT is not empty" >&2; exit 64; }
cd "$ROOT"
PY=${PYTHON:-python3}
SRC=${RLT_SOURCE:-https://github.com/thinkthoughts/rlt}
OXI=${RLT_SDK_OXILEAN_VERIFY:-}
OXIP=${RLT_SDK_OXILEAN_PROVENANCE:-}
NPIN=${RLT_SDK_NANODA_PINNED:-}
NPAT=${RLT_SDK_NANODA_PATCHED:-}
unset RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PINNED RLT_SDK_NANODA_PATCHED RLT_SDK_NANODA_PERDECL \
      RLT_SDK_HOME RLT_SDK_RLT_ROOT RLT_SDK_RLT_BIN RLT_RV_RLT_ROOT RLT_RV_RLT_BIN RLT_RV_AUDIT_ROOT RLT_RV_OUTCOMES_SPEC PYTHONPATH 2>/dev/null || true
L="$OUT/logs"; mkdir -p "$L"
printf 'gate\tstage\tstatus\tdetail\n' > "$OUT/steps.tsv"
printf 'stage\ttest\treason\n' > "$OUT/skips.tsv"
step() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" >> "$OUT/steps.tsv"; echo "$1 $2: $3 — $4"; }
check() { # GATE STAGE LOG DETAIL COMMAND...
  g=$1; n=$2; log="$L/$3"; d=$4; shift 4
  if "$@" > "$log" 2>&1; then step "$g" "$n" PASS "$d"; else step "$g" "$n" FAIL "see logs/$(basename "$log")"; return 1; fi
}
tests() { # GATE STAGE MODULES... : unittest with counts; skips are recorded by name and reason
  g=$1; n=$2; shift 2
  PYTHONPATH=src "$PY" -m unittest "$@" -v > "$L/$n.log" 2>&1; c=$?
  counts "$g" "$n" "$L/$n.log" $c
}
counts() {
  ran=$(sed -n 's/^Ran \([0-9]*\) tests\{0,1\} .*/\1/p' "$3" | tail -n 1)
  grep -E " \.\.\. skipped " "$3" | sed "s/^\(.*\) \.\.\. skipped \(.*\)$/$2\t\1\t\2/" >> "$OUT/skips.tsv"
  sk=$(grep -cE " \.\.\. skipped " "$3" || true)
  if [ "$4" -eq 0 ] && [ "${ran:-0}" -gt 0 ]; then step "$1" "$2" PASS "$ran ran, $((ran - sk)) passed, 0 failed, $sk skipped"
  else step "$1" "$2" FAIL "${ran:-0} ran, $(grep -cE '^(FAIL|ERROR): ' "$3" || true) failed or in error, $sk skipped; see logs/$(basename "$3")"; fi
}

# ---- identities ---------------------------------------------------------------------------------
HEAD=$(git rev-parse HEAD)
{ echo "rlt-rv $HEAD"; echo "tree $(git rev-parse 'HEAD^{tree}')"; echo "user $(id -un) uid $(id -u)"; uname -srm
  sed -n 's/^PRETTY_NAME=//p' /etc/os-release; "$PY" --version; git --version; rustc --version; cargo --version
  [ -z "$OXI" ] || sha256sum "$OXI"; } > "$OUT/identities.txt" 2>&1
cat "$OUT/identities.txt"
[ "$(id -u)" -ne 0 ] && step G6 non-root PASS "uid $(id -u)" || step G6 non-root NOT_RUN "running as root; the registered acceptance runs as an ordinary user"

# ---- G1 -----------------------------------------------------------------------------------------
[ -z "$(git status --porcelain)" ] && step G1 clean-checkout PASS "no modified or untracked file" || step G1 clean-checkout FAIL "the checkout differs from $HEAD"
if [ -n "$CANDIDATE" ]; then
  [ "$HEAD" = "$CANDIDATE" ] && step G1 candidate PASS "$HEAD" || step G1 candidate FAIL "checked out $HEAD, expected $CANDIDATE"
fi
a=1; for c in $BASE $CORR $REG; do git merge-base --is-ancestor $c HEAD 2>/dev/null || a=0; done
[ $a = 1 ] && step G1 ancestry PASS "descends from baseline a87d30e, correspondence 8af8d0f, registration 1a93c6b" || step G1 ancestry FAIL "an accepted commit is not an ancestor (or the clone is shallow)"
KEPT="formal examples spec/verification-outcomes.json spec/history src/rlt_rv/formal src/rlt_rv/compare src/rlt_rv/engines src/rlt_rv/outcomes.py src/rlt_rv/semantics.py src/rlt_rv/reconcile.py src/rlt_rv/__init__.py src/rlt_rv/backends/oxilean.py src/rlt_rv/backends/lean_export.py sdk/src/rlt_sdk/client.py sdk/src/rlt_sdk/discovery.py sdk/src/rlt_sdk/_process.py sdk/src/rlt_sdk/demos docs/RLT-RV-004.md docs/RLT-RV-005.md docs/RLT-RV-005-INDEPENDENT-ACCEPTANCE.md docs/RLT-OXI-001.md docs/INTEGRATED-ACCEPTANCE-001.md"
# shellcheck disable=SC2086
check G1 unchanged-since-baseline unchanged.log "evidence, kernels' drivers, specification, sandbox, adapters: byte-identical to a87d30e" git diff --exit-code --stat $BASE HEAD -- $KEPT
check G1 registrations-kept registrations.log "SDK-002, SDK-003 and installation records as at 1a93c6b" git diff --exit-code $REG HEAD -- docs/RLT-SDK-002-REGISTRATION.md docs/RLT-SDK-003-REGISTRATION.md docs/RLT-SDK-PERMANENT-INSTALL-001.md
tests G1 pins-and-references tests.test_preservation

# ---- G2, G3 -------------------------------------------------------------------------------------
tests G2 correspondence-controls tests.test_declaration_correspondence tests.test_correspondence_result
tests G3 outcomes-and-scope tests.test_outcome_spec tests.test_nanoda_regression.EvidenceBasis tests.test_correspondence_result.Outcomes
tests G5 nanoda-identity-controls tests.test_nanoda_regression.Identity tests.test_nanoda_regression.Regression tests.test_nanoda_regression.Vendored

# ---- RLT at its three pins, fetched once ----------------------------------------------------------
rlt_sources() {
  set -e
  git init -q --bare "$OUT/rlt.git"
  for p in $P3 $P4 $PS; do git -C "$OUT/rlt.git" fetch -q --depth 1 "$SRC" "$p:refs/heads/pin-$(echo "$p" | cut -c1-7)"; done
  for p in $P3 $P4; do
    d="$OUT/rlt-$(echo "$p" | cut -c1-7)"
    git init -q "$d"; git -C "$d" fetch -q --depth 1 "$OUT/rlt.git" "$p"; git -C "$d" -c advice.detachedHead=false checkout -q FETCH_HEAD
    [ "$(git -C "$d" rev-parse HEAD)" = "$p" ]
    (cd "$d" && cargo build -q --release --locked)
    sha256sum "$d/target/release/rlt"
  done
}
(rlt_sources) > "$L/rlt-sources.log" 2>&1; c=$?   # run on its own: `set -e` has no effect inside an && list
[ $c -eq 0 ] && step G1 rlt-kernels PASS "58f1d40 and 5b89f97 built; 06763c7 fetched" || step G1 rlt-kernels FAIL "see logs/rlt-sources.log"

# ---- G6 regression with every optional backend absent; G4 -----------------------------------------
replay() { RLT_RV_RLT_ROOT="$OUT/rlt-58f1d40" RLT_RV_AUDIT_ROOT="$OUT/rlt-5b89f97" PYTHON="$PY" sh scripts/replay.sh; }
check G6 kernel-replay replay.log "scripts/replay.sh: both kernels, formal artifacts, semantics workspace, Euler workspace, RV-004" replay
full() { RLT_RV_RLT_ROOT="$OUT/rlt-58f1d40" RLT_RV_AUDIT_ROOT="$OUT/rlt-5b89f97" tests "$1" "$2" discover -s tests -t .; }
full G6 regression-backends-absent
rv004() {
  PYTHONPATH=src "$PY" -m rlt_rv compare run examples/rv004-synthetic/experiment.json --out "$OUT/rv004" --allow-exec --rlt-root "$OUT/rlt-5b89f97" &&
  PYTHONPATH=src "$PY" -m rlt_rv compare verify "$OUT/rv004" &&
  grep -q "\"assessment_sha256\": \"$RV004\"" "$OUT/rv004/assessment.json"
}
check G4 rv004-digest rv004.log "assessment $RV004" rv004
consent() { # exit 2, INVALID, and no case in the record
  PYTHONPATH=src "$PY" -m rlt_rv compare run examples/rv004-synthetic/experiment.json --out "$OUT/rv004-noconsent" --rlt-root "$OUT/rlt-5b89f97"
  [ $? -eq 2 ] && grep -q '"status": "INVALID"' "$OUT/rv004-noconsent/assessment.json" && ! grep -q '"cases"' "$OUT/rv004-noconsent/assessment.json"
}
check G4 trusted-fixture-consent consent.log "without --allow-exec the subject is not run" consent

# ---- G6 distribution and installation -------------------------------------------------------------
dist() { # in its own environment: the system interpreter may lack pip. `wheels` is what an offline installation needs
  "$PY" -m venv "$OUT/tools" && PYTHON="$OUT/tools/bin/python" && export PYTHON &&
  sh sdk/scripts/build-dist.sh "$OUT/dist" && sh sdk/scripts/build-dist.sh "$OUT/dist2" && cmp "$OUT/dist/SHA256SUMS" "$OUT/dist2/SHA256SUMS" && rm -rf "$OUT/dist2" &&
  mkdir "$OUT/wheels" && cp "$OUT"/dist/*.whl "$OUT/wheels/" && "$PYTHON" -m pip download -q --disable-pip-version-check -d "$OUT/wheels" pyyaml
}
check G6 reproducible-wheels dist.log "two builds identical; digests in dist/SHA256SUMS" dist
sdkacc() { sh sdk/scripts/acceptance.sh --python "$PY" --rlt-source "$OUT/rlt.git" "$@"; }
sdkstep() { # STAGE ARGS...
  n=$1; shift
  if sdkacc "$@" > "$L/$n.log" 2>&1; then step G6 "$n" PASS "$(sed -n 's/^  ok  \(SDK tests:.*\)$/\1/p' "$L/$n.log"); $(sed -n 's/^== SDK ACCEPTANCE: //p' "$L/$n.log")"
  else step G6 "$n" FAIL "see logs/$n.log"; fi
  sed -n "s/^  SKIP \(.*\) \.\.\. skipped \(.*\)$/$n\t\1\t\2/p" "$L/$n.log" >> "$OUT/skips.tsv"
}
sdkstep sdk-backends-absent
offline() { # no network from the first step: wheels, local RLT, cached crates
  set -e
  P="$OUT/offline"; mkdir -p "$P"
  unshare -rn sh sdk/scripts/install.sh --prefix "$P/prefix" --bin-dir "$P/bin" --python "$PY" --wheels "$OUT/wheels" --rlt-source "$OUT/rlt.git" --cargo-offline
  grep -q "\"source_commit\": \"$HEAD\"" "$P/prefix/install.json"
  grep -q '"generated_certificates": true' "$P/prefix/install.json"
  RLT_SDK_HOME="$P/prefix" unshare -rn "$P/bin/rlt-sdk" demo all
  RLT_SDK_HOME="$P/prefix" unshare -rn "$P/bin/rlt-sdk" correspond "$ROOT"/sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson "$ROOT"/sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson --profile strict
  touch "$P/bin/unrelated"
  sh "$P/prefix/uninstall.sh"
  [ ! -e "$P/prefix" ] && [ ! -e "$P/bin/rlt-sdk" ] && [ ! -e "$P/bin/rlt-rv" ] && [ -e "$P/bin/unrelated" ]
}
if unshare -rn true 2>/dev/null; then
  (offline) > "$L/offline-install.log" 2>&1; c=$?
  [ $c -eq 0 ] && step G6 offline-install PASS "installed with generated certificates, demonstrated and uninstalled with no network; unrelated file kept" || step G6 offline-install FAIL "see logs/offline-install.log"
else step G6 offline-install NOT_RUN "unshare -rn is unavailable on this host"; fi

# ---- optional backends, each by explicit identity --------------------------------------------------
if [ "$BUILD_NANODA" = 1 ]; then
  for v in pinned patched-candidate; do
    PYTHON="$PY" check G5 "build-nanoda-$v" "build-nanoda-$v.log" "backends/nanoda/build.sh $v" sh backends/nanoda/build.sh $v "$OUT/nanoda-$v"
  done
  NPIN="$OUT/nanoda-pinned/rlt-oxi-nanoda-perdecl"; NPAT="$OUT/nanoda-patched-candidate/rlt-oxi-nanoda-perdecl"
fi
OXIOK=0
if [ -n "$OXI" ]; then
  export RLT_SDK_OXILEAN_VERIFY="$OXI"; [ -z "$OXIP" ] || export RLT_SDK_OXILEAN_PROVENANCE="$OXIP"
  oxid() { PYTHONPATH=src:sdk/src "$PY" -c 'from rlt_sdk.lean_backends import oxilean_status as s; s=s(); print(s.detail); raise SystemExit(0 if s.available else 1)'; }
  check G3 oxilean-identity oxilean.log "executable held to its build provenance and the SDK pins" oxid && OXIOK=1
fi
regress() { PYTHONPATH=src:sdk/src "$PY" -m rlt_sdk lean nanoda-regression --variant "$1" --nanoda "$2" --out "$OUT/nanoda-$1.json"; }
for v in pinned patched-candidate; do
  [ $v = pinned ] && { exe=$NPIN; d="execution ERROR reproduced, no verdict"; } || { exe=$NPAT; d="indexed projections checked, malformed ones rejected (research candidate)"; }
  if [ -z "$exe" ]; then step G5 "nanoda-$v" NOT_RUN "no $v build given (--build-nanoda, or RLT_SDK_NANODA_PINNED / RLT_SDK_NANODA_PATCHED)"; continue; fi
  check G5 "nanoda-$v" "nanoda-$v.log" "$d" regress $v "$exe"
done
cross() { for x in "pinned $NPAT" "patched-candidate $NPIN"; do set -- $x; PYTHONPATH=src:sdk/src "$PY" -m rlt_sdk lean nanoda-regression --variant "$1" --nanoda "$2"; [ $? -eq 2 ] || return 1; done; }
if [ -n "$NPIN" ] && [ -n "$NPAT" ]; then check G5 nanoda-never-interchanged cross.log "each build refused under the other's name" cross
else step G5 nanoda-never-interchanged NOT_RUN "needs both builds"; fi
if [ $OXIOK = 1 ] && [ -n "$NPIN" ] && [ -n "$NPAT" ]; then
  export RLT_SDK_NANODA_PINNED="$NPIN" RLT_SDK_NANODA_PATCHED="$NPAT"
  full G6 regression-backends-present
  sdkstep sdk-backends-present --no-skips
else
  step G6 regression-backends-present NOT_RUN "needs OxiLean and both Nanoda builds"
  step G6 sdk-backends-present NOT_RUN "needs OxiLean and both Nanoda builds"
fi

# ---- G7 -----------------------------------------------------------------------------------------
"$PY" - "$OUT" "$HEAD" <<'PY'
import csv, hashlib, json, sys
from pathlib import Path
out, head = Path(sys.argv[1]), sys.argv[2]
rows = list(csv.DictReader(open(out / "steps.tsv"), delimiter="\t"))
skips = list(csv.DictReader(open(out / "skips.tsv"), delimiter="\t"))
gates = {}
for r in rows:
    gates.setdefault(r["gate"], []).append(r["status"])
verdict = lambda s: "FAIL" if "FAIL" in s else "INCOMPLETE" if "NOT_RUN" in s else "PASS"
g = {k: verdict(gates.get(k, ["NOT_RUN"])) for k in ("G1", "G2", "G3", "G4", "G5", "G6")}
g["G7"] = "PASS" if rows and all(r["status"] in ("PASS", "FAIL", "NOT_RUN") for r in rows) else "FAIL"
doc = {"format": "rlt-sdk-003/acceptance/1", "candidate": head, "result": verdict(list(g.values()) if "INCOMPLETE" not in g.values()
       else [("NOT_RUN" if v == "INCOMPLETE" else v) for v in g.values()]), "gates": g, "stages": rows,
       "skipped_tests": skips, "counts": {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "NOT_RUN")}}
(out / "summary.json").write_text(json.dumps(doc, indent=1) + "\n")
keep = sorted(p for p in [*out.glob("*.*"), *(out / "logs").iterdir(), *(out / "dist").glob("*"), *(out / "rv004").glob("assessment.*")]
              if p.is_file() and p.name != "SHA256SUMS" or p.parent.name == "dist" and p.is_file())
(out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}\n" for p in keep))
print("\ngates: " + "  ".join(f"{k} {v}" for k, v in g.items()))
print(f"stages: {doc['counts']}; skipped tests: {len(skips)} (skips.tsv)")
print(f"RLT-SDK-003 ACCEPTANCE: {doc['result']} ({head})")
sys.exit({"PASS": 0, "FAIL": 1, "INCOMPLETE": 3}[doc["result"]])
PY
