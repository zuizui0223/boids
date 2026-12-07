"""V60 chronological within-session access-control transitions, same-sample descriptive test."""
import hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
from independent_v38_source import get
from cattano_v39 import sheets
from shoal_transfer_v45 import fit,summary
SHA="7430b69719f1a26cd6c5867382670b82cef59549af911d78bf1488472a9598bd"
B=["main","present","scan","small"]
def count(v,missing=False):
    if v=="x" and missing:return None
    x=float(v);assert math.isfinite(x) and x>=0 and x.is_integer();return int(x)
def build(rr):
    by=defaultdict(dict)
    for r in rr:
        d=r["A"];s=count(r["B"]);assert 1<=s<=20 and s not in by[d]
        q={k:count(r[c],k in ("before","after","ab","aa")) for k,c in zip(("present","main","small","before","after","ab","aa"),"CDEFGHI")}
        assert q["main"]<=q["present"]
        by[d][s]=q
    assert len(by)==8 and all(set(v)==set(range(1,21)) for v in by.values())
    out=[];audit=Counter();bydate=defaultdict(Counter)
    for d,v in sorted(by.items()):
        for s in range(1,20):
            a,b=v[s],v[s+1];audit["candidate"]+=1
            if a["after"] is None or b["before"] is None:
                audit["missing_interval"]+=1;bydate[d]["missing"]+=1;continue
            if a["after"]!=b["before"]:
                audit["mismatch_interval"]+=1;bydate[d]["mismatch"]+=1;continue
            x={k:math.log1p(a[k]) for k in ("main","present","small")}
            x.update(scan=s,acts=math.log1p(a["after"]))
            if a["aa"] is not None and b["ab"] is not None and a["aa"]==b["ab"]:
                assert a["aa"]<=a["after"];x["alpha"]=math.log1p(a["aa"]);audit["alpha_admitted"]+=1
            elif a["aa"] is not None and b["ab"] is not None:audit["alpha_mismatch"]+=1
            else:audit["alpha_missing"]+=1
            if a["before"] is not None:x["past"]=math.log1p(a["before"]);audit["past_admitted"]+=1
            out.append(dict(date=d,scan=s,x=x,main=math.log1p(b["main"]),present=math.log1p(b["present"])))
            audit["admitted"]+=1;bydate[d]["admitted"]+=1
    assert audit["candidate"]==audit["admitted"]+audit["missing_interval"]+audit["mismatch_interval"]
    return out,dict(audit),{d:dict(v) for d,v in bydate.items()}
def evaluate(raw,feat,target):
    a=[(r["date"],r[target],r["x"]) for r in raw if feat in r["x"]]
    n=Counter(g for g,_,_ in a);dates=sorted(g for g,v in n.items() if v>=5)
    a=[r for r in a if r[0] in dates]
    vary=sum(len({x[feat] for h,_,x in a if h==g})>=2 for g in dates)
    o=dict(candidate_rows=sum(n.values()),rows=len(a),dates=len(dates),date_counts=dict(n),varying_dates=vary)
    if len(dates)<6 or vary<4:return dict(o,status="SUPPORT_STOP",gate=False)
    result={};errors=[]
    for lam in (.001,.01,.1):
        loss={"B":{},"BA":{}};coeff={}
        for g in dates:
            train=[r for r in a if r[0]!=g];test=[r for r in a if r[0]==g]
            for model,cols in (("B",B),("BA",B+[feat])):
                f,b,e=fit(train,cols,lam);errors.append(e)
                loss[model][g]=mean((f(x)-y)**2 for _,y,x in test)
                if model=="BA":coeff[g]=b[-1]
        gain=summary({g:loss["B"][g]-loss["BA"][g] for g in dates})
        result[str(lam)]=dict(mse={k:mean(v.values()) for k,v in loss.items()},gain=gain,coefficient=coeff,negative=sum(v<0 for v in coeff.values()))
    q=result["0.01"]["gain"];gate=all(v["gain"]["mean"]>0 for v in result.values()) and q["positive"]>=math.ceil(2*len(dates)/3) and q["omission_range"][0]>0
    return dict(o,status="COMPLETE",gate=gate,results=result,max_normal_eq_error=max(errors))
def main():
    assert count("x",True) is None and count("0",True)==0
    b=get("https://phaidra.vetmeduni.ac.at/api/object/o%3A3909/download",2*1024**2)
    assert len(b)==751949 and hashlib.sha256(b).hexdigest()==SHA
    h,r=sheets(b)["Per scan values - Model 5,6"]
    assert [h[k] for k in "ABCDEFGHI"]==["date","scan","groupsize","feeding_groupsize_mainpatch","number_additional_foodpatches","AggDoBefore","AggDoAfter","AggDoBeforeAlpha","AggDoAfterAlpha"]
    assert len(r)==160
    rows,audit,dates=build(r)
    o=dict(status="COMPLETE_DESCRIPTIVE",sha256=SHA,audit=audit,date_support=dates,panels={f+"_"+t:evaluate(rows,f,t) for f,t in (("acts","main"),("acts","present"),("alpha","main"),("past","main"))})
    p=Path("predator_v60_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V60_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
