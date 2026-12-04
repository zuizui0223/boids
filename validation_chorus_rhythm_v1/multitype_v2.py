"""Five acoustic types; source-identical common-anchor prospective forecasts."""
import json,sys,itertools
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
import run as v1

from full9_temporal import original,local_time,TYPES
from v145_blockshift import eligible_complete_days,contiguous_runs
from v154_year_holdout import model_predictions,loss,solar_clock_features
H=v1.H
TAXA=("Bocaccio","Midshipman","White Seabass","UF310","UF440")
MODELS=tuple(v1.MODELS)+("K","KT")
REF=Path(__file__).with_name("completed_receipt.json")
def source():
    orig=original();n=nr=0;out={}
    assert set(TYPES)==set(TAXA) and len(orig)==9
    for site,r in sorted(orig.items()):
        days=eligible_complete_days(r["nominal"]-r["off"]-r["noise"])
        runs=contiguous_runs(days);rows={k:[] for k in TAXA}
        for run in runs:
            hs=[h for d in run for h in days[d]]
            assert all(b==a+1 for a,b in zip(hs,hs[1:]))
            n+=len(hs);nr+=1
            for k in TAXA:
                pos=r["fish"].get(k,set())
                rows[k].extend((h,int(h in pos),[int(h+j in pos) for j in H],local_time(h).year) for h in hs[:-8])
        out[site]=rows
    assert (n,nr,sum(len(x[TAXA[0]]) for x in out.values()))==(136032,275,133832)
    return out
def features(site,rows,h):
    z=v1.features(site,rows,h)
    # v154 solar_clock_features: first six daily harmonics, next four annual,
    # then three solar-altitude terms. K keeps just annual and current state.
    k=np.column_stack([z["D"][:,6:10],z["H"][:,-1]])
    z["K"]=k;z["KT"]=np.column_stack([k,z["L"][:,-2:]])
    assert tuple(z)==MODELS
    return z
def contrast(a):
    ix={m:i for i,m in enumerate(MODELS)}
    return {k:a[...,ix[u]]-a[...,ix[v]] for k,u,v in (
      ("history","D","H"),("solar","K","H"),("solar_after_M2","KT","L"),
      ("M2_before_solar","K","KT"),("M2","H","L"),("slow","L","S"))}
def summarize(a,seed=20261201):
    n=len(a);rng=np.random.default_rng(seed);b=a[rng.integers(n,size=(10000,n))].mean(1);q=a.mean(0)
    ix={m:i for i,m in enumerate(MODELS)};c=contrast(a);bc=contrast(b)
    def met(d,boot):
        return dict(mean=float(d.mean()),interval=np.quantile(boot,[.025,.975]).tolist(),positive=int((d>0).sum()),n=n)
    z={}
    for j,h in enumerate(H):
        u={k:met(d[:,j],bc[k][:,j]) for k,d in c.items()}
        for name,actual,others in (("M2_vs_wrong","L",["W1","W2"]),("slow_vs_wrong","S",["S13","S16"])):
            jj=[ix[i] for i in others];u[name]={"mean":float(q[j,jj].min()-q[j,ix[actual]]),"interval":np.quantile(b[:,j,jj].min(1)-b[:,j,ix[actual]],[.025,.975]).tolist()}
        u["loss"]={m:float(q[j,i]) for m,i in ix.items()}
        z[str(h)]=u
    last=z["8"]
    def support(d):return n>=5 and d["interval"][0]>0 and 3*d["positive"]>=2*n
    return dict(sites=n,horizons=z,solar_gate=support(last["solar"]) and support(last["solar_after_M2"]),frequency_gate=support(last["M2"]) and last["M2_vs_wrong"]["interval"][0]>0,slow_gate=support(last["slow"]) and last["slow_vs_wrong"]["interval"][0]>0,history_decay=met(c["history"][:,0]-c["history"][:,-1],bc["history"][:,0]-bc["history"][:,-1]))
def main():
    data=source();rows=[];stops=[];admission=[]
    for site,rr in data.items():
        for typ in TAXA:
            rs=rr[typ];yy=np.asarray([q[2] for q in rs]);years=np.array([q[3] for q in rs])
            eligible=[]
            for year in sorted(set(years.tolist())):
                tr=years<year;te=years==year;nt=int(tr.sum());ne=int(te.sum())
                row=dict(site=site,year=int(year),type=typ,train=nt,test=ne,train_positive=yy[tr].sum(0).tolist(),test_positive=yy[te].sum(0).tolist())
                if nt<1500 or ne<720 or any(yy[tr,j].sum()<80 or yy[te,j].sum()<20 or min(nt-yy[tr,j].sum(),ne-yy[te,j].sum())<20 for j in range(4)):
                    stops.append(dict(row,status="SOURCE_SUPPORT_STOP"));continue
                eligible.append((row,tr,te))
            if not eligible:continue
            fs={h:features(site,rs,h) for h in H}
            for row,tr,te in eligible:
                a=[]
                for j,h in enumerate(H):
                    y=yy[:,j];f=fs[h]
                    a.append([loss(y[te],model_predictions(f[m][tr],f[m][te],y[tr])) for m in MODELS])
                rows.append(dict(row,loss=a))
            print("SCORED",site,typ,len(eligible),flush=True)
    assert len(rows)+len(stops)==160
    indexed={(r["type"],r["site"],r["year"]):np.array(r["loss"]) for r in rows}
    assert len(indexed)==len(rows)
    out=dict(status="COMPLETED",source_anchor_count=133832,source_sites=9,source_siteyears=32,all_type_siteyears=160,models=MODELS,rows=rows,stops=stops,types={},pairs={})
    for typ in TAXA:
        by=defaultdict(list)
        for r in rows:
            if r["type"]==typ:by[r["site"]].append(np.array(r["loss"]))
        if not by:out["types"][typ]={"status":"STOP_NO_SITE"};continue
        s=summarize(np.array([np.mean(v,axis=0) for v in by.values()]))
        s.update(siteyears=sum(map(len,by.values())),site_loss={k:np.mean(v,axis=0).tolist() for k,v in by.items()})
        out["types"][typ]=s
    old=json.loads(REF.read_text());bc=out["types"]["Bocaccio"];assert (bc["sites"],bc["siteyears"])==(old["sites"],old["siteyears"])
    for h in map(str,H):
        for new,prior in (("history","D-H"),("M2","H-L"),("slow","L-S")):
            assert abs(bc["horizons"][h][new]["mean"]-old["horizons"][h][prior]["mean"])<1e-8,(h,new,bc["horizons"][h][new],old["horizons"][h][prior])
    out["v1_bocaccio_replay"]=True
    for t,u in itertools.combinations(TAXA,2):
        common=sorted({(s,y) for k,s,y in indexed if k==t}&{(s,y) for k,s,y in indexed if k==u})
        by=defaultdict(list)
        for site,year in common:
            a=indexed[t,site,year];b=indexed[u,site,year]
            x=contrast(a);y=contrast(b);ix=MODELS.index("H")
            assert np.all(a[:,ix]>0) and np.all(b[:,ix]>0)
            by[site].append(np.array([[x["solar"][-1],y["solar"][-1]],[x["M2"][-1],y["M2"][-1]],[x["solar"][-1]/a[-1,ix],y["solar"][-1]/b[-1,ix]],[x["M2"][-1]/a[-1,ix],y["M2"][-1]/b[-1,ix]]]))
        n=len(by);o=dict(siteyears=len(common),sites=n,status="EVALUATED_EXPLORATORY" if n>=5 else "STOP_MATCHED_SITE_SUPPORT")
        if n>=5:
            a=np.array([np.mean(v,axis=0) for v in by.values()]);rng=np.random.default_rng(20261201);d=a[:,:,0]-a[:,:,1];boot=d[rng.integers(n,size=(10000,n))].mean(1)
            o["contrasts"]={k:dict(type_A_mean=float(a[:,j,0].mean()),type_B_mean=float(a[:,j,1].mean()),difference=float(d[:,j].mean()),interval=np.quantile(boot[:,j],[.025,.975]).tolist(),positive=int((d[:,j]>0).sum()),n=n) for j,k in enumerate(("solar","M2","solar_normalized","M2_normalized"))}
        out["pairs"][t+" vs "+u]=o
    Path("chorus_multitype_v2.json").write_text(json.dumps(out,indent=2))
    compact={**{k:v for k,v in out.items() if k not in ("rows","stops","types")},"stopped":len(stops),"types":{k:{z:q for z,q in v.items() if z!="site_loss"} for k,v in out["types"].items()}}
    print("MULTITYPE_RESULT "+json.dumps(compact,separators=(",",":")),flush=True)
if __name__=="__main__":main()
