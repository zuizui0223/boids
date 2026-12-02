"""v5 civil/sunrise/sunset/warped solar time on identical original acoustic hours."""
import json,math
from datetime import timedelta
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
import numpy as np
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from astral import Observer
from astral.sun import sunrise,sunset
import multitype_v2 as v2
from full9_temporal import local_time,SITES,EPOCH
from v154_year_holdout import model_predictions,loss,ALPHA_C,MAX_ITER
H=v2.H
MODELS=("K","C","E","R","N","H")
REF=Path(__file__).with_name("multitype_v2_receipt.json")
@lru_cache(maxsize=100000)
def solar_events(site,date):
    geo=SITES[site];o=Observer(latitude=geo["lat"],longitude=geo["lon"])
    from full9_temporal import TZ
    # Astral date refers to local calendar day; convert to UTC before subtraction.
    return (sunrise(o,date=date,tzinfo=TZ).astimezone(EPOCH.tzinfo),sunset(o,date=date,tzinfo=TZ).astimezone(EPOCH.tzinfo))
@lru_cache(maxsize=400000)
def phases(site,h):
    t=EPOCH+timedelta(hours=int(h)+.5);dt=local_time(int(h));day=dt.date()
    r,e=solar_events(site,day);r0,e0=solar_events(site,day-timedelta(days=1));r1,e1=solar_events(site,day+timedelta(days=1))
    delta=lambda a,b:(a-b).total_seconds()/3600
    prev_e=e if t>=e else e0
    prev_r=r if t>=r else r0
    if t<r:
        span=delta(r,e0);n=math.pi*delta(t,e0)/span
    elif t<e:
        span=delta(e,r);n=math.pi+math.pi*delta(t,r)/span
    else:
        span=delta(r1,e);n=math.pi*delta(t,e)/span
    assert span>0 and 0<=n<=2*math.pi+1e-10 and prev_r<=t and prev_e<=t
    return (2*math.pi*(dt.hour+.5)/24,2*math.pi*delta(t,prev_e)/24,2*math.pi*delta(t,prev_r)/24,n,delta(e,r),delta(r1,e),e.astimezone(dt.tzinfo).hour+e.astimezone(dt.tzinfo).minute/60)
def features(site,rs,h):
    old=v2.features(site,rs,h);k=old["K"];a=np.array([phases(site,q[0]+h) for q in rs]);x={"K":k}
    for i,m in enumerate(("C","E","R","N")):
        theta=a[:,i];x[m]=np.column_stack([k]+[f(j*theta) for j in (1,2,3) for f in (np.sin,np.cos)])
    x["H"]=old["H"]
    assert all(np.isfinite(v).all() for v in x.values()) and len({x[m].shape[1] for m in ("C","E","R","N")})==1
    return x
def admit(yy,tr,te):
    nt=int(tr.sum());ne=int(te.sum())
    return nt>=1500 and ne>=720 and all(yy[tr,j].sum()>=80 and yy[te,j].sum()>=20 and min(nt-yy[tr,j].sum(),ne-yy[te,j].sum())>=20 for j in range(4))
def donor_ok(yy,tr):
    n=int(tr.sum());return n>=1500 and all(yy[tr,j].sum()>=80 and n-yy[tr,j].sum()>=20 for j in range(4))
def weighted_predict(x,z,y,w):
    sc=StandardScaler();a=sc.fit_transform(x);b=sc.transform(z)
    mod=LogisticRegression(C=ALPHA_C,solver="lbfgs",max_iter=MAX_ITER,tol=1e-6,random_state=20261115)
    mod.fit(a,y,sample_weight=w)
    return mod.predict_proba(b)[:,1]
def summary(rows):
    by=defaultdict(list)
    for r in rows:by[r["site"]].append(np.array(r["loss"]))
    a=np.array([np.mean(v,axis=0) for v in by.values()]);n=len(a)
    out=dict(sites=n,siteyears=len(rows),status="EVALUATED" if n>=5 else "STOP_SITE_SUPPORT",gates=dict(sunset=False,normalized=False),p=dict(sunset=1.,normalized=1.))
    if not n:return out
    rng=np.random.default_rng(20261202);b=a[rng.integers(n,size=(10000,n))].mean(1);ix={m:i for i,m in enumerate(MODELS)};z={}
    cs=(("C","E"),("E","N"),("C","N"),("R","E"),("R","N"),("K","C"),("K","E"),("K","R"),("K","N"),("H","N"),("H","E"))
    def met(d,bb):
        pos=int((d>0).sum());neg=int((d<0).sum())
        return dict(mean=float(d.mean()),interval=np.quantile(bb,[.025,.975]).tolist(),positive=pos,n=n,sign_p=float(binomtest(pos,pos+neg,.5).pvalue) if pos+neg else 1.)
    for j,h in enumerate(H):
        z[str(h)]={u+"-"+v:met(a[:,j,ix[u]]-a[:,j,ix[v]],b[:,j,ix[u]]-b[:,j,ix[v]]) for u,v in cs}
        z[str(h)]["loss"]={m:float(a[:,j,i].mean()) for m,i in ix.items()}
    d=z["8"];req={"sunset":["C-E","R-E"],"normalized":["C-N","E-N","R-N"]}
    for k,keys in req.items():
        out["gates"][k]=bool(n>=5 and all(d[x]["interval"][0]>0 and 3*d[x]["positive"]>=2*n for x in keys))
        out["p"][k]=max(d[x]["sign_p"] for x in keys) if n>=5 else 1.
    out["horizons"]=z;out["site_loss"]={k:np.mean(v,axis=0).tolist() for k,v in by.items()}
    return out
def holm(out,mode):
    keys=sorted([(t,k) for t in v2.TAXA for k in ("sunset","normalized")],key=lambda x:out[x[0]][mode]["p"][x[1]])
    prev=0.
    for i,(t,k) in enumerate(keys):
        p=out[t][mode]["p"][k];prev=max(prev,min(1.,(len(keys)-i)*p));out[t][mode].setdefault("holm",{})[k]=prev
def main():
    data=v2.source();prior=json.loads(REF.read_text());res={};allrows=[];stops=[];qa={}
    for typ in v2.TAXA:
        items={}
        for site,rr in data.items():
            rs=rr[typ];yy=np.array([q[2] for q in rs]);years=np.array([q[3] for q in rs]);fs={h:features(site,rs,h) for h in H}
            items[site]=(rs,yy,years,fs)
            if site not in qa:
                q=np.array([phases(site,r[0]+8)[4:] for r in rs]);qa[site]={"day_h_range":[float(q[:,0].min()),float(q[:,0].max())],"night_h_range":[float(q[:,1].min()),float(q[:,1].max())],"sunset_civil_h_range":[float(q[:,2].min()),float(q[:,2].max())]}
        loc=[];trans=[];locmatch=[]
        for site,(rs,yy,years,fs) in items.items():
            for year in sorted(set(years.tolist())):
                tr=years<year;te=years==year;row=dict(type=typ,site=site,year=year,train=int(tr.sum()),test=int(te.sum()))
                if not admit(yy,tr,te):stops.append(dict(row,stage="LOCAL",status="SOURCE_SUPPORT_STOP"));continue
                ll=[]
                for j,h in enumerate(H):
                    f=fs[h];y=yy[:,j];ll.append([loss(y[te],model_predictions(f[m][tr],f[m][te],y[tr])) for m in MODELS])
                lr=dict(row,loss=ll);loc.append(lr);allrows.append(dict(lr,stage="LOCAL"))
                donors=[]
                for ds,(dr,dy,dyer,df) in sorted(items.items()):
                    if ds==site:continue
                    mk=dyer<year
                    if donor_ok(dy,mk):donors.append((ds,dy,df,mk))
                if len(donors)<3:stops.append(dict(row,stage="TRANSFER",status="DONOR_SUPPORT_STOP",donors=[d[0] for d in donors]));continue
                n=sum(int(d[3].sum()) for d in donors);w=np.concatenate([np.full(int(d[3].sum()),n/(len(donors)*int(d[3].sum()))) for d in donors])
                assert abs(w.sum()-n)<1e-7
                ll=[]
                for j,h in enumerate(H):
                    y=np.concatenate([d[1][d[3],j] for d in donors])
                    ll.append([loss(yy[te,j],weighted_predict(np.concatenate([d[2][h][m][d[3]] for d in donors]),fs[h][m][te],y,w)) for m in MODELS])
                rr=dict(row,loss=ll,donors=[d[0] for d in donors],donor_train_rows=n)
                trans.append(rr);locmatch.append(lr);allrows.append(dict(rr,stage="TRANSFER"))
        a=summary(loc);p=prior["types"][typ]
        assert (a["sites"],a["siteyears"])==(p["sites"],p["siteyears"])
        for h in map(str,H):
            for m in ("K","H"):assert abs(a["horizons"][h]["loss"][m]-p["horizons"][h]["loss"][m])<1e-8,(typ,h,m)
        res[typ]={"local":a,"transfer":summary(trans),"local_on_transfer_support":summary(locmatch)}
        print("TYPE_SUPPORT",typ,a["sites"],len(loc),res[typ]["transfer"]["sites"],len(trans),flush=True)
    assert sum(v["local"]["siteyears"] for v in res.values())==44
    holm(res,"local");holm(res,"transfer")
    out=dict(status="COMPLETED_EXPLORATORY",v2_baseline_replay=True,types=res,opportunity=qa,models=MODELS,rows=allrows,stops=stops,claim_limit="Known solar geometry vs civil phase in historical annotations, not underwater irradiance, physiological clock, or causal light response.")
    Path("chorus_solar_phase_v5.json").write_text(json.dumps(out,indent=2))
    compact={k:v for k,v in out.items() if k not in ("rows","stops","types")}
    compact["types"]={t:{mode:{**{k:v for k,v in o.items() if k not in ("horizons","site_loss")},"h8":o.get("horizons",{}).get("8"),"h1":o.get("horizons",{}).get("1")} for mode,o in q.items()} for t,q in res.items()}
    print("SOLAR_PHASE_RESULT "+json.dumps(compact,separators=(",",":")),flush=True)
if __name__=="__main__":main()
