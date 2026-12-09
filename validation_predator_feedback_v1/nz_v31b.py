"""Frozen V31 cross-region survey occurrence prediction. No raw row export."""
import csv,io,json,math,hashlib,urllib.request,zipfile
from pathlib import Path
from datetime import datetime
from collections import Counter
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
URL="https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0217013.s002&type=supplementary"
ARCH="21ffc88c7a61d6f354dcba368d0535f5c5f4aaa265f093b3e45bf927f24ddf28"
MEM="0c33c71bf1535ddad0dc29561761005092e62b2f7f2cf3db989b2e6bd290288f"
LAM=(.001,.01,.1)
MODELS={"B":[0,1,2],"BA":[0,1,2,3],"BH":[0,1,2,4],"BAH":[0,1,2,3,4]}
CONTRASTS=(("BA","BAH"),("BH","BAH"),("B","BA"),("B","BH"),("B","BAH"),("BA","BH"))
def read_source():
    with urllib.request.urlopen(URL,timeout=30) as r:
        raw=r.read(11492)
    assert len(raw)==11491 and hashlib.sha256(raw).hexdigest()==ARCH,"archive identity mismatch"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        b=z.read("Predator-prey survey data.csv")
    assert hashlib.sha256(b).hexdigest()==MEM,"member identity mismatch"
    rows=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
    assert len(rows)==136 and all(None not in r for r in rows),"source row count/width"
    return rows
def prep(rows):
    names=["Survey","Survey region","Date","Survey.distance","Season","c.SchA","Prop.track","Penguin","Dolphin"]
    assert set(names)<=set(rows[0]),"source headers changed"
    keys=[r["Survey"].strip() for r in rows]
    assert all(keys) and len(set(keys))==len(keys),"survey identity duplicate/missing"
    records=[];missing=[]
    for i,r in enumerate(rows):
        if any(r[k].strip() in ("","NA","NaN") for k in names):
            missing.append({"row":i+1,"fields":[k for k in names if r[k].strip() in ("","NA","NaN")]});continue
        date=datetime.strptime(r["Date"].strip(),"%Y%m%d").date()
        assert date.year in (2015,2016)
        season=r["Season"].strip().lower()
        assert season in ("summer","winter"),("unknown season",season)
        d,a,h,p,q=map(float,[r[k] for k in ("Survey.distance","c.SchA","Prop.track","Penguin","Dolphin")])
        assert all(map(math.isfinite,[d,a,h,p,q])) and d>0 and min(a,h,p,q)>=0 and p==int(p) and q==int(q),"invalid source field"
        records.append((i+1,r["Survey region"].strip(),date.year,season,d,a,h,int(p),int(q)))
    reg=Counter(r[1] for r in records);assert len(reg)==6 and min(reg.values())>=5,"region support"
    return records,missing
def fit(X,y,regions,lam):
    n=len(y); cnt=Counter(regions)
    w=np.array([1/(len(cnt)*cnt[g]) for g in regions])
    assert np.isclose(w.sum(),1) and np.unique(y).size==2
    mu=w@X
    sd=np.sqrt(w@((X-mu)**2));sd=np.where(sd<1e-12,1,sd)
    Z=np.column_stack([np.ones(n),(X-mu)/sd])
    def objective(b):
        eta=Z@b
        obj=w@(np.logaddexp(0,eta)-y*eta)+.5*lam*(b[1:]@b[1:])
        grad=Z.T@(w*(expit(eta)-y));grad[1:]+=lam*b[1:]
        return obj,grad
    # Strictly convex ridge objective; Newton with an Armijo line search.
    # Same model, penalty, weights and acceptance tolerance as frozen v31.
    b=np.zeros(Z.shape[1])
    for iteration in range(2000):
        obj,grad=objective(b)
        if np.max(np.abs(grad))<1e-9:break
        p=expit(Z@b)
        Hess=Z.T@((w*p*(1-p))[:,None]*Z)+np.diag([0]+[lam]*(Z.shape[1]-1))
        direction=np.linalg.solve(Hess,grad)
        step=1.0
        while step>2**-40:
            candidate=b-step*direction
            val,gnew=objective(candidate)
            # At floating-point precision, gradient reduction is sufficient
            # when objective change is numerically indistinguishable.
            if val<=obj-1e-4*step*float(grad@direction) or (val<=obj+1e-14 and np.max(np.abs(gnew))<np.max(np.abs(grad))):
                b=candidate;break
            step*=.5
        else:
            assert np.max(np.abs(grad))<2e-6,"line search failed"
            break
    assert np.max(np.abs(objective(b)[1]))<2e-6,"fit failure: gradient tolerance"
    return b,mu,sd
def scores(p,y):
    p=np.clip(p,1e-12,1-1e-12)
    return float(np.mean(-y*np.log(p)-(1-y)*np.log1p(-p))),float(np.mean((p-y)**2))
def selftest():
    x=np.array([[0.,1.],[1.,1.],[2.,1.],[3.,1.]])
    y=np.array([0.,0.,1.,1.])
    b,m,s=fit(x,y,["a","a","a","b"],.01)
    assert abs(m[0]-2.)<1e-12 and s[1]==1 and b[1]>0 and abs(b[2])<1e-10
    assert np.allclose(scores(np.array([.25,.75]),np.array([0.,1.])),[-math.log(.75),.0625])
def main():
    selftest()
    rows,missing=prep(read_source())
    ids=np.array([r[0] for r in rows]);g=np.array([r[1] for r in rows])
    X=np.array([[math.log(r[4]),float(r[3]=="summer"),float(r[2]==2016),math.sqrt(r[5]),math.sqrt(r[6])] for r in rows])
    regions=sorted(set(g));folds=[];preds=[];fits=[]
    for species,col in (("Penguin",7),("Dolphin",8)):
        y=np.array([float(r[col]>0) for r in rows])
        for lam in LAM:
            for hold in regions:
                te=g==hold;tr=~te
                for model,cols in MODELS.items():
                    x=X[:,cols];b,mu,sd=fit(x[tr],y[tr],g[tr],lam)
                    p=expit(b[0]+((x[te]-mu)/sd)@b[1:])
                    l,bs=scores(p,y[te])
                    folds.append(dict(species=species,lam=lam,region=hold,model=model,n=int(te.sum()),positive=int(y[te].sum()),logloss=l,brier=bs))
                    fits.append(dict(species=species,lam=lam,region=hold,model=model,b=b.tolist(),mean=mu.tolist(),sd=sd.tolist()))
                    for i,yi,pi in zip(ids[te],y[te],p):preds.append(dict(species=species,lam=lam,region=hold,model=model,row=int(i),y=int(yi),p=float(pi)))
    contrasts=[]
    for species in ("Penguin","Dolphin"):
        for lam in LAM:
            subset={(f["region"],f["model"]):f for f in folds if f["species"]==species and f["lam"]==lam}
            for a,b in CONTRASTS:
                diff=[subset[r,a]["logloss"]-subset[r,b]["logloss"] for r in regions]
                bd=[subset[r,a]["brier"]-subset[r,b]["brier"] for r in regions]
                contrasts.append(dict(species=species,lam=lam,contrast=a+"-"+b,mean=float(np.mean(diff)),positive=sum(float(v)>0 for v in diff),by_region=dict(zip(regions,diff)),brier_mean=float(np.mean(bd))))
    # Reconstruct every saved fold score from stored per-survey predictions using
    # independent scalar arithmetic, not a second source fit.
    by={}
    for p in preds:by.setdefault(tuple(p[k] for k in ("species","lam","region","model")),[]).append(p)
    errors=[]
    for f in folds:
        k=tuple(f[v] for v in ("species","lam","region","model"))
        pp=by[k]; assert len(pp)==f["n"] and len({p["row"] for p in pp})==len(pp)
        assert sum(p["y"] for p in pp)==f["positive"]
        ll=[];br=[]
        for p in pp:
            pr=min(1-1e-12,max(1e-12,p["p"]))
            ll.append(-math.log(pr if p["y"] else 1-pr));br.append((pr-p["y"])**2)
        errors.extend([abs(math.fsum(ll)/len(pp)-f["logloss"]),abs(math.fsum(br)/len(pp)-f["brier"])])
    assert len(folds)==2*3*6*4 and max(errors)<1e-10
    desc=[]
    for region in regions:
        for season in ("summer","winter"):
            rr=[r for r in rows if r[1]==region and r[3]==season]
            if not rr:continue
            desc.append(dict(region=region,season=season,n=len(rr),km=sum(r[4] for r in rr),mean_area=sum(r[5] for r in rr)/len(rr),mean_track=sum(r[6] for r in rr)/len(rr),penguin_present=sum(r[7]>0 for r in rr),dolphin_present=sum(r[8]>0 for r in rr),penguin_total=sum(r[7] for r in rr),dolphin_total=sum(r[8] for r in rr)))
    consistency={}
    for species in ("Penguin","Dolphin"):
        for name in [a+"-"+b for a,b in CONTRASTS]:
            v=[c for c in contrasts if c["species"]==species and c["contrast"]==name]
            consistency[species+" "+name]=all(c["mean"]>0 for c in v) and next(c for c in v if c["lam"]==.01)["positive"]>=5
    summary=dict(status="COMPLETE",source_archive_sha256=ARCH,source_member_sha256=MEM,source_rows=136,complete_rows=len(rows),missing=missing,regions=regions,region_n=dict(Counter(g)),present_counts={s:sum(r[c]>0 for r in rows) for s,c in (("Penguin",7),("Dolphin",8))},zero_pattern=dict(Counter(("area_zero" if r[5]==0 else "area_positive")+"_"+("track_zero" if r[6]==0 else "track_positive") for r in rows)),raw_index_corr=float(np.corrcoef([r[5] for r in rows],[r[6] for r in rows])[0,1]),sqrt_index_corr=float(np.corrcoef(X[:,3],X[:,4])[0,1]),folds=folds,contrasts=contrasts,consistent_positive_gate=consistency,region_season=desc,audit=dict(fits=len(fits),predictions=len(preds),fold_scores=len(folds),max_score_error=max(errors),synthetic_checks="PASS"))
    out=Path("nz_v31_results");out.mkdir(exist_ok=False)
    for name,data in (("summary",summary),("predictions",preds),("fits",fits)):
        (out/(name+".json")).write_text(json.dumps(data,indent=2,allow_nan=False))
    print("V31_SUMMARY "+json.dumps({k:v for k,v in summary.items() if k!="folds"},separators=(",",":"),allow_nan=False),flush=True)
    print("V31_PRIMARY_FOLDS "+json.dumps([f for f in folds if f["lam"]==.01],separators=(",",":")),flush=True)
if __name__=="__main__":main()
