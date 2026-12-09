"""V77 exact paired incidence/intensity accounting, not a new causal mediation fit."""
import csv,hashlib,io,json,math,re,urllib.parse
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
from independent_v38_source import get
DIR="https://zenodo.org/records/4210945/files/"
P1="CBC2018_PredationExperiment1_data.csv";P2="CBC2018_PredationExperiment2_data.csv"
SHA1="1fceb45b1fbec86c8a1764e380edd050ec28757dd3ef7d87791bbbfb92c93551"
SHA2="73743a86a772bc0273d9bb62b402da9cdf17edaba8dfbb99f83853166d83821b"
RMD="Brooker_et_al_RMarkdown_Domestication.Rmd"
SHAR="9d3fde4b0af679057546e56948133d966a73f01b3fdec4f9baeec36c9f05e531"
F={"near":"NumberOfFishIndividuals_LessThan0.5m","attackers":"NumberOfFishThatMadeStrikes","strikes":"TotalNumberOfStrikes","chases":"NumberOfStegastesChases"}
def raw(n,h):
    b=get(DIR+urllib.parse.quote(n)+"?download=1",2*1024**2);assert hashlib.sha256(b).hexdigest()==h
    return b.decode("utf-8-sig")
def table(n,h):
    rd=csv.DictReader(io.StringIO(raw(n,h),newline=""));return [{k.strip():v.strip() for k,v in r.items()} for r in rd]
def count(x):
    v=float(x);assert math.isfinite(v) and v>=0 and v.is_integer();return int(v)
def hab(x):
    n=re.sub(r"[^a-z]","",x.lower())
    if n in ("in","inside","insidefarm","insidefarms","interritory","insideterritory","i"):return "inside"
    if n in ("out","outside","outsidefarm","outsidefarms","outterritory","outsideterritory","o"):return "outside"
    raise ValueError("unknown habitat "+repr(x))
def decomp(v):
    n=len(v);assert n>0 and all(x>=0 for x in v)
    p=[x for x in v if x>0];a=len(p)/n;b=mean(p) if p else None;c=mean(v)
    assert abs(c-a*(b if b is not None else 0))<1e-10
    return dict(n=n,positive=len(p),zeros=n-len(p),total=sum(v),incidence=a,mean=c,positive_mean=b)
def describe(v):
    a=list(v.values());loo=[mean(a[:i]+a[i+1:]) for i in range(len(a))] if len(a)>1 else []
    return dict(n=len(a),mean=mean(a) if a else None,positive=sum(x>1e-12 for x in a),negative=sum(x< -1e-12 for x in a),ties=sum(abs(x)<=1e-12 for x in a),omission_range=[min(loo),max(loo)] if loo else None,by_group=v)
def p1():
    a=table(P1,SHA1);assert len(a)==180
    labels={k:sorted({r[k] for r in a}) for k in ("Habitat","Treatment","Date","Order")}
    pairs=defaultdict(dict);dates={}
    try:
        for r in a:
            id=r["Trial"];date=r["Date"];h=hab(r["Habitat"]);t=r["Treatment"]
            assert t in ("M","FM","ANM") and id and date and (h,t) not in pairs[id]
            assert id not in dates or dates[id]==date;dates[id]=date
            q={k:count(r[f]) for k,f in F.items()};q["any"]=int(q["strikes"]>0);q["order"]=count(r["Order"])
            pairs[id][h,t]=q
        assert len(pairs)==30
        for g in pairs.values():
            assert set(g)=={(h,t) for h in ("inside","outside") for t in ("M","FM","ANM")}
            for h in ("inside","outside"):assert {g[h,t]["order"] for t in ("M","FM","ANM")}=={1,2,3}
    except Exception as e:return dict(status="SUPPORT_STOP",labels=labels,error=type(e).__name__+": "+str(e))
    bydate=defaultdict(list)
    for g in pairs:bydate[dates[g]].append(g)
    data={}
    for t in ("M","FM","ANM"):
        def panel(ids):
            p={h:[pairs[i][h,t] for i in ids] for h in ("inside","outside")}
            dif={k:mean(pairs[i]["inside",t][k]-pairs[i]["outside",t][k] for i in ids) for k in ("any","strikes","attackers","near","chases")}
            joint=Counter(str(pairs[i]["inside",t]["any"])+str(pairs[i]["outside",t]["any"]) for i in ids)
            return dict(n=len(ids),inside={k:decomp([r[k] for r in p["inside"]]) for k in F},outside={k:decomp([r[k] for r in p["outside"]]) for k in F},difference=dif,paired_incidence=dict(joint))
        pd={d:panel(g) for d,g in sorted(bydate.items())};data[t]=dict(pooled=panel(list(pairs)),by_date=pd,summary={k:describe({d:r["difference"][k] for d,r in pd.items()}) for k in ("any","strikes","attackers","near","chases")})
    primary=data["M"]["summary"]["any"]
    gate=len(bydate)>=3 and min(map(len,bydate.values()))>=3 and primary["positive"]==0 and primary["negative"]>=3 and primary["omission_range"][1]<0
    interaction=describe({d:data["M"]["by_date"][d]["difference"]["any"]-data["ANM"]["by_date"][d]["difference"]["any"] for d in bydate})
    # Keep exact treatment legend from original code, not infer the roles from observed outcomes.
    doc=raw(RMD,SHAR);lines=doc.splitlines();legend=[s for s in lines if re.search(r"\+\s*(Habitat|Treatment):",s)]
    return dict(status="COMPLETE_DESCRIPTIVE",labels=labels,trial_count=len(pairs),date_counts={d:len(v) for d,v in bydate.items()},primary_gate=gate,treatments=data,M_minus_ANM_incidence=interaction,source_legend=legend)
def p2():
    a=table(P2,SHA2);assert len(a)==30 and len({r["Territory"] for r in a})==30
    assert Counter(r["Treatment"] for r in a)=={"Control":15,"Removal":15}
    rows=[]
    for r in a:rows.append(dict(id=r["Territory"],date=r["Date"],t=r["Treatment"],p1=count(r["StrikesP1"]),p2=count(r["StrikesP2"])))
    dd=sorted({r["date"] for r in rows});assert len(dd)==2
    def panel(a):
        o={}
        for t in ("Control","Removal"):
            r=[x for x in a if x["t"]==t]
            if not r:continue
            before=decomp([x["p1"] for x in r]);after=decomp([x["p2"] for x in r])
            o[t]=dict(n=len(r),before=before,after=after,change_incidence=mean(int(x["p2"]>0)-int(x["p1"]>0) for x in r),change_count=mean(x["p2"]-x["p1"] for x in r),changes=describe({x["id"]:x["p2"]-x["p1"] for x in r}))
        if len(o)==2:o["Removal_minus_Control"]={k:o["Removal"][k]-o["Control"][k] for k in ("change_incidence","change_count")}
        return o
    pd={d:panel([r for r in rows if r["date"]==d]) for d in dd}
    support=all(all(t in v and v[t]["n"]>=3 for t in ("Control","Removal")) for v in pd.values())
    return dict(status="COMPLETE_DESCRIPTIVE",n=len(rows),baseline_histogram=dict(Counter(r["p1"] for r in rows)),date_support=support,pooled=panel(rows),by_date=pd,summary={k:describe({d:v["Removal_minus_Control"][k] for d,v in pd.items()}) for k in ("change_incidence","change_count")} if support else None)
def main():
    assert decomp([0,0,2,6])["positive_mean"]==4 and decomp([0,0])["positive_mean"] is None
    a=p1();b=p2();o=dict(status="COMPLETE",synthetic="PASS",p1=a,p2=b)
    p=Path("predator_v77_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False))
    print("V77_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False,allow_nan=False),flush=True)
if __name__=="__main__":main()
