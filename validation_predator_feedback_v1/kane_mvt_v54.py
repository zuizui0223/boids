"""V54 nominal discrete reward-rate accounting; no prior analysis rerun."""
import csv,hashlib,io,itertools,json,math
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean
from independent_v38_source import get
URL="https://cdn.elifesciences.org/articles/48429/elife-48429-fig1-data1-v2.csv"
SHA="88b80bc1e6939a2968d59cd9ee91c0dce850e8e22fec33d41917e6446a94e14b"
Q=(60,90,120); T=(10,30)
def gain(q,h):
    assert isinstance(h,int) and h>=0
    return sum(max(0,q-8*j) for j in range(min(h,(q+7)//8)))
def optimize(t,minimum):
    best=None;policies=[]
    for h in itertools.product(*(range(minimum,(q+7)//8+1) for q in Q)):
        n=sum(gain(q,k) for q,k in zip(Q,h));d=10*sum(h)+3*t
        v=Fraction(n,d)
        if best is None or v>best:best=v;policies=[h]
        elif v==best:policies.append(h)
    for h in itertools.product(*(range(minimum,(q+7)//8+1) for q in Q)):
        n=sum(gain(q,k) for q,k in zip(Q,h));d=10*sum(h)+3*t
        assert n*best.denominator<=d*best.numerator
    return dict(rate=float(best),rate_exact=str(best),policies=policies,policy=list(min(policies)))
def integer(v):
    f=float(v);assert math.isfinite(f) and f.is_integer() and f>=0
    return int(f)
def load():
    b=get(URL,20*1024**2);assert len(b)==18061643 and hashlib.sha256(b).hexdigest()==SHA
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""))
    assert len(set(rd.fieldnames))==len(rd.fieldnames)
    assert set(("Experiment","Subject","Treatment","Date","Trial","Decision","TravelTime","startVolume","PriorPresses"))<=set(rd.fieldnames)
    rows=list(rd);assert len(rows)==102909 and all(None not in r and all(v is not None for v in r.values()) for r in rows)
    a=[r for r in rows if r["Experiment"]=="Travel"];assert len(a)==22496
    key=[tuple(r[x] for x in ("Subject","Treatment","Date","Trial")) for r in a]
    assert len(set(key))==len(key),"duplicate session trial key"
    assert all(r["Subject"] and r["Date"] and integer(r["Trial"])>=0 and r["Treatment"] in ("Travel_10","Travel_30") for r in a)
    assert set(integer(r["Decision"]) for r in a)=={0,1}
    leaves=[r for r in a if integer(r["Decision"])==1]
    actual=set(float(r["startVolume"]) for r in leaves);assert all(math.isfinite(x) for x in actual)
    def map_volume(x,s):
        matches=[q for q in Q if abs(s*x-q)<=1e-6]
        return matches[0] if len(matches)==1 else None
    scales=[s for s in (1,1000) if all(map_volume(x,s) is not None for x in actual)]
    assert len(scales)==1,"unknown volume encoding"
    scale=scales[0];groups=defaultdict(list)
    for r in leaves:
        t=integer(r["TravelTime"]);assert t in T and r["Treatment"]==f"Travel_{t}"
        h=integer(r["PriorPresses"]);q=map_volume(float(r["startVolume"]),scale)
        assert q is not None
        groups[(r["Subject"],t,q)].append(h)
    rats=sorted({r["Subject"] for r in a});assert len(rats)==8
    counts={g:{str(t):{str(q):len(groups[(g,t,q)]) for q in Q} for t in T} for g in rats}
    assert all(len(groups[(g,t,q)])>=5 for g in rats for t in T for q in Q),"support stop"
    return rats,groups,dict(source_rows=len(rows),travel_rows=len(a),explicit_leave_rows=len(leaves),nonleave_rows=len(a)-len(leaves),volume_conversion_to_microlitre=scale,source_volume_values=sorted(actual),counts=counts,source_subjects=len(rats))
def eval_all(rats,groups):
    opt={t:{str(m):optimize(t,m) for m in (0,1)} for t in T}
    cells=[];rates=[]
    means={}
    for g in rats:
        for t in T:
            c=[];z=0
            for i,q in enumerate(Q):
                h=groups[(g,t,q)];v=mean(h);n=len(h);z+=h.count(0);means[(g,t,q)]=v
                o=opt[t]["0"]["policy"][i]
                x=dict(rat=g,travel=t,quality=q,n=n,mean_harvests=v,min_harvests=min(h),max_harvests=max(h),zero_harvests=h.count(0),beyond_positive_rewards=sum(k>(q+7)//8 for k in h),oracle_harvests=o,mean_signed_deviation=v-o,mean_nominal_reward=mean(gain(q,k) for k in h),mean_nominal_time=mean(10*k+t for k in h))
                c.append(x);cells.append(x)
            rate=sum(x["mean_nominal_reward"] for x in c)/sum(x["mean_nominal_time"] for x in c)
            f=rate/opt[t]["0"]["rate"];assert 0<=f<=1+1e-10
            f1=None if z else rate/opt[t]["1"]["rate"]
            if f1 is not None:assert 0<=f1<=1+1e-10
            rates.append(dict(rat=g,travel=t,nominal_rate=rate,oracle_ratio=f,forced_first_ratio=f1,mean_signed_deviation=mean(x["mean_signed_deviation"] for x in c),zero_harvests=z))
    transfer=[]
    for g in rats:
        training=[r for r in rats if r!=g]
        bias=mean(means[(r,t,q)]-opt[t]["0"]["policy"][i] for r in training for t in T for i,q in enumerate(Q))
        scores=defaultdict(list)
        for t in T:
            for i,q in enumerate(Q):
                y=means[(g,t,q)]
                a=opt[t]["0"]["policy"][i]
                e=mean(means[(r,t,q)] for r in training)
                for m,v in (("N",a),("NB",a+bias),("E",e)):scores[m].append((y-v)**2)
        transfer.append(dict(rat=g,training_bias=bias,mse={m:mean(v) for m,v in scores.items()}))
    agg=[]
    for t in T:
        v=[r for r in rates if r["travel"]==t];a=[r["oracle_ratio"] for r in v]
        agg.append(dict(travel=t,mean_oracle_ratio=mean(a),min_oracle_ratio=min(a),max_oracle_ratio=max(a),at_least_90_percent=sum(x>=.9 for x in a),mean_signed_deviation=mean(r["mean_signed_deviation"] for r in v),zero_harvests=sum(r["zero_harvests"] for r in v),forced_first_applicable=sum(r["forced_first_ratio"] is not None for r in v)))
    mse={m:mean(r["mse"][m] for r in transfer) for m in ("N","NB","E")}
    compare={a+"-"+b:dict(mean=mean(r["mse"][a]-r["mse"][b] for r in transfer),positive=sum(r["mse"][a]>r["mse"][b] for r in transfer)) for a,b in (("N","NB"),("NB","E"))}
    return dict(status="COMPLETE_DESCRIPTIVE",optima=opt,cells=cells,rates=rates,condition_summary=agg,transfer=transfer,transfer_mse=mse,transfer_contrasts=compare)
def test():
    assert gain(60,0)==0 and gain(60,1)==60 and gain(60,2)==112 and gain(60,8)==gain(60,100)
    assert optimize(10,0)["policy"]==[0,3,7]
    assert optimize(10,1)["policy"]==[1,3,7]
    assert optimize(30,0)["policy"]==[2,5,9]
def main():
    test();out=dict(status="SOURCE_STOP",synthetic="PASS",sha256=SHA)
    try:
        rats,groups,audit=load();out["audit"]=audit;out["status"]="SOURCE_VERIFIED"
        out["analysis"]=eval_all(rats,groups);out["status"]="COMPLETE_DESCRIPTIVE"
    except Exception as e:
        out["error"]=type(e).__name__+": "+str(e)
        if out["status"]=="SOURCE_VERIFIED":out["status"]="ANALYSIS_STOP"
    p=Path("predator_v54_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V54_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
