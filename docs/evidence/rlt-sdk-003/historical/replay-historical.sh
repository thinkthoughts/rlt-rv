# Historical results under the candidate's code (RV=checkout). Writes /srv/w/hist/result.txt
RV=${RV:-/srv/w/hist/rv}; O=/home/claude/oxilean; H=/srv/w/hist; OX=/srv/w/oxi-build/oxilean-verify; export PYTHONPATH=$RV/src
: > $H/result.txt; cd $H
# 1 OXI-002 C: ten reports, historical (header-reconstructed) export vs R2
n=0; mkdir -p dev C
for f in $O/rlt-oxi-002/evidence/C/*.json; do m=$(basename $f .json)
 python3 - $m $f <<'PY'
import sys,json,hashlib
m,f=sys.argv[1:]; b=open(f'/srv/w/r2/{m}.ndjson','rb').read(); i=b.index(b'\n'); h=b[:i].replace(b'"version":"4.37.0-rc1"',b'"version":"4.37.0"')
assert h!=b[:i]; open(f'dev/{m}.ndjson','wb').write(h+b[i:])
assert hashlib.sha256(h+b[i:]).hexdigest()==json.load(open(f))['files']['export']['left']['sha256']
PY
 python3 -m rlt_rv.correspondence dev/$m.ndjson /srv/w/r2/$m.ndjson --out C/$m.json 2>/dev/null
 cmp -s C/$m.json $f && n=$((n+1)) || echo "C differs $m" >> result.txt
 for p in strict kernel; do python3 -m rlt_rv.correspondence dev/$m.ndjson /srv/w/r2/$m.ndjson --profile $p --out C/$m.$p.json 2>>result.txt; echo "  $m $p exit $?" >> result.txt; done
done
echo "OXI-002 C reports byte-identical to evidence: $n/10" >> result.txt
# 2 OXI-002 D: 12,024-row matrix, pinned Nanoda
python3 $O/rlt-oxi-001/tools/comparative.py --registry $O/rlt-oxi-001/registry/outcomes.json --spec $RV/spec/verification-outcomes.json --root rltlean2=/srv/w/r2 --corpus $O/rlt-oxi-002/corpus/corpus-rlt-lean-r2.json --oxilean $OX --nanoda /srv/w/nb-pinned/rlt-oxi-nanoda-perdecl --lean-native $O/rlt-oxi-002/evidence/D/native-r2.json --out D > D.log 2>&1
cmp -s D/matrix.tsv $O/rlt-oxi-002/evidence/D/matrix.tsv && echo "OXI-002 D matrix ($(($(wc -l < D/matrix.tsv)-1)) rows) byte-identical" >> result.txt || echo "D matrix DIFFERS" >> result.txt
# 3 OXI-001 / NANODA-001 corpus, 3,500 rows, both variants
python3 $O/rlt-oxi-001/tools/make_controls.py $O controls > /dev/null
for v in pinned patched; do b=$([ $v = pinned ] && echo nb-pinned || echo nb-patched-candidate)
python3 $O/rlt-oxi-001/tools/comparative.py --registry $O/rlt-oxi-001/registry/outcomes.json --spec $RV/spec/verification-outcomes.json --root oxilean=$O --root controls=controls --corpus $O/rlt-oxi-001/corpus/corpus.json --oxilean $OX --nanoda /srv/w/$b/rlt-oxi-nanoda-perdecl --out M-$v > M-$v.log 2>&1; done
cmp -s M-patched/matrix.tsv $O/rlt-nanoda-001/evidence/corpus/historical-patched-harness.matrix.tsv && echo "NANODA-001 patched corpus matrix byte-identical" >> result.txt || echo "patched corpus DIFFERS" >> result.txt
python3 - $O >> result.txt <<'PY'
import csv,sys
O=sys.argv[1]; R=lambda p:{(r['entry'],r['record'],i):r for i,r in enumerate_rows(p)}
def enumerate_rows(p):
    seen={}
    for r in csv.DictReader(open(p),delimiter='\t'):
        k=(r['entry'],r['record']); seen[k]=seen.get(k,-1)+1; yield seen[k],r
a,b,old=R('M-pinned/matrix.tsv'),R('M-patched/matrix.tsv'),R(O+'/rlt-oxi-001/evidence/comparative/matrix.tsv')
d=[k[:2] for k in a if a[k]!=b.get(k)]; print(len(a),'corpus rows; pinned vs patched differ in',len(d),sorted(d))
common=[k for k in a if k in old]; print('rows also in the RLT-OXI-001 matrix:',len(common),'differing:',sum(a[k]!=old[k] for k in common))
PY
echo DONE >> result.txt
