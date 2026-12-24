"""RLT-RV-006C baseline: how existing RLT-RV treats newer formats and unrecognized keys. Writes only to a temporary folder.

    python -I baseline/probes.py        # with the RLT-RV under test installed
"""
import json,subprocess,sys,tempfile,hashlib
from pathlib import Path
RV=str(Path(sys.executable).parent/'rlt-rv')
def cli(*a):
    p=subprocess.run([RV,*map(str,a)],capture_output=True,text=True); return p.returncode,(p.stderr or p.stdout).strip().splitlines()[-1:] 
OK={"engine":"command","argv":["{python}","-c","pass"]}
def ws(t,req,extra=None,checks=None):
    w=t/'ws'; cli('init',w,'--title','p')
    (t/'r.json').write_text(json.dumps({"schema":"rlt-rv/requirements/v1","requirements":[{"id":"R-1"}]})); (t/'c.json').write_text(json.dumps(checks or {"schema":"rlt-rv/checks/v1","checks":{"R-1":[OK]},"assets":[]}))
    a=cli('-w',w,'import','requirements',t/'r.json'); b=cli('-w',w,'import','checks',t/'c.json')
    if req is not None: (w/'requirements/requirements.json').write_text(json.dumps(req))
    return w,a,b
def rec(w,*x):
    p=w/'reports/reconciliation.json'; p.unlink(missing_ok=True)
    c=cli('-w',w,'reconcile','--allow-exec','--verdict-exit',*x)
    return c[0],(json.loads(p.read_text())['overall']['status'] if p.exists() else c[1])
R={"id":"R-1","verification":"semantic","title":"","mandatory":True,"acceptance":"","fields":{},"source":"s"}
ex={"execution":[{"id":"E","record":"x"}]}
with tempfile.TemporaryDirectory() as d:
    d=Path(d); n=0
    def t():
        global n; n+=1; q=d/str(n); q.mkdir(); return q
    w,*_=ws(t(),{"schema":"rlt-rv/requirements/v1","requirements":[{**R,**ex}]}); print('Q1 hand-written registry with unrecognized key:',rec(w))
    s=hashlib.sha256((w/'requirements/requirements.json').read_bytes()).hexdigest(); print('Q2 same registry, pinned:',rec(w,'--expect-requirements',s))
    w,*_=ws(t(),{"schema":"rlt-rv/requirements/v2","requirements":[{**R,**ex}]}); print('Q3 v2 schema, same list key, unpinned:',rec(w))
    s=hashlib.sha256((w/'requirements/requirements.json').read_bytes()).hexdigest(); print('Q4 v2 schema, pinned:',rec(w,'--expect-requirements',s))
    w,*_=ws(t(),{"schema":"rlt-rv/requirements/v2","requirements_v2":[{**R,**ex}]}); print('Q5 v2 schema under a new list key:',rec(w))
    q=t(); w=q/'ws'; cli('init',w,'--title','p')
    for nm,doc in (('v2 import',{"schema":"rlt-rv/requirements/v2","requirements":[{"id":"R-1"}]}),('unknown requirement key',{"schema":"rlt-rv/requirements/v1","requirements":[{"id":"R-1","contract":"partial"}]}),('unknown top-level key',{"schema":"rlt-rv/requirements/v1","requirements":[{"id":"R-1"}],"policy":"strict"}),('misspelt mandatory',{"schema":"rlt-rv/requirements/v1","requirements":[{"id":"R-1","mandatroy":False}]})):
        (q/'r.json').write_text(json.dumps(doc)); print('Q6',nm,cli('-w',w,'import','requirements',q/'r.json','--replace'))
    print('   kept:',json.loads((w/'requirements/requirements.json').read_text()))
    (q/'r.tsv').write_text("requirement\ttitle\tcontract\nR-1\tx\tpartial\n"); print('Q7 table with extra column',cli('-w',w,'import','requirements',q/'r.tsv','--replace')); print('   kept:',json.loads((w/'requirements/requirements.json').read_text())['requirements'][0])
    w,a,b=ws(t(),None,checks={"schema":"rlt-rv/checks/v1","checks":{"R-1":[{**OK,"termination":"none"}]},"assets":[],"policy":"x"}); print('Q8 unknown check key and top-level key:',b,rec(w))
    p=w/'reports/reconciliation.json'; x=json.loads(p.read_text()); x['overall'].update(status='FAIL',rule='E2'); p.write_text(json.dumps(x)); print('Q9 accepted reader on a FAIL it cannot derive:',cli('-w',w,'report','--verdict-exit'))
