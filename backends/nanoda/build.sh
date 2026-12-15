#!/bin/sh
# Build one variant of the optional Nanoda comparison engine from pinned sources (RLT-SDK-003).
#
#   sh backends/nanoda/build.sh pinned            OUT_DIR    nanoda_lib exactly as upstream publishes it at the pin
#   sh backends/nanoda/build.sh patched-candidate OUT_DIR    the same commit + the RLT-NANODA-001 candidate correction
#
# The variant is a required argument. The SDK installer never runs this script, and nothing selects the
# patched candidate on its own. OUT_DIR must hold no earlier build. It receives rlt-oxi-nanoda-perdecl and
# nanoda-provenance.json (variant, source commit and tree, patch, harness, toolchain, executable digest),
# which rlt_rv.backends.nanoda.identify() checks before the build is used.
#
# Needs git, python3, Rust 1.97.0 and network access to github.com and crates.io. NANODA_SOURCE=PATH takes
# nanoda_lib from a local clone that holds the pin. Writes only to OUT_DIR and a temporary directory.
set -eu
VARIANT=${1:-}
OUT=${2:-}
case $VARIANT in pinned|patched-candidate) ;; *) sed -n '2,15p' "$0" >&2; exit 64 ;; esac
[ -n "$OUT" ] || { sed -n '2,15p' "$0" >&2; exit 64; }
die() { echo "build-nanoda: $*" >&2; exit 1; }
HERE=$(cd "$(dirname "$0")" && pwd)
RV=$(cd "$HERE/../.." && pwd)
PY=${PYTHON:-python3}
EXE=rlt-oxi-nanoda-perdecl
(cd "$HERE" && sha256sum -c --quiet SHA256SUMS) || die "the harness or patch differs from its registered digest"
export RUSTUP_TOOLCHAIN="${RUSTUP_TOOLCHAIN:-1.97.0}"
rustc --version | grep -q '^rustc 1\.97\.0 ' || die "Rust 1.97.0 is required (rustup toolchain install 1.97.0)"
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
[ ! -e "$OUT/$EXE" ] && [ ! -e "$OUT/nanoda-provenance.json" ] || die "$OUT already holds a build"
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
pin() { PYTHONPATH="$RV/src" "$PY" -c "from rlt_rv.backends import nanoda as N; print($1)"; }
COMMIT=$(pin N.COMMIT)
TREE=$(pin "N.VARIANTS['$VARIANT']['nanoda_tree']")

git init -q "$W/nanoda"
git -C "$W/nanoda" fetch -q --depth 1 "${NANODA_SOURCE:-https://github.com/ammkrn/nanoda_lib}" "$COMMIT" || die "cannot fetch nanoda_lib $COMMIT"
git -C "$W/nanoda" -c advice.detachedHead=false checkout -q FETCH_HEAD
[ "$(git -C "$W/nanoda" rev-parse HEAD)" = "$COMMIT" ] || die "fetched another commit than $COMMIT"
[ "$VARIANT" = pinned ] || git -C "$W/nanoda" apply --index "$HERE"/patch/0001-*.patch || die "the candidate correction does not apply"
GOT=$(git -C "$W/nanoda" write-tree)
[ "$GOT" = "$TREE" ] || die "source tree $GOT differs from the registered $TREE"

# The harness is the same for both; its nanoda_lib dependency is this checked-out tree, its other crates the
# locked ones. The tree sits inside the harness workspace so that no build path enters the executable.
cp -r "$HERE/harness" "$W/harness"
mv "$W/nanoda" "$W/harness/nanoda_lib"
printf '\n[patch."https://github.com/ammkrn/nanoda_lib"]\nnanoda_lib = { path = "nanoda_lib" }\n' >> "$W/harness/Cargo.toml"
sed -i '/^source = "git+https:\/\/github.com\/ammkrn\/nanoda_lib/d' "$W/harness/Cargo.lock"
export RUSTFLAGS="--remap-path-prefix=$W=/build --remap-path-prefix=${CARGO_HOME:-$HOME/.cargo}=/cargo" CARGO_INCREMENTAL=0
(cd "$W/harness" && cargo build -q --release --locked) || die "cargo build failed"
cp "$W/harness/target/release/$EXE" "$OUT/$EXE"
PYTHONPATH="$RV/src" "$PY" - "$VARIANT" "$OUT" "$(rustc --version)" <<'PY'
import json, sys
from pathlib import Path
from rlt_rv.backends import nanoda as N
variant, out, rustc = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
exe = out / "rlt-oxi-nanoda-perdecl"
doc = {**N.expected_provenance(variant), "rustc": rustc, "executable_sha256": N.sha256_file(exe)}
(out / N.PROVENANCE_NAME).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
i = N.identify(exe)
print(f"{i.variant}: {i.executable} sha256 {i.executable_sha256}")
PY
