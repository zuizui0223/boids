"""Original AFCC conditional calendar-window structure; no hourly activity claim."""
import csv,io,json,math,hashlib
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from scipy.stats import spearmanr
from external_source_v6 import get
ROOT="https://imos-data.s3.amazonaws.com/Curtin_University/Fish_Chorus_Catalogue/Australian_Fish_Chorus_Catalogue_2005-2023_20240703/"
PINS={"AFCC_seasonal_presence.csv":(15706,"eeb44bf22ea14ac912487fb54eeaf4baa78e1ea55722f6191a53df6dca0ee0f8"),"AFCC_measurement_spreadsheet.csv":(42180,"05e174a4fd147e4b0a0f2bf870cbe41abf1f25371845dfcc901aaf0e3ace5009")}
def load(name):
    raw=get(ROOT+name,5*1024**2);n,sha=PINS[name]
    assert len(raw)==n and hashlib.sha256(raw).hexdigest()==sha
    rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig",errors="replace"))))
    assert len(rows)==302
    return rows[0],rows[1:]
def stats(x,variable):
    z=x[variable].astype(np.int64);r=z.sum(1)
    t=float((np.sum(z*np.roll(z,1,axis=1),axis=1)/r).mean())
    o=z@z.T;score=(r[:,None]-o)*(r[None,:]-o)
    return t,float(score[np.triu_indices(len(r),1)].mean()/144)
def chain(x,variable,seed):
    rng=np.random.default_rng(seed);a=x.copy();n=len(a)
    rr=a.sum(1);cc=a.sum(0);vals=[];moves=0;attempts=0
    for step in range(31000):
        i,j=rng.choice(n,2,replace=False);attempts+=1
        ix=np.flatnonzero(a[i]!=a[j]);k=int(a[i,ix].sum())
        if k>0 and k<len(ix):
            p=rng.permutation(ix);old=a[i,ix].copy()
            a[i,ix]=0;a[j,ix]=1;a[i,p[:k]]=1;a[j,p[:k]]=0
            moves+=int(not np.array_equal(old,a[i,ix]))
        if step>=1000 and (step-1000)%30==0:
            assert np.array_equal(a.sum(1),rr) and np.array_equal(a.sum(0),cc)
            vals.append(stats(a,variable))
    assert len(vals)==1000
    return np.asarray(vals),moves/attempts
def boot(a):
    a=np.asarray(a,dtype=float);n=len(a)
    if not n:return None
    rng=np.random.default_rng(20261202);bb=a[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(a.mean()),interval=np.quantile(bb,[.025,.975]).tolist(),positive=int((a>0).sum()),negative=int((a<0).sum()),loo_min=float((a.sum()-a.max())/(n-1)) if n>1 else None)
def main():
    h,rows=load("AFCC_seasonal_presence.csv");hm,ms=load("AFCC_measurement_spreadsheet.csv")
    assert h==["Location","Label","Chorus ID","J","F","M","A","M","J","J","A","S","O","N","D"]
    assert hm[:3]==["Location","Label","ID"] and all(len(x)==len(h) for x in rows) and all(len(x)==len(hm) for x in ms)
    key=lambda r:(r[1],r[2])
    sr={key(r):r for r in rows};mr={key(r):r for r in ms}
    assert len(sr)==len(mr)==301
    matched={k for k in set(sr)&set(mr) if sr[k][0]==mr[k][0]}
    assert len(set(sr)-set(mr))==len(set(mr)-set(sr))==9 and len(matched)==270
    print("AFCC_V7B_ROSTER "+json.dumps({"seasonal_rows":len(sr),"strict_secondary_matches":len(matched),"unmatched_each":9,"location_mismatches":22}),flush=True)
    groups=defaultdict(list)
    for r in rows:groups[r[1]].append(r)
    assert all(len({x[0] for x in z})==1 for z in groups.values())
    code=Counter(v.strip() for r in rows for v in r[3:])
    print("AFCC_MONTH_CODES "+json.dumps(dict(code)),flush=True)
    valid=lambda r:all(v.strip() in ("0","1") for v in r[3:])
    good={k:r for k,r in sr.items() if valid(r)}
    rec=[];stop=[];sec=[];secstop=[];analysis_codes=Counter(x[hm.index("ANLS")].strip() for x in ms)
    for site,z in sorted(groups.items()):
        zz=[r for r in z if valid(r)]
        row=dict(label=site,location=z[0][0],total=len(z),complete=len(zz))
        a=np.array([[int(v.strip()) for v in r[3:]] for r in zz],dtype=np.int8)
        if len(zz)<3:stop.append(dict(row,reason="LT3_COMPLETE_ROWS"))
        else:
            r=a.sum(1);c=a.sum(0);vr=(r>0)&(r<12);vc=(c>0)&(c<len(a))
            row.update(variable_rows=int(vr.sum()),variable_columns=int(vc.sum()))
            if vr.sum()<2 or vc.sum()<4:stop.append(dict(row,reason="INSUFFICIENT_VARIABLE_MARGIN"))
            else:
                possible=any((a[i]>a[j]).any() and (a[i]<a[j]).any() for i in range(len(a)) for j in range(i))
                if not possible:stop.append(dict(row,reason="NO_NONTRIVIAL_SWITCH"))
                else:
                    t=stats(a,vr);seed=int.from_bytes(hashlib.sha256(("AFCCv7:"+site).encode()).digest()[:8],"little")
                    rs=[chain(a,vr,seed+i) for i in range(4)];val=np.concatenate([r[0] for r in rs]);mov=[r[1] for r in rs];sd=val.std(0);cm=np.array([r[0].mean(0) for r in rs]);cr=float(np.ptp(cm[:,0]))
                    d=dict(row,observed=float(t[0]),null_mean=float(val[:,0].mean()),null_sd=float(sd[0]),delta=float(t[0]-val[:,0].mean()),move_rates=mov,chain_mean_range=cr,secondary_cscore_observed=t[1],secondary_cscore_null=float(val[:,1].mean()),upper_tail_fraction=float((val[:,0]>=t[0]-1e-12).mean()))
                    if sd[0]<=1e-12 or cr>.5*sd[0] or min(mov)<.01:stop.append(dict(d,reason="NULL_DIAGNOSTIC_STOP"))
                    else:rec.append(d)
                    print("AFCC_LABEL_EVALUATED",site,"n",len(zz),"delta",d["delta"],flush=True)
        ds=[]
        for r in zz:
            if key(r) not in matched:continue
            rr=mr[key(r)];k=sum(int(v.strip()) for v in r[3:])
            if rr[hm.index("ANLS")].strip()!="1" or not k:continue
            try:d=float(rr[hm.index("DurE90 (mins)")])
            except ValueError:continue
            if math.isfinite(d) and d>0:ds.append((k,d))
        if len(ds)<4 or len({q[0] for q in ds})<2 or len({q[1] for q in ds})<2:secstop.append(dict(label=site,n=len(ds)))
        else:sec.append(dict(label=site,n=len(ds),rho=float(spearmanr(*zip(*ds)).statistic)))
    summary=boot([x["delta"] for x in rec]);secondary=boot([x["rho"] for x in sec])
    gate=bool(summary and summary["n"]>=10 and 3*summary["positive"]>=2*summary["n"] and summary["interval"][0]>0 and summary["loo_min"]>0)
    out=dict(status="COMPLETED_CONDITIONAL_CATALOGUE_ANALYSIS",source_rows=301,source_labels=len(groups),monthly_codes=dict(code),complete_binary_rows=len(good),analysis_codes=dict(analysis_codes),source_join_exact=False,primary_seasonal_file_only=True,secondary_exact_matches=len(matched),primary_gate=gate,primary=summary,secondary=secondary,secondary_n_entries=sum(x["n"] for x in sec),admitted=rec,stops=stop,secondary_sites=sec,secondary_stops=secstop,claim_limit="Calendar-month catalogue patterns conditional on fixed margins and recorded effort; not daily records, species identities, direct competition, endogenous clocks, or unbiased event duration.")
    Path("afcc_seasonal_v7b.json").write_text(json.dumps(out,indent=2))
    compact={k:v for k,v in out.items() if k not in ("admitted","stops","secondary_sites","secondary_stops")};compact["stop_counts"]=dict(Counter(r["reason"] for r in stop));compact["secondary_stopped"]=len(secstop);compact["label_deltas"]=[{k:r[k] for k in ("label","complete","variable_rows","variable_columns","observed","null_mean","delta","null_sd","move_rates","chain_mean_range")} for r in rec]
    print("AFCC_SEASONAL_V7B_RESULT "+json.dumps(compact,separators=(",",":")),flush=True)
if __name__=="__main__":main()
