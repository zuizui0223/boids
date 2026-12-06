"""Survey-held-out prey availability and depth association, verified published FSS data."""
import csv,io,hashlib,json,math
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from source_v1b import get
FILES={
"FSSData.csv":(14985374,89844,"a0359a38d6036b0027526a0437540223d8948ba0188fefea29f47bac63a385b5"),
"FRmodelData_TripDuration.csv":(14985383,29073,"7b16f0518a976c49ecf341a595d3dc265cd951f9b494b5e8fa8ec8cfbba7dd0f"),
"FRmodelData_dives.csv":(14985386,8239,"3b2d86116510e44bc836ae60101e05df3b41ae15e480f1b59daa4bbd24aa4537"),
"FRmodelData_PathLength.csv":(14985389,17735,"2550d7032f577417f53966a40dc78d16454ef6bd8b8e6c36409b1e4532cf1ce6"),
"FRmodelData_PDB.csv":(14985392,25186,"110c19c56174565730e1e6c1a9458adf423759b72c3326c2b4d809f2532cd45f")}
RESP=["count_69all","count_6995","count_50all","count_5095"]
def load(name):
    fid,n,sha=FILES[name]; raw=get("https://api.figshare.com/v2/file/download/"+str(fid),1024**2,60)
    assert len(raw)==n and hashlib.sha256(raw).hexdigest()==sha
    a=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))));assert all(None not in r for r in a)
    return a
def number(x):
    try:
        y=float(x);return y if math.isfinite(y) else None
    except (ValueError,TypeError):return None
def key(r):
    return (r["Island"].strip(),r.get("year",r.get("Year","")).strip(),r["Survey"].strip())
def features(train,test):
    # x,y,year, log abundance, depth in units of 10 m
    s=StandardScaler().fit(train)
    tr=s.transform(train); te=s.transform(test)
    def expand(a):
        x,y,t,l,z=a.T
        return {"G":np.column_stack([x,y,x*x,x*y,y*y,t]),
                "A":np.column_stack([x,y,x*x,x*y,y*y,t,l]),
                "Z":np.column_stack([x,y,x*x,x*y,y*y,t,z]),
                "AZ":np.column_stack([x,y,x*x,x*y,y*y,t,l,z])}
    return expand(tr),expand(te),s
def summary(vals, rng):
    v=np.asarray(vals,float); n=len(v)
    if not n:return None
    bs=v[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(v.mean()),median=float(np.median(v)),interval=np.quantile(bs,[.025,.975]).tolist(),positive=int((v>0).sum()),negative=int((v<0).sum()))
def main():
    raw=load("FSSData.csv");assert len(raw)==811
    assert list(raw[0])==["","Survey","x","y","TVA","AWDI","Island","year","count_5095","count_50all","count_6995","count_69all"]
    assert all(all(key(r)) for r in raw)
    raw_keys=Counter(key(r) for r in raw); islands=sorted({k[0] for k in raw_keys})
    print("V19_RAW_SUPPORT "+json.dumps(dict(rows=len(raw),islands=islands,surveys={"|".join(k):v for k,v in sorted(raw_keys.items())},first_rows=raw[:3]),default=str),flush=True)
    assert len(raw_keys)==14 and len(islands)==2
    records=[];stops=Counter()
    for r in raw:
        x,y,year,a,z=[number(r[k]) for k in ["x","y","year","TVA","AWDI"]]
        counts=[number(r[k]) for k in RESP]
        if any(v is None for v in [x,y,year,a,z]+counts):
            stops["missing_or_nonfinite"]+=1;continue
        if a<=0 or z<=0:
            stops["nonpositive_prey_or_depth"]+=1;continue
        if any(v<0 or v!=int(v) for v in counts):
            stops["invalid_count"]+=1;continue
        records.append(dict(key=key(r),X=[x,y,year,math.log1p(a),z/10],count=counts,TVA=a,AWDI=z))
    n=len(records);assert n>0
    groups=defaultdict(list)
    for i,r in enumerate(records):groups[r["key"]].append(i)
    X=np.array([r["X"] for r in records]);Y=np.array([r["count"] for r in records],int)>0
    out=dict(status="COMPLETED_EXPLORATORY",source_sha=FILES["FSSData.csv"][2],raw_rows=len(raw),admitted_rows=n,row_stops=dict(stops),raw_survey_counts={"|".join(k):v for k,v in sorted(raw_keys.items())},admitted_survey_counts={"|".join(k):len(v) for k,v in sorted(groups.items())},depth_range=[float(min(r["AWDI"] for r in records)),float(max(r["AWDI"] for r in records))],abundance_range=[float(min(r["TVA"] for r in records)),float(max(r["TVA"] for r in records))],responses={})
    rng=np.random.default_rng(20261206)
    for j,resp in enumerate(RESP):
        folds=[];skips=[]
        for k in sorted(raw_keys):
            te=np.array(groups.get(k,[]),int)
            trainkeys=[g for g in sorted(groups) if g!=k and g[0]==k[0]]
            tr=np.array([i for g in trainkeys for i in groups[g]],int)
            nt=len(te);n1=int(Y[te,j].sum());n0=nt-n1;tr1=int(Y[tr,j].sum());tr0=len(tr)-tr1
            d=dict(survey="|".join(k),island=k[0],n_test=nt,positive_test=n1,negative_test=n0,n_train=len(tr),train_surveys=len(trainkeys),positive_train=tr1,negative_train=tr0)
            if nt<10 or min(n0,n1)<2 or len(trainkeys)<3 or min(tr0,tr1)<20:
                skips.append(dict(**d,reason="FROZEN_SUPPORT_STOP"));continue
            wt=np.array([len(tr)/(len(trainkeys)*len(groups[g])) for g in trainkeys for i in groups[g]])
            assert abs(wt.sum()-len(tr))<1e-8
            a,b,s=features(X[tr],X[te])
            loss={};coef={}
            for m in ("G","A","Z","AZ"):
                fit=LogisticRegression(C=1,solver="lbfgs",max_iter=5000).fit(a[m],Y[tr,j],sample_weight=wt)
                p=fit.predict_proba(b[m])[:,1]
                loss[m]=float(log_loss(Y[te,j],p,labels=[False,True]))
                if m in ("Z","AZ"):coef[m+"_depth_per_10m"]=float(fit.coef_[0,-1]/s.scale_[-1])
            folds.append(dict(**d,loss=loss,gains={"depth_after_abundance":loss["A"]-loss["AZ"],"abundance_after_depth":loss["Z"]-loss["AZ"],"abundance_after_geo":loss["G"]-loss["A"],"depth_after_geo":loss["G"]-loss["Z"]},coefficients=coef))
        gs=["depth_after_abundance","abundance_after_depth","abundance_after_geo","depth_after_geo"]
        summ={g:summary([z["gains"][g] for z in folds],rng) for g in gs}
        island_stats={i:{g:summary([z["gains"][g] for z in folds if z["island"]==i],rng) for g in gs} for i in islands}
        p=summ["depth_after_abundance"];ok=bool(p and p["n"]>=10 and 3*p["positive"]>=2*p["n"] and p["interval"][0]>0 and all(island_stats[i]["depth_after_abundance"] and island_stats[i]["depth_after_abundance"]["n"]>=3 and island_stats[i]["depth_after_abundance"]["mean"]>0 for i in islands))
        out["responses"][resp]=dict(folds=folds,stops=skips,summary=summ,islands=island_stats,positive_gate=ok,prevalence=float(Y[:,j].mean()))
    audit={}
    for name in FILES:
        if name=="FSSData.csv":continue
        a=load(name);ks={key(r) for r in a}
        audit[name]=dict(rows=len(a),survey_keys=len(ks),matched_keys=len(ks&set(raw_keys)),unmatched_keys=["|".join(k) for k in sorted(ks-set(raw_keys))],unique_nonempty_IDs=len({r["ID"] for r in a if r["ID"].strip()}),header=list(a[0]))
    out["effort_file_audit"]=audit;out["primary_gate"]=out["responses"][RESP[0]]["positive_gate"]
    out["claim_limit"]="Survey-level prediction of derived foraging-range intersection on positive-prey cells; two colonies, same-colony temporal holdout, not causal depth accessibility or worldwide generality."
    Path("penguin_depth_v19.json").write_text(json.dumps(out,indent=2))
    print("V19_RESULT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
