"""V89 matched disturbance history, actual-calendar interval accounting."""
import csv,hashlib,io,json,math,datetime
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
from independent_v38_source import get
from protection_v77 import describe
URL="https://datadocs.bco-dmo.org/dataset/1000908/file/JE0XPkzsQmQQDr/1000908_v1_benthic_composition_summary.csv"
SHA="d7649810e2a59f1e0a13335049ece0c7ad23eed0efa9a7c46db2959c7cf58f7a"
BLOCKS=("A","B","C","D");H=("1X1","2X2","3X3","Open");N=("Ambient","Enriched");D=("Disturbed","Intact");Y=("Macroalgae","Coral")
def datestr(s):return datetime.date.fromisoformat(s)
def number(s):
    if s.strip().lower() in ("","na","nd","nan","null"):return None
    x=float(s);assert math.isfinite(x) and 0<=x<=100
    return x
def load():
    b=get(URL,2*1024**2);assert len(b)==132246 and hashlib.sha256(b).hexdigest()==SHA
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));a=list(rd);assert len(a)==703 and all(None not in r for r in a)
    rows={};plots={};assign={};dates={};missing=Counter()
    for r in a:
        r={k:v.strip() for k,v in r.items()}
        b,p,h,d,n=r["Block"],r["Block_Plot"],r["Herb_TRT"],r["Disturbance_Trt"],r["Nutrient_Trt"];j=int(r["Time_point"]);t=datestr(r["Date"])
        assert b in BLOCKS and h in H and d in D and n in N and p==b+r["Plot"] and r["Block_Plot_Herb_TRT"]==p+"_"+h and r["Timepoint"]=="T"+str(j)
        assert p not in plots or plots[p]==(b,d,n);plots[p]=(b,d,n)
        assert (b,d,n) not in assign or assign[b,d,n]==p;assign[b,d,n]=p
        assert j not in dates or dates[j]==t;dates[j]=t
        k=(b,d,n,h,j);assert k not in rows
        rows[k]={y:number(r[y]) for y in Y}
        for y,v in rows[k].items():
            if v is None:missing[y]+=1
    assert len(plots)==16 and len(assign)==16 and len({k[:4] for k in rows})==64
    js=sorted(dates);assert js==[0,1,2,3,4,6,8,9,10,11,12] and [dates[j] for j in js]==sorted(dates.values())
    allkeys={(b,d,n,h,j) for b in BLOCKS for d in D for n in N for h in H for j in js}
    assert len(allkeys-set(rows))==1
    return rows,dates,dict(n_rows=len(rows),missing_rows=[list(k) for k in sorted(allkeys-set(rows))],missing_outcomes=dict(missing),plots={k:list(v) for k,v in plots.items()})
def integral(z,dates):
    js=sorted(dates);total=(dates[js[-1]]-dates[js[0]]).days
    used=0;area=0.;intervals=[]
    for a,b in zip(js,js[1:]):
        if z.get(a) is None or z.get(b) is None:continue
        dt=(dates[b]-dates[a]).days;used+=dt;area+=dt*(z[a]+z[b])/2
        intervals.append([a,b])
    ok=z.get(js[0]) is not None and z.get(js[-1]) is not None and used/total>=.8
    return dict(eligible=ok,days_covered=used,total_days=total,intervals=intervals,time_mean=area/used if used else None)
def val(rows,b,d,n,h,j,y):
    return rows.get((b,d,n,h,j),{}).get(y)
def compare(rows,dates,y):
    js=sorted(dates);out={}
    for h in H[:-1]:
        strata={}
        for b in BLOCKS:
            for n in N:
                q={};diff={}
                for j in js:
                    v=[val(rows,b,d,n,h0,j,y) for h0 in (h,"Open") for d in D]
                    if any(x is None for x in v):q[j]=None;diff[j]=None
                    else:
                        dh=v[0]-v[1];do=v[2]-v[3];diff[j]=dict(disturbance_low=dh,disturbance_open=do,contrast=dh-do);q[j]=dh-do
                base=q[0];z={j:v-base if v is not None and base is not None else None for j,v in q.items()}
                a=integral(z,dates)
                strata[b+"|"+n]=dict(a,terminal=z[js[-1]],initial=base,trajectory=z,raw_differences=diff)
        ok=all(s["eligible"] for s in strata.values());o=dict(strata=strata,support=ok)
        if ok:
            sm={}
            for field in ("time_mean","terminal"):
                sm[field]=describe({b:mean(strata[b+"|"+n][field] for n in N) for b in BLOCKS})
            sm["nutrient_modification"]=describe({b:strata[b+"|Enriched"]["time_mean"]-strata[b+"|Ambient"]["time_mean"] for b in BLOCKS})
            z=sm["time_mean"];o.update(summary=sm,gate=z["positive"]>=3 and z["omission_range"][0]>0)
        out[h]=o
    return out
def stocks(rows,dates,y):
    out={};js=sorted(dates)
    for d in D:
        a={}
        for b in BLOCKS:
            for n in N:
                # Common intervals across all four access arms within one main plot.
                v={j:{h:val(rows,b,d,n,h,j,y) for h in H} for j in js}
                z={h:{j:v[j][h] if all(x is not None for x in v[j].values()) else None for j in js} for h in H}
                a[b+"|"+n]={h:dict(integral(z[h],dates),initial=z[h][0],terminal=z[h][js[-1]]) for h in H}
        out[d]=dict(strata=a)
        if all(x["eligible"] for v in a.values() for x in v.values()):
            out[d]["means"]={h:{k:mean(v[h][k] for v in a.values()) for k in ("initial","terminal","time_mean")} for h in H}
            out[d]["block_time_means"]={b:{h:mean(a[b+"|"+n][h]["time_mean"] for n in N) for h in H} for b in BLOCKS}
    return out
def main():
    d0={0:datetime.date(2020,1,1),1:datetime.date(2020,1,11),2:datetime.date(2020,1,21)}
    assert integral({0:0,1:1,2:2},d0)["time_mean"]==1 and not integral({0:0,1:None,2:2},d0)["eligible"]
    rows,dates,a=load()
    o=dict(status="COMPLETE_DESCRIPTIVE",source_sha256=SHA,audit=a,dates={str(j):t.isoformat() for j,t in dates.items()},results={y:compare(rows,dates,y) for y in Y},stocks={y:stocks(rows,dates,y) for y in Y})
    p=Path("predator_v89_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V89_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
