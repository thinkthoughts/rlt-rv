#!/usr/bin/env bash
# RLT-OXI-HTT-001: matched Mathlib comparator only.
set -euo pipefail
umask 077
test "$(id -u)" != 0
P="$HOME/.elan/toolchains/leanprover--lean4---v4.37.0-rc1"
OXI="$HOME/rlt-sdk-004b-c1.PxNnz7/oxilean/target/release/oxilean-verify"
export ELAN_TOOLCHAIN=leanprover/lean4:v4.37.0-rc1
export LEAN_SYSROOT="$P"
export PATH="$P/bin:$HOME/.elan/bin:/usr/local/bin:/usr/bin:/bin"
unset LEAN_PATH
W=$(mktemp -d "$HOME/rlt-oxi-htt-stage2.XXXXXX")
E="$W/evidence"
M="$W/mathlib"
mkdir "$E"
export MATHLIB_CACHE_DIR="$W/cache"
echo "WORKSPACE=$W"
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
  printf '%q ' "$@" > "$E/$label.command"; echo >> "$E/$label.command"
  "$@" > "$E/$label.log" 2>&1 || rc=$?
  printf '%s\t%s\n' "$label" "$rc" | tee -a "$E/exits.tsv"
  printf '%s\n' "$rc" > "$E/$label.exit"
}
expect() {
  if [[ "$(cat "$E/$1.exit")" != "$2" ]]; then
    echo "STOP: $1 expected $2, actual $(cat "$E/$1.exit")"
    tail -25 "$E/$1.log"
    exit 2
  fi
}
disk() {
  df -h "$W"
  if (( $(df -Pk "$W" | awk 'NR==2 {print $4}') < $1 * 1024 * 1024 )); then
    echo "BLOCKED: less than $1 GiB available"
    exit 2
  fi
}
{ date -u; uname -a; df -h "$W"; free -h; } > "$E/environment.txt"
disk 12
test "$(lean --print-prefix)" = "$P"
run lean-version lean --version; expect lean-version 0
grep -F '0b77e12952ad39077d80d8bd6b66d601f225c321' "$E/lean-version.log"
printf '%s  %s\n' \
  d42bdbe506509e88ecadfef183c0df6f55ddb4dd0c7a9933cb224000c0688490 "$P/bin/lean" \
  4f5226680a15811444273975284fcb78cf7f8e6af7afa6312ab41a5b945b8542 "$P/bin/leanexport" \
  47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575 "$OXI" \
  | tee "$E/binary-pins.sha256" | sha256sum -c -
run clone timeout 600 git clone --depth 1 --branch v4.37.0-rc1 \
  https://github.com/leanprover-community/mathlib4.git "$M"
expect clone 0
cd "$M"
git rev-parse HEAD > "$E/mathlib-commit.txt"
test "$(cat "$E/mathlib-commit.txt")" = 31ce06eaadf4a200c0e1407c5f10953cf606b8f8
test "$(cat lean-toolchain)" = "$ELAN_TOOLCHAIN"
F="Mathlib/CategoryTheory/Limits/Shapes/BinaryProducts/BinaryProducts"
MOD="Mathlib.CategoryTheory.Limits.Shapes.BinaryProducts.BinaryProducts"
TARGET="CategoryTheory.Limits.coprod.functor._proof_8"
git hash-object "$F.lean" > "$E/source-blob.txt"
test "$(cat "$E/source-blob.txt")" = 804a375144caadc149447b9f3ff1f5c1bfb8ca85
sha256sum lean-toolchain lakefile.lean lake-manifest.json "$F.lean" > "$E/source-inputs.sha256"
cp lake-manifest.json "$E/lake-manifest.json"
run cache timeout 1800 lake exe cache get "$MOD"
expect cache 0
disk 5
run dependency-pins python3 -c '
import json, subprocess, pathlib
m=json.load(open("lake-manifest.json"))
for p in m["packages"]:
    d=pathlib.Path(m["packagesDir"])/p["name"].strip("«»")
    a=subprocess.check_output(["git","-C",str(d),"rev-parse","HEAD"],text=True).strip()
    print(p["name"],p["rev"],a)
    assert a==p["rev"], p["name"]
'
expect dependency-pins 0
git diff --exit-code HEAD -- "$F.lean"
OBJ="$M/.lake/build/lib/lean/$F.olean"
test -f "$OBJ"
# Preserve cached output hashes, then remove only the affected module artifacts
# from this new disposable checkout. Recompile the unchanged source.
find "$(dirname "$OBJ")" -maxdepth 1 -type f -name 'BinaryProducts.olean*' \
  -print0 | sort -z | xargs -0 sha256sum > "$E/cached-target.sha256"
find "$(dirname "$OBJ")" -maxdepth 1 -type f -name 'BinaryProducts.olean*' \
  -print -delete > "$E/removed-target.txt"
run native timeout 900 lake env lean --root="$M" -o "$OBJ" "$M/$F.lean"
expect native 0
test -f "$OBJ"
find "$(dirname "$OBJ")" -maxdepth 1 -type f -name 'BinaryProducts.olean*' \
  -print0 | sort -z | xargs -0 sha256sum > "$E/fresh-target.sha256"
git diff --exit-code HEAD -- "$F.lean"
rc=0
printf '%q ' timeout 600 lake env "$P/bin/leanexport" "$MOD" -- "$TARGET" > "$E/export.command"
echo >> "$E/export.command"
timeout 600 lake env "$P/bin/leanexport" "$MOD" -- "$TARGET" \
  > "$E/matched-root.ndjson" 2> "$E/export.log" || rc=$?
printf 'export\t%s\n' "$rc" | tee -a "$E/exits.tsv"
printf '%s\n' "$rc" > "$E/export.exit"
expect export 0
cd "$E"
head -1 matched-root.ndjson
python3 - <<'PY'
import json
with open("matched-root.ndjson") as f:
    m=json.loads(f.readline())["meta"]
assert m["lean"]=={"githash":"0b77e12952ad39077d80d8bd6b66d601f225c321","version":"4.37.0-rc1"}
assert m["exporter"]=={"name":"lean4export","version":"3.1.0"}
assert m["format"]["version"]=="3.1.0"
PY
disk 5
run matched-check timeout 600 "$OXI" --require-pinned-header --limits corpus \
  --quiet --no-color --json-full --json matched-root.json matched-root.ndjson
cat matched-check.log
# Preserve either outcome; do not assert that a matched acceptance or rejection
# is the expected outcome. Require that the actual named target is present.
case "$(cat matched-check.exit)" in
  0|1) ;;
  *) echo "BLOCKED: checker did not complete normally"; exit 2;;
esac
python3 - <<'PY'
import hashlib,json
d=json.load(open("matched-root.json"))
h=hashlib.sha256(open("matched-root.ndjson","rb").read()).hexdigest()
assert d["input"]["sha256"]==h
target=[x for x in d["decls"] if x["name"]=="CategoryTheory.Limits.coprod.functor._proof_8"]
assert len(target)==1, "Target absent from export"
print("TOTALS",d["totals"])
print("TARGET",target[0]["name"],target[0]["verdict"])
for r in d.get("rejected",[]):
    print("REJECTED",r["name"],hashlib.sha256(r["reason"].encode()).hexdigest())
PY
echo "Completed matched-version comparison; no final defect adjudication."
