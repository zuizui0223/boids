"""V52 held-out red-knot residency with history-only alternative-cell proxy."""
import hashlib,math,json,urllib.parse,datetime as dt,bisect
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
from independent_v38_source import get
from cattano_v39 import sheets
from shoal_transfer_v45 import fit,summary
SHA="c4b63cdad5146f1d05ec529308622f97db167b4b36f7b0778e5abafc0cda5eb4"
HOUR=3600
def num(x):
    v=float(x);assert math.isfinite(v);return v
def time(x):
    try:v=float(x)
    except ValueError:
        t=dt.datetime.fromisoformat(x.strip().replace("Z","+00:00"))
        if t.tzinfo is None:t=t.replace(tzinfo=dt.timezone.utc)
    else:
        assert 20000<=v<=80000
        t=dt.datetime(1899,12,30,tzinfo=dt.timezone.utc)+dt.timedelta(days=v)
    assert t.year==2013
    return t.timestamp()
def load():
    b=get("https://zenodo.org/records/4997794/files/patches.xlsx?download=1",2*1024**2)
    assert len(b)==575256 and hashlib.sha256(b).hexdigest()==SHA
    h,r=sheets(b)["patches"]
    assert [h[k] for k in "ABCDEFGHIJKLMNOPQRST"]==["PatchID","TagID","tideID","X","Y","Xsd","Ysd","StartTime","EndTime","HTtime","HTwater","LTtime","LTwater","HTtime2","HTwater2","DayTime","GizzardCatch","GizzardRelease","Treatment","ReleaseDay"]
    assert len(r)==3904 and len({x["A"] for x in r})==3904 and len({x["B"] for x in r})==38 and len({x["C"] for x in r})==66
    a=[];bad=Counter();invalid=[]
    for x in r:
        try:
            start,end,ht,lt,ht2=[time(x[k]) for k in "HIJLN"]
            X,Y=[num(x[k]) for k in "DE"];assert 0<X<1e7 and 0<Y<1e7
            gc,gr=num(x["Q"]),num(x["R"]);assert gc>0 and gr>0
            day=num(x["P"]);assert day in (0,1)
            assert ht<lt<ht2 and end>start
            low=num(x["M"]);release=num(x["T"])
            q=dict(id=x["A"],g=x["B"],tide=x["C"],start=start,end=end,cell=(math.floor(X/250),math.floor(Y/250)),X=X,Y=Y,phase=(start-lt)/HOUR,water=low,day=day,gc=math.log(gc),gr=math.log(gr),treatment=x["S"],release=release,y=math.log((end-start)/60))
        except Exception as e:
            invalid.append(dict(id=x["A"],reason=type(e).__name__+": "+str(e)[:120]))
            continue
        if abs(start-lt)>2*HOUR:bad["arrival_outside_low_tide"]+=1;continue
        if any(start<v+2*HOUR and end>v-2*HOUR for v in (ht,ht2)):bad["overlaps_high_tide_window"]+=1;continue
        if end-start<600-1e-4:bad["short_residence"]+=1;continue
        a.append(q)
    assert len(a)+sum(bad.values())+len(invalid)==3904
    return a,dict(source_rows=3904,retained=len(a),excluded=dict(bad),invalid=invalid[:20],invalid_n=len(invalid),treatment_labels=sorted({x["treatment"] for x in a}))
def history(target,prior,holdout):
    donor=[p for p in prior if p["g"]!=target["g"] and p["g"]!=holdout and p["tide"]!=target["tide"] and target["start"]-24*HOUR<=p["end"]<target["start"]]
    c=target["cell"]
    local=[p for p in donor if (p["cell"][0]-c[0])**2+(p["cell"][1]-c[1])**2<=16]
    n=len(donor);tags=len({p["g"] for p in donor})
    if n<10 or tags<3 or len(local)<3:return None
    same=sum(p["cell"]==c for p in local);alts=len({p["cell"] for p in local if p["cell"]!=c})
    return dict(n=n,tags=tags,local=len(local),same=same,alts=alts)
def make_feature(target,h,labels):
    x={k:target[k] for k in ("X","Y","phase","water","day","gc","gr","release")}
    for i,v in enumerate(labels):x["tr"+str(i)]=float(target["treatment"]==v)
    for k in ("n","tags","local","same","alts"):x[k]=math.log1p(h[k])
    return x
def windows(rows):
    ordered=sorted(rows,key=lambda q:q["end"]);ends=[q["end"] for q in ordered]
    return {q["id"]:ordered[bisect.bisect_left(ends,q["start"]-24*HOUR):bisect.bisect_left(ends,q["start"])] for q in rows}
def synthetic():
    target=dict(g="f",tide="t",start=90000,cell=(0,0))
    a=[dict(g=str(i%3),tide="old",end=89900,cell=(0,0)) for i in range(10)]
    a.extend([dict(g="a",tide="old",end=89900,cell=(4,0)),dict(g="a",tide="old",end=89900,cell=(5,0)),dict(g="h",tide="old",end=89900,cell=(0,1)),dict(g="f",tide="old",end=89900,cell=(0,2)),dict(g="a",tide="t",end=89900,cell=(0,3)),dict(g="a",tide="old",end=90000,cell=(0,4))])
    h=history(target,a,"h");assert h==dict(n=12,tags=4,local=11,same=10,alts=1),h
def main():
    synthetic();rows,audit=load();labels=audit["treatment_labels"];out=dict(status="SUPPORT_STOP",sha256=SHA,audit=audit,synthetic="PASS")
    if audit["invalid_n"] or not rows:
        out["stop_reason"]="Source row validity failure; no score"
    else:
        prev=windows(rows);alltags=sorted({q["g"] for q in rows});testdata={};counts={};vary=0
        for g in alltags:
            te=[]
            for q in rows:
                if q["g"]!=g:continue
                h=history(q,prev[q["id"]],g)
                if h is not None:te.append((g,q["y"],make_feature(q,h,labels)))
            counts[g]=len(te)
            if len(te)>=5:
                testdata[g]=te;vary+=len({x["alts"] for _,_,x in te})>1
        out.update(test_counts=counts,eligible_tags=len(testdata),varying_tags=vary,test_rows=sum(len(v) for v in testdata.values()))
        if len(testdata)<15 or vary<10:
            out["stop_reason"]="Insufficient test support"
        else:
            base=["X","Y","phase","water","day","gc","gr","release"]+["tr"+str(i) for i in range(len(labels))]+["n","tags","local","same"];models={"B":base,"BA":base+["alts"]}
            train={};support={}
            for g in testdata:
                tr=[]
                for q in rows:
                    if q["g"]==g:continue
                    h=history(q,prev[q["id"]],g)
                    if h is not None:tr.append((q["g"],q["y"],make_feature(q,h,labels)))
                count=Counter(x[0] for x in tr);tr=[x for x in tr if count[x[0]]>=5]
                support[g]={"groups":len({x[0] for x in tr}),"rows":len(tr)}
                train[g]=tr
            out["train_support"]=support
            if min(v["groups"] for v in support.values())<12:
                out["stop_reason"]="Insufficient training support"
            else:
                result={};errs=[]
                for lam in (.001,.01,.1):
                    losses={m:{} for m in models};coef={}
                    for g,te in testdata.items():
                        for m,c in models.items():
                            f,b,e=fit(train[g],c,lam);errs.append(e)
                            losses[m][g]=mean((f(x)-y)**2 for _,y,x in te)
                            if m=="BA":coef[g]=b[-1]
                    gain=summary({g:losses["B"][g]-losses["BA"][g] for g in testdata})
                    assert abs(gain["mean"]-(mean(losses["B"].values())-mean(losses["BA"].values())))<1e-10
                    result[str(lam)]=dict(mse={m:mean(z.values()) for m,z in losses.items()},gain=gain,alt_coef=coef,negative_coef=sum(v<0 for v in coef.values()))
                gate=all(v["gain"]["mean"]>0 for v in result.values()) and result["0.01"]["gain"]["positive"]>=math.ceil(2*len(testdata)/3)
                out.update(status="COMPLETE_DESCRIPTIVE",primary_gate=gate,max_normal_eq_error=max(errs),results=result)
    p=Path("predator_v52_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V52_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
