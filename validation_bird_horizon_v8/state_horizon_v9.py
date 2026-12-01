"""v9 two-stage low-displacement/heading forecast; separate from v8."""
import argparse,json,math,tempfile,time,warnings,hashlib
from pathlib import Path
from collections import Counter
from datetime import timedelta
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import ConvergenceWarning
import run as v8

def state_step(a,b):
    dt=(b[0]-a[0]).total_seconds()
    if not v8.MIN_DT_S<=dt<=v8.MAX_DT_S:return None
    s=v8.haversine_m(a,b)*3.6/dt
    if not math.isfinite(s) or s>v8.MAX_KMPH:return None
    if s<v8.MIN_KMPH:return (0,0.,0.,math.log1p(s))
    u=v8.unit_direction(a,b)
    if u is None:return None
    return (1,*u,math.log1p(s))

def anchors(groups,year):
    out=[];audit=Counter()
    offsets=sorted({-1,0,*v8.H,*(h-1 for h in v8.H)})
    for bird,fix in groups.items():
        for hr,b in sorted(fix.items()):
            if b[0].year!=year:continue
            d={i:fix.get(hr+timedelta(hours=i)) for i in offsets}
            if any(v is None for v in d.values()):audit["missing_endpoint"]+=1;continue
            if any(v[0].year!=year for v in d.values()):audit["cross_year"]+=1;continue
            prev=state_step(d[-1],d[0]);future=[state_step(d[h-1],d[h]) for h in v8.H]
            if prev is None or any(v is None for v in future):audit["invalid_step"]+=1;continue
            t,lat,lon=b
            out.append(dict(bird=bird,t=t,pos=(lat,lon),prev=prev,target=[v[:3] for v in future],elapsed=[(d[h][0]-t).total_seconds()/3600 for h in v8.H]))
    return v8.filter_birds(out),dict(audit)

def weights(rows,mask=None):
    rr=rows if mask is None else [r for r,m in zip(rows,mask) if m]
    n=Counter(r["bird"] for r in rr);w=np.array([1/n[r["bird"]] for r in rr]);return w*len(w)/w.sum()

def binary_predict(x,z,y,w):
    if min(np.bincount(y,minlength=2))<50:raise ValueError("TRAIN_MOVEMENT_CLASS_SUPPORT_STOP")
    sc=StandardScaler().fit(x);m=LogisticRegression(C=.25,solver="lbfgs",max_iter=1000)
    with warnings.catch_warnings():
        warnings.simplefilter("error",ConvergenceWarning);m.fit(sc.transform(x),y,sample_weight=w)
    assert np.array_equal(m.classes_,np.arange(2))
    return m.predict_proba(sc.transform(z))

def loss_cube(train,test,has_tide,offset):
    xx=v8.features(train,has_tide);zz=v8.features(test,has_tide);models=list(xx)
    tr=np.array([r["target"] for r in train]);te=np.array([r["target"] for r in test])
    m=tr[:,:,0].astype(int);q=te[:,:,0].astype(int);y=v8.classes(tr[:,:,1:],offset);z=v8.classes(te[:,:,1:],offset)
    w=weights(train);shape=(len(test),len(v8.H),len(models))
    binary=np.empty(shape);direction=np.zeros(shape)
    for j,h in enumerate(v8.H):
        keep=m[:,j]==1;wd=weights(train,keep)
        for k,name in enumerate(models):
            p=binary_predict(xx[name],zz[name],m[:,j],w)
            binary[:,j,k]=-np.log(np.maximum(p[np.arange(len(test)),q[:,j]],1e-15))
            p=v8.predict(xx[name][keep],zz[name],y[keep,j],wd)
            direction[:,j,k]=-np.log(np.maximum(p[np.arange(len(test)),z[:,j]],1e-15))*q[:,j]
    return {"joint":binary+direction,"binary":binary,"direction_per_anchor":direction},models

def panel(train,test,has_tide):
    qa=v8.support(train,test)
    if not qa["admit"]:return dict(status="STOP_SOURCE_SUPPORT",support=qa)
    qa["elapsed_h_quantiles"]={str(h):np.quantile([r["elapsed"][i] for r in test],[0,.5,1]).tolist() for i,h in enumerate(v8.H)}
    qa["move_fraction"]={name:np.array([r["target"] for r in rows])[:,:,0].mean(axis=0).tolist() for name,rows in (("train",train),("test",test))}
    results={}
    for i,o in enumerate((0.,np.pi/8)):
        try:cubes,models=loss_cube(train,test,has_tide,o)
        except (ValueError,ConvergenceWarning) as e:return dict(status="STOP_MODEL",support=qa,reason=str(e)[:300])
        results[str(i)]={}
        for k,a in cubes.items():
            b,w=v8.group_cube(test,a)
            results[str(i)][k]={"bird":v8.stats(b,models,20261201),"week":v8.stats(w,models,20261202),"anonymous_bird_loss_cube":b.tolist(),"anonymous_week_loss_cube":w.tolist(),"models":models}
        for x in ("bird","week"):
            a=results[str(i)]["joint"][x]
            z=results[str(i)]["binary"][x];w=results[str(i)]["direction_per_anchor"][x]
            for h in map(str,v8.H):
                for mod in models:
                    assert abs(a["horizons"][h]["loss"][mod]-z["horizons"][h]["loss"][mod]-w["horizons"][h]["loss"][mod])<1e-12
    return dict(status="COMPLETED",support=qa,offsets=results,history_gate=all(x["joint"]["bird"]["history_gate"] for x in results.values()),environment_gate=all(x["joint"]["bird"].get("environment_gate",False) for x in results.values()) if has_tide else None)

def compact(panel):
    return {**{k:v for k,v in panel.items() if k!="offsets"},"offsets":{i:{k:{a:b for a,b in x.items() if not a.startswith("anonymous")} for k,x in r.items()} for i,r in panel.get("offsets",{}).items()}}

def main(site):
    out={"site":site,"status":"SOURCE_ONLY","source":{}}
    path=Path("bird_state_horizon_"+site+".json")
    with tempfile.TemporaryDirectory() as folder:
        rows={}
        for year in (2010,2011):
            fp=Path(folder)/f"{year}.gz"
            try:mf=v8.fetch_original(site,year,fp)
            except (OSError,RuntimeError,ValueError) as e:
                out["status"]="GPS_SOURCE_STOP";out["source_failure"]={"year":year,"type":type(e).__name__,"reason":str(e)[:300]}
                path.write_text(json.dumps(out,indent=2))
                print("V9_SUMMARY "+json.dumps(out,separators=(",",":")),flush=True);return
            gr,qa=v8.read_hourly(fp,site);rows[year],aa=anchors(gr,year)
            out["source"][str(year)]={"GPS_sha256":mf["original_sha256"],"provider_md5_verified":True,"GPS":qa,"anchor_exclusions":aa,"eligible_anchors":len(rows[year])}
        out["GPS_only"]=panel(rows[2010],rows[2011],False)
        path.write_text(json.dumps(out,indent=2))
        print("V9_GPS_RESULT "+json.dumps(compact(out["GPS_only"]),separators=(",",":")),flush=True)
        if out["GPS_only"]["status"]!="COMPLETED":out["status"]="GPS_COMMON_SUPPORT_OR_MODEL_STOP"
        else:
            try:
                cache=v8.OriginalRwsCache(Path(folder)/"rws",sleeper=time.sleep)
                matched={}
                for year in (2010,2011):
                    tide,meta=v8.observed_original_rws_year_cached(cache,v8.STATIONS[site],year)
                    assert tide.provenance=="observed" and meta["gauge_rows"]==52561
                    sha=hashlib.sha256()
                    for t,h in zip(tide.times,tide.heights):sha.update((t.isoformat()+" "+float(h).hex()+"\n").encode())
                    out["source"][str(year)].update(RWS_rows=meta["gauge_rows"],RWS_canonical_SHA256=sha.hexdigest(),station=v8.STATIONS[site])
                    matched[year]=v8.match_tide(rows[year],tide)
                out["tide"]=panel(matched[2010],matched[2011],True);out["status"]=out["tide"]["status"]
                print("V9_TIDE_RESULT "+json.dumps(compact(out["tide"]),separators=(",",":")),flush=True)
            except (RuntimeError,ValueError,AssertionError,OSError) as e:
                out["status"]="TIDE_SOURCE_OR_MODEL_STOP";out["tide_failure"]=type(e).__name__+": "+str(e)[:400]
                print(out["status"],out["tide_failure"],flush=True)
    out["claim_limit"]="Low net displacement is not proven inactivity; two-stage prediction conditional on observed GPS endpoints, not social mechanism, not a rescue of v8."
    path.write_text(json.dumps(out,indent=2))
    print("V9_SUMMARY "+json.dumps({k:v for k,v in out.items() if k not in ("GPS_only","tide")},separators=(",",":")),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",choices=list(v8.STATIONS),required=True);a=p.parse_args();v8.selftest();main(a.site)
