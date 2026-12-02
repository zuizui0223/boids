"""Original acoustic v4 phase/shape discrimination and unseen-site year transfer."""
import json,itertools
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from scipy.stats import binomtest
import temporal_niche_v3 as v3
import multitype_v2 as v2
from full9_temporal import local_time
REF=Path(__file__).with_name("temporal_niche_v3_receipt.json")
REF2=Path(__file__).with_name("multitype_v2_receipt.json")
FIELDS=("C","P","S","phase_gain","shape_gain","full_gain","test_overlap","C_overlap","P_overlap","S_overlap","shift_abs","assignment")
def models(a,b,c,d):
    assert all(x.shape==(24,) and (x>0).all() and np.isclose(x.sum(),1) for x in (a,b,c,d))
    ce=v3.crossent
    shared=(a+b)/2
    fit=[]
    for k in range(24):
        m=(a+np.roll(b,k))/2
        cost=(ce(a,m)+ce(b,np.roll(m,-k)))/2
        fit.append((cost,k,m))
    lo=min(x[0] for x in fit)
    _,k,m=next(x for x in fit if x[0]<=lo+1e-12)
    pred_b=np.roll(m,-k)
    C=(ce(c,shared)+ce(d,shared))/2
    P=(ce(c,m)+ce(d,pred_b))/2
    S=(ce(c,a)+ce(d,b))/2
    row=dict(C=C,P=P,S=S,phase_gain=C-P,shape_gain=P-S,full_gain=C-S,test_overlap=v3.overlap(c,d),C_overlap=1.,P_overlap=v3.overlap(m,pred_b),S_overlap=v3.overlap(a,b),shift_abs=float(min(k,24-k)),signed_B_shift_to_A=int(k if k<=12 else k-24),assignment=v3.evaluate(a,b,c,d)["assignment"])
    assert abs(row["full_gain"]-row["phase_gain"]-row["shape_gain"])<1e-12
    return row
def summarize(rows):
    by=defaultdict(lambda:defaultdict(list))
    for r in rows:by[r["site"]][r["year"]].append(r)
    ss=[]
    for site,years in sorted(by.items()):
        a=np.mean([np.mean([[r[k] for k in FIELDS] for r in x],axis=0) for x in years.values()],axis=0)
        ss.append(dict(site=site,years=len(years),months=sum(map(len,years.values())),**dict(zip(FIELDS,a.tolist()))))
    n=len(ss)
    o=dict(sites=n,siteyears=sum(x["years"] for x in ss),months=len(rows),status="EVALUATED_EXPLORATORY" if n>=5 else "STOP_MATCHED_SITE_SUPPORT",site_summary=ss,sign_p=1.,gates={k:False for k in ("full_gain","phase_gain","shape_gain")})
    if not n:return o
    a=np.array([[s[k] for k in FIELDS] for s in ss]);rng=np.random.default_rng(20261202)
    boot=a[rng.integers(n,size=(10000,n))].mean(1)
    o["metrics"]={k:dict(mean=float(a[:,i].mean()),interval=np.quantile(boot[:,i],[.025,.975]).tolist(),positive=int((a[:,i]>0).sum()),n=n) for i,k in enumerate(FIELDS)}
    for k in o["gates"]:
        m=o["metrics"][k];o["gates"][k]=bool(n>=5 and 3*m["positive"]>=2*n and m["interval"][0]>0)
    g=a[:,FIELDS.index("full_gain")];pos=int((g>0).sum());neg=int((g<0).sum())
    if n>=5 and pos+neg:o["sign_p"]=float(binomtest(pos,pos+neg,.5).pvalue)
    return o
def holm(result,mode):
    ranked=sorted(result,key=lambda k:result[k][mode]["sign_p"]);v=0.
    for i,k in enumerate(ranked):
        p=result[k][mode]["sign_p"];v=max(v,min(1.,(len(ranked)-i)*p));result[k][mode]["holm_sign_p"]=v
def main():
    data=v2.source();prior=json.loads(REF.read_text());prior2=json.loads(REF2.read_text())
    src={};eligible=set();n_adm=0
    for site,rr in sorted(data.items()):
        for typ in v2.TAXA:
            r=rr[typ];year=np.array([q[3] for q in r]);yall=np.array([q[2] for q in r]);y=yall[:,-1]
            target=[local_time(q[0]+8) for q in r]
            assert all(t.year==a for t,a in zip(target,year))
            mon=np.array([t.month for t in target]);hour=np.array([t.hour for t in target]);src[typ,site]=(year,mon,hour,y)
            for t in sorted(set(year.tolist())):
                tr=year<t;te=year==t;nt=int(tr.sum());ne=int(te.sum());n_adm+=1
                if nt>=1500 and ne>=720 and all(yall[tr,j].sum()>=80 and yall[te,j].sum()>=20 and min(nt-yall[tr,j].sum(),ne-yall[te,j].sum())>=20 for j in range(4)):eligible.add((typ,site,t))
    assert n_adm==160 and len(eligible)==44
    for typ in v2.TAXA:
        keys=[(s,t) for k,s,t in eligible if k==typ];p=prior2["types"][typ]
        assert (len(keys),len({s for s,t in keys}))==(p["siteyears"],p["sites"])
    def profile(typ,site,year,month,train):
        yr,m,h,y=src[typ,site];mask=((yr<year) if train else (yr==year))&(m==month)
        return v3.profile(y,h,mask)
    result={};local_rows=[];transfer_rows=[];stops=[]
    for a,b in itertools.combinations(v2.TAXA,2):
        pair=a+" vs "+b;common=sorted({(s,t) for k,s,t in eligible if k==a}&{(s,t) for k,s,t in eligible if k==b})
        p=prior2["pairs"][pair];assert (len(common),len({s for s,t in common}))==(p["siteyears"],p["sites"])
        local=[];transfer=[];matched_local=[]
        for site,yr in common:
            y,m,h,_=src[a,site]
            for mo in sorted(set(m[y==yr].tolist())):
                row=dict(pair=pair,site=site,year=int(yr),month=int(mo));pp=[profile(t,site,yr,mo,tr)[0] for t,tr in ((a,True),(b,True),(a,False),(b,False))]
                if any(x is None for x in pp):
                    stops.append(dict(row,stage="LOCAL",status="MONTH_SUPPORT_STOP"));continue
                pa,pb,ta,tb=pp
                lo=dict(row,**models(pa,pb,ta,tb));local.append(lo);local_rows.append(lo)
                # Strict prior-year and unseen target-site donors, no site-specific offset from target.
                donor=[]
                for ds in sorted(data):
                    if ds==site:continue
                    da,_=profile(a,ds,yr,mo,True);db,_=profile(b,ds,yr,mo,True)
                    if da is not None and db is not None:donor.append((ds,da,db))
                if len(donor)<3:
                    stops.append(dict(row,stage="TRANSFER",status="DONOR_SITE_SUPPORT_STOP",donors=[d[0] for d in donor]));continue
                aa=np.mean([d[1] for d in donor],axis=0);bb=np.mean([d[2] for d in donor],axis=0)
                tt=dict(row,**models(aa,bb,ta,tb),donor_sites=[d[0] for d in donor])
                assert site not in tt["donor_sites"];transfer.append(tt);transfer_rows.append(tt);matched_local.append(lo)
        loc=summarize(local);tr=summarize(transfer);ml=summarize(matched_local)
        old=prior["pairs"][pair]
        assert (loc["sites"],loc["siteyears"],loc["months"])==(old["sites"],old["siteyears"],old["months"]),(pair,"v3 counts")
        old_site={x["site"]:x for x in old.get("site_summary",[])}
        for s in loc["site_summary"]:
            for k in ("test_overlap","assignment"):
                assert abs(s[k]-old_site[s["site"]][k])<1e-9,(pair,s["site"],k)
        result[pair]=dict(local=loc,transfer=tr,local_on_transfer_support=ml,donor_counts=dict(Counter(len(r["donor_sites"]) for r in transfer)))
        print("PAIR_SUPPORT",pair,loc["sites"],tr["sites"],len(local),len(transfer),flush=True)
    holm(result,"local");holm(result,"transfer")
    o=dict(status="COMPLETED_EXPLORATORY",source_anchors=133832,v3_exact_site_replay=True,pairs=result,local_rows=local_rows,transfer_rows=transfer_rows,stops=stops,claim_limit="Annotation-relative profiles, no causal niche partition or endogenous oscillator inference; same coastline and original study.")
    Path("chorus_phase_shape_v4.json").write_text(json.dumps(o,indent=2))
    compact={k:v for k,v in o.items() if k not in ("local_rows","transfer_rows","stops","pairs")}
    compact["pairs"]={p:{k:{**{a:b for a,b in q.items() if a not in ("metrics","site_summary")},"metrics":{m:x for m,x in q.get("metrics",{}).items() if m in ("C","P","S","full_gain","phase_gain","shape_gain","test_overlap","shift_abs")}} if isinstance(q,dict) and "sites" in q else q for k,q in z.items()} for p,z in result.items()}
    print("PHASE_SHAPE_RESULT "+json.dumps(compact,separators=(",",":")),flush=True)
if __name__=="__main__":main()
