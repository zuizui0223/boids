"""v12 fixed phase products vs matched wrong-period interactions."""
import argparse,json,math,hashlib,tempfile,time
from pathlib import Path
import numpy as np
import run as v8
import state_horizon_v9 as v9
import two_clocks_v11 as v11
from two_clocks_v11 import REF,REF10,hours,water_fit,harmonic
REF11=Path(__file__).with_name("v11_completed_receipt.json")
MODELS=("D","L","W1","W2","AR","L24","L12","LI","W1I","W2I","ARL","ARLI")
def interaction(t,period):
    theta=2*np.pi*t/period
    a=np.column_stack([np.sin(theta),np.cos(theta)])
    terms=[]
    for k in (1,2):
        phi=2*np.pi*k*t/24
        z=np.column_stack([np.sin(phi),np.cos(phi)])
        terms.append((a[:,:,None]*z[:,None,:]).reshape(len(t),4))
    return np.column_stack(terms)
def panels(rows,h,beta):
    z=v11.panels(rows,h,beta);t=hours([r["t"] for r in rows])
    x=interaction(t,12.4206012)
    out={k:z[k] for k in ("D","L","W1","W2","AR")}
    out.update(L24=np.column_stack([z["L"],x[:,:4]]),L12=np.column_stack([z["L"],x[:,4:]]),LI=np.column_stack([z["L"],x]),W1I=np.column_stack([z["W1"],interaction(t,11.6)]),W2I=np.column_stack([z["W2"],interaction(t,12.8)]))
    out["ARL"]=np.column_stack([z["AR"],z["L"][:,-2:]])
    out["ARLI"]=np.column_stack([out["ARL"],x])
    assert tuple(out)==MODELS and all(np.isfinite(a).all() for a in out.values())
    return out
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
    ix={m:i for i,m in enumerate(MODELS)};rng=np.random.default_rng(seed)
    boot=a[rng.integers(len(a),size=(10000,len(a)))].mean(1);q=a.mean(0)
    def metric(d,b):
        return {"mean":float(d.mean()),"interval":np.quantile(b,[.025,.975]).tolist(),"positive":int((d>0).sum()),"n":len(d)}
    contrasts=[("D","L"),("L","LI"),("L","L24"),("L","L12"),("W1","W1I"),("W2","W2I"),("ARL","ARLI"),("AR","ARL")]
    out={}
    for j,h in enumerate(v8.H):
        d={}
        for u,v in contrasts:
            d[u+"-"+v]=metric(a[:,j,ix[u]]-a[:,j,ix[v]],boot[:,j,ix[u]]-boot[:,j,ix[v]])
        true=q[j,ix["L"]]-q[j,ix["LI"]]
        wrong=np.array([q[j,ix[u]]-q[j,ix[v]] for u,v in (("W1","W1I"),("W2","W2I"))])
        bt=boot[:,j,ix["L"]]-boot[:,j,ix["LI"]]
        bw=np.column_stack([boot[:,j,ix[u]]-boot[:,j,ix[v]] for u,v in (("W1","W1I"),("W2","W2I"))])
        d["true_interaction_vs_best_wrong"]={"mean":float(true-wrong.max()),"interval":np.quantile(bt-bw.max(axis=1),[.025,.975]).tolist()}
        d["loss"]={m:float(q[j,k]) for m,k in ix.items()};out[str(h)]=d
    d=out["8"];v=d["L-LI"];g=d["true_interaction_vs_best_wrong"];rr=d["ARL-ARLI"]
    return {"horizons":out,"phase_interaction_gate":v["interval"][0]>0 and 3*v["positive"]>=2*v["n"] and g["interval"][0]>0,"rich_tide_robustness_gate":rr["interval"][0]>0 and 3*rr["positive"]>=2*rr["n"]}
def selftest():
    t=np.array([0.,.5,1.,5.,50.])
    p=12.4206012
    a=interaction(t,p)
    # product identity checks: difference and sum are sideband harmonics
    for j,k in enumerate((1,2)):
        u=2*np.pi*t/p;v=2*np.pi*k*t/24
        assert np.allclose(a[:,4*j]+a[:,4*j+3],np.cos(u-v))
        assert np.allclose(a[:,4*j+3]-a[:,4*j],np.cos(u+v))
    print("PASS fixed sideband equivalence",flush=True)
def main(site):
    ref=json.loads(REF.read_text())["sites"][site];ref10=json.loads(REF10.read_text())["sites"][site];ref11=json.loads(REF11.read_text())["sites"][site]
    out={"site":site,"status":"SOURCE_ONLY"}
    path=Path("bird_interacting_rhythms_v12_"+site+".json")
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
                for name in ("D","L","W1","W2","AR"):
                    assert abs(birds.mean(0)[j,MODELS.index(name)]-old[str(h)]["loss"][name])<1e-9
            out["v11_baseline_replay"]=True;out["anonymous_bird_loss_cube"]=birds.tolist();out["anonymous_week_loss_cube"]=weeks.tolist();out["status"]="COMPLETED"
    except (OSError,RuntimeError,ValueError,AssertionError) as e:
        out["status"]="SOURCE_OR_MODEL_STOP";out["reason"]=type(e).__name__+": "+str(e)[:400]
    out["claim_limit"]="Phase products are sideband harmonics; predictive increment does not identify physiological coupling or independent clocks. Same original historical cohorts."
    path.write_text(json.dumps(out,indent=2))
    print("V12_RESULT "+json.dumps({k:v for k,v in out.items() if not k.startswith("anonymous")},separators=(",",":")),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",choices=list(v8.STATIONS),required=True);a=p.parse_args();v8.selftest();selftest();main(a.site)
