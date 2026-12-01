import argparse,json,hashlib,tempfile,time
from pathlib import Path
import numpy as np
import run as v8
import state_horizon_v9 as v9
import interacting_rhythms_v12 as v12
from two_clocks_v11 import REF,REF10,hours,water_fit,harmonic
REF12=Path(__file__).with_name("v12_completed_receipt.json")
MODELS=("D","L","L12","ARL","ARLI","Lslow","Lfast","L13d","L16d","ARLslow")
SLOW=abs(1/12-1/12.4206012)
FAST=1/12+1/12.4206012
def panels(rows,h,beta):
    z=v12.panels(rows,h,beta);t=hours([r["t"] for r in rows]);a={k:z[k] for k in MODELS[:5]}
    def f(freq):
        return np.column_stack([np.sin(2*np.pi*t*freq),np.cos(2*np.pi*t*freq)])
    for name,freq in (("Lslow",SLOW),("Lfast",FAST),("L13d",1/(13*24)),("L16d",1/(16*24))):a[name]=np.column_stack([z["L"],f(freq)])
    a["ARLslow"]=np.column_stack([z["ARL"],f(SLOW)])
    return a
def score(train,test,beta):
    y=np.asarray([r["target"] for r in train])[:,:,0].astype(int);z=np.asarray([r["target"] for r in test])[:,:,0].astype(int)
    w=v9.weights(train);out=np.zeros((len(test),len(v8.H),len(MODELS)))
    for j,h in enumerate(v8.H):
        x=panels(train,h,beta);xx=panels(test,h,beta)
        for k,m in enumerate(MODELS):
            p=v9.binary_predict(x[m],xx[m],y[:,j],w)
            out[:,j,k]=-np.log(np.maximum(p[np.arange(len(test)),z[:,j]],1e-15))
    return out
def summarize(a,seed):
    ix={m:i for i,m in enumerate(MODELS)};rng=np.random.default_rng(seed);boot=a[rng.integers(len(a),size=(10000,len(a)))].mean(1);q=a.mean(0);out={}
    def metric(d,b):return dict(mean=float(d.mean()),interval=np.quantile(b,[.025,.975]).tolist(),positive=int((d>0).sum()),n=len(d))
    for j,h in enumerate(v8.H):
        d={}
        for u,v in (("L","Lslow"),("L","Lfast"),("L","L12"),("ARL","ARLslow"),("L","L13d"),("L","L16d")):
            d[u+"-"+v]=metric(a[:,j,ix[u]]-a[:,j,ix[v]],boot[:,j,ix[u]]-boot[:,j,ix[v]])
        alt=[ix["L13d"],ix["L16d"]];d["slow_vs_best_alt"]={"mean":float(q[j,alt].min()-q[j,ix["Lslow"]]),"interval":np.quantile(boot[:,j,alt].min(1)-boot[:,j,ix["Lslow"]],[.025,.975]).tolist()}
        d["loss"]={m:float(q[j,k]) for m,k in ix.items()};out[str(h)]=d
    z=out["8"];d=z["L-Lslow"];g=z["slow_vs_best_alt"]
    return {"horizons":out,"slow_period_gate":d["interval"][0]>0 and 3*d["positive"]>=2*d["n"] and g["interval"][0]>0,"slow_period_days":1/SLOW/24,"fast_period_hours":1/FAST}
def main(site):
    ref=json.loads(REF.read_text())["sites"][site];ref10=json.loads(REF10.read_text())["sites"][site];ref11=json.loads(REF12.read_text())["sites"][site]
    out={"site":site,"status":"SOURCE_ONLY"}
    path=Path("bird_sideband_v13_"+site+".json")
    try:
        with tempfile.TemporaryDirectory() as folder:
            rows={};roster={}
            for year in (2010,2011):
                fp=Path(folder)/f"{year}.gz";mf=v8.fetch_original(site,year,fp)
                src=ref["summary"]["source"][str(year)];assert mf["original_sha256"]==src["GPS_sha256"]
                gr,qa=v8.read_hourly(fp,site);roster[year]=set(gr);rows[year],aa=v9.anchors(gr,year)
                assert len(rows[year])==src["eligible_anchors"] and qa==src["GPS"]
            cache=v8.OriginalRwsCache(Path(folder)/"rws",sleeper=time.sleep);matched={}
            for year in (2010,2011):
                tide,meta=v8.observed_original_rws_year_cached(cache,v8.STATIONS[site],year)
                assert tide.provenance=="observed" and meta["gauge_rows"]==52561
                sha=hashlib.sha256()
                for t,h in zip(tide.times,tide.heights):sha.update((t.isoformat()+" "+float(h).hex()+"\n").encode())
                assert sha.hexdigest()==ref["summary"]["source"][str(year)]["RWS_canonical_SHA256"]
                matched[year]=v8.match_tide(rows[year],tide)
                if year==2010:beta,mse=water_fit(tide)
                else:holdout_mse=float(np.mean((harmonic(hours(tide.times))@beta-np.asarray(tide.heights))**2))
            tr=v8.filter_birds([r for r in matched[2010] if r["bird"] not in roster[2011]]);te=matched[2011]
            old=ref10["summary"]["identity_split"];assert len(tr)==old["retained_train_anchors"] and len(te)==old["test_anchors"] and not ({r["bird"] for r in tr}&roster[2011])
            support=v8.support(tr,te);assert support["admit"]
            out["support"]=support;out["water_harmonic_train_mse"]=mse;out["water_harmonic_test_mse_diagnostic"]=holdout_mse
            a=score(tr,te,beta);birds,weeks=v8.group_cube(te,a)
            out["bird"]=summarize(birds,20261201);out["week"]=summarize(weeks,20261202)
            old=ref11["bird"]["horizons"]
            for j,h in enumerate(v8.H):
                for name in ("D","L","L12","ARL","ARLI"):
                    assert abs(birds.mean(0)[j,MODELS.index(name)]-old[str(h)]["loss"][name])<1e-9
            out["v12_baseline_replay"]=True;out["anonymous_bird_loss_cube"]=birds.tolist();out["anonymous_week_loss_cube"]=weeks.tolist();out["status"]="COMPLETED"
    except (OSError,RuntimeError,ValueError,AssertionError) as e:
        out["status"]="SOURCE_OR_MODEL_STOP";out["reason"]=type(e).__name__+": "+str(e)[:400]
    out["claim_limit"]="Slow/fast sideband forecasts; no physiological clock or causal spring-neap effect identified."
    path.write_text(json.dumps(out,indent=2))
    print("V13_RESULT "+json.dumps({k:v for k,v in out.items() if not k.startswith("anonymous")},separators=(",",":")),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",choices=list(v8.STATIONS),required=True);a=p.parse_args();v8.selftest();main(a.site)
