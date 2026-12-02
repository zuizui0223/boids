"""AFCC seasonal breadth versus geometric day-length amplitude; source-only pins."""
import json,hashlib,re,math
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime,timedelta
import numpy as np
from scipy.stats import spearmanr,pearsonr
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
import fitz
from afcc_seasonal_v7 import load,ROOT,boot
from external_source_v6 import get
REF=Path(__file__).with_name("afcc_seasonal_v7b_receipt.json")
def deployment():
    raw=get(ROOT+"AFCC_deployment_information.pdf",2*1024**2)
    assert len(raw)==526865 and hashlib.sha256(raw).hexdigest()=="707a093955e92ffb9dfbffdaed42f564a9db1b582912a9122ea19ccdad16c96c"
    doc=fitz.open(stream=raw,filetype="pdf");assert len(doc)==5
    pat=re.compile(r'^(.*?)\s+([A-Z][A-Z0-9]*)\s+(-\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}/\d{1,2}/\d{4})\s*$')
    dp=re.compile(r'(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}/\d{1,2}/\d{4})\s*$')
    d={};label=None;n=0
    for line in '\n'.join(p.get_text('text',sort=True) for p in doc).splitlines():
        m=pat.match(line)
        if m:
            name,label,lat,lon,a,b=m.groups();assert label not in d
            d[label]=dict(lat=float(lat),lon=float(lon),dates=[(a,b)]);n+=1
        elif (m:=dp.search(line)):
            assert label and not re.search(r'-\d+\.\d+',line)
            d[label]['dates'].append(m.groups());n+=1
        else:assert not re.search(r'\d{1,2}/\d{1,2}/\d{4}',line)
    assert len(d)==83 and n==169
    invalid=[];dups=[]
    for k,v in d.items():
        days=set();seen=set();bad=False
        for a,b in v['dates']:
            if (a,b) in seen:dups.append((k,a,b))
            seen.add((a,b));u=datetime.strptime(a,'%d/%m/%Y').date();w=datetime.strptime(b,'%d/%m/%Y').date()
            if w<u:invalid.append((k,a,b));bad=True;continue
            for i in range((w-u).days+1):days.add(u+timedelta(days=i))
        v['bad']=bad;v['nominal_days']=len(days);v['monthly_days']=[sum(x.month==m for x in days) for m in range(1,13)]
    assert invalid==[("NW1","11/08/2019","31/01/2019")] and dups==[("DH2","3/04/2013","5/06/2013")]
    return d,invalid,dups
def amplitude(lat):
    p=math.radians(lat);d=math.radians(23.43928)
    f=lambda q:24/math.pi*math.acos(-math.tan(p)*math.tan(q))
    return abs(f(d)-f(-d))
def block(x,shift):return (math.floor((x["lat"]+shift)/5),math.floor((x["lon"]+shift)/5))
def wls(X,y,w):
    if len(y)<X.shape[1]:return None
    a=X*np.sqrt(w[:,None]);b=y*np.sqrt(w)
    if np.linalg.matrix_rank(a)<X.shape[1]:return None
    return np.linalg.lstsq(a,b,rcond=None)[0]
def panel(rows,shift):
    if len(rows)<4:return dict(status="SOURCE_SUPPORT_STOP",labels=len(rows))
    y=np.array([x["breadth"] for x in rows]);amp=np.array([x["amp"] for x in rows])
    base=np.array([[math.log(x["nominal_days"]),x["cv"]] for x in rows]);X=np.column_stack([np.ones(len(y)),base,amp]);U=np.column_stack([np.ones(len(y)),amp])
    by=defaultdict(list)
    for i,x in enumerate(rows):by[block(x,shift)].append(i)
    keys=sorted(by);bs=[np.array(by[k]) for k in keys];nb=len(bs)
    w=np.array([1/len(by[block(x,shift)]) for x in rows]);co=wls(X,y,w);un=wls(U,y,w)
    if co is None or un is None:return dict(status="RANK_STOP",labels=len(rows),blocks=nb)
    rng=np.random.default_rng(20261202);vals=[]
    for _ in range(10000):
        m=rng.integers(nb,size=nb);ii=np.concatenate([bs[k] for k in m]);z=wls(X[ii],y[ii],w[ii])
        if z is not None:vals.append(z[-1])
    ci=np.quantile(vals,[.025,.975]).tolist() if vals else [None,None]
    gains=[];pred=[]
    for k,ii in zip(keys,bs):
        tr=np.ones(len(y),dtype=bool);tr[ii]=False;te=~tr
        if tr.sum()<4:continue
        ww=w[tr];ww=ww*tr.sum()/ww.sum();ls=[]
        for z in (base,np.column_stack([base,amp])):
            sc=StandardScaler().fit(z[tr]);a=sc.transform(z[tr]);b=sc.transform(z[te])
            mod=Ridge(alpha=1).fit(a,y[tr],sample_weight=ww)
            ls.append(float(np.mean((y[te]-mod.predict(b))**2)))
        gains.append(ls[0]-ls[1]);pred.append(dict(block=list(k),labels=len(ii),MSE0=ls[0],MSE1=ls[1],gain=ls[0]-ls[1]))
    q=boot(gains)
    sup=len(rows)>=20 and nb>=6 and np.ptp(amp)>=3 and len(vals)>=9500
    return dict(status="EVALUATED",labels=len(rows),blocks=nb,amp_range=[float(amp.min()),float(amp.max())],slope=float(co[-1]),interval=ci,unadjusted=float(un[-1]),pearson=float(pearsonr(amp,y).statistic),spearman=float(spearmanr(amp,y).statistic),valid_bootstrap=len(vals),support=bool(sup),negative_slope_gate=bool(sup and ci[1]<0),forecast=q,forecast_gate=bool(q and len(gains)>=6 and 3*q["positive"]>=2*len(gains) and q["interval"][0]>0),heldout_blocks=pred)
def main():
    d,invalid,dups=deployment();h,raw=load("AFCC_seasonal_presence.csv")
    assert len(raw)==301 and len({r[1] for r in raw})==80 and len({(r[1],r[2]) for r in raw})==301
    assert h[:3]==["Location","Label","Chorus ID"]
    code=Counter(v.strip() for r in raw for v in r[3:]);assert code=={"0":1023,"1":1537,"2":100,"3":952}
    by=defaultdict(list)
    for r in raw:by[r[1]].append(r)
    a=[];stops=[];allrows=[]
    for k,v in sorted(by.items()):
        zz=[r for r in v if all(q.strip() in ("0","1") for q in r[3:])]
        row=dict(label=k,complete=len(zz),total=len(v))
        if k not in d:stops.append(dict(row,reason="NO_EXACT_DEPLOYMENT_LABEL"));continue
        dep=d[k]
        if dep["bad"]:stops.append(dict(row,reason="REVERSED_DEPLOYMENT_DATE"));continue
        m=np.asarray(dep["monthly_days"]);row.update(lat=dep["lat"],lon=dep["lon"],nominal_days=dep["nominal_days"],monthly_days=m.tolist(),amp=amplitude(dep["lat"]),cv=float(m.std()/m.mean()),min_days=int(m.min()))
        if not zz or m.min()<7:stops.append(dict(row,reason="NO_COMPLETE_ROW" if not zz else "LT7_NOMINAL_DAYS"));continue
        months=[sum(q.strip()=="1" for q in r[3:]) for r in zz];row["breadth"]=float(np.mean(months));row["min21_two_rows"]=bool(m.min()>=21 and len(zz)>=2)
        a.append(row)
    z=[x for x in a if x["min21_two_rows"]]
    mainp=panel(a,0);shifted=panel(a,2.5);sens=panel(z,0)
    prior=json.loads(REF.read_text());prior_map={x["label"]:x["delta"] for x in prior["label_deltas"]};se=[dict(x,breadth=prior_map[x["label"]]) for x in a if x["label"] in prior_map]
    sec=panel(se,0)
    gate=bool(mainp.get("negative_slope_gate",False) and shifted.get("negative_slope_gate",False) and sens.get("support",False) and sens.get("slope",0)<0)
    out=dict(status="COMPLETED_EXPLORATORY",source_labels=len(by),deployment_labels=len(d),deployment_intervals=169,exact_label_matches=len(set(by)&set(d)),seasonal_only_labels=sorted(set(by)-set(d)),deployment_only_labels=sorted(set(d)-set(by)),invalid_dates=invalid,duplicate_dates=dups,source_complete_rows=sum(all(x.strip() in ("0","1") for x in r[3:]) for r in raw),admitted_rows=sum(x["complete"] for x in a),main=mainp,shifted_grid=shifted,sensitivity=sens,secondary_clustering_excess=sec,primary_gate=gate,rows=a,stops=stops,claim_limit="Nominal deployment-day exposure only, catalogue acoustic entries not species, deterministic photoperiod-latitude proxy; no causal temperature or light mechanism.")
    Path("afcc_photoperiod_v11.json").write_text(json.dumps(out,indent=2))
    print("AFCC_PHOTOPERIOD_RESULT "+json.dumps({**{k:v for k,v in out.items() if k!="stops"},"stop_counts":dict(Counter(x["reason"] for x in stops))},separators=(",",":")),flush=True)
if __name__=="__main__":main()
