#!/bin/sh
# RLT-SDK-004B mutation controls: each mutant removes one correction from a copy of the candidate; the registered
# controls of that gate must then fail. A mutant whose controls still pass would show the controls cannot see the defect.
#
#   sh docs/evidence/rlt-sdk-004b/mutants.sh WORKDIR RLT_ROOT [PYTHON]
#
# Writes WORKDIR/mutants.tsv. Exit 0 only when every mutant is detected (its target controls FAIL) and the unmutated
# copy passes the same controls.
set -eu
[ $# -ge 2 ] || { sed -n '2,8p' "$0" >&2; exit 2; }
W=$1; RLT=$2; PY=${3:-python3}
mkdir -p "$W"; W=$(cd "$W" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=$(cd "$HERE/../../.." && pwd)
OUT=$W/mutants.tsv
printf 'mutant\tgate\tcontrols\tresult\tdetail\n' > "$OUT"
FAILED=0

# name | gate | file | python expression applied to the file's text | controls that must fail
MUTANTS='none|-|-|s|B1-01 B2-04 B3-01 B4-07 B5-08
m1-duplicates-allowed|B1|src/rlt_rv/strictjson.py|s.replace("raise _Refused(DUPLICATE_KEY", "pass  # _Refused(DUPLICATE_KEY")|B1-01 B1-03 B1-06
m2-pin-unchecked|B2|src/rlt_rv/reconcile.py|s.replace("if observed != pin:", "if False:")|B2-01 B2-04 B2-05 B2-07
m3-signal-is-failure|B3|src/rlt_rv/engines/builtin.py|s.replace("    if code is None or code >= 0:\n        return None", "    return None")|B3-01 B3-02 B3-03
m4-recorded-verdict-trusted|B4|src/rlt_rv/report.py|s.replace("if (again[\"status\"], again[\"rule\"]) != (status, doc[\"overall\"].get(\"rule\")):", "if False:")|B4-07
m5-exit-ignored|B5|sdk/src/rlt_sdk/client.py|s.replace("if _CHECK_EXIT.get(code) != word:", "if False:")|B5-08 B5-09'

printf '%s\n' "$MUTANTS" | while IFS='|' read -r name gate file expr controls; do
  d=$W/$name; rm -rf "$d"; mkdir -p "$d"
  (cd "$SRC" && git archive HEAD src sdk studio pyproject.toml README.md LICENSE) | tar -x -C "$d"
  if [ "$file" != "-" ]; then
    "$PY" - "$d/$file" "$expr" <<'EOF'
import sys
p, expr = sys.argv[1], sys.argv[2]
s = open(p).read()
t = eval(expr, {"s": s})
if t == s:
    sys.exit(f"mutation did not apply to {p}")
open(p, "w").write(t)
EOF
  fi
  "$PY" -m venv "$d/venv" && "$d/venv/bin/python" -m pip install -q "$d" "$d/sdk" "$d/studio" > "$d/pip.txt" 2>&1
  set +e
  (cd /tmp && "$d/venv/bin/python" -I "$HERE/controls.py" --target candidate --roster "$HERE/controls-roster.json" --out "$d/controls.json" \
     --rlt-root "$RLT" --repo "$SRC" --only $controls) > "$d/controls.txt" 2>&1
  code=$?
  set -e
  failing=$("$PY" -c "import json,sys; d=json.load(open(sys.argv[1])); print(' '.join(c['id'] for c in d['controls'] if c['result'] != 'PASS'))" "$d/controls.json")
  if [ "$name" = none ]; then
    [ "$code" -eq 0 ] && r=PASS || { r=FAIL; FAILED=1; }
    detail="unmutated copy: exit $code; failing [$failing]"
  else
    [ "$failing" = "$controls" ] && r=DETECTED || { r=MISSED; FAILED=1; }
    detail="failing [$failing]"
  fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$gate" "$controls" "$r" "$detail" >> "$OUT"
  printf '%-28s %-4s %-9s %s\n' "$name" "$gate" "$r" "$detail"
done
FAILED=$(awk -F'\t' 'NR>1 && $4!="PASS" && $4!="DETECTED"' "$OUT" | wc -l)
[ "$FAILED" -eq 0 ] && { echo "mutation controls: every mutant detected"; exit 0; }
echo "mutation controls: FAILED"; exit 1
