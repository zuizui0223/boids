import argparse,json,sys,math
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for p in ("validation_v144","validation_v145","validation_v154"):sys.path.insert(0,str(ROOT/p))
from full9_temporal import original,local_time
from v145_blockshift import eligible_complete_days,contiguous_runs
from v154_year_holdout import solar_clock_features,model_predictions,loss
H=(1,2,4,8)
P=12.4206012;S=abs(1/12-1/P)
MODELS=("D","H","L","W1","W2","S","S13","S16")
def source():
    orig=original();n=nr=0;out={}
    assert len(orig)==9
    for site,r in sorted(orig.items()):
        days=eligible_complete_days(r["nominal"]-r["off"]-r["noise"])
        runs=contiguous_runs(days);rows=[];pos=r["fish"].get("Bocaccio",set())
        for run in runs:
            hs=[h for d in run for h in days[d]]
            assert all(b==a+1 for a,b in zip(hs,hs[1:]))
            n+=len(hs);nr+=1
            rows.extend((h,int(h in pos),[int(h+k in pos) for k in H],local_time(h).year) for h in hs[:-8])
        out[site]=rows
    assert (n,nr,sum(map(len,out.values())))==(136032,275,133832)
    return out
def features(site,rows,h):
    t=np.array([q[0]+h+.5 for q in rows],dtype=float)
    d=np.array([solar_clock_features(q[0]+h,site) for q in rows]);hh=np.column_stack([d,[q[1] for q in rows]])
    def ph(f):
        a=2*np.pi*t*f;return np.column_stack([np.sin(a),np.cos(a)])
    l=np.column_stack([hh,ph(1/P)])
    return dict(D=d,H=hh,L=l,W1=np.column_stack([hh,ph(1/11.6)]),W2=np.column_stack([hh,ph(1/12.8)]),S=np.column_stack([l,ph(S)]),S13=np.column_stack([l,ph(1/(13*24))]),S16=np.column_stack([l,ph(1/(16*24))]))
def main():
    data=source();rows=[];stops=[]
    for site,rr in data.items():
        yy=np.array([q[2] for q in rr]);years=np.array([q[3] for q in rr])
        fs={h:features(site,rr,h) for h in H}
        for year in sorted(set(years.tolist())):
            tr=years<year;te=years==year;nt=int(tr.sum());ne=int(te.sum())
            row={"site":site,"year":int(year),"train":nt,"test":ne}
            if nt<1500 or ne<720 or any(yy[tr,j].sum()<80 or yy[te,j].sum()<20 or min(nt-yy[tr,j].sum(),ne-yy[te,j].sum())<20 for j in range(4)):
                stops.append(dict(row,status="SOURCE_SUPPORT_STOP"));continue
            scores={}
            for j,h in enumerate(H):
                f=fs[h];y=yy[:,j]
                scores[str(h)]={m:loss(y[te],model_predictions(f[m][tr],f[m][te],y[tr])) for m in MODELS}
            rows.append(dict(row,scores=scores));print("SCORED",site,year,nt,ne,flush=True)
    assert len(rows)+len(stops)==32
    by=defaultdict(list)
    for row in rows:by[row["site"]].append(np.array([[row["scores"][str(h)][m] for m in MODELS] for h in H]))
    a=np.array([np.mean(v,axis=0) for v in by.values()]);n=len(a)
    out={"status":"COMPLETED_EXPLORATORY" if n else "NO_SOURCE_SUPPORT","sites":n,"siteyears":len(rows),"anchors":133832,"source_stops":stops,"rows":rows,"site_loss":{k:np.mean(v,axis=0).tolist() for k,v in by.items()},"models":MODELS}
    if n:
        ix={m:i for i,m in enumerate(MODELS)};rng=np.random.default_rng(20261201);b=a[rng.integers(n,size=(10000,n))].mean(1);q=a.mean(0)
        def met(d,boot):return dict(mean=float(d.mean()),interval=np.quantile(boot,[.025,.975]).tolist(),positive=int((d>0).sum()),n=n)
        z={}
        for j,h in enumerate(H):
            u={}
            for m,k in (("D","H"),("H","L"),("L","S")):
                u[m+"-"+k]=met(a[:,j,ix[m]]-a[:,j,ix[k]],b[:,j,ix[m]]-b[:,j,ix[k]])
            for name,actual,others in (("M2_vs_wrong","L",["W1","W2"]),("slow_vs_wrong","S",["S13","S16"])):
                jj=[ix[i] for i in others];u[name]={"mean":float(q[j,jj].min()-q[j,ix[actual]]),"interval":np.quantile(b[:,j,jj].min(1)-b[:,j,ix[actual]],[.025,.975]).tolist()}
            z[str(h)]=u
        last=z["8"]
        def gate(k,g):
            d=last[k];return n>=5 and d["interval"][0]>0 and 3*d["positive"]>=2*n and last[g]["interval"][0]>0
        hist=a[:,:,ix["D"]]-a[:,:,ix["H"]];bh=b[:,:,ix["D"]]-b[:,:,ix["H"]]
        out.update(horizons=z,frequency_gate=gate("H-L","M2_vs_wrong"),slow_gate=gate("L-S","slow_vs_wrong"),history_decay=met(hist[:,0]-hist[:,-1],bh[:,0]-bh[:,-1]))
    Path("chorus_rhythm_v1.json").write_text(json.dumps(out,indent=2))
    print("CHORUS_RHYTHM_RESULT "+json.dumps({k:v for k,v in out.items() if k not in ("rows","site_loss")},separators=(",",":")),flush=True)
if __name__=="__main__":main()
