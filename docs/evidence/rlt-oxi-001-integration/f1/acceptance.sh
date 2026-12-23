#!/bin/sh
# RLT-OXI-001-F1 acceptance. About two minutes. It builds nothing and repeats nothing from the O3 run.
#
#   F1_CANDIDATE=<40-hex commit> O3_OUT=<output directory of your O3 acceptance run> sh acceptance.sh OUT_DIR
#
# Needs git, Python 3.10+, RLT_SDK_OXILEAN_VERIFY and RLT_SDK_OXILEAN_PROVENANCE (the executable accepted under O1).
# O3_OUT is read only: its seal, its verdict and its U01 observation. Without it, A03 is NOT_RUN and the result INCOMPLETE.
# F1_ACCEPTANCE=PASS means the F1 findings are reproduced on the uncorrected build. K1 to K3 fail there by registration.
set -u
[ $# = 1 ] && [ ! -e "$1" ] || { sed -n '2,10p' "$0"; exit 64; }
H=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$H/../../../.." && pwd); mkdir -p "$1/logs"; OUT=$(cd "$1" && pwd); T=$OUT/stages.tsv; : > "$T"
O3B=018f2148b21c1b20cedd353506b0706adef46b94; VPS=47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575
export PYTHONDONTWRITEBYTECODE=1
stage() { n=$1; shift; "$@" > "$OUT/logs/$n.txt" 2>&1; c=$?; [ $c = 0 ] && s=PASS || s=FAIL; printf '%s\t%s\t%s\n' "$n" "$s" "$c" | tee -a "$T"; }
identity() {
  [ "$(git -C "$ROOT" rev-parse HEAD)" = "$F1_CANDIDATE" ] && [ -z "$(git -C "$ROOT" status --porcelain)" ] || { echo "HEAD or worktree"; return 1; }
  for c in 426595c6afe7215ff5079dc91f4957aec08dd7af 0c02081; do git -C "$ROOT" merge-base --is-ancestor $c HEAD || { echo "registration $c"; return 1; }; done
  [ -z "$(git -C "$ROOT" diff --name-only --diff-filter=MDRT $O3B HEAD)" ] || { echo "an O3 or earlier file changed"; return 1; }
  echo "candidate $F1_CANDIDATE; every file of the O3 evidence head is unchanged"; }
executable() { x=$(sha256sum "$RLT_SDK_OXILEAN_VERIFY" | cut -c1-64); echo "oxilean-verify $x"; [ "$x" = "$VPS" ] && echo "the executable accepted under O1" || echo "NOTE: differs from the executable accepted under O1; the identity check in A04 still applies"; }
o3_result() {  # reads the finished O3 run
  (cd "$O3_OUT" && sha256sum -c SHA256SUMS --quiet) && grep -qx 'O3_ACCEPTANCE=PASS' "$O3_OUT/verdict.txt" || { echo "O3 seal or verdict"; return 1; }
  python3 -I - "$O3_OUT" <<'PY'
import json, sys
from pathlib import Path
o = Path(sys.argv[1]) / "study"
r = json.loads((o / "results.json").read_text())
assert r["summary"]["not_passed"] == ["Q03", "U01", "V05"], r["summary"]
c = json.loads((o / "observations/U01/native.json").read_text())["oxilean"]["records"]
rej = {k: v["diagnostic"] for k, v in c.items() if v["outcome"] == "FAIL"}
root = [k for k, d in rej.items() if not d.startswith("depends on rejected declaration")]
print(len(rej), "rejections in U01, root", root, "| Eq:", c["Eq"]["outcome"], c["Eq"].get("subkind"))
assert root == ["Quot"] and c["Eq"]["outcome"] == "UNSUPPORTED"
print("the three O3 deviations stand, and U01 has the root cause described in F1")
PY
}
same() { python3 -I "$H/f1.py" "$1" --out "$OUT/$1.json" && cmp "$OUT/$1.json" "$H/$2" && echo "identical to the developer record"; }
stage A01-IDENTITY identity
stage A02-EXECUTABLE executable
if [ -n "${O3_OUT:-}" ]; then stage A03-O3-RESULT o3_result; else printf 'A03-O3-RESULT\tNOT_RUN\t-\n' | tee -a "$T"; fi
stage A04-INVESTIGATION same investigate investigation.json
stage A05-CRITERIA same criteria criteria-uncorrected.json
if grep -q FAIL "$T"; then v=FAIL; elif grep -q NOT_RUN "$T"; then v=INCOMPLETE; else v=PASS; fi
echo "F1_ACCEPTANCE=$v" | tee "$OUT/verdict.txt"
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum SHA256SUMS)
[ $v = PASS ]
