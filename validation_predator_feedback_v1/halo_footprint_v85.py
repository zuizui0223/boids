"""V85 ordinal reef resource gradients and exact local-date fish count transfer."""
import csv,hashlib,io,json,math,datetime,re
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
from independent_v38_source import get
from shoal_transfer_v45 import fit,summary
from protection_v77 import describe
ROOT=Path(__file__).parent
REF="0c64abcb1394fdbe64ab18c5a1ae05fdebe4762e"
BLOB="fb9d2576191d887a882a6eaa19e641980b3e8a99"
REEFS={"R1","R2","R3"}
def rows(b):
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));a=list(rd);assert rd.fieldnames and all(None not in r and all(v is not None for v in r.values()) for r in a)
    return [{k:v.strip() for k,v in r.items()} for r in a]
def read(name):
    d=json.loads((ROOT/"halo_source_v84_summary.json").read_text())["files"][name]
    b=get(d["url"],2*1024**2);assert len(b)==d["bytes"] and hashlib.sha256(b).hexdigest()==d["sha256"]
    a=rows(b);assert len(a)==d["rows"];return a
def num(s):
    if s.lower() in ("","na","nd","nan","null"):return None
    v=float(s);assert math.isfinite(v);return v
def veg(a):
    assert len(a)==3150
    d=defaultdict(dict);bad=Counter();dist_bad=0
    for r in a:
        date=datetime.date.fromisoformat(r["Date"]);assert (date.year,date.month,date.day)==tuple(int(r[k]) for k in ("Year","Month","Day"))
        reef=r["Reef"];tr=r["Transect"];assert reef in REEFS and tr in ("T1","T2","T3")
        m=re.fullmatch(r"B([1-9]|1[0-9]|2[0-5])",r["BinNumber"]);assert m
        k=int(m.group(1));key=(r["Date"],reef,tr);assert k not in d[key]
        md=re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*",r["DistanceTransect"])
        if not md or float(md.group(2))<=float(md.group(1)):dist_bad+=1
        x,y=num(r["NumberAlgae"]),num(r["NumberSand"]);reason=None
        if x is None or y is None:reason="missing_count"
        elif not(x.is_integer() and y.is_integer() and x>=0 and y>=0 and x+y==20):reason="non20_points"
        elif r["QuadratSize"].lower()!="20x20":reason="quadrat_size_missing_or_other"
        if reason:bad[reason]+=1
        d[key][k]=None if reason else x/20
    assert len(d)==126 and all(set(v)==set(range(1,26)) for v in d.values())
    out=defaultdict(list);excluded=[]
    for (date,reef,tr),v in sorted(d.items()):
        a=[v[i] for i in range(1,6) if v[i] is not None];b=[v[i] for i in range(21,26) if v[i] is not None]
        if min(len(a),len(b))<4:excluded.append(dict(date=date,reef=reef,transect=tr,near_n=len(a),far_n=len(b)));continue
        out[date,reef].append(dict(transect=tr,near=mean(a),far=mean(b),delta=mean(b)-mean(a),near_n=len(a),far_n=len(b)))
    result={k:dict(n=len(v),near=mean(x["near"] for x in v),far=mean(x["far"] for x in v),delta=mean(x["delta"] for x in v),transects=v) for k,v in out.items() if len(v)>=2}
    dates=sorted({date for date,reef,tr in d});complete=[date for date in dates if all((date,r) in result for r in REEFS)]
    by={date:mean(result[date,r]["delta"] for r in sorted(REEFS)) for date in complete}
    s=describe(by);gate=len(complete)>=10 and s["positive"]>=math.ceil(.75*len(complete)) and s["omission_range"][0]>0
    return result,dict(invalid_quadrats=dict(bad),malformed_or_reversed_distance_strings=dist_bad,excluded_transects=excluded,valid_transects=sum(len(v) for v in out.values()),eligible_reef_dates=len(result),complete_dates=complete,summary=s,gate=gate,near=mean(result[date,r]["near"] for date in complete for r in sorted(REEFS)),far=mean(result[date,r]["far"] for date in complete for r in sorted(REEFS)),by_reef={r:describe({date:result[date,r]["delta"] for date in complete}) for r in sorted(REEFS)},reef_dates={"|".join(k):v for k,v in sorted(result.items())})
def guild():
    u="https://raw.githubusercontent.com/ainnesgold/kbay_halos_2025/"+REF+"/Data/length-weight.csv"
    b=get(u,100000);assert hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==BLOB
    out={}
    for r in rows(b):
        k=tuple(r[x] for x in ("Scientific_Name","Common_Name","Family"));assert k not in out and r["Herbivore"] in ("Y","N")
        a,beta=num(r["Intercept"]),num(r["Slope"]);assert a>0 and beta>0
        out[k]=(r["Herbivore"],a,beta)
    return out
def fishes(a,lw):
    assert len(a)==252
    d=defaultdict(list);unknown=Counter();bad=Counter();sites=sorted({r["Site"] for r in a})
    if set(sites)!=REEFS:return {},dict(status="SOURCE_STOP",site_labels=sites)
    for r in a:
        date=datetime.date.fromisoformat(r["Date_local"]);assert (date.year,date.month)==tuple(int(r[k]) for k in ("Year_local","Month_local"))
        d[r["Date_local"],r["Site"]].append(r)
    result={}
    for key,v in d.items():
        counts={"Y":0.,"N":0.};mass={"Y":0.,"N":0.};valid=True;mvalid=True;matched=0;unmatched=0
        for r in v:
            k=tuple(r[x] for x in ("Scientific_Name","Common_Name","Family"))
            if k not in lw:unknown["|".join(k)]+=1;unmatched+=1;continue
            matched+=1;h,c,beta=lw[k];n=num(r["Number"])
            if n is None or n<0 or not n.is_integer():valid=False;bad["missing_or_invalid_matched_count"]+=1;continue
            counts[h]+=n;s=num(r["Size_cm"])
            if s is None or s<=0:mvalid=False;bad["missing_or_invalid_matched_size"]+=1
            else:mass[h]+=n*c*s**beta
        if valid and matched:
            result[key]=dict(counts=counts,mass=mass if mvalid else None,matched_rows=matched,unmatched_rows=unmatched)
        else:bad["ineligible_survey"]+=1
    return result,dict(status="COMPLETE",survey_keys=len(d),eligible_keys=len(result),site_labels=sites,unknown_labels=dict(unknown),bad=dict(bad),surveys={"|".join(k):v for k,v in sorted(result.items())})
def model(a,cols,comparisons):
    dates=sorted({r[0] for r in a});n=Counter(r[0] for r in a);vary=sum(len({r[2]["H"] for r in a if r[0]==g})>=2 for g in dates)
    o=dict(rows=len(a),dates=dates,date_counts=dict(n),varying_dates=vary)
    if len(dates)<10 or min(n.values())<2 or vary<8:return dict(o,status="SUPPORT_STOP")
    result={}
    for lam in (.001,.01,.1):
        loss={m:{} for m in cols};coef={m:{} for m in cols};errors=[]
        for g in dates:
            tr=[r for r in a if r[0]!=g];te=[r for r in a if r[0]==g]
            for m,c in cols.items():
                f,b,e=fit(tr,c,lam);errors.append(e);loss[m][g]=mean((f(x)-y)**2 for _,y,x in te);coef[m][g]=dict(zip(c,b))
        contrasts={u+"-"+v:summary({g:loss[u][g]-loss[v][g] for g in dates}) for u,v in comparisons}
        for u,v in comparisons:assert abs(contrasts[u+"-"+v]["mean"]-(mean(loss[u].values())-mean(loss[v].values())))<1e-10
        result[str(lam)]=dict(mse={m:mean(v.values()) for m,v in loss.items()},contrasts=contrasts,coefficients=coef,max_normal_eq_error=max(errors))
    q=result["0.01"]["contrasts"]["B-BH"];gate=all(v["contrasts"]["B-BH"]["mean"]>0 for v in result.values()) and q["positive"]>=math.ceil(2*len(dates)/3) and q["omission_range"][0]>0
    return dict(o,status="COMPLETE",gate=gate,results=result)
def paired(v,f):
    keys=sorted(set(v)&set(f));dates=Counter(k[0] for k in keys);keys=[k for k in keys if dates[k[0]]>=2]
    cols={"B":["r2","r3","t","sin","cos"],"BH":["r2","r3","t","sin","cos","H"],"BN":["r2","r3","t","sin","cos","N"],"BHN":["r2","r3","t","sin","cos","H","N"]}
    comps=[("B","BH"),("B","BN"),("BH","BHN"),("BN","BHN"),("B","BHN")]
    out={}
    for name in ("counts","mass"):
        a=[]
        for date,reef in keys:
            q=f[date,reef][name]
            if q is None:continue
            day=datetime.date.fromisoformat(date);t=(day-datetime.date(2022,8,24)).days/365.25;ph=2*math.pi*(day.timetuple().tm_yday-1)/365.25
            a.append((date,v[date,reef]["delta"],dict(r2=int(reef=="R2"),r3=int(reef=="R3"),t=t,sin=math.sin(ph),cos=math.cos(ph),H=math.log1p(q["Y"]),N=math.log1p(q["N"]))))
        ns=Counter(r[0] for r in a);a=[r for r in a if ns[r[0]]>=2]
        out[name]=model(a,cols,comps) if a else dict(status="SUPPORT_STOP",rows=0)
    return dict(exact_matched_keys=len(set(v)&set(f)),eligible_date_keys=len(keys),panels=out)
def nutrients(a,v):
    d={}
    for r in a:
        date=datetime.date.fromisoformat(r["Date"]);reef=r["Reef_Number"]
        if reef in ("1","2","3"):reef="R"+reef
        if reef not in REEFS:return dict(status="SOURCE_STOP",reef_labels=sorted({r["Reef_Number"] for r in a}))
        k=(r["Date"],reef);assert k not in d
        d[k]={k:num(r[k]) for k in ("NO3_plus_NO2","Phosphate")}
    match=set(d)&set(v)
    return dict(status="SOURCE_ONLY",rows=len(a),exact_join_keys=len(match),valid_nonnegative_both=sum(all(x is not None and x>=0 for x in d[k].values()) for k in match),unmatched_nutrient_keys=sorted(set(d)-set(v)),unmatched_vegetation_keys=sorted(set(v)-set(d)))
def main():
    v,vs=veg(read("vegetation"));o=dict(status="COMPLETE_WITH_PANEL_GATES",vegetation=vs)
    try:
        f,fs=fishes(read("fish"),guild());o["fish"]=fs;o["paired"]=paired(v,f)
    except Exception as e:o["fish"]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    try:o["nutrients"]=nutrients(read("nutrients"),v)
    except Exception as e:o["nutrients"]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    p=Path("predator_v85_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V85_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
