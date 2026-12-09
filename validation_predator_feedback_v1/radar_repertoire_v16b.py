"""Original broad-scale radar daily repertoire co-expression, fixed conditional rotations."""
import csv,io,json,hashlib,math,datetime,itertools
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from source_v1b import get
SHA="b6efee264f0bbdf5cd9a3ffc0576a295340c822dc49ad9991d29f32363f0a908"
HEADER=["Ship","Day","Birds","Rake","Train","Chess","Cluster","Parrallel","Lat","Lon"]
PATS=("Rake","Train","Chess","Cluster")
PAIRS=list(itertools.combinations(range(4),2))
EXPECTED={"Rake":280,"Train":203,"Chess":208,"Cluster":307,"Parrallel":18}
def source():
    b=get("https://api.figshare.com/v2/file/download/68623528",1024**2,50)
    assert len(b)==28520 and hashlib.sha256(b).hexdigest()==SHA and hashlib.md5(b).hexdigest()=="54e7426ed8245e7d622e4dda9a73417e"
    a=list(csv.reader(io.StringIO(b.decode("utf-8-sig")),delimiter=","))
    assert len(a)==417 and a[8]==HEADER and all(len(x)==10 for x in a)
    rows=[]
    for x in a[9:]:
        r=dict(zip(HEADER,x));assert r["Ship"] and r["Birds"] in ("1","2") and all(r[k] in ("1","NaN") for k in EXPECTED)
        d=datetime.datetime.strptime(r["Day"],"%Y%m%d").date()
        try:la=float(r["Lat"]);lo=float(r["Lon"]);geo_ok=math.isfinite(la) and math.isfinite(lo) and -90<=la<=90 and -180<=lo<=180
        except ValueError:la=lo=float("nan");geo_ok=False
        rows.append(dict(ship=r["Ship"],day=d,density=int(r["Birds"]),lat=la,lon=lo,geo_ok=geo_ok,x=np.array([int(r[k]=="1") for k in PATS],dtype=np.int8),par=int(r["Parrallel"]=="1")))
    assert len(rows)==len({(r["ship"],r["day"]) for r in rows})==408
    counts={k:sum(int(r["x"][i]) for r in rows) for i,k in enumerate(PATS)};counts["Parrallel"]=sum(r["par"] for r in rows)
    assert counts==EXPECTED,("PUBLISHED_MARGIN_STOP",counts)
    geo=[r for r in rows if r["geo_ok"]]
    excluded=[dict(ship=r["ship"],day=str(r["day"]),lat=str(r["lat"]),lon=str(r["lon"])) for r in rows if not r["geo_ok"]]
    meta=dict(rows=len(rows),geographic_rows=len(geo),invalid_coordinates=excluded,ships=dict(Counter(r["ship"] for r in rows)),patterns=counts,density=dict(Counter(r["density"] for r in rows)),years=dict(Counter(r["day"].year for r in rows)),range=dict(lat=[min(r["lat"] for r in geo),max(r["lat"] for r in geo)],lon=[min(r["lon"] for r in geo),max(r["lon"] for r in geo)]))
    print("RADAR_ADMISSION "+json.dumps(meta,separators=(",",":")),flush=True)
    return geo,counts,meta
def segments(rows,shift):
    by=defaultdict(list)
    for r in rows:by[r["ship"]].append(r)
    out=[]
    for ship,rr in sorted(by.items()):
        current=[];prev=None
        for r in sorted(rr,key=lambda a:a["day"]):
            cell=None if shift is None else (math.floor((r["lat"]+shift)/10),math.floor((r["lon"]+shift)/10))
            key=(r["density"],cell)
            if current and (key!=prev or (r["day"]-current[-1]["day"]).days!=1):
                out.append(current);current=[]
            current.append(r);prev=key
        if current:out.append(current)
    return out
def summar(a):
    n=len(a)
    if not n:return None
    a=np.asarray(a);rng=np.random.default_rng(20261206);v=a[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(a.mean()),interval=np.quantile(v,[.025,.975]).tolist(),positive=int((a>0).sum()),negative=int((a<0).sum()),zero=int((a==0).sum()))
def panel(rows,shift):
    runs=segments(rows,shift);stops=Counter();ss=[];rng=np.random.default_rng(20261206)
    for r in runs:
        x=np.array([a["x"] for a in r]);n=len(x);p=x.mean(0)
        if n<4:stops["LT4_DAYS"]+=1;continue
        if sum((p>0)&(p<1))<2:stops["LT2_VARIABLE_PATTERNS"]+=1;continue
        obs=np.array([np.mean(x[:,i]*x[:,j]) for i,j in PAIRS]);ex=np.array([p[i]*p[j] for i,j in PAIRS])
        # Relative shift overlap vectors preserve original full circular shapes.
        overlap=np.array([[np.mean(x[:,i]*np.roll(x[:,j],d)) for d in range(n)] for i,j in PAIRS])
        assert np.max(abs(overlap.mean(1)-ex))<1e-12
        draw=rng.integers(n,size=(10000,4));values=np.array([overlap[k,(draw[:,j]-draw[:,i])%n] for k,(i,j) in enumerate(PAIRS)]).T
        gain=obs-ex
        ss.append(dict(ship=r[0]["ship"],density=r[0]["density"],start=str(r[0]["day"]),end=str(r[-1]["day"]),days=n,observed=float(obs.mean()),expected=float(ex.mean()),gain=float(gain.mean()),pair_gain=gain.tolist(),margins=x.sum(0).tolist(),null=(values-ex).mean(1)))
    by=defaultdict(list)
    for q in ss:by[q["ship"]].append(q)
    ship=[]
    for k,z in sorted(by.items()):
        ship.append(dict(ship=k,runs=len(z),days=sum(v["days"] for v in z),gain=float(np.mean([v["gain"] for v in z])),observed=float(np.mean([v["observed"] for v in z])),expected=float(np.mean([v["expected"] for v in z])),pairs=np.mean([v["pair_gain"] for v in z],axis=0).tolist()))
    q=summar([s["gain"] for s in ship]);n=len(ship);days=sum(s["days"] for s in ship)
    if not ship:return dict(status="SUPPORT_STOP",total_runs=len(runs),stops=dict(stops),ships=0,runs=0,days=0,positive_gate=False,negative_gate=False)
    null=np.mean([np.mean([v["null"] for v in z],axis=0) for z in by.values()],axis=0);v=q["mean"]
    pp=(1+int((null>=v).sum()))/10001;pn=(1+int((null<=v).sum()))/10001;pt=(1+int((abs(null)>=abs(v)).sum()))/10001
    support=n>=4 and len(ss)>=10 and days>=60
    d={}
    for k in (1,2):
        b=defaultdict(list)
        for z in ss:
            if z["density"]==k:b[z["ship"]].append(z)
        d[str(k)]=dict(runs=sum(map(len,b.values())),ships=len(b),days=sum(z["days"] for rr in b.values() for z in rr),summary=summar([float(np.mean([q["gain"] for q in rr])) for rr in b.values()]))
    return dict(status="EVALUATED" if support else "DESCRIPTIVE_SUPPORT_STOP",total_runs=len(runs),stops=dict(stops),ships=n,runs=len(ss),days=days,summary=q,observed=float(np.mean([s["observed"] for s in ship])),expected=float(np.mean([s["expected"] for s in ship])),null_interval=np.quantile(null,[.025,.975]).tolist(),p_positive=pp,p_negative=pn,p_two_sided=pt,positive_gate=bool(support and 3*q["positive"]>=2*n and q["interval"][0]>0 and pp<=.05),negative_gate=bool(support and 3*q["negative"]>=2*n and q["interval"][1]<0 and pn<=.05),pair_gains={PATS[i]+"+"+PATS[j]:summar([s["pairs"][k] for s in ship]) for k,(i,j) in enumerate(PAIRS)},density=d,ship_scores=ship,run_scores=[{k:v for k,v in z.items() if k!="null"} for z in ss])
def main():
    rows,counts,meta=source();a=panel(rows,0);b=panel(rows,5);c=panel(rows,None)
    o=dict(status="COMPLETED_EXPLORATORY",source_rows=408,admission=meta,source_sha=SHA,published_counts=counts,ship_counts=dict(Counter(r["ship"] for r in rows)),primary=a,shifted=b,no_grid=c,positive_gate=a["positive_gate"] and b["positive_gate"],negative_gate=a["negative_gate"] and b["negative_gate"],claim_limit="Same-day pattern co-recording, conditional on ideal observed days, coarse density and ship/contiguous segments. No simultaneous configuration, actual fish detection, causal interaction, true trips or prey capture outcomes.")
    Path("radar_repertoire_v16b.json").write_text(json.dumps(o,indent=2))
    print("RADAR_REPERTOIRE_V16B_RESULT "+json.dumps(o,separators=(",",":")),flush=True)
if __name__=="__main__":main()
