"""Original bird direction horizon v8; no original coordinates/IDs exported."""
import argparse,csv,gzip,math,json,hashlib,tempfile,time,warnings
from pathlib import Path
from bisect import bisect_right
from datetime import timedelta,timezone
from collections import Counter,defaultdict
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import ConvergenceWarning
from source_preflight import download_and_pin,parse_stamp,haversine_m
from ameland_external_site import original_gps
from original_heading_tide import unit_direction,ORIGINAL_FIELDS,MIN_KMPH,MAX_KMPH,MIN_DT_S,MAX_DT_S
from source_gate_2012 import REGIONS
from original_rws_cached_transport import OriginalRwsCache,observed_original_rws_year_cached
from run_bearing_audit import require_original
H=(1,2,4,8)
STATIONS={"schiermonnikoog":"schiermonnikoog.waddenzee","ameland":"ameland.nes"}
GHOST=(3,7,11)
def read_hourly(path,site):
    groups=defaultdict(dict);seen=set();audit=Counter();bounds=REGIONS[site]
    with gzip.open(path,'rt',encoding='utf-8-sig',newline='') as fh:
        reader=csv.DictReader(fh);assert ORIGINAL_FIELDS<=set(reader.fieldnames or [])
        for row in reader:
            audit["raw"]+=1
            eid=(row.get("event-id") or "").strip()
            if not eid or eid in seen:continue
            seen.add(eid)
            bird=(row.get("individual-local-identifier") or "").strip()
            if not bird or row["visible"].strip().upper() in ("FALSE","0"):continue
            try:t=parse_stamp(row["timestamp"]).replace(tzinfo=timezone.utc);lat=float(row["location-lat"]);lon=float(row["location-long"])
            except (ValueError,TypeError):continue
            if not all(map(math.isfinite,(lat,lon))) or not(bounds[0]<=lat<=bounds[1] and bounds[2]<=lon<=bounds[3]):continue
            h=t.replace(minute=0,second=0,microsecond=0)
            if h not in groups[bird] or t<groups[bird][h][0]:groups[bird][h]=(t,lat,lon)
    audit["birds"]=len(groups);audit["hourly_fixes"]=sum(map(len,groups.values()))
    return groups,dict(audit)
def step(a,b):
    dt=(b[0]-a[0]).total_seconds()
    if not MIN_DT_S<=dt<=MAX_DT_S:return None
    s=haversine_m(a,b)*3.6/dt
    if not MIN_KMPH<=s<=MAX_KMPH:return None
    u=unit_direction(a,b)
    if u is None:return None
    return (*u,math.log1p(s))
def anchors(groups,year):
    out=[];audit=Counter()
    offsets=sorted({-1,0,*H,*(h-1 for h in H)})
    for bird,fix in groups.items():
        for hr,b in sorted(fix.items()):
            if b[0].year!=year:continue
            d={i:fix.get(hr+timedelta(hours=i)) for i in offsets}
            if any(v is None for v in d.values()):audit["missing_endpoint"]+=1;continue
            if any(v[0].year!=year for v in d.values()):audit["cross_year"]+=1;continue
            prev=step(d[-1],d[0]);future=[step(d[h-1],d[h]) for h in H]
            if prev is None or any(v is None for v in future):audit["invalid_step"]+=1;continue
            t,lat,lon=b
            out.append(dict(bird=bird,t=t,pos=(lat,lon),prev=prev,target=[v[:2] for v in future],elapsed=[(d[h][0]-t).total_seconds()/3600 for h in H]))
    return filter_birds(out),dict(audit)
def filter_birds(rows):
    n=Counter(r["bird"] for r in rows)
    return [r for r in rows if n[r["bird"]]>=10]
def support(train,test):
    tr={r["bird"] for r in train};te={r["bird"] for r in test}
    w={r["t"].isocalendar()[:2] for r in test}
    return dict(train=len(train),test=len(test),train_birds=len(tr),test_birds=len(te),shared_birds=len(tr&te),weeks=len(w),admit=len(train)>=500 and len(test)>=300 and min(len(tr),len(te))>=5 and len(w)>=4)
def tide_at(tide,t):
    j=bisect_right(tide.times,t)-1
    if j<2 or (t-tide.times[j]).total_seconds()>600 or (tide.times[j]-tide.times[j-2]).total_seconds()!=1200:return None
    h=tide.heights[j];rate=3*(h-tide.heights[j-2]);phase=1 if rate>.012 else (-1 if rate<-.012 else 0)
    return (h,h*h,rate,phase,h*phase)
def match_tide(rows,tide):
    out=[]
    for r in rows:
        tt=[tide_at(tide,r["t"]-timedelta(days=d)) for d in (0,*GHOST)]
        if any(a is None for a in tt):continue
        out.append(dict(r,tide=tt))
    return filter_birds(out)
def clock(r):
    t=r["t"];hour=t.hour+t.minute/60+t.second/3600;day=t.timetuple().tm_yday+hour/24
    return [v for j in (1,2,3) for v in (math.sin(2*math.pi*j*hour/24),math.cos(2*math.pi*j*hour/24))]+[v for j in (1,2) for v in (math.sin(2*math.pi*j*day/365.25),math.cos(2*math.pi*j*day/365.25))]
def features(rows,has_tide):
    c=np.array([clock(r) for r in rows]);h=np.column_stack([c,np.array([r["prev"] for r in rows])])
    p=np.array([r["pos"] for r in rows])-np.array([53.45,6.])
    x,y=p.T;hp=np.column_stack([h,x,y,x*x,y*y,x*y]);out={"C":c,"H":h,"HP":hp}
    if has_tide:
        a=np.array([r["tide"] for r in rows])
        for i,d in enumerate((0,*GHOST)):out["T"+str(d)]=np.column_stack([hp,a[:,i]])
    return out
def classes(v,offset):
    return (np.floor(((np.arctan2(v[...,1],v[...,0])+offset)%(2*np.pi))/(2*np.pi/8)).astype(int)%8)
def predict(x,z,y,w):
    if len(set(y.tolist()))!=8:raise ValueError("TRAIN_HEADING_CLASS_SUPPORT_STOP")
    sc=StandardScaler().fit(x);m=LogisticRegression(C=.25,solver="lbfgs",max_iter=1000)
    with warnings.catch_warnings():
        warnings.simplefilter("error",ConvergenceWarning);m.fit(sc.transform(x),y,sample_weight=w)
    assert np.array_equal(m.classes_,np.arange(8))
    return m.predict_proba(sc.transform(z))
def loss_cube(train,test,has_tide,offset):
    xx=features(train,has_tide);zz=features(test,has_tide);models=list(xx)
    y=classes(np.array([r["target"] for r in train]),offset);z=classes(np.array([r["target"] for r in test]),offset)
    n=Counter(r["bird"] for r in train);w=np.array([1/n[r["bird"]] for r in train]);w*=len(w)/w.sum()
    a=np.empty((len(test),len(H),len(models)))
    for j,h in enumerate(H):
        for k,name in enumerate(models):
            p=predict(xx[name],zz[name],y[:,j],w)
            a[:,j,k]=-np.log(np.maximum(p[np.arange(len(test)),z[:,j]],1e-15))
    return a,models
def group_cube(test,a):
    birds=defaultdict(list);weeks=defaultdict(lambda:defaultdict(list))
    for i,r in enumerate(test):
        b=r["bird"];birds[b].append(i);weeks[r["t"].isocalendar()[:2]][b].append(i)
    return np.array([a[v].mean(0) for v in birds.values()]),np.array([np.mean([a[v].mean(0) for v in q.values()],axis=0) for q in weeks.values()])
def stats(a,models,seed):
    ix={m:i for i,m in enumerate(models)};rng=np.random.default_rng(seed)
    mean=a.mean(0);boot=a[rng.integers(len(a),size=(10000,len(a)))].mean(1)
    def val(z,m,n):return z[...,ix[m]]-z[...,ix[n]]
    def ci(v):return np.quantile(v,[.025,.975]).tolist()
    def metric(q,b,s):return dict(mean=float(q),interval=ci(b),positive=int(np.sum(s>0)),n=len(s))
    hist=val(a,"C","H");hb=val(boot,"C","H")
    pos=val(a,"H","HP");pb=val(boot,"H","HP")
    d=metric(hist.mean(0)[0]-hist.mean(0)[-1],hb[:,0]-hb[:,-1],hist[:,0]-hist[:,-1])
    gate=lambda m:m["mean"]>0 and m["interval"][0]>0 and 3*m["positive"]>=2*m["n"]
    out={"history_decay":d,"history_gate":gate(d),"horizons":{}}
    if "T0" in ix:
        t=val(a,"HP","T0");tb=val(boot,"HP","T0")
        td=metric(t.mean(0)[-1]-t.mean(0)[0],tb[:,-1]-tb[:,0],t[:,-1]-t[:,0])
        late=metric(t.mean(0)[-1],tb[:,-1],t[:,-1])
        ghosts=[ix["T"+str(k)] for k in GHOST]
        g=mean[:,ghosts].min(axis=-1)-mean[:,ix["T0"]]
        gb=boot[:,:,ghosts].min(axis=-1)-boot[:,:,ix["T0"]]
        out.update(tide_growth=td,late_tide=late,late_true_vs_best_ghost=dict(mean=float(g[-1]),interval=ci(gb[:,-1])),environment_gate=gate(td) and gate(late) and g[-1]>0 and ci(gb[:,-1])[0]>0)
    for j,h in enumerate(H):
        v={"loss":{m:float(mean[j,k]) for k,m in enumerate(models)},
           "history":metric(hist[:,j].mean(),hb[:,j],hist[:,j]),"position":metric(pos[:,j].mean(),pb[:,j],pos[:,j])}
        if "T0" in ix:v.update(tide=metric(t[:,j].mean(),tb[:,j],t[:,j]),true_vs_best_ghost={"mean":float(g[j]),"interval":ci(gb[:,j])},tide_minus_history=float(t[:,j].mean()-hist[:,j].mean()))
        out["horizons"][str(h)]=v
    return out
def run_panel(train,test,has_tide):
    qa=support(train,test)
    if not qa["admit"]:return dict(status="STOP_SOURCE_SUPPORT",support=qa)
    qa["elapsed_h_quantiles"]={str(h):np.quantile([r["elapsed"][i] for r in test],[0,.5,1]).tolist() for i,h in enumerate(H)}
    results={}
    for i,o in enumerate((0.,np.pi/8)):
        try:a,m=loss_cube(train,test,has_tide,o)
        except (ValueError,ConvergenceWarning) as e:return dict(status="STOP_MODEL",support=qa,reason=str(e)[:250])
        b,w=group_cube(test,a)
        results[str(i)]={"bird":stats(b,m,20261201),"week":stats(w,m,20261202),"anonymous_bird_loss_cube":b.tolist(),"anonymous_week_loss_cube":w.tolist(),"models":m}
    return dict(status="COMPLETED",support=qa,offsets=results,history_gate=all(x["bird"]["history_gate"] for x in results.values()),environment_gate=all(x["bird"].get("environment_gate",False) for x in results.values()) if has_tide else None)
def compact(o):
    return {**{k:v for k,v in o.items() if k!="offsets"},"offsets":{i:{k:v for k,v in x.items() if not k.startswith("anonymous")} for i,x in o.get("offsets",{}).items()}}
# Transport-only retry; same provider, years, source pins and estimand.
from urllib.error import HTTPError, URLError
def fetch_original(site,year,fp):
    for attempt in range(3):
        try:
            mf=download_and_pin(year,fp) if site=="schiermonnikoog" else original_gps(year,fp)
            require_original(mf,site,year)
            return mf
        except HTTPError as e:
            if e.code not in (500,502,503,504):raise
            error=e
        except (TimeoutError,ConnectionError,URLError) as e:
            error=e
        fp.unlink(missing_ok=True)
        print("GPS_TRANSIENT_TRANSPORT",year,attempt+1,type(error).__name__,str(error),flush=True)
        if attempt<2:time.sleep(2**attempt)
    raise RuntimeError("SOURCE_STOP_GPS_TRANSPORT_RETRY_EXHAUSTED") from error
def main(site):
    out={"site":site,"status":"SOURCE_ONLY","source":{}}
    path=Path("bird_horizon_"+site+".json")
    with tempfile.TemporaryDirectory() as folder:
        rows={}
        for year in (2010,2011):
            fp=Path(folder)/f"{year}.gz"
            try:mf=fetch_original(site,year,fp)
            except (OSError,RuntimeError,ValueError) as e:
                out["status"]="GPS_SOURCE_STOP";out["source_failure"]={"year":year,"type":type(e).__name__,"reason":str(e)[:300]}
                path.write_text(json.dumps(out,indent=2))
                print("V8_SUMMARY "+json.dumps(out,separators=(",",":")),flush=True)
                return
            gr,qa=read_hourly(fp,site);rows[year],aa=anchors(gr,year)
            out["source"][str(year)]={"GPS_sha256":mf["original_sha256"],"provider_md5_verified":True,"GPS":qa,"anchor_exclusions":aa,"eligible_anchors":len(rows[year])}
        out["GPS_only"]=run_panel(rows[2010],rows[2011],False)
        path.write_text(json.dumps(out,indent=2))
        print("V8_GPS_RESULT "+json.dumps(compact(out["GPS_only"]),separators=(",",":")),flush=True)
        if out["GPS_only"]["status"]!="COMPLETED":out["status"]="GPS_COMMON_SUPPORT_OR_MODEL_STOP"
        else:
            try:
                cache=OriginalRwsCache(Path(folder)/"rws",sleeper=time.sleep)
                matched={}
                for year in (2010,2011):
                    tide,meta=observed_original_rws_year_cached(cache,STATIONS[site],year)
                    assert tide.provenance=="observed" and meta["gauge_rows"]==52561
                    sha=hashlib.sha256()
                    for t,h in zip(tide.times,tide.heights):sha.update((t.isoformat()+" "+float(h).hex()+"\n").encode())
                    out["source"][str(year)].update(RWS_rows=meta["gauge_rows"],RWS_canonical_SHA256=sha.hexdigest(),station=STATIONS[site])
                    matched[year]=match_tide(rows[year],tide)
                out["tide"]=run_panel(matched[2010],matched[2011],True)
                out["status"]=out["tide"]["status"]
                print("V8_TIDE_RESULT "+json.dumps(compact(out["tide"]),separators=(",",":")),flush=True)
            except (RuntimeError,ValueError,AssertionError,OSError) as e:
                out["status"]="TIDE_SOURCE_OR_MODEL_STOP";out["tide_failure"]=type(e).__name__+": "+str(e)[:400]
                print(out["status"],out["tide_failure"],flush=True)
    out["claim_limit"]="Historical same-cohort directional forecasts, condition on observed moving steps; measured harbor gauge not local field, no social interaction, no direct ecological mechanism."
    path.write_text(json.dumps(out,indent=2))
    print("V8_SUMMARY "+json.dumps({k:v for k,v in out.items() if k not in ("GPS_only","tide")},separators=(",",":")),flush=True)
def selftest():
    class F:pass
    t=__import__("datetime").datetime(2010,1,2,tzinfo=timezone.utc)
    f=F();f.times=[t+timedelta(minutes=10*i) for i in range(5)];f.heights=[0.,.1,.2,.3,.4]
    v=tide_at(f,t+timedelta(minutes=25));assert abs(v[0]-.2)<1e-12 and abs(v[2]-.6)<1e-12
    f.heights[-1]=500;assert tide_at(f,t+timedelta(minutes=25))==v
    print("PASS no future gauge observation",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",choices=list(STATIONS),required=True);a=p.parse_args();selftest();main(a.site)
