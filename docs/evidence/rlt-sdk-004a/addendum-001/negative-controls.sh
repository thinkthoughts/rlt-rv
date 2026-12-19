#!/bin/sh
# RLT-SDK-004A addendum 001: negative controls for reproduce-hardened.sh's own failure propagation.
#
#   sh docs/evidence/rlt-sdk-004a/addendum-001/negative-controls.sh WORKDIR KERNELS VPY
#
# KERNELS  a directory holding verified RLT checkouts rlt/, rv/ and audit/ (as reproduce-hardened.sh builds them)
# VPY      an interpreter with rlt-rv, rlt-sdk and rlt-studio installed from this commit
#
# Each control injects one fault into a fresh clone of this commit, a substitute interpreter, a kernel
# directory or a results file, runs the hardened procedure (or one of its checks), and requires the
# registered exit status: 1 for every fault, 2 for usage errors, 3 for a clean partial run. A control
# passes only when the observed status equals the expected one. Writes WORKDIR/controls.tsv.
# Exit 0 only when every control passes.
set -eu
[ $# -eq 3 ] || { sed -n '2,13p' "$0" >&2; exit 2; }
W=$1; KERNELS=$(cd "$2" && pwd); REALPY=$3
mkdir -p "$W"; W=$(cd "$W" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=$(cd "$HERE/../../../.." && pwd)
PY=${PYTHON:-python3}
REL=docs/evidence/rlt-sdk-004a/addendum-001
OUT=$W/controls.tsv
printf 'id\tdescription\texpected\tobserved\tresult\n' > "$OUT"
FAILED=0

clone() { # clone NAME -> path of a fresh clone of this commit
  rm -rf "$W/$1"
  git clone -q --no-hardlinks "$SRC" "$W/$1" 2>/dev/null
  git -C "$W/$1" -c advice.detachedHead=false checkout -q "$(git -C "$SRC" rev-parse HEAD)"
  git -C "$W/$1" config user.email controls@example.invalid
  git -C "$W/$1" config user.name controls
  echo "$W/$1"
}
work() { # fresh work directory with the verified kernels linked in
  rm -rf "$W/run-$1"; mkdir -p "$W/run-$1"; ln -s "$KERNELS" "$W/run-$1/kernel"; echo "$W/run-$1"
}
expect() { # expect ID EXPECTED DESCRIPTION -- command...
  id=$1 want=$2 desc=$3; shift 4
  set +e
  "$@" > "$W/$id.log" 2>&1
  got=$?
  set -e
  if [ "$got" -eq "$want" ]; then r=PASS; else r=FAIL; FAILED=1; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$desc" "$want" "$got" "$r" >> "$OUT"
  printf '%-6s %-4s expected %s observed %s  %s\n' "$id" "$r" "$want" "$got" "$desc"
}
hardened() { # hardened CLONE WORKDIR [VAR=VALUE ...]
  c=$1 w=$2; shift 2
  env PYTHON="$PY" "$@" sh "$c/$REL/reproduce-hardened.sh" "$w"
}

# ---------------------------------------------------------------- substitute interpreter
# The substitute passes everything to the real interpreter except the behaviour named by FAKE_MODE.
FAKE=$W/fake-python
cat > "$W/mutate.py" <<'EOF'
import json, sys
mode, out, rec = sys.argv[1:4]
doc = json.load(open(rec))
p = doc["probes"]
if mode == "mismatch":
    p[0]["outcome"] = "HANDLED" if p[0]["outcome"] != "HANDLED" else "BOUNDARY"
elif mode == "missing":
    del p[-1]
elif mode == "extra":
    p.append(dict(p[-1], id="P-999"))
elif mode == "duplicate":
    p[1] = dict(p[1], id=p[0]["id"])
elif mode == "skipped":
    p[-1]["outcome"] = "SKIPPED"
elif mode == "error":
    p[-1]["outcome"] = "PROBE_ERROR"
if mode not in ("summary",):
    doc["summary"] = {k: sum(x["outcome"] == k for x in p) for k in ("HANDLED", "DEFECT_REPRODUCED", "BOUNDARY", "SKIPPED", "PROBE_ERROR")}
else:
    doc["summary"]["HANDLED"] += 1
text = json.dumps(doc, indent=1)
if mode == "dupkey":
    text = text.replace('"format":', '"format": "x", "format":', 1)
if mode != "none":
    open(out, "w").write(text)
sys.exit(1 if mode == "error" else 0)
EOF
cat > "$FAKE" <<EOF
#!/bin/sh
case "\$*" in
  *"-m unittest"*)
    case "\${FAKE_MODE:-}" in
      suite-exit) echo "Ran 262 tests in 1.0s"; echo "FAILED (failures=1)"; exit 1 ;;
      suite-zero) echo "Ran 0 tests in 0.0s"; echo "OK"; exit 0 ;;
      suite-fewer) echo "Ran 261 tests in 1.0s"; echo "OK"; exit 0 ;;
      suite-failed-exit0) echo "FAIL: test_x (t.T)"; echo "Ran 262 tests in 1.0s"; echo "FAILED (failures=1)"; exit 0 ;;
    esac ;;
  *probes.py*)
    if [ -n "\${PROBE_MODE:-}" ]; then
      out=""; prev=""
      for a in "\$@"; do [ "\$prev" = "--out" ] && out=\$a; prev=\$a; done
      exec "$REALPY" -I "$W/mutate.py" "\$PROBE_MODE" "\$out" "$SRC/docs/evidence/rlt-sdk-004a/results/probe-results.json"
    fi ;;
esac
exec "$REALPY" "\$@"
EOF
chmod +x "$FAKE"

C=$(clone base)

# ---------------------------------------------------------------- usage and the clean partial run
expect NC-00 2 "no work directory given (usage)" -- env PYTHON="$PY" sh "$C/$REL/reproduce-hardened.sh"
expect NC-01 2 "unknown stage name" -- hardened "$C" "$(work 01)" RLT_004A_ONLY=everything
expect PC-01 3 "clean partial run (identity inventory kernels install) is reported as partial" -- \
  hardened "$C" "$(work p1)" RLT_004A_ONLY="identity inventory kernels install" RLT_004A_VPY="$REALPY"

# ---------------------------------------------------------------- failed test suites
for m in suite-exit:NC-02:"suite exits nonzero" suite-zero:NC-03:"suite runs zero tests and prints OK" \
         suite-fewer:NC-04:"suite runs fewer tests than registered" suite-failed-exit0:NC-05:"suite reports FAILED with exit 0"; do
  mode=${m%%:*}; rest=${m#*:}; id=${rest%%:*}; desc=${rest#*:}
  expect "$id" 1 "$desc" -- hardened "$C" "$(work "$id")" RLT_004A_ONLY="suites" RLT_004A_VPY="$FAKE" FAKE_MODE="$mode"
done

# ---------------------------------------------------------------- probe harness and comparison
for m in error:NC-06:"probe harness reports a probe error (exit 1)" none:NC-07:"probe harness exits 0 and writes no results" \
         mismatch:NC-08:"one outcome differs from the recorded run" missing:NC-09:"a probe ID is missing" \
         extra:NC-10:"an extra probe ID" duplicate:NC-11:"a duplicated probe ID" skipped:NC-12:"a probe is skipped" \
         summary:NC-13:"summary disagrees with the records" dupkey:NC-14:"results file has a duplicated JSON key"; do
  mode=${m%%:*}; rest=${m#*:}; id=${rest%%:*}; desc=${rest#*:}
  expect "$id" 1 "$desc" -- hardened "$C" "$(work "$id")" RLT_004A_ONLY="probes" RLT_004A_VPY="$FAKE" PROBE_MODE="$mode"
done

# ---------------------------------------------------------------- ancestry and accepted files
C2=$(clone orphan)
git -C "$C2" checkout -q --orphan rewritten && git -C "$C2" commit -q -m "same tree, no history"
expect NC-15 1 "history rewritten: registered commits are not ancestors" -- hardened "$C2" "$(work 15)" RLT_004A_ONLY=identity

C3=$(clone altered-src)
printf '\n# altered\n' >> "$C3/src/rlt_rv/reconcile.py"; git -C "$C3" commit -qam "alter accepted source"
expect NC-16 1 "accepted source file altered and committed" -- hardened "$C3" "$(work 16)" RLT_004A_ONLY=identity

C4=$(clone dirty)
printf '\n# altered\n' >> "$C4/sdk/src/rlt_sdk/workspace/core.py"
expect NC-17 1 "accepted source file altered, uncommitted" -- hardened "$C4" "$(work 17)" RLT_004A_ONLY=identity

C5=$(clone altered-evidence)
"$PY" - "$C5/docs/evidence/rlt-sdk-004a/results/probe-results.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); d["probes"][0]["outcome"] = "HANDLED"; json.dump(d, open(sys.argv[1], "w"), indent=1)
EOF
(cd "$C5" && { grep '^#' docs/evidence/rlt-sdk-004a/SHA256SUMS; grep -v '^#' docs/evidence/rlt-sdk-004a/SHA256SUMS | awk '{print $2}' | xargs sha256sum; } > /tmp/sums.$$ && mv /tmp/sums.$$ docs/evidence/rlt-sdk-004a/SHA256SUMS)
git -C "$C5" commit -qam "rewrite an original finding with a consistent inventory"
expect NC-18 1 "original audit evidence and its inventory rewritten consistently (identity)" -- hardened "$C5" "$(work 18)" RLT_004A_ONLY=identity
expect NC-19 1 "original audit evidence and its inventory rewritten consistently (inventory pin)" -- hardened "$C5" "$(work 19)" RLT_004A_ONLY=inventory

C6=$(clone registration)
printf '\nedited\n' >> "$C6/docs/RLT-SDK-004A-REGISTRATION.md"; git -C "$C6" commit -qam "edit registration"
expect NC-20 1 "registration edited after registration" -- hardened "$C6" "$(work 20)" RLT_004A_ONLY=identity

# ---------------------------------------------------------------- inventories (worktree faults, inventory stage alone)
C7=$(clone inv-altered); printf 'x' >> "$C7/docs/evidence/rlt-sdk-004a/baseline/baseline-sdk.txt"
expect NC-21 1 "an inventoried original evidence file altered" -- hardened "$C7" "$(work 21)" RLT_004A_ONLY=inventory
C8=$(clone inv-extra); printf 'x\n' > "$C8/docs/evidence/rlt-sdk-004a/results/unlisted.txt"
expect NC-22 1 "an unlisted file added to the original evidence" -- hardened "$C8" "$(work 22)" RLT_004A_ONLY=inventory
C9=$(clone inv-missing); rm "$C9/docs/evidence/rlt-sdk-004a/probes/probes.py"
expect NC-23 1 "an inventoried file removed" -- hardened "$C9" "$(work 23)" RLT_004A_ONLY=inventory
C10=$(clone inv-dup); grep -v '^#' "$C10/$REL/SHA256SUMS" | head -1 >> "$C10/$REL/SHA256SUMS"
expect NC-24 1 "a duplicated entry in the addendum inventory" -- hardened "$C10" "$(work 24)" RLT_004A_ONLY=inventory
C11=$(clone inv-addfile); printf 'x\n' > "$C11/$REL/unlisted.txt"
expect NC-25 1 "an unlisted file added to the addendum" -- hardened "$C11" "$(work 25)" RLT_004A_ONLY=inventory

# ---------------------------------------------------------------- reused kernel identities
mk() { d=$W/k-$1; rm -rf "$d"; mkdir -p "$d"; for k in rlt rv audit; do ln -s "$KERNELS/$k" "$d/$k"; done; echo "$d"; }
K=$(mk wrong); rm "$K/rlt"; ln -s "$KERNELS/rv" "$K/rlt"
w=$(work 26); rm "$w/kernel"; ln -s "$K" "$w/kernel"
expect NC-26 1 "reused kernel at the wrong commit" -- hardened "$C" "$w" RLT_004A_ONLY=kernels

K=$(mk dirty); rm "$K/rlt"; git clone -q --no-hardlinks "$KERNELS/rlt" "$K/rlt"; mkdir -p "$K/rlt/target/release"
cp "$KERNELS/rlt/target/release/rlt" "$K/rlt/target/release/rlt"; printf '\n' >> "$K/rlt/README.md"
w=$(work 27); rm "$w/kernel"; ln -s "$K" "$w/kernel"
expect NC-27 1 "reused kernel with a modified tracked file" -- hardened "$C" "$w" RLT_004A_ONLY=kernels

K=$(mk subst); rm "$K/rlt"; git clone -q --no-hardlinks "$KERNELS/rlt" "$K/rlt"; mkdir -p "$K/rlt/target/release"
printf '#!/bin/sh\nexit 0\n' > "$K/rlt/target/release/rlt"; chmod +x "$K/rlt/target/release/rlt"
w=$(work 28); rm "$w/kernel"; ln -s "$K" "$w/kernel"
expect NC-28 1 "reused kernel with a substituted executable" -- hardened "$C" "$w" RLT_004A_ONLY=kernels

K=$(mk nogit); rm "$K/rlt"; mkdir -p "$K/rlt/target/release"; cp "$KERNELS/rlt/target/release/rlt" "$K/rlt/target/release/"
w=$(work 29); rm "$w/kernel"; ln -s "$K" "$w/kernel"
expect NC-29 1 "reused kernel directory that is not a git checkout" -- hardened "$C" "$w" RLT_004A_ONLY=kernels

# ---------------------------------------------------------------- installed packages
expect NC-30 1 "interpreter without the packages" -- hardened "$C" "$(work 30)" RLT_004A_ONLY=install RLT_004A_VPY="$PY"
STALE=$W/stale-venv
rm -rf "$STALE"; "$PY" -m venv "$STALE" >/dev/null
"$STALE/bin/python" -m pip install -q --disable-pip-version-check "$C" "$C/sdk" "$C/studio" > "$W/stale-pip.log" 2>&1
f=$("$STALE/bin/python" -c 'import rlt_rv.reconcile as m; print(m.__file__)'); printf '\n# stale\n' >> "$f"
expect NC-31 1 "installed package differs from the checkout" -- hardened "$C" "$(work 31)" RLT_004A_ONLY=install RLT_004A_VPY="$STALE/bin/python"

echo
if [ "$FAILED" -eq 0 ]; then echo "negative controls: all $(($(wc -l < "$OUT") - 1)) passed"; exit 0; fi
echo "negative controls: FAILED (see $OUT)"; exit 1
