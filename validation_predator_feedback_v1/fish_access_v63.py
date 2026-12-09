"""V63 distinct observed prey disappearance prediction."""
import hashlib,io,json,math
from collections import Counter
from pathlib import Path
from statistics import mean
import numpy as np
from scipy.io import loadmat
from fish_acquisition_v62_source import fetch,FILES
from shoal_transfer_v45 import fit,summary
def events(obj,n,tag):
    x=np.atleast_2d(np.asarray(obj.x,float));y=np.atleast_2d(np.asarray(obj.y,float))
    xy=np.atleast_2d(np.asarray(obj.flake_xy,float));ad=np.atleast_2d(np.asarray(obj.flake_app_diss_time,float))
    t=np.asarray(obj.consumption_times,float).reshape(-1)
    assert x.shape==y.shape and x.shape[0]==n and xy.shape==ad.shape and ad.shape[1]==2 and len(t)==len(ad)
    assert np.isfinite(ad).all() and np.isfinite(t).all() and (ad==np.floor(ad)).all() and (t==np.floor(t)).all()
    assert (ad[:,0]>=1).all() and (ad[:,1]>=ad[:,0]).all() and (ad[:,1]<=x.shape[1]).all()
    assert np.array_equal(np.sort(t),np.sort(ad[:,1])),"consumption timestamp multiset mismatch"
    rows=[];audit=Counter(source_events=len(ad))
    for i,(ap,dis) in enumerate(ad.astype(int)):
        k=ap+50
        if k>=dis:audit["consumed_by_landmark"]+=1;continue
        if not np.isfinite(x[:,k-1]).all() or not np.isfinite(y[:,k-1]).all() or not np.isfinite(xy[i]).all():audit["missing_landmark_geometry"]+=1;continue
        active=(ad[:,0]<=k)&(ad[:,1]>k);active[i]=False
        if not np.isfinite(xy[active]).all():audit["missing_active_flake_geometry"]+=1;continue
        distances=np.sort(np.hypot(x[:,k-1]-xy[i,0],y[:,k-1]-xy[i,1])/30.)
        local=int(np.sum(np.linalg.norm(xy[active]-xy[i],axis=1)<=60.))
        f=dict(nearest=math.log1p(float(distances[0])),available=math.log1p(int(active.sum())),elapsed=math.log1p(k/50.),alternatives=math.log1p(local))
        if n>1:f["second"]=math.log1p(float(distances[1]))
        rows.append((tag,math.log1p((dis-k)/50.),f));audit["admitted"]+=1
    assert sum(v for k,v in audit.items() if k!="source_events")==len(ad)
    return rows,dict(audit)
def evaluate(rows,n):
    counts=Counter(g for g,_,_ in rows);groups=sorted(g for g,c in counts.items() if c>=5);a=[r for r in rows if r[0] in groups]
    o=dict(groups=len(groups),rows=len(a),candidate_rows=len(rows),counts=dict(counts),excluded_low_events=[g for g,c in counts.items() if c<5])
    if len(groups)<8:return dict(o,status="SUPPORT_STOP",gate=False)
    B=["nearest","available","elapsed"];models={"B":B,"BA":B+["alternatives"]};pairs=[("B","BA")]
    if n>1:models.update(BC=B+["second"],BCA=B+["second","alternatives"]);pairs=[("B","BC"),("B","BA"),("BC","BCA"),("BA","BCA")]
    results={}
    for lam in (.001,.01,.1):
        loss={m:{} for m in models};coef={m:{} for m in models}
        for g in groups:
            tr=[r for r in a if r[0]!=g];te=[r for r in a if r[0]==g]
            for m,c in models.items():
                f,b,e=fit(tr,c,lam);loss[m][g]=mean((f(x)-y)**2 for _,y,x in te);coef[m][g]=dict(zip(c,b))
        contrasts={x+"-"+y:summary({g:loss[x][g]-loss[y][g] for g in groups}) for x,y in pairs}
        for x,y in pairs:assert abs(contrasts[x+"-"+y]["mean"]-(mean(loss[x].values())-mean(loss[y].values())))<1e-10
        results[str(lam)]=dict(mse={m:mean(v.values()) for m,v in loss.items()},contrasts=contrasts,coefficients=coef)
    primary="B-BC" if n>1 else "B-BA";q=results["0.01"]["contrasts"][primary]
    return dict(o,status="COMPLETE",primary=primary,gate=all(v["contrasts"][primary]["mean"]>0 for v in results.values()) and q["positive"]>=math.ceil(2*len(groups)/3) and q["omission_range"][0]>0,results=results)
def main():
    from types import SimpleNamespace
    obj=SimpleNamespace(x=np.ones((3,151))*30.,y=np.zeros((3,151)),flake_xy=np.array([[0.,0.],[60.,0.],[90.,0.]]),flake_app_diss_time=np.array([[1,101],[51,151],[1,51]]),consumption_times=np.array([51,101,151]))
    a,q=events(obj,3,"test")
    assert q["admitted"]==2 and q["consumed_by_landmark"]==1 and abs(a[0][2]["alternatives"]-math.log(2))<1e-12 and abs(a[0][1]-math.log(2))<1e-12
    receipt=json.loads(Path(__file__).with_name("fish_acquisition_v62_source_receipt.json").read_text())
    out=dict(status="COMPLETE_DESCRIPTIVE",synthetic="PASS",panels={})
    for n in (1,3,6):
        name=f"fish{n}.mat";size,h=FILES[name];b,u=fetch(name,size,h)
        assert hashlib.sha256(b).hexdigest()==receipt["fish"][name]["sha256"]
        data=np.atleast_1d(loadmat(io.BytesIO(b),squeeze_me=True,struct_as_record=False)["data"]).reshape(-1)
        assert len(data)=={1:14,3:10,6:10}[n]
        rows=[];audit={};excluded=[]
        for i,obj in enumerate(data):
            tag=f"{n}_{i+1}"
            try:a,q=events(obj,n,tag);rows.extend(a);audit[tag]=q
            except Exception as e:excluded.append(dict(trial=tag,reason=type(e).__name__+": "+str(e)))
        panel=evaluate(rows,n);out["panels"][str(n)]=dict(panel,trial_audit=audit,invalid_trials=excluded)
    p=Path("predator_v63_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V63_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
