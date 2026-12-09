"""Prospective sociality increment; no prior biological contrast rerun."""
import math,json
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
from guppy_conversion_source_20261208 import load
from guppy_social_prospective_source_20261209 import social
from shoal_transfer_v45 import fit,summary
B=["male","size","group_size","food_day","a1","f1","s0","group_a1","group_f1","group_s0"]
MODELS={"B":B,"BS":B+["delta"],"BG":B+["group_delta"],"BGI":B+["group_delta","within_delta"]}
PAIRS=[("B","BS"),("B","BG"),("BG","BGI"),("B","BGI")]
def integer(x):
    v=float(x);assert math.isfinite(v) and v.is_integer();return int(v)
def binary(x):
    v=integer(x);assert v in (0,1);return v
def missing(x):return x.strip().lower() in ("","na","nan","null")
def prepare():
    a=load();s=social()
    trials=defaultdict(list)
    for r in a:trials[r["Observation.ID"]].append(r)
    assert len(trials)==4303
    ids={r["Individual.ID"] for r in a};assert len(ids)==140
    n=Counter();rec=defaultdict(lambda:defaultdict(Counter));info={}
    for oid,rr in sorted(trials.items()):
        r=rr[0]
        assert len({v["Individual.ID"] for v in rr})==len(rr)==integer(r["Groupsize"])
        for k in ("Treatment","PROBLEM","Session","Day","Batch.ID","Pool","Groupsize"):
            assert len({v[k] for v in rr})==1
        if r["Treatment"]!="Food":n["control"]+=1;continue
        if r["PROBLEM"]!="0":n["unreliable"]+=1;continue
        if oid=="OID.3830":n["known_conflict"]+=1;continue
        sess=r["Session"];assert sess in ("F1","F2")
        day=integer(r["Day"]);assert day in (1,2)
        arrivals=feeders=0;ranks=[]
        for v in rr:
            ident=v["Individual.ID"];arrival=binary(v["Presence"])
            fed=binary(v["Bite"]) if arrival else 0
            if not arrival:assert missing(v["Bite"]) or binary(v["Bite"])==0
            if arrival:ranks.append(integer(v["Arrival.Rank"]))
            assert v["Sex"] in ("Male","Female")
            key=(v["Batch.ID"],v["Pool"],v["Sex"],float(v["Size.mm"]),integer(v["Groupsize"]),day)
            assert key[3]>0
            if ident in info:assert info[ident]==key
            info[ident]=key
            q=rec[ident][sess];q["n"]+=1;q["a"]+=arrival;q["f"]+=fed
            arrivals+=arrival;feeders+=fed
        assert sorted(ranks)==list(range(1,arrivals+1))
        for field,expected in (("Total.fish",arrivals),("Total.fish.bite",feeders)):
            assert all(integer(v[field])==expected for v in rr if not missing(v[field]))
        n.update(trials=1,members=len(rr),arrivals=arrivals,feeders=feeders)
    assert dict(n)=={"control":2160,"unreliable":6,"known_conflict":1,"trials":2136,"members":16625,"arrivals":3852,"feeders":2538},n
    assert set(info)==ids and len(s)==840
    sr=defaultdict(dict)
    for r in s:
        i=r["Individual.ID"];k=integer(r["Network"]);assert i in info and k not in sr[i] and 1<=k<=6
        v=float(r["Individual_social_time"]);assert math.isfinite(v) and 0<=v<=1
        g,p,sex,size,N,day=info[i]
        assert (r["Batch.ID"],r["Pool"],r["Sex"],float(r["Size.mm"]))==(g,p,sex,size)
        assert r["Treatment"]==("Food" if (k-1)//3+1==day else "Control")
        sr[i][k]=v
    rows=[];batches=defaultdict(list)
    for i in sorted(ids):
        assert set(sr[i])==set(range(1,7)) and set(rec[i])=={"F1","F2"}
        g,p,sex,size,N,day=info[i];x=rec[i]["F1"];y=rec[i]["F2"]
        assert min(x["n"],y["n"])>=20
        k=3*(day-1)+1;s0=sr[i][k];s1=sr[i][k+1]
        f=dict(male=float(sex=="Male"),size=math.log(size),group_size=float(N),food_day=float(day),a1=x["a"]/x["n"],f1=x["f"]/x["n"],s0=s0,delta=s1-s0)
        z=dict(id=i,batch=g,pool=p,features=f,feeding=y["f"]/y["n"],arrival=y["a"]/y["n"],F1=dict(x),F2=dict(y))
        rows.append(z);batches[g].append(z)
    assert len(batches)==18 and len({r["pool"] for r in rows})==4
    for g,v in batches.items():
        assert len({r["pool"] for r in v})==1 and len(v)==int(v[0]["features"]["group_size"])
        for r in v:
            for k in ("a1","f1","s0","delta"):r["features"]["group_"+k]=mean(t["features"][k] for t in v)
            r["features"]["within_delta"]=r["features"]["delta"]-r["features"]["group_delta"]
        assert abs(sum(r["features"]["within_delta"] for r in v))<1e-10
    return rows,dict(n)
def evaluate(rows,group,outcome):
    groups=sorted({r[group] for r in rows});res={};errors=[]
    for lam in (.001,.01,.1):
        losses={m:{} for m in MODELS};coef={m:{} for m in MODELS}
        for g in groups:
            tr=[(r[group],r[outcome],r["features"]) for r in rows if r[group]!=g]
            te=[r for r in rows if r[group]==g]
            for m,cols in MODELS.items():
                f,b,e=fit(tr,cols,lam);errors.append(e)
                losses[m][g]=mean((f(r["features"])-r[outcome])**2 for r in te)
                coef[m][g]=dict(zip(cols,b))
        mse={m:mean(v.values()) for m,v in losses.items()}
        gains={a+"-"+b:summary({g:losses[a][g]-losses[b][g] for g in groups}) for a,b in PAIRS}
        for k,v in gains.items():
            a,b=k.split("-");assert abs(v["mean"]-(mse[a]-mse[b]))<1e-10
        res[str(lam)]=dict(mse=mse,gains=gains,coefficients=coef,losses=losses)
    p=res["0.01"]["gains"]["B-BS"];gate=all(z["gains"]["B-BS"]["mean"]>0 for z in res.values()) and p["positive"]>=math.ceil(2*len(groups)/3) and p["omission_range"][0]>0
    return dict(group=group,outcome=outcome,n_groups=len(groups),n_rows=len(rows),gate=gate,results=res,max_solver_residual=max(errors))
def main():
    f,b,e=fit([("a",1.,{"x":0.}),("b",3.,{"x":1.}),("c",5.,{"x":2.})],["x"],.01);assert abs(f({"x":1.})-3)<1e-10 and b[0]>0
    rows,audit=prepare()
    out=dict(status="COMPLETE_DESCRIPTIVE",synthetic="PASS",audit=audit,individuals=len(rows),batch_counts=dict(Counter(r["batch"] for r in rows)),pool_counts=dict(Counter(r["pool"] for r in rows)),min_session_n=min(r[s]["n"] for r in rows for s in ("F1","F2")),panels={group+"_"+y:evaluate(rows,group,y) for group in ("pool","batch") for y in ("feeding","arrival")},no_prior_refits=True)
    p=Path("predator_guppy_social_prospective_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    compact={**out,"panels":{k:{**v,"results":{l:{a:b for a,b in z.items() if a!="losses"} for l,z in v["results"].items()}} for k,v in out["panels"].items()}}
    print("GUPPY_SOCIAL_RESULT "+json.dumps(compact,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
