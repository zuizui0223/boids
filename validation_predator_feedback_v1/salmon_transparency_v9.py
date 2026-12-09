"""Basin-scale observational Secchi by conspecific catch-size association."""
import json,math,datetime
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from salmon_audit_v8 import raw_sources,corrected,num,s,canonical,COUNTS
SPEC=("Chum","Coho","Pink","Sockeye")
FIELDS=["Year","Month","Day","Gear","Area","Hemisphere","Lat_deg","Lat_min","Long_deg","Long_min"]
JUV={"Chum":"Juv_Chum","Coho":"Juv_coho","Pink":"Juv_pink","Sockeye":"Juv_Sockeye"}
def admit():
    catch,fish,metadata=raw_sources();rep=corrected(catch)
    cc={s(r["ID_code"]):r for r in catch};assert len(cc)==4765
    rawcnt=Counter(s(r["ID_code"]) for r in fish);assert not set(rawcnt)-set(cc)
    base=Counter();stops=Counter();rows=[];raw_codes=Counter()
    for x in fish:
        k=s(x["ID_code"]);y=cc[k]
        if s(x["Gear"])!="Purse_seine" or s(y["Gear"])!="Purse_seine" or s(y["Haul_Effectivness"])!="1_Excellent":continue
        base["PURSE_EXCELLENT"]+=1
        z=num(y["Secchi_meters"])
        if z is None or z<=0:continue
        base["SECCHI_POSITIVE"]+=1;code=s(x["Injury"]);raw_codes[code]+=1
        if s(x["Species"]) not in SPEC:stops["OTHER_SPECIES"]+=1;continue
        if any(canonical(x[f])!=canonical(y[f]) for f in FIELDS):stops["JOIN_CONTEXT_MISMATCH"]+=1;continue
        if code not in ("","0","1","Unknown_predator_wound"):stops["OTHER_INJURY_CODE"]+=1;continue
        vals=[num(y[f]) for f in COUNTS]
        if any(v is None or v<0 or v!=int(v) for v in vals):stops["CATCH_COUNTS_INVALID"]+=1;continue
        if rawcnt[k]>sum(vals):stops["SUBSAMPLE_GT_CATCH"]+=1;continue
        sp=s(x["Species"]);adult=num(y[sp+"_total"]);g=adult+num(y[JUV[sp]])
        if g<1:stops["NO_CONSPECIFIC_CATCH"]+=1;continue
        L=num(x["Length_TSFT_mm"]);age=num(x["Ocean_age"])
        if L is None or L<=0 or age is None or age<0 or age!=int(age):stops["INVALID_BODY_AGE"]+=1;continue
        try:
            year,month,day=[int(num(y[f])) for f in ("Year","Month","Day")]
            datetime.date(year,month,day)
            la,lm,lo,om=[num(y[f]) for f in ("Lat_deg","Lat_min","Long_deg","Long_min")]
            if not (0<=lm<60 and 0<=om<60 and 0<=la<=90 and 0<=lo<=180 and s(y["Hemisphere"]) in ("W","E")):raise ValueError("coordinate")
            lat=la+lm/60;lon=((lo+om/60)*(-1 if s(y["Hemisphere"])=="W" else 1))%360
            tm=num(y["Set_time"])
            if tm is None or tm!=int(tm) or not 0<=tm<=2359 or int(tm)%100>=60:raise ValueError("clock")
            hour=int(tm)//100+(int(tm)%100)/60
        except (TypeError,ValueError,OverflowError):stops["INVALID_DATE_POSITION_TIME"]+=1;continue
        rows.append(dict(id=k,sp=sp,year=year,month=month,lat=lat,lon=lon,hour=hour,length=L,age=age,group=g,adult=adult,secchi=z,sst=num(y["Sea_surface_temp_C"]),y=int(code in ("1","Unknown_predator_wound")),injury_code=code))
    assert base=={"PURSE_EXCELLENT":46659,"SECCHI_POSITIVE":36360},base
    assert len(rows)+sum(stops.values())==36360
    return rows,dict(base=dict(base),stops=dict(stops),raw_secchi_injury_codes=dict(raw_codes),corrected=rep)
def block(r,kind):
    if kind=="time":return ((r["year"]-1956)//5,)
    a,b=(0,0) if kind=="space" else (2.5,5)
    return (math.floor((r["lat"]+a)/5),math.floor(((r["lon"]+b)%360)/10))
def make(rows,groupfield="group",sst=False):
    X=[];Y=[];names=["sp_Coho","sp_Pink","sp_Sockeye","year","month_sin","month_cos","hour_sin","hour_cos","lat","lon_sin","lon_cos","log_length","age"]+[f"G_{x}" for x in SPEC]+[f"S_{x}" for x in SPEC]+(["SST_source_units"] if sst else [])+["GxS"]
    for r in rows:
        sp=r["sp"];g=math.log2(r[groupfield])-6;z=math.log2(r["secchi"])-3
        q=[int(sp==k) for k in SPEC[1:]]+[r["year"],math.sin(2*math.pi*(r["month"]-1)/12),math.cos(2*math.pi*(r["month"]-1)/12),math.sin(2*math.pi*r["hour"]/24),math.cos(2*math.pi*r["hour"]/24),r["lat"],math.sin(math.radians(r["lon"])),math.cos(math.radians(r["lon"])),math.log(r["length"]),r["age"]]+[g*int(sp==k) for k in SPEC]+[z*int(sp==k) for k in SPEC]+([r["sst"]] if sst else [])+[g*z]
        X.append(q);Y.append(r["y"])
    X=np.asarray(X,dtype=float);Y=np.asarray(Y,dtype=int)
    assert X.shape==(len(rows),len(names)) and np.isfinite(X).all()
    return X,Y,names
def groups(rows,kind):
    out=defaultdict(list)
    for i,r in enumerate(rows):out[block(r,kind)].append(i)
    return {k:np.asarray(v,dtype=int) for k,v in sorted(out.items())}
def base_weight(rows,G):
    w=np.zeros(len(rows))
    for k,v in G.items():
        ct=Counter(rows[i]["id"] for i in v)
        for i in v:w[i]=1/(len(G)*len(ct)*ct[rows[i]["id"]])
    assert abs(w.sum()-1)<1e-10
    return w
def fit(X,Y,ii,w,k=None,scw=None):
    if k is None:k=X.shape[1]
    a=X[ii,:k]
    scaler=StandardScaler().fit(a,sample_weight=scw)
    wt=w[ii].copy();wt*=len(ii)/wt.sum()
    m=LogisticRegression(C=.25,solver="lbfgs",max_iter=1500,tol=1e-9).fit(scaler.transform(a),Y[ii],sample_weight=wt)
    assert m.n_iter_[0]<1500
    return m,scaler
def loss(X,Y,ii,w,m,scaler,k):
    p=np.clip(m.predict_proba(scaler.transform(X[ii,:k]))[:,1],1e-10,1-1e-10)
    y=Y[ii];ww=w[ii]/w[ii].sum()
    return float(ww@(-y*np.log(p)-(1-y)*np.log1p(-p)))
def summarize(v):
    a=np.asarray(v);n=len(a)
    if not n:return None
    rng=np.random.default_rng(20261206);b=a[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(a.mean()),interval=np.quantile(b,[.025,.975]).tolist(),positive=int((a>0).sum()),negative=int((a<0).sum()))
def stats(rows,ii,Y):
    return dict(fish=len(ii),hauls=len({rows[i]["id"] for i in ii}),wounded=int(Y[ii].sum()),wound_hauls=len({rows[i]["id"] for i in ii if Y[i]}),unwounded=int(len(ii)-Y[ii].sum()))
def cv(rows,X,Y,kind):
    G=groups(rows,kind);w=base_weight(rows,G);res=[];stops=[];allids=np.arange(len(rows))
    for key,te in G.items():
        tr=np.setdiff1d(allids,te,assume_unique=True)
        a,b=stats(rows,tr,Y),stats(rows,te,Y)
        row=dict(block=list(key),train=a,test=b)
        if a["hauls"]<40 or min(a["wounded"],a["unwounded"])<20 or b["hauls"]<10 or b["wounded"]<3 or b["wound_hauls"]<3 or b["unwounded"]<10:
            stops.append(row);continue
        # Same training support, weights and scaler rule for both models.
        z=[]
        for k in (X.shape[1]-1,X.shape[1]):
            m,sc=fit(X,Y,tr,w,k)
            z.append(loss(X,Y,te,w,m,sc,k))
        res.append(dict(row,base=z[0],interaction=z[1],gain=z[0]-z[1],beta=float(m.coef_[0,-1]/sc.scale_[-1])))
    q=summarize([v["gain"] for v in res]);minimum=4 if kind=="time" else 6
    return dict(kind=kind,total_blocks=len(G),summary=q,gate=bool(q and q["n"]>=minimum and 3*q["positive"]>=2*q["n"] and q["interval"][0]>0),heldout=res,stops=stops)
def coefs(m,sc,names):
    b=dict(zip(names,(m.coef_[0]/sc.scale_).tolist()));beta=b["GxS"]
    return dict(beta=beta,interaction_OR=math.exp(beta),species={sp:{str(z):{"slope":b["G_"+sp]+beta*(math.log2(z)-3),"OR":math.exp(b["G_"+sp]+beta*(math.log2(z)-3))} for z in (5,15)} for sp in SPEC})
def full(rows,X,Y,names,nboot=0):
    G=groups(rows,"space");w=base_weight(rows,G);ii=np.arange(len(rows))
    m,sc=fit(X,Y,ii,w);out=coefs(m,sc,names)
    if nboot:
        rng=np.random.default_rng(20261206);keys=list(G);nb=len(keys);r=[]
        for q in range(nboot):
            cnt=np.bincount(rng.integers(nb,size=nb),minlength=nb)
            mult=np.zeros(len(rows))
            for j,key in enumerate(keys):mult[G[key]]=cnt[j]
            ix=np.flatnonzero(mult)
            if len(np.unique(Y[ix]))<2:continue
            try:
                m,sc=fit(X,Y,ix,w*mult,scw=mult[ix])
                r.append(coefs(m,sc,names))
            except (ValueError,AssertionError):continue
        out["bootstrap_valid"]=len(r);out["bootstrap_supported"]=len(r)>=270
        if r:
            out["beta_interval"]=np.quantile([q["beta"] for q in r],[.025,.975]).tolist()
            out["interaction_OR_interval"]=np.quantile([q["interaction_OR"] for q in r],[.025,.975]).tolist()
            for sp in SPEC:
                for z in ("5","15"):
                    out["species"][sp][z]["OR_interval"]=np.quantile([q["species"][sp][z]["OR"] for q in r],[.025,.975]).tolist()
    return out
def panel(rows,field="group",sst=False,nboot=0,all_grids=True):
    X,Y,names=make(rows,field,sst)
    if len(np.unique(Y))<2:return dict(status="OUTCOME_SUPPORT_STOP",fish=len(rows))
    q=dict(status="EVALUATED",fish=len(rows),hauls=len({r["id"] for r in rows}),wounded=int(Y.sum()),species={sp:stats(rows,np.flatnonzero([r["sp"]==sp for r in rows]),Y) for sp in SPEC},secchi_range=[min(r["secchi"] for r in rows),max(r["secchi"] for r in rows)],year_range=[min(r["year"] for r in rows),max(r["year"] for r in rows)],full=full(rows,X,Y,names,nboot),space=cv(rows,X,Y,"space"))
    if all_grids:q.update(shifted=cv(rows,X,Y,"shifted"),time=cv(rows,X,Y,"time"))
    return q
def main():
    rows,a=admit();assert rows
    raw_counts=Counter(r["injury_code"] for r in rows);explicit=[r for r in rows if r["injury_code"]!=""]
    p=panel(rows,nboot=300)
    print("SALMON_MAIN "+json.dumps(p,separators=(",",":")),flush=True)
    adult=[r for r in rows if r["adult"]>=1]
    ss=[r for r in rows if r["sst"] is not None]
    out=dict(status="COMPLETED_EXPLORATORY",admission=a,admitted_codes=dict(raw_counts),explicit_only=dict(status="NO_NEGATIVE_CLASS_STOP" if not any(r["y"]==0 for r in explicit) else "CHECK_NEEDED",fish=len(explicit),wounded=sum(r["y"] for r in explicit)),primary=p,adult=panel(adult,"adult",all_grids=False),adult_matched=panel(adult,all_grids=False),sst=panel(ss,sst=True,all_grids=False),sst_matched=panel(ss,all_grids=False),primary_gate=p["space"]["gate"] and p["shifted"]["gate"],claim_limit="Recorded predator wounds on caught survivors; author blank-as-zero; measured transparency at catch not necessarily when injured; conspecific catch proxy not school size; no identified predator or causal mechanism.")
    Path("salmon_transparency_v9.json").write_text(json.dumps(out,indent=2))
    print("SALMON_TRANSPARENCY_RESULT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
