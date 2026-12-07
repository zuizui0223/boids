"""V50: new source, strict adjacent-dive histories, no previous biological reruns."""
import csv, hashlib, io, json, math, urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from shoal_transfer_v45 import fit, summary
URL="https://zenodo.org/records/13308835/files/foraging_data.csv?download=1"
MD5="86bc2e7bda51193b6810deaa6ffdf878"
FIELDS=("deployment","divenum","durwho","maxdep","NLmax","sc","bzsounds","kindet","population","sex")
B=["duration","depth","search","pursuit","noise","south","male"]
MODELS={"B":B,"BC":B+["capture"]}
LAM=(.001,.01,.1)
def number(v):
    x=float(v); assert math.isfinite(x); return x
def binary(v):
    x=number(v);assert x in (0,1);return x
def key(r):
    g=r["deployment"].strip();d=number(r["divenum"]);assert g and d.is_integer() and d>0
    return g,int(d)
def valid(r):
    t=number(r["durwho"]);z=number(r["maxdep"]);assert t>0 and z>=1
    assert r["population"] in ("NRKW","SRKW") and r["sex"] in ("F","M")
    return dict(duration=math.log1p(t),depth=math.log1p(z),search=binary(r["sc"]),pursuit=binary(r["bzsounds"]),noise=number(r["NLmax"]),south=float(r["population"]=="SRKW"),male=float(r["sex"]=="M"),capture=binary(r["kindet"]))
def pairs(rows):
    keyed={};audit=Counter();bad=[]
    for i,r in enumerate(rows,2):
        k=key(r);assert k not in keyed,"duplicate deployment/dive key"
        try:v=valid(r)
        except (ValueError,TypeError,AssertionError,KeyError):v=None;bad.append(i)
        keyed[k]=v
    out=[]
    for (g,d),now in sorted(keyed.items()):
        if now is None:audit["current_incomplete"]+=1;continue
        if (g,d-1) not in keyed:audit["no_exact_predecessor"]+=1;continue
        prior=keyed[g,d-1]
        if prior is None:audit["predecessor_incomplete"]+=1;continue
        assert (prior["south"],prior["male"])==(now["south"],now["male"]),"inconsistent deployment labels"
        out.append((g,now,prior));audit["valid_pairs"]+=1
    assert sum(audit.values())==len(rows)
    return out,dict(audit),bad
def evaluate(raw):
    n=Counter(g for g,_,_ in raw);groups=sorted(g for g,k in n.items() if k>=5)
    raw=[(g,y,x) for g,y,x in raw if g in groups]
    varying=sum(len({x["capture"] for a,_,x in raw if a==g})>1 for g in groups)
    info=dict(admitted_pairs=len(raw),all_group_pairs=dict(n),groups=len(groups),groups_with_prior_capture_variation=varying,prior_capture_positive=sum(x["capture"]==1 for _,_,x in raw))
    if len(groups)<15 or varying<8:return dict(info,status="SUPPORT_STOP")
    results={};err=[]
    for outcome in ("duration","depth"):
        rows=[(g,y[outcome],x) for g,y,x in raw]
        results[outcome]={}
        for lam in LAM:
            losses={m:{} for m in MODELS};coef={m:{} for m in MODELS}
            for g in groups:
                tr=[r for r in rows if r[0]!=g];te=[r for r in rows if r[0]==g]
                for m,cols in MODELS.items():
                    p,b,e=fit(tr,cols,lam);err.append(e)
                    losses[m][g]=mean((p(x)-y)**2 for _,y,x in te)
                    coef[m][g]=dict(zip(cols,b))
            gains={g:losses["B"][g]-losses["BC"][g] for g in groups}
            s=summary(gains);mse={m:mean(v.values()) for m,v in losses.items()}
            assert abs(s["mean"]-(mse["B"]-mse["BC"]))<1e-10
            c=[v["capture"] for v in coef["BC"].values()]
            results[outcome][str(lam)]=dict(mse=mse,gain=s,capture_coefficient_range=[min(c),max(c)],capture_coefficient_positive=sum(v>0 for v in c),losses=losses,coefficients=coef)
    p=results["duration"];gate=all(v["gain"]["mean"]>0 for v in p.values()) and p["0.01"]["gain"]["positive"]>=math.ceil(2*len(groups)/3)
    return dict(info,status="COMPLETE",primary_gate=gate,max_normal_eq_error=max(err),results=results)
def test():
    def r(g,d,c):
        return dict(deployment=g,divenum=str(d),durwho="20",maxdep="4",NLmax="90",sc="1",bzsounds="0",kindet=str(c),population="NRKW",sex="F")
    rows=[r("a",3,0),r("a",1,1),r("a",2,0),r("a",5,1),r("b",1,0),r("b",2,1)]
    p,a,b=pairs(rows)
    assert len(p)==3 and p[0][2]["capture"]==1 and a["no_exact_predecessor"]==3
    p,a,b=pairs(rows+[r("b",3,"NA"),r("b",4,1)])
    assert len(p)==3 and a["predecessor_incomplete"]==1 and a["current_incomplete"]==1
    f,coef,err=fit([("a",1.,{"x":0.}),("b",3.,{"x":1.}),("c",5.,{"x":2.})],["x"],.01)
    assert abs(f({"x":1.})-3)<1e-10 and coef[0]>0
def main():
    test()
    result=dict(status="SOURCE_STOP",synthetic_check="PASS",source_url=URL,expected_md5=MD5)
    try:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={"User-Agent":"Boids-research-source-audit/1.0"}),timeout=45) as f:b=f.read(1048577)
        assert len(b)<=1048576
        result.update(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
        assert result["md5"]==MD5,"provider MD5 mismatch"
        rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""))
        result["header"]=rd.fieldnames
        assert rd.fieldnames and len(set(rd.fieldnames))==len(rd.fieldnames) and set(FIELDS)<=set(rd.fieldnames),"required headers missing"
        rows=list(rd);assert rows and all(None not in r and all(v is not None for v in r.values()) for r in rows)
        result.update(source_rows=len(rows),source_deployments=len({key(r)[0] for r in rows}))
        raw,a,bad=pairs(rows);result.update(pair_audit=a,incomplete_source_row_numbers=bad)
        result["status"]="SOURCE_VERIFIED"
        result["analysis"]=evaluate(raw)
    except Exception as e:
        result["error"]=type(e).__name__+": "+str(e)
        if result["status"]=="SOURCE_VERIFIED":result["status"]="ANALYSIS_STOP"
    p=Path("predator_v50_results");p.mkdir(exist_ok=False)
    (p/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    compact={k:v for k,v in result.items() if k not in ("analysis","incomplete_source_row_numbers")}
    if "analysis" in result:
        a=result["analysis"];compact["analysis"]={k:v for k,v in a.items() if k!="results"}
        compact["analysis"]["results"]={o:{l:{k:v for k,v in x.items() if k not in ("losses","coefficients")} for l,x in z.items()} for o,z in a.get("results",{}).items()}
    print("V50_RESULT "+json.dumps(compact,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
