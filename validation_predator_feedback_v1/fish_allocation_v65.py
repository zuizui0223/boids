"""V65 fixed-landmark acquisition-label transfer, paired descriptive comparison."""
import hashlib,io,json,math
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
import numpy as np
from scipy.io import loadmat
from scipy.special import expit
from fish_acquisition_v62_source import fetch,FILES
from shoal_transfer_v45 import summary
def events(obj,n,tag):
    x=np.atleast_2d(np.asarray(obj.x,float));y=np.atleast_2d(np.asarray(obj.y,float))
    xy=np.atleast_2d(np.asarray(obj.flake_xy,float));ad=np.atleast_2d(np.asarray(obj.flake_app_diss_time,float))
    t=np.asarray(obj.consumption_times,float).reshape(-1);ids=np.asarray(obj.consuming_fish_id,float).reshape(-1)
    assert x.shape==y.shape and x.shape[0]==n and xy.shape==ad.shape and ad.shape[1]==2 and len(t)==len(ids)==len(ad)
    assert np.isfinite(ad).all() and np.isfinite(ids).all() and (ad==np.floor(ad)).all() and (ids==np.floor(ids)).all()
    assert (ids>=1).all() and (ids<=n).all() and (ad[:,0]>=1).all() and (ad[:,1]>=ad[:,0]).all() and (ad[:,1]<=x.shape[1]).all()
    assert np.array_equal(np.sort(t),np.sort(ad[:,1]))
    ct=Counter(int(v) for v in t);ix={int(v):i for i,v in enumerate(t) if ct[int(v)]==1}
    rows=[];a=Counter(source_events=len(ad))
    for i,(ap,dis) in enumerate(ad.astype(int)):
        if dis not in ix:a["duplicate_time"]+=1;continue
        k=ap+50
        if k>=dis:a["consumed_by_landmark"]+=1;continue
        active=(ad[:,0]<=k)&(ad[:,1]>k);active[i]=False
        if not(np.isfinite(x[:,k-1]).all() and np.isfinite(y[:,k-1]).all() and np.isfinite(xy[i]).all() and np.isfinite(xy[active]).all()):
            a["missing_geometry"]+=1;continue
        dd=np.hypot(x[:,k-1]-xy[i,0],y[:,k-1]-xy[i,1]);order=np.argsort(dd)
        if abs(dd[order[1]]-dd[order[0]])<=1e-8:a["nearest_tie"]+=1;continue
        nearest=int(order[0]);winner=int(ids[ix[dis]])-1;d1=float(dd[order[0]])/30;d2=float(dd[order[1]])/30
        f=dict(nearest=math.log1p(d1),available=math.log1p(int(active.sum())),elapsed=math.log1p(k/50),second=math.log1p(d2))
        rows.append(dict(g=tag,y=int(nearest==winner),features=f,nearest=nearest,winner=winner,d1=d1,gap=d2-d1,remaining=math.log1p((dis-k)/50)))
        a["admitted"]+=1
    assert sum(v for k,v in a.items() if k!="source_events")==len(ad)
    return rows,dict(a)
def logfit(rows,cols,lam):
    counts=Counter(r["g"] for r in rows);w=np.array([1/(len(counts)*counts[r["g"]]) for r in rows]);X=np.array([[r["features"][c] for c in cols] for r in rows]);y=np.array([r["y"] for r in rows],float)
    assert abs(w.sum()-1)<1e-10 and len(set(y))==2
    mu=np.sum(w[:,None]*X,axis=0);sd=np.sqrt(np.sum(w[:,None]*(X-mu)**2,axis=0));sd[sd<1e-12]=1
    X=np.column_stack((np.ones(len(X)),(X-mu)/sd));beta=np.zeros(len(cols)+1);pen=np.r_[0.,np.repeat(lam,len(cols))]
    def objective(b):
        z=X@b;return float(w@(np.logaddexp(0,z)-y*z)+.5*np.sum(pen*b*b))
    for i in range(100):
        z=X@beta;p=expit(z);grad=X.T@(w*(p-y))+pen*beta
        if np.max(np.abs(grad))<1e-10:break
        hess=(X.T*(w*p*(1-p)))@X+np.diag(pen);step=np.linalg.solve(hess,grad);old=objective(beta)
        a=1.
        while a>2**-30 and objective(beta-a*step)>old+1e-14:a*=.5
        assert a>2**-30
        beta-=a*step
    res=float(np.max(np.abs(X.T@(w*(expit(X@beta)-y))+pen*beta)));assert res<1e-8
    def predict(row):return float(np.r_[1.,(np.array([row["features"][c] for c in cols])-mu)/sd]@beta)
    return predict,beta[1:].tolist(),res
def describe(a):
    v=list(a.values());loo=[mean(v[:i]+v[i+1:]) for i in range(len(v))] if len(v)>1 else []
    return dict(n=len(v),mean=mean(v) if v else None,positive=sum(x>1e-12 for x in v),negative=sum(x< -1e-12 for x in v),zero=sum(abs(x)<=1e-12 for x in v),omission_range=[min(loo),max(loo)] if loo else None,by_trial=a)
def equality(counts):
    n=len(counts);s=sum(counts);assert s>0 and n>1
    return -sum((v/s)*math.log(v/s) for v in counts if v)/math.log(n)
def secondary(rows,n,groups):
    allocation={};matched={}
    for g in groups:
        a=[r for r in rows if r["g"]==g];actual=[0]*n;initial=[0]*n;bins=defaultdict(lambda:{"close":[],"far":[]})
        for r in a:
            actual[r["winner"]]+=1;initial[r["nearest"]]+=1
            b=sum(r["d1"]>=v for v in (1,2,4,8));bins[b]["close" if r["gap"]<1 else "far"].append(r)
        v=equality(actual)-equality(initial)
        allocation[g]=dict(events=len(a),actual_counts=actual,initial_nearest_counts=initial,nearest_wins=mean(r["y"] for r in a),TV=sum(abs(i-j) for i,j in zip(actual,initial))/(2*len(a)),actual_equality=equality(actual),initial_equality=equality(initial),equality_difference=v)
        strata=[]
        for b,z in sorted(bins.items()):
            a0,b0=z["close"],z["far"]
            if min(len(a0),len(b0))<2:continue
            strata.append(dict(bin=b,close=len(a0),far=len(b0),credit_difference=mean(r["y"] for r in a0)-mean(r["y"] for r in b0),remaining_difference=mean(r["remaining"] for r in a0)-mean(r["remaining"] for r in b0)))
        if strata:matched[g]=dict(strata=strata,credit=mean(v["credit_difference"] for v in strata),remaining=mean(v["remaining_difference"] for v in strata))
    return dict(allocation=allocation,nearest_fraction=describe({g:v["nearest_wins"] for g,v in allocation.items()}),TV=describe({g:v["TV"] for g,v in allocation.items()}),equality_difference=describe({g:v["equality_difference"] for g,v in allocation.items()}),matched=matched,matched_credit=describe({g:v["credit"] for g,v in matched.items()}),matched_remaining=describe({g:v["remaining"] for g,v in matched.items()}),matched_joint_negative=sum(v["credit"]< -1e-12 and v["remaining"]< -1e-12 for v in matched.values()),matched_support=len(matched)>=6)
def evaluate(rows,n):
    counts=Counter(r["g"] for r in rows);groups=sorted(g for g,v in counts.items() if v>=5);a=[r for r in rows if r["g"] in groups]
    varying=sum(len({r["y"] for r in a if r["g"]==g})==2 for g in groups)
    out=dict(groups=len(groups),n_rows=len(a),all_candidate_rows=len(rows),counts=dict(counts),varying_groups=varying)
    if len(groups)<8 or varying<5:return dict(out,status="SUPPORT_STOP",gate=False)
    B=["nearest","available","elapsed"];models={"B":B,"BC":B+["second"]};result={};errors=[]
    for lam in (.001,.01,.1):
        loss={m:{} for m in models};brier={m:{} for m in models};coef={}
        for g in groups:
            tr=[r for r in a if r["g"]!=g];te=[r for r in a if r["g"]==g]
            for m,c in models.items():
                pred,b,e=logfit(tr,c,lam);errors.append(e);z=np.array([pred(r) for r in te]);y=np.array([r["y"] for r in te])
                loss[m][g]=float(np.mean(np.logaddexp(0,z)-y*z));brier[m][g]=float(np.mean((expit(z)-y)**2))
                if m=="BC":coef[g]=b[-1]
        gain=summary({g:loss["B"][g]-loss["BC"][g] for g in groups})
        assert abs(gain["mean"]-(mean(loss["B"].values())-mean(loss["BC"].values())))<1e-10
        result[str(lam)]=dict(logloss={m:mean(v.values()) for m,v in loss.items()},brier={m:mean(v.values()) for m,v in brier.items()},gain=gain,second_coef=coef,positive_coef=sum(v>0 for v in coef.values()))
    q=result["0.01"]["gain"];gate=all(v["gain"]["mean"]>0 for v in result.values()) and q["positive"]>=math.ceil(2*len(groups)/3) and q["omission_range"][0]>0
    return dict(out,status="COMPLETE",gate=gate,results=result,max_gradient=max(errors),secondary=secondary(a,n,groups))
def main():
    # Synthetic logistic check and normalized equality endpoints.
    r=[dict(g=str(i),y=int(i>=2),features={"v":float(i)}) for i in range(4)];f,b,e=logfit(r,["v"],.01);assert b[0]>0 and f(r[0])<0<f(r[-1])
    assert equality([1,1,1])>1-1e-12 and abs(equality([3,0,0]))<1e-12
    src=json.loads(Path(__file__).with_name("fish_acquisition_v62_source_receipt.json").read_text())
    audit=json.loads(Path(__file__).with_name("fish_identity_v64_summary.json").read_text())
    out=dict(status="COMPLETE_DESCRIPTIVE",synthetic="PASS",panels={})
    for n in (3,6):
        assert audit["panels"][str(n)]["gate"]
        valid={r["trial"] for r in audit["panels"][str(n)]["trial_audit"] if r["status"]=="AUDITED"}
        name=f"fish{n}.mat";size,h=FILES[name];b,u=fetch(name,size,h);assert hashlib.sha256(b).hexdigest()==src["fish"][name]["sha256"]
        data=np.atleast_1d(loadmat(io.BytesIO(b),squeeze_me=True,struct_as_record=False)["data"]).reshape(-1);assert len(data)==10
        rows=[];aud={};stops=[]
        for i,obj in enumerate(data):
            g=f"{n}_{i+1}"
            if g not in valid:stops.append(g);continue
            r,q=events(obj,n,g);rows.extend(r);aud[g]=q
        panel=evaluate(rows,n);out["panels"][str(n)]=dict(panel,audit=aud,prior_identity_stops=stops)
    out["both_sizes_pass"]=all(v["gate"] for v in out["panels"].values())
    p=Path("predator_v65_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V65_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
