"""Guppy matched arrival-order conversion, frozen 2026-12-08 protocol."""
import json,math
from collections import Counter,defaultdict
from statistics import mean
from pathlib import Path
from guppy_conversion_source_20261208 import load,SHA
def integer(x):
    v=float(x);assert math.isfinite(v) and v.is_integer();return int(v)
def missing(x):return x.strip().lower() in ("","na","nan","null")
def binary(x):
    v=integer(x);assert v in (0,1);return v
def summarize_trials(rows):
    trials=defaultdict(list)
    for r in rows:trials[r["Observation.ID"]].append(r)
    keys=["PROBLEM","Pool","Batch.ID","Groupsize","Date","Day","Treatment","Session","Trial_nr","Zone"]
    assert len(trials)==4303 and len({r["Individual.ID"] for r in rows})==140
    out=[];ex=Counter();issues=defaultdict(list)
    for oid,a in sorted(trials.items()):
        r=a[0]
        assert all(len({v[k] for v in a})==1 for k in keys)
        assert len({v["Individual.ID"] for v in a})==len(a)==integer(r["Groupsize"])
        if r["Treatment"]!="Food":ex["control"]+=1;continue
        if r["PROBLEM"]!="0":ex["food_unreliable_bite"]+=1;continue
        try:
            arrive=[v for v in a if binary(v["Presence"])==1]
            assert not any(not missing(v["Bite"]) and binary(v["Bite"])==1 for v in a if v not in arrive),"nonarrival_positive_bite"
            ranks=[integer(v["Arrival.Rank"]) for v in arrive]
            if sorted(ranks)!=list(range(1,len(arrive)+1)):raise ValueError("rank_inconsistent")
            bites=[binary(v["Bite"]) for v in arrive]
            N=len(a);A=len(arrive);F=sum(bites)
            for k,expected in (("Total.fish",A),("Total.fish.bite",F)):
                vals=[integer(v[k]) for v in a if not missing(v[k])]
                if any(x!=expected for x in vals):raise ValueError("redundant_"+k+"_conflict")
            first=bites[ranks.index(1)] if A else None
            out.append(dict(trial=oid,pool=r["Pool"],batch=r["Batch.ID"],session=r["Session"],n=N,arrive=A,feed=F,first=first,later_feed=F-first if A else 0))
        except (ValueError,AssertionError) as e:
            key=str(e) or "invalid_or_missing_numeric"
            if "could not convert" in key:key="invalid_or_missing_numeric"
            ex[key]+=1;issues[key].append(oid)
    assert len(out)+sum(ex.values())==len(trials)
    return out,dict(ex),dict(issues)
def summarize_counts(a):
    n=sum(r["n"] for r in a);arr=sum(r["arrive"] for r in a);feed=sum(r["feed"] for r in a)
    assert 0<=feed<=arr<=n
    q=dict(trials=len(a),members=n,arrivals=arr,feeders=feed,detected=sum(r["arrive"]>0 for r in a),arrival_fraction=arr/n if n else None,feeding_given_arrival=feed/arr if arr else None,feeding_fraction=feed/n if n else None,group_detection_fraction=mean(r["arrive"]>0 for r in a) if a else None,mean_feeders_per_presentation=mean(r["feed"] for r in a) if a else None)
    if arr:assert abs(q["feeding_fraction"]-q["arrival_fraction"]*q["feeding_given_arrival"])<1e-12
    return q
def hierarchy(bybatch,min_trials):
    eligible={k:v for k,v in bybatch.items() if v["n"]>=min_trials}
    p=defaultdict(list)
    for k,v in eligible.items():p[v["pool"]].append(v["difference"])
    pools={k:dict(n_batches=len(v),difference=mean(v)) for k,v in sorted(p.items()) if len(v)>=2}
    retained={k:v for k,v in eligible.items() if v["pool"] in pools}
    x=[v["difference"] for v in pools.values()]
    omit=[mean(x[:i]+x[i+1:]) for i in range(len(x))] if len(x)>1 else []
    support=len(retained)>=10 and len(pools)>=3
    positive=sum(v["difference"]>1e-12 for v in retained.values())
    gate=support and mean(x)>0 and sum(v>1e-12 for v in x)>= (3 if len(x)==4 else len(x)) and positive>=math.ceil(2*len(retained)/3) and min(omit)>0
    return dict(by_batch=bybatch,eligible_batches=len(retained),by_pool=pools,positive_batches=positive,mean=mean(x) if x else None,positive_pools=sum(v>1e-12 for v in x),omission_range=[min(omit),max(omit)] if omit else None,support=support,gate=bool(gate))
def primary(a):
    batches=defaultdict(list)
    for r in a:
        if r["arrive"]>=2:batches[r["batch"]].append(r)
    out={}
    for k,v in sorted(batches.items()):
        assert len({r["pool"] for r in v})==1
        f=mean(r["first"] for r in v);l=mean(r["later_feed"]/(r["arrive"]-1) for r in v)
        out[k]=dict(pool=v[0]["pool"],n=len(v),first_fraction=f,later_fraction=l,difference=f-l,first_feeders=sum(r["first"] for r in v),later_members=sum(r["arrive"]-1 for r in v),later_feeders=sum(r["later_feed"] for r in v))
    z=hierarchy(out,5)
    use=[v for v in out.values() if v["n"]>=5 and v["pool"] in z["by_pool"]]
    for k in ("first_fraction","later_fraction"):
        if use:z[k]=mean(mean(v[k] for v in use if v["pool"]==p) for p in z["by_pool"])
    z["matched_trials"]=sum(v["n"] for v in use)
    z["all_matched_trials"]=sum(v["n"] for v in out.values())
    return z
def crowding(a):
    bins=defaultdict(lambda:[[],[]])
    for r in a:
        if r["arrive"]:bins[(r["pool"],r["batch"],r["session"],r["n"])][int(r["arrive"]>=2)].append(r["first"])
    b=defaultdict(list)
    for (pool,batch,session,n),(one,multi) in sorted(bins.items()):
        if min(len(one),len(multi))>=3:
            b[batch].append(dict(pool=pool,session=session,group_size=n,n_single=len(one),n_multiple=len(multi),first_single=mean(one),first_multiple=mean(multi),difference=mean(multi)-mean(one)))
    out={k:dict(pool=v[0]["pool"],n=sum(x["n_single"]+x["n_multiple"] for x in v),strata=v,difference=mean(x["difference"] for x in v),first_single=mean(x["first_single"] for x in v),first_multiple=mean(x["first_multiple"] for x in v)) for k,v in b.items()}
    z=hierarchy(out,5)
    z.pop("gate",None)
    return z
def main():
    rows=load();a,ex,issues=summarize_trials(rows)
    assert ex["control"]==2160 and ex["food_unreliable_bite"]==6
    assert len(a)+sum(v for k,v in ex.items() if k not in ("control","food_unreliable_bite"))==2137
    counts={"all":summarize_counts(a),"by_pool":{p:summarize_counts([r for r in a if r["pool"]==p]) for p in sorted({r["pool"] for r in a})},"by_batch":{p:summarize_counts([r for r in a if r["batch"]==p]) for p in sorted({r["batch"] for r in a})},"by_session_detected":{p:summarize_counts([r for r in a if r["session"]==p and r["arrive"]>0]) for p in ("F1","F2")}}
    o=dict(status="COMPLETE_DESCRIPTIVE",sha256=SHA,exclusions=ex,excluded_trial_ids=issues,counts=counts,primary=primary(a),secondary_crowding=crowding(a),no_prior_refits=True)
    p=Path("predator_guppy_access_conversion_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("GUPPY_ACCESS_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
