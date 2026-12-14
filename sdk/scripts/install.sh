#!/bin/sh
# RLT SDK developer-preview installer (RLT-SDK-001). No root privileges; nothing outside PREFIX and BIN_DIR.
#
#   sh sdk/scripts/install.sh [options]          (run from an rlt-rv checkout)
#
#   --prefix DIR       installation directory          (default ~/.local/share/rlt-sdk)
#   --bin-dir DIR      where the rlt-sdk command goes   (default ~/.local/bin)
#   --rlt-source SRC   git repository holding the pinned RLT commit: a local path for offline
#                      installation, or a URL          (default https://github.com/thinkthoughts/rlt)
#   --wheels DIR       install rlt-rv and rlt-sdk from wheels in DIR with no package index
#                      (offline; build them with sdk/scripts/build-dist.sh)
#   --cargo-offline    pass --offline to cargo (needs the crates already in ~/.cargo)
#   --python PY        Python >= 3.10 to use           (default python3)
#   --skip-lib         do not materialize the generated certificates the theorem library cites
#                      (they need PyYAML: taken from PY, else installed into the venv, from --wheels
#                      when offline; skipped with a note when unavailable)
#
# Steps: preflight; RLT at the pinned commit; cargo build --release --locked; generated
# certificates checked against their pinned manifests; a virtual environment with rlt-rv and
# rlt-sdk; install.json recording every identity and every file placed outside PREFIX;
# `rlt-sdk doctor` run offline. Uninstall: sh PREFIX/uninstall.sh
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SDK=$(cd "$HERE/.." && pwd)
RV=$(cd "$SDK/.." && pwd)
PREFIX="$HOME/.local/share/rlt-sdk"
BIN_DIR="$HOME/.local/bin"
SRC=https://github.com/thinkthoughts/rlt
WHEELS=""
CARGO_OFFLINE=""
PY=python3
LIB=1
while [ $# -gt 0 ]; do
  case $1 in
    --prefix) PREFIX=$2; shift 2 ;;
    --bin-dir) BIN_DIR=$2; shift 2 ;;
    --rlt-source) SRC=$2; shift 2 ;;
    --wheels) WHEELS=$(cd "$2" && pwd); shift 2 ;;
    --cargo-offline) CARGO_OFFLINE=--offline; shift ;;
    --python) PY=$2; shift 2 ;;
    --skip-lib) LIB=0; shift ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) echo "install: unknown option $1" >&2; exit 64 ;;
  esac
done
say() { printf '\n== %s\n' "$*"; }
die() { echo "install: $*" >&2; exit 1; }

PIN=$(sed -n 's/^RLT_COMMIT = "\([0-9a-f]\{40\}\)"$/\1/p' "$SDK/src/rlt_sdk/_pins.py")
TOOLCHAIN=$(sed -n 's/^RLT_TOOLCHAIN = "\(.*\)"$/\1/p' "$SDK/src/rlt_sdk/_pins.py")
[ -n "$PIN" ] || die "cannot read the RLT pin from $SDK/src/rlt_sdk/_pins.py"

say "preflight"
[ "$(id -u)" -ne 0 ] || echo "note: running as root is not needed; the installation is per user"
case "$(uname -s) $(uname -m)" in
  "Linux x86_64") echo "platform: Linux x86_64 (supported)" ;;
  *) echo "platform: $(uname -s) $(uname -m) is not a tested platform; continuing" ;;
esac
"$PY" -c 'import sys, venv; assert sys.version_info >= (3, 10)' 2>/dev/null \
  || die "Python >= 3.10 with the venv module is required (--python PY); on Debian/Ubuntu: apt install python3-venv"
command -v git > /dev/null || die "git is required (to fetch and identify the pinned RLT sources)"
command -v cargo > /dev/null || die "cargo is required: install Rust with rustup (https://rustup.rs); toolchain $TOOLCHAIN is selected by RLT's rust-toolchain.toml"
command -v sha256sum > /dev/null || die "sha256sum (coreutils) is required"
[ -e "$PREFIX/install.json" ] && die "$PREFIX already holds an installation; run sh $PREFIX/uninstall.sh first"
mkdir -p "$PREFIX" "$BIN_DIR"
PREFIX=$(cd "$PREFIX" && pwd)
BIN_DIR=$(cd "$BIN_DIR" && pwd)
echo "prefix $PREFIX; commands in $BIN_DIR; RLT pin $PIN from $SRC"

say "RLT sources at $PIN"
git init -q "$PREFIX/rlt"
git -C "$PREFIX/rlt" fetch -q --depth 1 "$SRC" "$PIN" || die "cannot fetch $PIN from $SRC (offline: --rlt-source PATH to a clone that has it)"
git -C "$PREFIX/rlt" -c advice.detachedHead=false checkout -q FETCH_HEAD
HEAD=$(git -C "$PREFIX/rlt" rev-parse HEAD)
[ "$HEAD" = "$PIN" ] || die "fetched $HEAD, pinned $PIN"
echo "RLT $HEAD"

say "build RLT (cargo build --release --locked $CARGO_OFFLINE)"
(cd "$PREFIX/rlt" && cargo build -q --release --locked $CARGO_OFFLINE) || die "RLT build failed (toolchain $TOOLCHAIN; offline builds need --cargo-offline and cached crates)"
BIN="$PREFIX/rlt/target/release/rlt"
BIN_SHA=$(sha256sum "$BIN" | cut -d' ' -f1)
RUSTC=$(cd "$PREFIX/rlt" && rustc --version 2>/dev/null || echo unknown)
echo "rlt executable sha256 $BIN_SHA ($RUSTC)"

say "Python environment"
"$PY" -m venv "$PREFIX/venv"
VPY="$PREFIX/venv/bin/python"
if [ -n "$WHEELS" ]; then
  "$VPY" -m pip install -q --disable-pip-version-check --no-index --find-links "$WHEELS" rlt-sdk \
    || die "cannot install from $WHEELS"
else
  "$VPY" -m pip install -q --disable-pip-version-check "$RV" "$SDK" || die "pip install failed (offline: --wheels DIR)"
fi
"$PREFIX/venv/bin/rlt-sdk" --version

if [ "$LIB" = 1 ]; then
  say "generated certificates cited by the theorem library (checked against pinned manifests)"
  # RLT's generators read YAML. Use a Python that has PyYAML; otherwise add it to the SDK's
  # environment (from --wheels when offline). Without it the library certificates are skipped,
  # and `rlt-sdk doctor --verify-lib` reports how to materialize them later.
  GENPY=""
  if "$PY" -c 'import yaml' 2>/dev/null; then GENPY=$PY
  elif "$VPY" -c 'import yaml' 2>/dev/null; then GENPY=$VPY
  else
    if [ -n "$WHEELS" ]; then
      "$VPY" -m pip install -q --disable-pip-version-check --no-index --find-links "$WHEELS" pyyaml 2>/dev/null && GENPY=$VPY
    else
      "$VPY" -m pip install -q --disable-pip-version-check pyyaml 2>/dev/null && GENPY=$VPY
    fi
    [ -n "$GENPY" ] && echo "PyYAML installed into $PREFIX/venv (needed by RLT's certificate generators)"
  fi
  if [ -z "$GENPY" ]; then
    echo "note: PyYAML unavailable; generated library certificates skipped (proofs, audits and comparisons do not need them)"
    LIB=0
  else
    for g in rlt006 rlt007s1 rlt007s4; do
      (cd "$PREFIX/rlt" && "$GENPY" "scripts/gen-$g.py" "$BIN" --materialize-only > /dev/null) \
        || die "RLT generator scripts/gen-$g.py failed"
      (cd "$PREFIX/rlt" && sha256sum -c --quiet "tests/$g/manifest.sha256") || die "tests/$g/gen does not match its manifest"
      echo "tests/$g/gen: matches manifest"
    done
  fi
fi

say "links and manifest"
LINKS=""
for c in rlt-sdk rlt-rv; do
  t="$BIN_DIR/$c"
  if [ -e "$t" ] && [ ! -L "$t" ]; then
    echo "note: $t exists and is not a link; leaving it (use $PREFIX/venv/bin/$c)"
    continue
  fi
  ln -sf "$PREFIX/venv/bin/$c" "$t"
  LINKS="$LINKS $t"
done
cp "$HERE/uninstall.sh" "$PREFIX/uninstall.sh"
RV_COMMIT=$(git -C "$RV" rev-parse HEAD 2>/dev/null || echo unknown)
RV_CLEAN=$( [ -z "$(git -C "$RV" status --porcelain --untracked-files=no 2>/dev/null)" ] && echo true || echo false)
"$VPY" - "$PREFIX" "$BIN" "$BIN_SHA" "$PIN" "$SRC" "$RUSTC" "$RV_COMMIT" "$RV_CLEAN" "$LIB" $LINKS <<'EOF'
import json, sys, platform, datetime
prefix, binary, sha, pin, src, rustc, rv_commit, rv_clean, lib, *links = sys.argv[1:]
import rlt_rv, rlt_sdk
doc = {"format": "rlt-sdk/install/1", "sdk": rlt_sdk.__version__, "prefix": prefix,
       "rlt": {"root": prefix + "/rlt", "commit": pin, "source": src, "binary": binary, "binary_sha256": sha,
               "rustc": rustc, "generated_certificates": lib == "1"},
       "rlt_rv": {"version": rlt_rv.__version__, "source_commit": rv_commit, "source_tracked_clean": rv_clean == "true"},
       "python": {"venv": prefix + "/venv", "version": platform.python_version()},
       "links": links, "platform": f"{platform.system()} {platform.machine()}"}
open(prefix + "/install.json", "w").write(json.dumps(doc, indent=2) + "\n")
print("wrote", prefix + "/install.json")
EOF

say "doctor (offline)"
"$PREFIX/venv/bin/rlt-sdk" doctor || die "doctor reports a failure (installation kept for inspection; sh $PREFIX/uninstall.sh removes it)"
case ":$PATH:" in *":$BIN_DIR:"*) ;; *) echo "note: add $BIN_DIR to PATH" ;; esac
say "RLT SDK INSTALLED ($PREFIX)"
