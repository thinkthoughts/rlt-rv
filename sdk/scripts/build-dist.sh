#!/bin/sh
# Reproducible developer-preview distribution of rlt-rv and rlt-sdk (pure-Python wheels and sdists).
#
#   sh sdk/scripts/build-dist.sh OUT_DIR
#
# SOURCE_DATE_EPOCH is the rlt-rv commit time, so two builds of the same commit with the same
# Python and setuptools produce byte-identical wheels; OUT_DIR/SHA256SUMS records them. The build
# backend (setuptools) comes from the package index unless it is already installed
# (RLT_SDK_NO_BUILD_ISOLATION=1 uses the installed one). The RLT executable is not part of these
# artifacts: it is built from pinned sources by install.sh (prebuilt binaries are not distributed
# in this preview). Nothing is published.
set -eu
OUT=${1:?usage: build-dist.sh OUT_DIR}
HERE=$(cd "$(dirname "$0")" && pwd)
SDK=$(cd "$HERE/.." && pwd)
RV=$(cd "$SDK/.." && pwd)
PY=${PYTHON:-python3}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
SOURCE_DATE_EPOCH=$(git -C "$RV" log -1 --format=%ct 2>/dev/null || echo 315532800)
export SOURCE_DATE_EPOCH PYTHONHASHSEED=0
ISO=""
[ "${RLT_SDK_NO_BUILD_ISOLATION:-0}" = 1 ] && ISO=--no-build-isolation
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
for src in "$RV" "$SDK"; do
  # build from a clean copy so stale build/ and *.egg-info directories cannot leak in
  name=$(basename "$src")
  mkdir -p "$W/$name"
  (cd "$src" && git ls-files -z . 2>/dev/null | xargs -0 -I{} cp --parents {} "$W/$name/") \
    || cp -r "$src/." "$W/$name/"
  [ "$src" = "$RV" ] && rm -rf "$W/$name/sdk"
  "$PY" -m pip wheel -q --disable-pip-version-check --no-deps $ISO -w "$OUT" "$W/$name"
done
(cd "$OUT" && sha256sum *.whl > SHA256SUMS && cat SHA256SUMS)
echo "SOURCE_DATE_EPOCH=$SOURCE_DATE_EPOCH"
