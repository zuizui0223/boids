"""v11 daily/tidal frequency and predictable water vs measured present water."""
import argparse,json,math,hashlib,tempfile,time
from datetime import datetime,timezone,timedelta
from pathlib import Path
from collections import Counter
import numpy as np
import run as v8
import state_horizon_v9 as v9
EPOCH=datetime(2010,1,1,tzinfo=timezone.utc)
PERIODS=np.array([12.4206012,12,12.6583475,23.9344721,25.8193387,11.9672361,24.0658877,26.8683567])
FREQ=2*np.pi/PERIODS
MODELS=("D","L","W1","W2","A","DR","AR")
REF=Path(__file__).with_name("v9_completed_receipt.json")
REF10=Path(__file__).with_name("v10_completed_receipt.json")
def hours(ts):return np.array([(t-EPOCH).total_seconds()/3600 for t in ts])
def harmonic(x):
    q=x[:,None]*FREQ[None,:]
    return np.column_stack([np.ones(len(x)),np.cos(q),np.sin(q)])
def water_fit(tide):
    x=hours(tide.times);y=np.asarray(tide.heights)
    X=harmonic(x);beta=np.linalg.lstsq(X,y,rcond=None)[0]
    return beta,float(np.mean((X@beta-y)**2))
def water_features(x,b):
    q=x[:,None]*FREQ[None,:];h=harmonic(x)@b
    rate=(-np.sin(q)*FREQ)@b[1:9]+(np.cos(q)*FREQ)@b[9:]
    phase=np.where(rate>.012,1,np.where(rate<-.012,-1,0))
    return np.column_stack([h,h*h,rate,phase,h*phase])
def panels(rows,h,beta):
    z=v8.features(rows,True);d=z["HP"];t=hours([r["t"] for r in rows])
    def add_period(p):
        x=2*np.pi*t/p
        return np.column_stack([d,np.sin(x),np.cos(x)])
    a=np.column_stack([d,water_features(t,beta),water_features(t+h,beta)])
    return dict(D=d,L=add_period(PERIODS[0]),W1=add_period(11.6),W2=add_period(12.8),A=a,DR=z["T0"],AR=np.column_stack([a,np.asarray([r["tide"][0] for r in rows])]))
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
    ix={m:i for i,m in enumerate(MODELS)};rng=np.random.default_rng(seed);boot=a[rng.integers(len(a),size=(10000,len(a)))].mean(1);q=a.mean(0)
    def metric(d,b):
        return {"mean":float(d.mean()),"interval":np.quantile(b,[.025,.975]).tolist(),"positive":int((d>0).sum()),"n":len(d)}
    out={}
    for j,h in enumerate(v8.H):
        d={}
        for u,v in (("D","L"),("D","A"),("D","DR"),("A","AR"),("DR","A")):
            d[u+"-"+v]=metric(a[:,j,ix[u]]-a[:,j,ix[v]],boot[:,j,ix[u]]-boot[:,j,ix[v]])
        wrong=[ix["W1"],ix["W2"]];v=float(q[j,wrong].min()-q[j,ix["L"]])
        ci=np.quantile(boot[:,j,wrong].min(1)-boot[:,j,ix["L"]],[.025,.975]).tolist()
        d["L_vs_best_wrong_period"]={"mean":v,"interval":ci}
        d["loss"]={m:float(q[j,k]) for m,k in ix.items()}
        out[str(h)]=d
    late=out["8"];v=late["D-L"];g=late["L_vs_best_wrong_period"]
    growth={}
    for u,v in (("D","L"),("D","A"),("D","DR"),("A","AR")):
        z=a[:,:,ix[u]]-a[:,:,ix[v]];b=boot[:,:,ix[u]]-boot[:,:,ix[v]]
        growth[u+"-"+v]=metric(z[:,-1]-z[:,0],b[:,-1]-b[:,0])
    v=late["D-L"];gate=v["interval"][0]>0 and 3*v["positive"]>=2*v["n"] and g["interval"][0]>0
    return {"horizons":out,"growth":growth,"frequency_gate":gate}
def main(site):
    ref=json.loads(REF.read_text())["sites"][site];ref10=json.loads(REF10.read_text())["sites"][site]
    out={"site":site,"status":"SOURCE_ONLY"}
    path=Path("bird_two_clocks_v11_"+site+".json")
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
            # Exact unchanged D/DR scores versus v10 binary outcome baseline.
            old=ref10["panel"]["offsets"]["0"]["binary"]["bird"]["horizons"]
            for j,h in enumerate(v8.H):
                for new,prev in (("D","HP"),("DR","T0")):
                    assert abs(birds.mean(0)[j,MODELS.index(new)]-old[str(h)]["loss"][prev])<1e-9
            out["v10_baseline_replay"]=True;out["anonymous_bird_loss_cube"]=birds.tolist();out["anonymous_week_loss_cube"]=weeks.tolist();out["status"]="COMPLETED"
    except (OSError,RuntimeError,ValueError,AssertionError) as e:
        out["status"]="SOURCE_OR_MODEL_STOP";out["reason"]=type(e).__name__+": "+str(e)[:400]
    out["claim_limit"]="Field periodic predictability, not endogenous circadian/circatidal oscillators. Nominal horizon predicted water uses training year harmonic coefficients only; heldout gauge MSE diagnostic not used to fit."
    path.write_text(json.dumps(out,indent=2))
    print("V11_RESULT "+json.dumps({k:v for k,v in out.items() if not k.startswith("anonymous")},separators=(",",":")),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",choices=list(v8.STATIONS),required=True);a=p.parse_args();v8.selftest();main(a.site)
