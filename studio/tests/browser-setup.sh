#!/bin/sh
# Prepare Playwright and a headless Chromium below DIR, without root and without touching the system.
#
#   sh studio/tests/browser-setup.sh DIR [PYTHON]      then:  . DIR/environment
#
# Needs network access to the Python package index and Playwright's download host. Shared libraries a server lacks are
# taken from the distribution's own packages with `apt-get download` and unpacked below DIR (nothing is installed).
# RLT_STUDIO_CHROMIUM=PATH uses that browser and downloads none. Used by the tests only: Studio itself needs none of it.
set -eu
[ $# -ge 1 ] || { sed -n '2,9p' "$0" >&2; exit 64; }
mkdir -p "$1"; D=$(cd "$1" && pwd); PY=${2:-python3}
"$PY" -m venv "$D/venv"
"$D/venv/bin/python" -m pip install -q --disable-pip-version-check playwright==1.63.0
export PLAYWRIGHT_BROWSERS_PATH="$D/browsers"
EXE=${RLT_STUDIO_CHROMIUM:-}
if [ -z "$EXE" ]; then
  "$D/venv/bin/python" -m playwright install --only-shell chromium
  EXE=$(find "$D/browsers" -type f \( -name chrome-headless-shell -o -name headless_shell \) | head -n 1)
fi
[ -x "$EXE" ] || { echo "browser-setup: no browser executable" >&2; exit 1; }
LIBS="$D/libs/usr/lib/$(uname -m)-linux-gnu:$D/libs/lib/$(uname -m)-linux-gnu"
missing() { LD_LIBRARY_PATH="$LIBS" ldd "$EXE" $(find "$D/libs" -name '*.so*' -type f 2>/dev/null) 2>/dev/null | sed -n 's/^[[:space:]]*\([^ ]*\) => not found.*/\1/p' | sort -u; }
package() { # library -> package names, newest distribution first
  case $1 in
    libnss3.so|libnssutil3.so|libsmime3.so|libssl3.so) echo libnss3 ;; libnspr4.so|libplc4.so|libplds4.so) echo libnspr4 ;;
    libatk-1.0.so.0) echo libatk1.0-0t64 libatk1.0-0 ;; libatk-bridge-2.0.so.0) echo libatk-bridge2.0-0t64 libatk-bridge2.0-0 ;; libatspi.so.0) echo libatspi2.0-0t64 libatspi2.0-0 ;;
    libasound.so.2) echo libasound2t64 libasound2 ;; libgbm.so.1) echo libgbm1 ;; libdrm.so.2) echo libdrm2 ;; libcups.so.2) echo libcups2t64 libcups2 ;;
    libglib-2.0.so.0|libgobject-2.0.so.0|libgio-2.0.so.0|libgmodule-2.0.so.0) echo libglib2.0-0t64 libglib2.0-0 ;; libdbus-1.so.3) echo libdbus-1-3 ;; libexpat.so.1) echo libexpat1 ;;
    libX11.so.6) echo libx11-6 ;; libX11-xcb.so.1) echo libx11-xcb1 ;; libxcb.so.1) echo libxcb1 ;; libxkbcommon.so.0) echo libxkbcommon0 ;; libXau.so.6) echo libxau6 ;; libXdmcp.so.6) echo libxdmcp6 ;;
    libwayland-server.so.0) echo libwayland-server0 ;; libwayland-client.so.0) echo libwayland-client0 ;; libffi.so.8) echo libffi8 ;; libffi.so.7) echo libffi7 ;; libpcre.so.3) echo libpcre3 ;; libpcre2-8.so.0) echo libpcre2-8-0 ;;
    libbsd.so.0) echo libbsd0 ;; libmd.so.0) echo libmd0 ;; libfontconfig.so.1) echo libfontconfig1 ;; libfreetype.so.6) echo libfreetype6 ;; libpng16.so.16) echo libpng16-16t64 libpng16-16 ;; libbrotli*) echo libbrotli1 ;;
    libavahi-*) echo "${1%%.so*}3" ;; libcairo.so.2) echo libcairo2 ;; libpango-1.0.so.0) echo libpango-1.0-0 ;; libsystemd.so.0) echo libsystemd0 ;; libselinux.so.1) echo libselinux1 ;; libmount.so.1) echo libmount1 ;; libblkid.so.1) echo libblkid1 ;;
    libgcrypt.so.20) echo libgcrypt20 ;; liblz4.so.1) echo liblz4-1 ;; libgpg-error.so.0) echo libgpg-error0 ;; libcap.so.2) echo libcap2 ;; libsqlite3.so.0) echo libsqlite3-0 ;; libstdc++.so.6) echo libstdc++6 ;;
    lib*.so.*) n=${1%%.so.*}; n=$(echo "$n" | tr 'A-Z_' 'a-z-'); echo "$n${1##*.so.}" ;;
  esac
}
get() { # unpack the first of these packages that the distribution has
  for p in "$@"; do (cd "$D/debs" && apt-get download "$p" > /dev/null 2>&1) && { dpkg -x "$(ls -t "$D"/debs/"$p"_*.deb | head -n 1)" "$D/libs"; echo "unpacked $p"; return 0; }; done
  echo "browser-setup: none of these packages can be downloaded: $*" >&2; return 1
}
mkdir -p "$D/libs" "$D/debs"; n=0
while M=$(missing) && [ -n "$M" ]; do
  n=$((n + 1)); [ $n -le 12 ] || { echo "browser-setup: still missing: $M" >&2; exit 1; }
  for l in $M; do
    P=$(package "$l"); [ -n "$P" ] || { echo "browser-setup: no known package for $l" >&2; exit 1; }
    # shellcheck disable=SC2086
    get $P
  done
done
{ echo "export PLAYWRIGHT_BROWSERS_PATH='$D/browsers' RLT_STUDIO_CHROMIUM='$EXE' RLT_STUDIO_TEST_PYTHON='$D/venv/bin/python'"
  [ $n = 0 ] || echo "export LD_LIBRARY_PATH='$LIBS'"; } > "$D/environment"
if ! find /usr/share/fonts /usr/local/share/fonts "$HOME/.fonts" "$HOME/.local/share/fonts" \( -name '*.ttf' -o -name '*.otf' \) 2>/dev/null | grep -q .; then
  get fonts-dejavu-core
  printf '<?xml version="1.0"?>\n<fontconfig><dir>%s</dir><cachedir>%s</cachedir></fontconfig>\n' "$D/libs/usr/share/fonts" "$D/fontcache" > "$D/fonts.conf"
  echo "export FONTCONFIG_FILE='$D/fonts.conf'" >> "$D/environment"
fi
# shellcheck disable=SC1091
. "$D/environment"
"$D/venv/bin/python" -c '
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ["RLT_STUDIO_CHROMIUM"]); g = b.new_page(); g.set_content("<h1>ready</h1>")
    assert g.evaluate("document.querySelector(\"h1\").offsetHeight") > 0
    print("browser ready:", b.version); b.close()'
