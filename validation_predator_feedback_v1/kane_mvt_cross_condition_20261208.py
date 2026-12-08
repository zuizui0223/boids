"""New MVT target experiments; read saved V54 only, no previous refit."""
import csv,hashlib,io,json,math
from fractions import Fraction
from pathlib import Path
from collections import defaultdict
from statistics import mean
from independent_v38_source import get
URL="https://cdn.elifesciences.org/articles/48429/elife-48429-fig1-data1-v2.csv"
SHA="88b80bc1e6939a2968d59cd9ee91c0dce850e8e22fec33d41917e6446a94e14b"
P={"Deplete":(21487,{"deplete_8":(90,8,12,12),"deplete_16":(90,16,12,12)}),"Scale":(18949,{"single":(90,8,10,10),"double":(180,16,20,20)}),"HT":(16929,{"HT_0":(90,8,15,15),"HT_3":(90,8,15,15)})}
def reward(q,d,h):
    assert isinstance(h,int) and h>=0
    return sum(max(0,q-d*j) for j in range(min(h,(q+d-1)//d)))
def rate(par,h):
    q,d,H,T=par
    return Fraction(reward(q,d,h),H*h+T)
def opt(par):
    q,d,H,T=par
    a=[rate(par,h) for h in range((q+d-1)//d+1)]
    b=max(a);o=[i for i,v in enumerate(a) if v==b]
    assert all(reward(q,d,h)*b.denominator<=(H*h+T)*b.numerator for h in range(len(a)))
    return dict(h=o[0],ties=o,rate=float(b),exact=str(b))
def integer(v):
    x=float(v);assert math.isfinite(x) and x.is_integer() and x>=0
    return int(x)
def descr(a):
    vals=list(a.values());loo=[mean(vals[:i]+vals[i+1:]) for i in range(len(vals))]
    return dict(mean=mean(vals),positive=sum(v>1e-12 for v in vals),negative=sum(v< -1e-12 for v in vals),omission_range=[min(loo),max(loo)],by_rat=a)
def panel(name,rows,rats,bias):
    n,conds=P[name];a=[r for r in rows if r["Experiment"]==name]
    assert len(a)==n
    assert {r["Subject"] for r in a}==set(rats)
    assert set(r["Treatment"] for r in a)==set(conds)
    assert set(integer(r["Decision"]) for r in a)=={0,1}
    keys=[tuple(r[k] for k in ("Subject","Treatment","Date","Trial")) for r in a]
    assert len(keys)==len(set(keys)),"duplicate session/trial key"
    leaves=[r for r in a if integer(r["Decision"])==1]
    raw=defaultdict(list)
    scales=[s for s in (1,1000) if all(abs(float(r["startVolume"])*s-conds[r["Treatment"]][0])<1e-6 for r in leaves)]
    assert len(scales)==1,"volume encoding"
    for r in leaves:
        c=r["Treatment"];q,d,H,T=conds[c]
        assert abs(float(r["TravelTime"])-T)<1e-6,"travel time mismatch"
        raw[(r["Subject"],c)].append(integer(r["PriorPresses"]))
    assert all(len(raw[g,c])>=5 for g in rats for c in conds)
    oracle={c:opt(par) for c,par in conds.items()}
    cells={}
    for g in rats:
        cells[g]={}
        for c,par in conds.items():
            h=raw[g,c];q,d,H,T=par
            G=sum(reward(q,d,v) for v in h);time=sum(H*v+T for v in h)
            r=G/time;ratio=r/oracle[c]["rate"]
            assert 0<=ratio<=1+1e-10
            cells[g][c]=dict(n=len(h),mean_harvests=mean(h),deviation=mean(h)-oracle[c]["h"],reward_sum=G,time_sum=time,rate=r,oracle_ratio=ratio,zero=sum(v==0 for v in h),beyond_positive=sum(v>(q+d-1)//d for v in h))
    summary={c:{k:mean(cells[g][c][k] for g in rats) for k in ("mean_harvests","deviation","rate","oracle_ratio")} for c in conds}
    scores={}
    for g in rats:
        train=[r for r in rats if r!=g]
        loss=defaultdict(list)
        for c in conds:
            y=cells[g][c]["mean_harvests"];N=oracle[c]["h"];E=mean(cells[r][c]["mean_harvests"] for r in train)
            for m,p in (("N",N),("NBtravel",N+bias[g]),("E",E)):loss[m].append((y-p)**2)
        scores[g]={m:mean(v) for m,v in loss.items()}
    mse={m:mean(v[m] for v in scores.values()) for m in ("N","NBtravel","E")}
    contrasts={x+"-"+y:descr({g:scores[g][x]-scores[g][y] for g in rats}) for x,y in (("N","NBtravel"),("NBtravel","E"))}
    for k,v in contrasts.items():
        x,y=k.split("-");assert abs(v["mean"]-(mse[x]-mse[y]))<1e-10
    c0,c1=conds.keys()
    paired={k:descr({g:cells[g][c1][k]-cells[g][c0][k] for g in rats}) for k in ("mean_harvests","deviation","rate","oracle_ratio")}
    return dict(status="COMPLETE",source_rows=len(a),leaves=len(leaves),volume_scale=scales[0],conditions=conds,oracle=oracle,cells=cells,condition_summary=summary,paired_second_minus_first=paired,transfer_scores=scores,mse=mse,contrasts=contrasts,gate=contrasts["N-NBtravel"]["mean"]>0 and contrasts["N-NBtravel"]["positive"]>=6)
def test():
    assert reward(90,8,0)==0 and reward(90,8,2)==172 and reward(90,8,12)==reward(90,8,100)
    for h in range(25):assert rate((90,8,10,10),h)==rate((180,16,20,20),h)
    assert opt((90,8,10,10))==opt((180,16,20,20))
def main():
    test()
    vpath=Path(__file__).with_name("kane_mvt_v54_summary.json");vb=vpath.read_bytes();v=json.loads(vb)
    assert v["status"]=="COMPLETE_DESCRIPTIVE" and v["sha256"]==SHA
    saved=v["analysis"]["cells"];rats=sorted({x["rat"] for x in saved})
    assert len(rats)==8 and len(saved)==48 and all(sum(x["rat"]==g for x in saved)==6 for g in rats)
    bias={g:mean(x["mean_signed_deviation"] for x in saved if x["rat"]!=g) for g in rats}
    out=dict(status="SOURCE_STOP",synthetic="PASS",sha256=SHA,saved_v54_sha256=hashlib.sha256(vb).hexdigest(),bias=bias)
    try:
        b=get(URL,20*1024**2);assert len(b)==18061643 and hashlib.sha256(b).hexdigest()==SHA
        rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd)
        assert len(rows)==102909 and len(set(rd.fieldnames))==len(rd.fieldnames) and all(None not in r and all(v is not None for v in r.values()) for r in rows)
        out["status"]="SOURCE_VERIFIED";panels={}
        for name in P:
            try:panels[name]=panel(name,rows,rats,bias)
            except Exception as e:panels[name]=dict(status="STOP",error=type(e).__name__+": "+str(e))
        out["panels"]=panels
        if all(p["status"]=="COMPLETE" for p in panels.values()):
            out["status"]="COMPLETE_DESCRIPTIVE";out["all_experiments_gate"]=all(p["gate"] for p in panels.values())
            out["macro_mse"]={m:mean(p["mse"][m] for p in panels.values()) for m in ("N","NBtravel","E")}
    except Exception as e:out["error"]=type(e).__name__+": "+str(e)
    p=Path("predator_mvt_cross_condition_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("MVT_CROSS_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
