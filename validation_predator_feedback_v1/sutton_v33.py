"""Frozen V33, one complete selected-bout descriptive prediction analysis."""
import csv,io,hashlib,json,math,urllib.request
from collections import Counter
from pathlib import Path
import numpy as np
SHA="ddf84eabd543967be3d3314489141625642c33e875a3e4492abcf7034c4c0cde"
LAM=(.001,.01,.1)
def load():
    with urllib.request.urlopen("https://ndownloader.figshare.com/files/35320318",timeout=30) as r:
        b=r.read(13258)
    assert len(b)==13257 and hashlib.md5(b).hexdigest()=="db7e4789d6fc40c2e4b2cafaaea26ae7" and hashlib.sha256(b).hexdigest()==SHA
    rows=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
    assert len(rows)==84 and all(None not in r and all(v is not None for v in r.values()) for r in rows)
    ids=[];X=[];Y=[];prey=[];times=[];minutes=[]
    for r in rows:
        g=r["B_ID"];p=r["Prey"];assert g.startswith(("GI-","LB-")) and p in ("anchovy","larval fish","sprat")
        t,c,d,a,m=map(float,[r[k] for k in ("totaltimeatpatchs","tot.cat.ppat","div.ppat","densitym2","totaltimeatpatchm")])
        assert all(map(math.isfinite,[t,c,d,a,m])) and t>0 and c>1 and c.is_integer() and d>0 and d.is_integer() and a>=0
        ids.append(g);prey.append(p);times.append(t);minutes.append(m)
        X.append([float(p=="larval fish"),float(p=="sprat"),float(g.startswith("LB-")),math.log1p(a)])
        Y.append([math.log(t/60),math.log(c/(t/60)),math.log(c),math.log(d)])
    assert len(set(ids))==20 and Counter(prey)=={"anchovy":38,"larval fish":36,"sprat":10}
    return np.array(X),np.array(Y),np.array(ids),rows,dict(max_abs_minutes_diff=max(abs(t/60-m) for t,m in zip(times,minutes)),exact_duplicate_extra_rows=len(rows)-len({tuple(r.items()) for r in rows}))
def fit(X,Y,groups,lam):
    n=Counter(groups)
    w=np.array([1/(len(n)*n[g]) for g in groups])
    assert abs(w.sum()-1)<1e-12
    mu=w@X;sd=np.sqrt(w@((X-mu)**2));sd=np.where(sd<1e-12,1,sd)
    Z=np.column_stack([np.ones(len(X)),(X-mu)/sd])
    M=Z.T@(w[:,None]*Z)+np.diag([0]+[lam]*(Z.shape[1]-1))
    b=np.linalg.solve(M,Z.T@(w[:,None]*Y))
    err=float(np.max(np.abs(M@b-Z.T@(w[:,None]*Y))))
    assert err<1e-10
    return b,mu,sd,err
def test():
    X=np.array([[0.,0.],[1.,0.],[2.,0.],[3.,0.]])
    Y=np.column_stack([X[:,0],-X[:,0]])
    b,mu,sd,err=fit(X,Y,["a","a","a","b"],.01)
    assert abs(mu[0]-2)<1e-12 and sd[1]==1 and b[1,0]>0 and b[1,1]<0
def main():
    test()
    X,Y,g,rows,audit=load()
    names=("residence","capture_rate","capture_count","dives")
    groups=sorted(set(g));folds=[];pred=[];fits=[];err=[]
    for lam in LAM:
        for bird in groups:
            tr=g!=bird;te=~tr
            for model,idx in (("B",[0,1,2]),("BD",[0,1,2,3])):
                b,mu,sd,e=fit(X[tr][:,idx],Y[tr],g[tr],lam)
                assert np.all(np.isfinite(b))
                pp=b[0]+((X[te][:,idx]-mu)/sd)@b[1:]
                losses=np.mean((Y[te]-pp)**2,axis=0)
                fits.append(dict(lam=lam,bird=bird,model=model,coef=b.tolist(),mean=mu.tolist(),sd=sd.tolist()))
                err.append(e)
                for k,outcome in enumerate(names):
                    folds.append(dict(lam=lam,bird=bird,model=model,outcome=outcome,n=int(te.sum()),mse=float(losses[k]),density_coefficient=float(b[-1,k]) if model=="BD" else None))
                    for i,y,p in zip(np.flatnonzero(te),Y[te,k],pp[:,k]):pred.append(dict(lam=lam,bird=bird,model=model,outcome=outcome,row=int(i+1),y=float(y),prediction=float(p)))
    index={(f["lam"],f["bird"],f["outcome"],f["model"]):f for f in folds}
    results=[]
    for outcome in names:
        for lam in LAM:
            base=[index[lam,b,outcome,"B"]["mse"] for b in groups];alt=[index[lam,b,outcome,"BD"]["mse"] for b in groups]
            gain=[a-b for a,b in zip(base,alt)]
            co=[index[lam,b,outcome,"BD"]["density_coefficient"] for b in groups]
            results.append(dict(outcome=outcome,lam=lam,B=float(np.mean(base)),BD=float(np.mean(alt)),gain=float(np.mean(gain)),positive=sum(v>0 for v in gain),gain_by_bird=dict(zip(groups,gain)),density_coef_range=[min(co),max(co)],density_coef_positive=sum(v>0 for v in co)))
    gates={o:all(r["gain"]>0 for r in results if r["outcome"]==o) and next(r["positive"] for r in results if r["outcome"]==o and r["lam"]==.01)>=15 for o in names}
    # independent scalar replay of scores, no refit
    z={}
    for p in pred:z.setdefault((p["lam"],p["bird"],p["outcome"],p["model"]),[]).append(p)
    errors=[]
    for k,f in index.items():
        v=z[k];assert len(v)==f["n"] and len({p["row"] for p in v})==len(v)
        errors.append(abs(math.fsum((p["y"]-p["prediction"])**2 for p in v)/len(v)-f["mse"]))
    assert len(folds)==480 and len(pred)==2016 and max(errors)<1e-10
    out=dict(status="COMPLETE",source_sha256=SHA,n_rows=len(rows),n_birds=len(groups),bird_n=dict(Counter(g)),audit={**audit,"fit_count_multiresponse":len(fits),"fold_count":len(folds),"predictions":len(pred),"max_normal_equation_error":max(err),"max_score_error":max(errors),"synthetic_test":"PASS"},results=results,consistency_gates=gates)
    d=Path("sutton_v33_results");d.mkdir(exist_ok=False)
    for k,v in (("summary",out),("folds",folds),("predictions",pred),("fits",fits)):(d/(k+".json")).write_text(json.dumps(v,indent=2,allow_nan=False))
    print("V33_SUMMARY "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
