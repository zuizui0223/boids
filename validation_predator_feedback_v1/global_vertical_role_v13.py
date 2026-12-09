"""Global documented aquatic feeding role asymmetry in independent bird traits."""
import csv,io,json,hashlib,math
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from macro_schema_v6 import source
from macro_source_v4 import get,j
from global_facilitator_v7 import clean,good
STRATA=("watbelowsurf","wataroundsurf","ground","understory","midhigh","canopy","aerial")
FIELDS=["ForStrat."+x for x in STRATA]
def num(x):
    try:
        q=float(x)
        return q if math.isfinite(q) else None
    except (ValueError,TypeError):return None
def trait_source():
    base="https://api.figshare.com/v2"
    a=j(base+"/collections/3306933/articles?page_size=100");assert len(a)<100
    m=[]
    for x in a:
        y=j(base+"/articles/"+str(x["id"]))
        for f in y.get("files",[]):
            if f["id"]==5631081:m.append((y,f))
    assert len(m)==1
    y,f=m[0];assert f["name"]=="BirdFuncDat.txt" and f.get("computed_md5")
    raw=get(f.get("download_url") or f.get("downloadUrl") or base+"/file/download/5631081",5*1024**2,60)
    assert len(raw)==f["size"] and hashlib.md5(raw).hexdigest()==f["computed_md5"]
    enc="utf-8-sig"
    try:st=raw.decode(enc)
    except UnicodeDecodeError:enc="cp1252";st=raw.decode(enc)
    rr=list(csv.DictReader(io.StringIO(st),delimiter="\t"));assert rr and None not in rr[0]
    # Field-name punctuation is documented in original codebook; deterministic normalization.
    h=[x.replace("-",".") for x in rr[0]]
    assert len(h)==len(set(h))
    rr=[{k.replace("-","."):str(v).strip() for k,v in r.items()} for r in rr]
    req=["Scientific","ForStrat.SpecLevel","BodyMass.Value","BodyMass.SpecLevel"]+FIELDS
    assert all(k in rr[0] for k in req),list(rr[0])
    by=defaultdict(list)
    for r in rr:by[r["Scientific"]].append(r)
    meta=dict(article=y["id"],article_title=y["title"],doi=y.get("doi"),file=f["name"],file_id=f["id"],bytes=len(raw),md5=f["computed_md5"],sha256=hashlib.sha256(raw).hexdigest(),encoding=enc,source_rows=len(rr),unique_names=len(by),duplicate_names=sum(len(v)>1 for v in by.values()),header=h)
    print("ELTON_TRAIT_ADMISSION "+json.dumps(meta,separators=(",",":")),flush=True)
    return by,meta
def trait(by,sp,threshold):
    a=by.get(sp,[])
    if len(a)!=1:return None,"NO_EXACT_NAME" if not a else "DUPLICATE_TRAIT_NAME"
    r=a[0]
    if num(r["ForStrat.SpecLevel"])!=1:return None,"NON_SPECIES_LEVEL_STRATUM"
    v=[num(r[k]) for k in FIELDS]
    if any(x is None or not 0<=x<=100 for x in v) or abs(sum(v)-100)>1e-8:return None,"INVALID_STRATUM_VALUES"
    aq=v[0]+v[1]
    if aq<threshold or aq<=0:return None,"LT_AQUATIC_THRESHOLD"
    mass=num(r["BodyMass.Value"])
    return dict(B=v[0]/aq,below=v[0],surface=v[1],aquatic=aq,mass=mass if mass is not None and mass>0 and num(r["BodyMass.SpecLevel"])==1 else None),None
def summary(v):
    a=np.array(v,dtype=float);n=len(a)
    if not n:return None
    rng=np.random.default_rng(20261206);b=a[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(a.mean()),interval=np.quantile(b,[.025,.975]).tolist(),positive=int((a>0).sum()),negative=int((a<0).sum()),zero=int((a==0).sum()),loo_min=float((a.sum()-a.max())/(n-1)) if n>1 else None)
def collapse(rows):
    d={}
    for r in rows:
        k=(r["citation"],r["ds"],r["rs"])
        if k not in d:d[k]=r
        else:assert d[k]["D"]==r["D"]
    return list(d.values())
def summarize(rows):
    rr=collapse(rows);by=defaultdict(list)
    for r in rr:by[r["citation"]].append(r)
    detail=[]
    for k,z in sorted(by.items()):
        detail.append(dict(citation=k,pairs=len(z),D=float(np.mean([x["D"] for x in z])),disturber_B=float(np.mean([x["bd"] for x in z])),responder_B=float(np.mean([x["br"] for x in z]))))
    q=summary([r["D"] for r in detail]);n=len({(r["ds"],r["rs"]) for r in rows})
    unique={(r["ds"],r["rs"]):r["D"] for r in rr}
    g=bool(q and q["n"]>=10 and n>=20 and 3*q["positive"]>=2*q["n"] and q["interval"][0]>0 and q["loo_min"]>0)
    return dict(records=len(rows),citation_pairs=len(rr),distinct_pairs=n,disturber_species=len({r["ds"] for r in rr}),responder_species=len({r["rs"] for r in rr}),family_pairs=len({(r["fd"],r["fr"]) for r in rr}),summary=q,gate=g,unique_pair_mean=float(np.mean(list(unique.values()))) if unique else None,disturber_B=float(np.mean([r["disturber_B"] for r in detail])) if detail else None,responder_B=float(np.mean([r["responder_B"] for r in detail])) if detail else None,citation_scores=detail)
def mass_diag(rows):
    rr=collapse([r for r in rows if r["mass_ratio"] is not None]);by=defaultdict(list)
    for r in rr:by[r["citation"]].append(r)
    cross=sum(min(r["mass_ratio"] for r in z)<=0<=max(r["mass_ratio"] for r in z) for z in by.values())
    meta=dict(citations=len(by),pairs=len(rr),citations_spanning_equal_mass=cross)
    if len(by)<10 or cross<5:return dict(meta,status="SUPPORT_STOP")
    arr=[]
    for z in by.values():
        x=np.array([r["mass_ratio"] for r in z]);y=np.array([r["D"] for r in z])
        arr.append([x.mean(),np.mean(x*x),y.mean(),np.mean(x*y)])
    arr=np.array(arr)
    def calc(z):
        x,x2,y,xy=np.moveaxis(z,-1,0)
        v=x2-x*x
        b=np.divide(xy-x*y,v,out=np.full_like(v,np.nan),where=v>1e-12)
        return y-b*x,b
    a,b=calc(arr.mean(0));rng=np.random.default_rng(20261206);z=arr[rng.integers(len(arr),size=(10000,len(arr)))].mean(1);ab,bb=calc(z);ok=np.isfinite(ab)
    return dict(meta,status="DESCRIPTIVE",intercept=float(a),mass_slope=float(b),bootstrap_valid=int(ok.sum()),intercept_interval=np.quantile(ab[ok],[.025,.975]).tolist())
def avian_pairs(rr,by,habitats,threshold):
    stop=Counter();raw=[]
    for r in rr:
        if r["habitat"] not in habitats or r["disturbance"]!="aquatic bird" or r["class_ds"]!="Aves" or r["diet_ds"]!="piscivore" or r["diet_rs"]!="piscivore":continue
        ds,rs=r["disturbing_sp"],r["responding_sp"]
        if not all(good(r[k]) for k in ("citation","family_ds","family_rs","disturbing_sp","responding_sp")):stop["MISSING_ID"]+=1;continue
        if ds==rs:stop["SAME_SPECIES"]+=1;continue
        a,e=trait(by,ds,threshold);b,f=trait(by,rs,threshold)
        if e or f:
            if e:stop["DISTURBER_"+e]+=1
            if f:stop["RESPONDER_"+f]+=1
            continue
        raw.append(dict(citation=r["citation"],realm=r["realm"],habitat=r["habitat"],ds=ds,rs=rs,fd=r["family_ds"],fr=r["family_rs"],bd=a["B"],br=b["B"],D=a["B"]-b["B"],mass_ratio=math.log(a["mass"]/b["mass"]) if a["mass"] and b["mass"] else None))
    rows=list({(r["citation"],r["realm"],r["habitat"],r["ds"],r["rs"]):r for r in raw}.values())
    re=defaultdict(list)
    for r in rows:
        if good(r["realm"]):re[r["realm"]].append(r)
    return dict(raw_matched=len(raw),stops=dict(stop),main=summarize(rows),different_family=summarize([r for r in rows if r["fd"]!=r["fr"]]),same_family=summarize([r for r in rows if r["fd"]==r["fr"]]),mass=mass_diag(rows),realms={k:summarize(v) for k,v in sorted(re.items())},matched_rows=rows)
def guilds(rr,by):
    out=defaultdict(lambda:defaultdict(dict));stop=Counter();allnames=defaultdict(set);admit=defaultdict(set)
    for r in rr:
        if r["habitat"] not in ("marine","coastal") or r["diet_ds"]!="piscivore" or r["diet_rs"]!="piscivore":continue
        q=r["disturbance"];cl=r["class_ds"]
        if not ((q=="fish" and cl in ("Actinopterygii","Chondrichthyes")) or (q=="aquatic mammal" and cl=="Mammalia") or (q=="aquatic bird" and cl=="Aves")):continue
        if not good(r["citation"]) or not good(r["responding_sp"]):continue
        sp=r["responding_sp"];allnames[q].add(sp);v,e=trait(by,sp,50)
        if e:stop[q+":"+e]+=1;continue
        out[q][r["citation"]][sp]=v["B"];admit[q].add(sp)
    meta={k:dict(all_species=len(allnames[k]),matched_species=len(admit[k]),citations=len(v),mean_B=summary([float(np.mean(list(z.values()))) for z in v.values()])) for k,v in out.items()}
    detail=[]
    for c in sorted(set(out["aquatic mammal"])&set(out["aquatic bird"])):
        a=out["aquatic mammal"][c];b=out["aquatic bird"][c]
        detail.append(dict(citation=c,mammal_responders=len(a),bird_responders=len(b),mammal_B=float(np.mean(list(a.values()))),bird_B=float(np.mean(list(b.values()))),delta=float(np.mean(list(a.values()))-np.mean(list(b.values())))))
    return dict(guilds=meta,stops=dict(stop),same_citation_mammal_minus_bird=summary([r["delta"] for r in detail]),paired_citations=detail,overlap={a+" vs "+b:len(admit[a]&admit[b]) for i,a in enumerate(sorted(admit)) for b in sorted(admit)[i+1:]})
def main():
    rr=[clean(r) for r in source()];assert len(rr)==2103 and len({r["citation"] for r in rr})==327
    by,meta=trait_source()
    a=avian_pairs(rr,by,("marine","coastal"),50);b=avian_pairs(rr,by,("marine",),50);c=avian_pairs(rr,by,("marine","coastal"),80);g=guilds(rr,by)
    o=dict(status="COMPLETED_EXPLORATORY",source=meta,primary=a,marine=b,aquatic80=c,guild_context=g,primary_gate=a["main"]["gate"],claim_limit="Documented directed aquatic bird association pairs, species-level estimated foraging strata. No standardized available species pool, dive depth, prey schooling, dependence, or causal facilitation inference.")
    Path("global_vertical_role_v13.json").write_text(json.dumps(o,indent=2))
    print("GLOBAL_VERTICAL_RESULT "+json.dumps(o,separators=(",",":")),flush=True)
if __name__=="__main__":main()
