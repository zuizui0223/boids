"""v3 relative diel profile overlap and cross-year type assignment, source-identical."""
import json,itertools,math
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import binomtest
import multitype_v2 as v2
from full9_temporal import local_time
REF=Path(__file__).with_name("multitype_v2_receipt.json")
def profile(y,hour,mask):
    e=np.bincount(hour[mask],minlength=24)
    p=np.bincount(hour[mask],weights=y[mask],minlength=24)
    if e.min()<7 or p.sum()<20:return None,dict(min_hour_effort=int(e.min()),positive=int(p.sum()),total=int(e.sum()))
    rate=(p+.5)/(e+1)
    return rate/rate.sum(),dict(min_hour_effort=int(e.min()),positive=int(p.sum()),total=int(e.sum()))
def crossent(p,q):return float(-np.sum(p*np.log(q)))
def overlap(p,q):return float(np.minimum(p,q).sum())
def concentration(p):return float(abs(np.sum(p*np.exp(2j*np.pi*np.arange(24)/24))))
def evaluate(a,b,c,d):
    # a,b training type A/B, c,d their heldout profiles
    assert all(np.isclose(x.sum(),1) and (x>0).all() for x in (a,b,c,d))
    ga=crossent(c,b)-crossent(c,a);gb=crossent(d,a)-crossent(d,b)
    return dict(train_overlap=overlap(a,b),test_overlap=overlap(c,d),
      A_assignment=ga,B_assignment=gb,assignment=(ga+gb)/2,
      A_train_R=concentration(a),B_train_R=concentration(b),
      A_test_R=concentration(c),B_test_R=concentration(d),
      A_test_peak_hour=int(np.argmax(c)),B_test_peak_hour=int(np.argmax(d)))
def main():
    data=v2.source();prior=json.loads(REF.read_text());src={};eligible={};admissions=[]
    for site,rr in sorted(data.items()):
        for typ in v2.TAXA:
            r=rr[typ];year=np.array([q[3] for q in r]);yall=np.array([q[2] for q in r]);y=yall[:,-1]
            target=[local_time(q[0]+8) for q in r]
            assert all(t.year==a for t,a in zip(target,year))
            mon=np.array([t.month for t in target]);hour=np.array([t.hour for t in target])
            src[typ,site]=(year,mon,hour,y)
            for t in sorted(set(year.tolist())):
                tr=year<t;te=year==t;nt=int(tr.sum());ne=int(te.sum())
                ok=nt>=1500 and ne>=720 and all(yall[tr,j].sum()>=80 and yall[te,j].sum()>=20 and min(nt-yall[tr,j].sum(),ne-yall[te,j].sum())>=20 for j in range(4))
                admissions.append(dict(type=typ,site=site,year=t,train=nt,test=ne,admit=bool(ok)))
                if ok:eligible[typ,site,t]=True
    assert len(admissions)==160 and len(eligible)==44
    for typ in v2.TAXA:
        keys=[(s,t) for k,s,t in eligible if k==typ];p=prior["types"][typ]
        assert (len(keys),len({s for s,t in keys}))==(p["siteyears"],p["sites"])
    result={};monthrows=[];stops=[];rng=np.random.default_rng(20261202)
    for a,b in itertools.combinations(v2.TAXA,2):
        pair=a+" vs "+b
        common=sorted({(s,t) for k,s,t in eligible if k==a}&{(s,t) for k,s,t in eligible if k==b})
        p=prior["pairs"][pair];assert (len(common),len({s for s,t in common}))==(p["siteyears"],p["sites"])
        by=defaultdict(lambda:defaultdict(list))
        for site,yr in common:
            ya,ma,ha,oa=src[a,site];yb,mb,hb,ob=src[b,site]
            assert np.array_equal(ya,yb) and np.array_equal(ma,mb) and np.array_equal(ha,hb)
            for m in sorted(set(ma[ya==yr].tolist())):
                profiles=[];support={}
                for typ,y,yr0,mo,hr in ((a,oa,ya,ma,ha),(b,ob,yb,mb,hb)):
                    for split,mask in (("train",(yr0<yr)&(mo==m)),("test",(yr0==yr)&(mo==m))):
                        z,q=profile(y,hr,mask);profiles.append(z);support[typ+"_"+split]=q
                row=dict(pair=pair,site=site,year=yr,month=int(m),support=support)
                if any(p is None for p in profiles):stops.append(dict(row,status="MONTH_SUPPORT_STOP"));continue
                pa,ta,pb,tb=profiles
                mscore=evaluate(pa,pb,ta,tb)
                row.update(mscore,profiles={"A_train":pa.tolist(),"A_test":ta.tolist(),"B_train":pb.tolist(),"B_test":tb.tolist()})
                monthrows.append(row);by[site][yr].append(mscore)
        fields=["train_overlap","test_overlap","A_assignment","B_assignment","assignment","A_train_R","B_train_R","A_test_R","B_test_R"]
        ss=[]
        for site,years in sorted(by.items()):
            v=np.mean([np.mean([[r[k] for k in fields] for r in rs],axis=0) for rs in years.values()],axis=0)
            ss.append((site,len(years),sum(map(len,years.values())),v))
        n=len(ss);o=dict(v2_sites=p["sites"],v2_siteyears=p["siteyears"],sites=n,siteyears=sum(x[1] for x in ss),months=sum(x[2] for x in ss),status="EVALUATED_EXPLORATORY" if n>=5 else "STOP_MATCHED_SITE_SUPPORT",sign_p=1.,primary_gate=False)
        if n:
            aa=np.array([x[3] for x in ss]);o["site_summary"]=[dict(site=s,years=y,months=m,**dict(zip(fields,v.tolist()))) for s,y,m,v in ss]
            bb=aa[rng.integers(n,size=(10000,n))].mean(axis=1)
            o["metrics"]={k:dict(mean=float(aa[:,i].mean()),interval=np.quantile(bb[:,i],[.025,.975]).tolist(),positive=int((aa[:,i]>0).sum()),n=n) for i,k in enumerate(fields)}
            g=aa[:,fields.index("assignment")];pos=int((g>0).sum());neg=int((g<0).sum())
            if n>=5:
                o["sign_p"]=float(binomtest(pos,pos+neg,.5).pvalue) if pos+neg else 1.
                o["primary_gate"]=bool(3*pos>=2*n and o["metrics"]["assignment"]["interval"][0]>0)
        result[pair]=o
    ranked=sorted(result,key=lambda k:result[k]["sign_p"]);adjusted=0.
    for i,k in enumerate(ranked):
        adjusted=max(adjusted,min(1.,(len(ranked)-i)*result[k]["sign_p"]));result[k]["holm_sign_p"]=adjusted
    o=dict(status="COMPLETED_EXPLORATORY",source_anchors=133832,v2_admissions_replayed=True,pairs=result,month_rows=monthrows,month_stops=stops,admissions=admissions,claim_limit="Observed annotation profiles, not detectability-corrected activity or causal competition; exploratory same original study.")
    Path("chorus_temporal_niche_v3.json").write_text(json.dumps(o,indent=2))
    print("NICHE_RESULT "+json.dumps({k:v for k,v in o.items() if k not in ("month_rows","month_stops","admissions")},separators=(",",":")),flush=True)
if __name__=="__main__":main()
