"""Do two exports differ in anything but bound-variable names?   python -I compare_exports.py A.ndjson B.ndjson   (environment with ddc92bc)"""
import sys,json,hashlib
from pathlib import Path
from rlt_rv.backends import lean_export
from rlt_rv.execution.statement import _tables
def norm(p):
    raw=Path(p).read_bytes(); names,exprs=_tables(raw); lv={}; out={}
    def nm(i):
        r=[]
        while i: r.append(str(names[i].get("str",names[i].get("i")))); i=names[i]["pre"]
        return ".".join(r[::-1])
    recs=[json.loads(l) for l in raw.split(b"\n") if l.strip()]
    for r in recs:
        if "il" in r: lv[r["il"]]={k:v for k,v in r.items() if k!="il"}
    def lev(i):
        if not i: return "0"
        k,v=next(iter(lv[i].items())); return nm(v) if k=="param" else f"{k}({','.join(map(lev,v if isinstance(v,list) else [v]))})"
    memo={}
    def ex(i):
        if i in memo: return memo[i]
        k,v=exprs[i]
        if k=="const": s="C"+nm(v["name"])+str([lev(u) for u in v.get("us",[])])
        elif k=="app": s="A"+ex(v["fn"])+ex(v["arg"])
        elif k in("forallE","lam"): s=k+str(v.get("binderInfo"))+ex(v["type"])+ex(v["body"])
        elif k=="sort": s="S"+lev(v)
        elif k=="letE": s="L"+ex(v["type"])+ex(v["value"])+ex(v["body"])
        elif k=="proj": s="P"+nm(v["typeName"])+str(v["idx"])+ex(v["struct"])
        else: s=k+json.dumps(v)
        memo[i]=hashlib.sha256(s.encode()).hexdigest(); return memo[i]
    e=lean_export.read(Path(p))
    return {n:(d.record_sha256,tuple(None if x is None else ex(x) for x in (d.type_ie,d.value_ie,*d.extra_ies))) for n,d in e.declarations.items()}
a,b=(norm(p) for p in sys.argv[1:]); c=set(a)&set(b); dif=[n for n in c if a[n][0]!=b[n][0]]
print(len(a),len(b),"shared",len(c),"different digests",sorted(dif),"| different apart from bound names:",[n for n in c if a[n][1]!=b[n][1]])
