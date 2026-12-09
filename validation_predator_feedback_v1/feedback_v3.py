"""Original bird-fish event comparison and date-heldout next attack location."""
import json,io,math
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import openpyxl
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from schema_v2 import acquire
SPECIES=("ak","gk","kk")
def num(x):
    try:
        z=float(x);return z if math.isfinite(z) else None
    except (ValueError,TypeError):return None
def integer(x):
    z=num(x)
    return int(z) if z is not None and z==int(z) else None
def known(x):return x is not None and str(x).strip() not in ("","NA","None")
def summarize(v):
    a=np.asarray(v,dtype=float);n=len(a)
    if not n:return None
    rng=np.random.default_rng(20261206);b=a[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(a.mean()),interval=np.quantile(b,[.025,.975]).tolist(),positive=int((a>0).sum()),negative=int((a<0).sum()))
def gate(q):
    return bool(q and q["n"]>=6 and 3*q["positive"]>=2*q["n"] and q["interval"][0]>0)
def groupdiff(rows,keys,minn,fields):
    ss=defaultdict(list)
    for r in rows:ss[tuple(r[k] for k in keys)].append(r)
    out=[];stops=[]
    for key,rr in sorted(ss.items(),key=lambda q:str(q[0])):
        a=[r for r in rr if r["centre"]==1];b=[r for r in rr if r["centre"]==0]
        if min(len(a),len(b))<minn:stops.append(dict(key=list(key),centre=len(a),periphery=len(b)));continue
        d=dict(key=list(key),date=rr[0]["date"],species=rr[0]["species"],centre_n=len(a),periphery_n=len(b))
        d["centre"]={k:float(np.mean([r[k] for r in a])) for k in fields};d["periphery"]={k:float(np.mean([r[k] for r in b])) for k in fields}
        d["delta"]={k:d["centre"][k]-d["periphery"][k] for k in fields};out.append(d)
    by=defaultdict(list)
    for r in out:by[r["date"]].append(r)
    date=[dict(date=k,delta={f:float(np.mean([r["delta"][f] for r in v])) for f in fields}) for k,v in sorted(by.items())]
    s={k:summarize([r["delta"][k] for r in date]) for k in fields}
    species={}
    for sp in SPECIES:
        y=[r for r in out if r["species"]==sp];b=defaultdict(list)
        for r in y:b[r["date"]].append(r)
        species[sp]=dict(strata=len(y),dates=len(b),delta={f:summarize([float(np.mean([r["delta"][f] for r in z])) for z in b.values()]) for f in fields})
    return dict(strata=len(out),stopped=len(stops),centre=sum(x["centre_n"] for x in out),periphery=sum(x["periphery_n"] for x in out),summary=s,date_scores=date,species=species,strata_rows=out,stops=stops)
def forecast(rows):
    groups=defaultdict(list)
    for q in rows:groups[q["date"]].append(q)
    out=[];stops=[]
    for date,test in sorted(groups.items()):
        train=[r for k,v in groups.items() if k!=date for r in v];yt=np.array([r["target"] for r in train],dtype=int);y=np.array([r["target"] for r in test],dtype=int)
        q=dict(date=date,train=len(train),test=len(test),train_positive=int(yt.sum()),test_positive=int(y.sum()))
        if len(train)<100 or len(test)<10 or min(yt.sum(),len(yt)-yt.sum())<20 or min(y.sum(),len(y)-y.sum())<5:
            stops.append(dict(q,status="SOURCE_SUPPORT_STOP"));continue
        # Current event attributes only; observed next attack used solely as target.
        X=np.array([r["features"] for r in train]);XX=np.array([r["features"] for r in test]);cnt=Counter(r["date"] for r in train);w=np.array([len(train)/(len(cnt)*cnt[r["date"]]) for r in train])
        losses=[];coef=None
        for k in (X.shape[1]-1,X.shape[1]):
            sc=StandardScaler();a=sc.fit_transform(X[:,:k]);b=sc.transform(XX[:,:k])
            model=LogisticRegression(C=.25,solver="lbfgs",max_iter=400,tol=1e-6,random_state=20261206).fit(a,yt,sample_weight=w)
            p=np.clip(model.predict_proba(b)[:,1],1e-6,1-1e-6);losses.append(float(np.mean(-y*np.log(p)-(1-y)*np.log1p(-p))))
            if k==X.shape[1]:coef=float(model.coef_[0,-1])
        out.append(dict(q,B=losses[0],W=losses[1],gain=losses[0]-losses[1],wave_coef=coef))
    s=summarize([r["gain"] for r in out])
    return dict(summary=s,gate=gate(s),heldout=out,stops=stops)
def main():
    raw=acquire(63783900,185236,"92564cda18673ae76b0bc096c451c276","c19f6e0cc53e85ba3ef88d9c9f8e555bfd323c544ee01a8de288b6387046f08a")
    wb=openpyxl.load_workbook(io.BytesIO(raw),data_only=True,read_only=True);rr=list(wb["events"].values)
    original=[dict(zip(rr[0],x)) for x in rr[1:] if any(v is not None for v in x)];assert len(original)==817
    seq=defaultdict(list);valid=[];bad=Counter()
    for r in original:
        ix=integer(r["attack_in_sequence"]);last=integer(r["is_last_atk"])
        if not all(known(r[k]) for k in ("recording_date","sample_ID","video_id","sequence_number","loc_ID","pred_sp")) or ix is None or ix<1 or last not in (0,1) or r["pred_sp"] not in SPECIES:
            bad["BAD_ID_INDEX_LAST"]+=1;continue
        r=dict(r,date=str(r["recording_date"])[:10],site=r["loc_ID"],species=r["pred_sp"],sample=str(r["sample_ID"]),seq=str(r["sequence_number"]),index=ix,last=last,clock=num(r["daytime_numeric"]))
        r["centre"]=1 if r["centrality_fact"]=="centre" else 0 if r["centrality_fact"]=="periphery" else None
        r["capture"]=1 if r["success"]=="yes" else 0 if r["success"]=="no" else None
        r["wave"]=integer(r["waves"]);r["area"]=num(r["shoal_size"]);r["repeat"]=1-last
        valid.append(r);seq[r["sample"],r["seq"]].append(r)
    assert len(valid)+sum(bad.values())==817
    assert len({r["date"] for r in valid})==10
    complete=[r for r in valid if r["centre"] is not None and r["capture"] is not None and r["wave"] is not None and r["wave"]>=0]
    fields=("capture","wave","repeat")
    desc=groupdiff(complete,("date","site","species"),3,fields)
    within=groupdiff(complete,("sample","seq"),1,fields)
    pairs=[];wait=[];ps=Counter();agreement=[]
    for key,z in sorted(seq.items()):
        if len({(r["date"],r["site"],r["species"]) for r in z})!=1 or len({r["index"] for r in z})!=len(z):
            ps["AMBIGUOUS_SEQUENCE"]+=len(z);continue
        z=sorted(z,key=lambda r:r["index"])
        for a,b in zip(z,z[1:]):
            if b["index"]!=a["index"]+1 or a["video_id"]!=b["video_id"] or a["last"]!=0 or a["clock"] is None or b["clock"] is None or b["clock"]<=a["clock"]:
                ps["GAP_OR_VIDEO_OR_CLOCK"]+=1;continue
            dt=b["clock"]-a["clock"];cap=num(b["cap_inter"])
            if cap is not None and cap>0:agreement.append(abs(dt-cap))
            if a["centre"] is None or b["centre"] is None:
                ps["UNCLASSIFIED_OR_OUTSIDE"]+=1;continue
            if a["capture"] is None or a["wave"] is None or a["wave"]<0 or a["area"] is None or a["area"]<=0:
                ps["MISSING_PREVIOUS_CONTEXT"]+=1;continue
            wait.append(dict(a,log_gap=math.log(dt)))
            x=[int(a["species"]=="gk"),int(a["species"]=="kk"),a["centre"],a["capture"],math.log(a["area"]),math.log1p(a["index"]),math.log1p(a["wave"])]
            pairs.append(dict(date=a["date"],site=a["site"],species=a["species"],target=b["centre"],features=x))
    pred=forecast(pairs)
    timing=groupdiff(wait,("date","site","species"),3,("log_gap",))
    o=dict(status="COMPLETED_EXPLORATORY",source_rows=len(original),valid_event_rows=len(valid),event_stops=dict(bad),complete_event_rows=len(complete),seq_keys=len(seq),pairs=len(pairs),pair_stops=dict(ps),clock_vs_cap_interval=dict(n=len(agreement),within_1s=sum(x<=1 for x in agreement),median_abs_difference=float(np.median(agreement)) if agreement else None),matched=desc,within_sequence=within,tradeoff_gate=gate(desc["summary"]["capture"]) and gate(desc["summary"]["wave"]),next_location=pred,waiting_conditional=timing,claim_limit="Same published sample, known repeat inside events only; no full observation exposure, no causal effect or observed quitting; original paper already reports centrality and priming effects.")
    Path("predator_feedback_v3.json").write_text(json.dumps(o,indent=2))
    compact={k:v for k,v in o.items() if k not in ("matched","within_sequence","waiting_conditional")}
    for k in ("matched","within_sequence","waiting_conditional"):compact[k]={z:v for z,v in o[k].items() if z not in ("strata_rows","stops")}
    print("PREDATOR_FEEDBACK_RESULT "+json.dumps(compact,separators=(",",":")),flush=True)
if __name__=="__main__":main()
