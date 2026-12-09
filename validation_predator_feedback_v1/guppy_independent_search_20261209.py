"""Frozen independent-search arithmetic benchmark for 2018 field guppy data."""
import csv,hashlib,io,json,math
from collections import defaultdict,Counter
from statistics import mean
from pathlib import Path
from independent_v38_source import get
URL="https://osf.io/download/x5ndk/"
SHA="ed08243ada444a6474aa70adee055df9e8c0b0104064575341c6934b7fbfaadf"
HEADER=["Observation.id","Data","Inter.Obs","Date","Observer","Pool","Surface","BatchID","Treatment.batch","Treatment.indiv","Nr.Present","Trial","Zone","Video.Observer","RESPONSE","PROBLEMCODE","Start.trial.sec","First.fish.sec","Videofilename"]
CORRECTIONS={"2260","2316","2340"}
def integer(x):
    v=float(x);assert math.isfinite(v) and v.is_integer();return int(v)
def benchmark(p,n):
    assert 0<=p<=1 and n>=1
    return 1-(1-p)**n
def load():
    b=get(URL,1024**2);assert len(b)==183168 and hashlib.sha256(b).hexdigest()==SHA
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd)
    assert rd.fieldnames==HEADER and len(r)==1765 and all(None not in x and all(v is not None for v in x.values()) for x in r)
    assert len({x["Observation.id"] for x in r})==1765
    assert {integer(x["Data"]) for x in r}=={0,1}
    a=[x for x in r if integer(x["Data"])==1];assert len(a)==1645
    assert len({(x["BatchID"],integer(x["Trial"])) for x in a})==len(a)
    fixed=set();meta={};bins=defaultdict(list);ex=Counter();all_sizes=Counter()
    for x in a:
        g=x["BatchID"];p=x["Pool"];s=x["Treatment.batch"];n=integer(x["Nr.Present"]);t=integer(x["Trial"]);y=integer(x["RESPONSE"])
        assert g and p and s in ("F","M","C") and 1<=n<=8 and 1<=t<=25 and y in (0,1)
        if x["Observation.id"] in CORRECTIONS:
            assert y==1
            y=0;fixed.add(x["Observation.id"])
        if g in meta:assert meta[g]==(p,s,n),"batch metadata conflict"
        meta[g]=(p,s,n)
        if s=="C":ex["mixed_sex"]+=1;continue
        if t>20:ex["trial_above20"]+=1;continue
        bins[(g,1 if t<=10 else 2)].append(y)
    assert fixed==CORRECTIONS and len(meta)==84
    assert sum(len(v) for v in bins.values())+sum(ex.values())==len(a)
    for p,s,n in meta.values():all_sizes[str(n)]+=1
    out=[]
    for (g,h),v in sorted(bins.items()):
        p,s,n=meta[g]
        out.append(dict(batch=g,pool=p,sex=s,size=n,phase=h,trials=len(v),detected=sum(v),fraction=mean(v)))
    return out,dict(source_rows=len(r),unique_trials=len(a),source_batches=len(meta),source_pools=len({v[0] for v in meta.values()}),batch_size_distribution=dict(all_sizes),corrections=sorted(fixed),excluded=dict(ex))
def aggregate(rows):
    d=defaultdict(list)
    for r in rows:d[r["batch"]].append(r)
    b={g:dict(pool=v[0]["pool"],size=v[0]["size"],n_phases=len(v),trials=sum(r["trials"] for r in v),observed=mean(r["fraction"] for r in v),expected=mean(r["expected"] for r in v),difference=mean(r["difference"] for r in v)) for g,v in d.items()}
    p=defaultdict(list)
    for g,v in b.items():p[v["pool"]].append(v)
    pools={k:dict(n_batches=len(v),observed=mean(r["observed"] for r in v),expected=mean(r["expected"] for r in v),difference=mean(r["difference"] for r in v)) for k,v in sorted(p.items()) if len(v)>=2}
    chosen=[v for v in b.values() if v["pool"] in pools]
    vals=[v["difference"] for v in pools.values()]
    omit=[mean(vals[:i]+vals[i+1:]) for i in range(len(vals))] if len(vals)>1 else []
    support=len(pools)>=4 and len(chosen)>=12
    pb=sum(v["difference"]>1e-12 for v in chosen);pp=sum(v>1e-12 for v in vals)
    gate=support and mean(vals)>0 and pb>=math.ceil(2*len(chosen)/3) and pp>=math.ceil(2*len(vals)/3) and min(omit)>0
    return dict(by_batch=b,by_pool=pools,eligible_batches=len(chosen),eligible_pools=len(vals),positive_batches=pb,positive_pools=pp,support=support,gate=bool(gate),mean=mean(vals) if vals else None,observed=mean(v["observed"] for v in pools.values()) if vals else None,expected=mean(v["expected"] for v in pools.values()) if vals else None,omission_range=[min(omit),max(omit)] if omit else None)
def compare(rows,min_solo):
    solo=defaultdict(list)
    for r in rows:
        if r["size"]==1 and r["trials"]>=5:solo[(r["pool"],r["sex"],r["phase"])].append(r)
    refs=[];target=[];omitted=[]
    for k,v in sorted(solo.items()):
        refs.append(dict(pool=k[0],sex=k[1],phase=k[2],n_batches=len(v),p=mean(r["fraction"] for r in v),batches=v))
    for r in rows:
        if r["size"]==1:continue
        v=solo[(r["pool"],r["sex"],r["phase"])]
        if r["trials"]<5 or len(v)<min_solo:
            omitted.append(dict(**r,reason="target_trials" if r["trials"]<5 else "reference_support"));continue
        p=mean(x["fraction"] for x in v);e=benchmark(p,r["size"])
        target.append(dict(**r,solo_p=p,solo_batches=len(v),expected=e,difference=r["fraction"]-e))
    return dict(min_solo=min_solo,references=refs,target_phases=target,omitted=omitted,all=aggregate(target),small=aggregate([r for r in target if r["size"]<=4]),large=aggregate([r for r in target if r["size"]>=5]))
def main():
    assert abs(benchmark(.2,2)-.36)<1e-12 and benchmark(0,8)==0 and benchmark(1,8)==1
    z=aggregate([dict(batch="a",pool="p",size=2,trials=5,fraction=.5,expected=.4,difference=.1),dict(batch="b",pool="p",size=2,trials=10,fraction=.3,expected=.4,difference=-.1)])
    assert abs(z["mean"])<1e-12 and not z["support"]
    rows,audit=load()
    o=dict(status="COMPLETE_DESCRIPTIVE",sha256=SHA,audit=audit,synthetic="PASS",primary=compare(rows,1),sensitivity=compare(rows,2),no_prior_refits=True)
    p=Path("predator_guppy_independent_search_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("GUPPY_SEARCH_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
