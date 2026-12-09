"""V64 event identity/time-link audit; no new ecological fits."""
import hashlib,io,json,math
from pathlib import Path
from collections import Counter
from statistics import mean
import numpy as np
from scipy.io import loadmat
from fish_acquisition_v62_source import fetch,FILES
def audit_trial(obj,n,tag):
    x=np.atleast_2d(np.asarray(obj.x,float));y=np.atleast_2d(np.asarray(obj.y,float))
    xy=np.atleast_2d(np.asarray(obj.flake_xy,float));ad=np.atleast_2d(np.asarray(obj.flake_app_diss_time,float))
    t=np.asarray(obj.consumption_times,float).reshape(-1);ids=np.asarray(obj.consuming_fish_id,float).reshape(-1)
    q=dict(trial=tag,n_flakes=len(ad),n_times=len(t),n_ids=len(ids),id_shape=list(np.asarray(obj.consuming_fish_id).shape),time_shape=list(np.asarray(obj.consumption_times).shape),id_labels=sorted({int(v) for v in ids if np.isfinite(v) and v==np.floor(v)}),invalid_id_values=int(sum(not np.isfinite(v) or v!=np.floor(v) for v in ids)),time_order_nondecreasing=bool(np.all(np.diff(t)>=0)))
    q["one_based_compatible"]=bool(np.isfinite(ids).all() and (ids==np.floor(ids)).all() and ((ids>=1)&(ids<=n)).all())
    q["zero_based_compatible"]=bool(np.isfinite(ids).all() and (ids==np.floor(ids)).all() and ((ids>=0)&(ids<n)).all())
    q["same_length"]=len(ids)==len(t)==len(ad)
    q["times_match_multiset"]=bool(len(t)==len(ad) and np.array_equal(np.sort(t),np.sort(ad[:,1])))
    q["times_match_row_order"]=bool(len(t)==len(ad) and np.array_equal(t,ad[:,1]))
    if not(q["one_based_compatible"] and q["same_length"] and q["times_match_multiset"]):
        return dict(q,status="LINK_STOP")
    assert x.shape==y.shape and x.shape[0]==n and xy.shape==ad.shape and ad.shape[1]==2
    assert np.isfinite(ad).all() and (ad==np.floor(ad)).all() and (ad[:,0]>=1).all() and (ad[:,1]>=ad[:,0]).all() and (ad[:,1]<=x.shape[1]).all()
    ct=Counter(int(v) for v in t);ix={int(v):i for i,v in enumerate(t) if ct[int(v)]==1}
    au=Counter();d=[]
    for i,(ap,dis) in enumerate(ad.astype(int)):
        if dis not in ix:au["duplicate_time"]+=1;continue
        k=int(ids[ix[dis]])-1
        if not np.isfinite(x[:,dis-1]).all() or not np.isfinite(y[:,dis-1]).all() or not np.isfinite(xy[i]).all():au["missing_geometry"]+=1;continue
        dist=np.hypot(x[:,dis-1]-xy[i,0],y[:,dis-1]-xy[i,1])
        z=float(dist[k]);minimum=float(np.min(dist));tied=int(np.sum(abs(dist-minimum)<=1e-8))
        au["finite_link"]+=1;au["within_60px"]+=int(z<=60)
        au["unique_nearest"]+=int(tied==1 and abs(z-minimum)<=1e-8)
        au["nearest_tie"]+=int(tied>1);d.append(z)
    assert au["duplicate_time"]+au["missing_geometry"]+au["finite_link"]==len(ad)
    m=au["finite_link"]
    q.update(status="AUDITED",counts=dict(au),within_rate=au["within_60px"]/m if m else None,nearest_rate=au["unique_nearest"]/m if m else None,median_label_distance_px=float(np.median(d)) if m else None,ambiguous_base=q["zero_based_compatible"])
    return q
def main():
    # Timestamp mapping synthetic: flake rows not in consumption-time order.
    from types import SimpleNamespace
    o=SimpleNamespace(x=np.array([[0.,0.,60.],[60.,60.,0.]]),y=np.zeros((2,3)),flake_xy=np.array([[60.,0.],[0.,0.]]),flake_app_diss_time=np.array([[1,3],[1,2]]),consumption_times=np.array([2,3]),consuming_fish_id=np.array([1,1]))
    q=audit_trial(o,2,"test");assert q["counts"]["unique_nearest"]==2 and not q["times_match_row_order"]
    receipt=json.loads(Path(__file__).with_name("fish_acquisition_v62_source_receipt.json").read_text())
    out=dict(status="SOURCE_MEASUREMENT_AUDIT",synthetic="PASS",panels={})
    for n in (1,3,6):
        name=f"fish{n}.mat";size,h=FILES[name];b,u=fetch(name,size,h);assert hashlib.sha256(b).hexdigest()==receipt["fish"][name]["sha256"]
        data=np.atleast_1d(loadmat(io.BytesIO(b),squeeze_me=True,struct_as_record=False)["data"]).reshape(-1);assert len(data)=={1:14,3:10,6:10}[n]
        rows=[]
        for i,obj in enumerate(data):
            try:rows.append(audit_trial(obj,n,f"{n}_{i+1}"))
            except Exception as e:rows.append(dict(trial=f"{n}_{i+1}",status="LINK_STOP",error=type(e).__name__+": "+str(e)))
        a=[r for r in rows if r["status"]=="AUDITED" and r["counts"].get("finite_link",0)>=5]
        total=sum(r["counts"]["finite_link"] for r in a)
        wp=sum(r["counts"].get("within_60px",0) for r in a)/total if total else None;np_=sum(r["counts"].get("unique_nearest",0) for r in a)/total if total else None
        passing=sum(r["within_rate"]>=.9 and r["nearest_rate"]>=.75 for r in a)
        gate=bool(len(a)>=8 and wp>=.9 and np_>=.75 and passing>=math.ceil(2*len(a)/3))
        out["panels"][str(n)]=dict(trials=len(rows),audited_trials=len(a),finite_links=total,pooled_within_60px=wp,pooled_unique_nearest=np_,mean_trial_within_60px=mean(r["within_rate"] for r in a) if a else None,mean_trial_unique_nearest=mean(r["nearest_rate"] for r in a) if a else None,passing_trials=passing,gate=gate,trial_audit=rows)
    p=Path("predator_v64_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V64_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
