"""NPPSD functional sorting and explicitly recorded feeding, matched survey strata."""
import io,csv,hashlib,json,math,re
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import pandas as pd
from nppsd_v20 import fetch_file
from source_v1b import get
ROOT=Path(__file__).parent
NAMES={"L":"Locations_NPPSDv4.1.csv","O":"Observations_NPPSDv4.1.csv","T":"SpeciesTaxonomy_NPPSDv4.1.csv"}
LC=["location_id","survey_id","modified_platform_type","modified_survey_type","local_date_time","survey_target","fly_bird_method","loc_method","latitude","longitude","sea_state","sample_area"]
OC=["obs_id","location_id","species_code","primary_behavior","secondary_behavior","number","on_off_tx"]
TC=["species_code","scientific_name","is_valid","taxa"]
STR=["ForStrat."+x for x in ("watbelowsurf","wataroundsurf","ground","understory","midhigh","canopy","aerial")]
def acquire():
    p=json.loads((ROOT/"nppsd_v20_receipt.json").read_text())
    assert p["admission"]["status"]=="VERIFIED_TABLES"
    a=p["resolution"]["candidates"];a=[x for x in a if x["id"]=="5e434499e4b0edb47be84712"]
    assert len(a)==1
    fs={f["name"]:f for f in a[0]["files"]}
    out={}
    for k,cols in (("L",LC),("O",OC),("T",TC)):
        n=NAMES[k];raw=fetch_file(fs[n]);sha=hashlib.sha256(raw).hexdigest()
        assert sha==p["admission"]["sources"][n]["sha256"]
        out[k]=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False,encoding="utf-8-sig",usecols=cols)
        assert len(out[k])==p["audit"]["rows"][n]
        print("REPLAY "+json.dumps(dict(table=n,rows=len(out[k]),sha256=sha)),flush=True)
        del raw
    return out
def traits(t):
    raw=get("https://api.figshare.com/v2/file/download/5631081",5*1024**2,60)
    assert len(raw)==2199507 and hashlib.sha256(raw).hexdigest()=="97216eb1797da077169ebb1ebea275db293b09fc62f8bb8911f9beb98c50d321"
    q=pd.read_csv(io.BytesIO(raw),sep="\t",dtype=str,keep_default_na=False,encoding="cp1252")
    q.columns=[x.replace("-",".") for x in q.columns]
    assert len(q)==9995 and set(["Scientific","Diet.Vfish","ForStrat.SpecLevel"]+STR)<=set(q)
    q["Scientific"]=q.Scientific.str.strip()
    d=Counter(q.Scientific);q=q.set_index("Scientific",drop=True)
    out=[];stops=Counter();names={}
    for r in t.itertuples(index=False):
        if r.taxa!="Bird" or r.is_valid!="1":continue
        sp=r.scientific_name.strip()
        reason=None
        if not re.fullmatch(r"[A-Z][a-zA-Z-]+ [a-z][a-z-]+",sp):reason="NOT_BINOMIAL"
        elif d[sp]!=1:reason="NO_EXACT_UNIQUE_ELTON"
        else:
            row=q.loc[sp];v=pd.to_numeric(row[STR],errors="coerce").to_numpy(float)
            f=pd.to_numeric(row["Diet.Vfish"],errors="coerce")
            if not np.isfinite(f) or f<50:reason="LT50_FISH_DIET"
            elif row["ForStrat.SpecLevel"]!="1":reason="NON_SPECIES_LEVEL"
            elif not np.isfinite(v).all() or (v<0).any() or (v>100).any() or abs(v.sum()-100)>1e-8:reason="INVALID_STRATUM"
            elif v[0]+v[1]<50:reason="LT50_WATER"
            else:out.append(dict(species_code=r.species_code,sp=sp,S=float(v[1]/(v[0]+v[1])),fish_diet=float(f)));continue
        stops[reason]+=1
    tr=pd.DataFrame(out);assert tr.species_code.is_unique and len(tr)>0
    # Preserve exact traits and admitted source labels for verification.
    return tr,dict(codes=len(tr),species=int(tr.sp.nunique()),high_surface=int((tr.S>=.8).sum()),high_underwater=int((tr.S<=.2).sum()),stops=dict(stops),traits=out)
def prepare():
    d=acquire();L,O,T=d["L"],d["O"],d["T"]
    assert L.location_id.is_unique and O.obs_id.is_unique and T.species_code.is_unique
    assert O.location_id.isin(L.location_id).all() and O.species_code.isin(T.species_code).all()
    tr,ta=traits(T)
    base=L[(L.survey_target=="All")&(L.modified_platform_type=="Large Boat")&(L.modified_survey_type=="Pelagic Survey-Strip")].copy()
    assert len(base)==417568
    base["lat"]=pd.to_numeric(base.latitude,errors="coerce");base["lon"]=pd.to_numeric(base.longitude,errors="coerce");base["area"]=pd.to_numeric(base.sample_area,errors="coerce")
    dt=pd.to_datetime(base.local_date_time,format="%Y-%m-%d %H:%M:%S",errors="coerce");base["date"]=dt.dt.strftime("%Y-%m-%d");base["year"]=dt.dt.year
    good=np.isfinite(base.lat)&np.isfinite(base.lon)&base.lat.gt(0)&base.lat.le(90)&base.lon.ge(-180)&base.lon.le(180)&np.isfinite(base.area)&base.area.gt(0)&dt.notna()&base.survey_id.ne("")
    l=base.loc[good,["location_id","survey_id","date","year","lat","lon","area","fly_bird_method","loc_method","sea_state"]].copy()
    l["lon360"]=l.lon%360;l["area_bin"]=np.floor(np.log2(l.area)).astype(int)
    o=O[O.location_id.isin(l.location_id)&O.on_off_tx.eq("ON")&O.secondary_behavior.ne("Dead")].merge(T,on="species_code",how="left",validate="many_to_one")
    o["n"]=pd.to_numeric(o.number,errors="coerce")
    bad=~np.isfinite(o.n)|o.n.le(0)|~o.taxa.isin(["Bird","Mammal"])
    badloc=set(o.loc[bad,"location_id"]);l=l[~l.location_id.isin(badloc)].copy();o=o[~o.location_id.isin(badloc)].copy()
    m=o[(o.taxa=="Mammal")&(o.is_valid=="1")&(o.primary_behavior=="Water")].copy()
    mids=set(m.location_id);l["M"]=l.location_id.isin(mids).astype(int)
    birds=o[(o.taxa=="Bird")&(o.is_valid=="1")&o.primary_behavior.isin(["Fly","Water"])].merge(tr,on="species_code",how="inner",validate="many_to_one")
    birds["F"]=birds.secondary_behavior.eq("Feeding").astype(int);birds["FH"]=birds.secondary_behavior.isin(["Feeding","Holding fish"]).astype(int)
    # Collapse multiple codes for identical scientific species, not pseudo-replication.
    assert birds.groupby("sp").S.nunique().max()==1
    bs=birds.groupby(["location_id","sp"],as_index=False).agg(n=("n","sum"),S=("S","first"),F=("F","max"),FH=("FH","max"))
    bs["weighted"]=bs.n*bs.S;bs["surface"]=bs.S.ge(.8).astype(int);bs["underwater"]=bs.S.le(.2).astype(int)
    loc=bs.groupby("location_id",as_index=False).agg(S=("S","mean"),richness=("sp","size"),N=("n","sum"),weighted=("weighted","sum"),surface=("surface","max"),underwater=("underwater","max"))
    loc["Sweighted"]=loc.weighted/loc.N
    l=l.merge(loc,on="location_id",how="left",validate="one_to_one")
    l["bird"]=l.N.notna().astype(int)
    for k in ("richness","N","surface","underwater"):l[k]=l[k].fillna(0)
    l["logdensity"]=np.log1p(l.N/l.area);l["surface_minus_underwater"]=l.surface-l.underwater
    assert l.S.notna().equals(l.bird.eq(1))
    metadata=dict(base_locations=len(base),invalid_location_context=int((~good).sum()),invalid_ON_count_locations=len(badloc),admitted_locations=len(l),survey_ids=int(l.survey_id.nunique()),years=[int(l.year.min()),int(l.year.max())],mammal_locations=int(l.M.sum()),mammal_rows=len(m),mammal_taxa=int(m.species_code.nunique()),mammal_names=m.scientific_name.value_counts().to_dict(),trait_bird_records=len(birds),trait_bird_location_species=len(bs),trait_bird_locations=int(l.bird.sum()),trait_bird_species=int(bs.sp.nunique()),trait_bird_species_by_M={str(k):int(v) for k,v in bs.merge(l[["location_id","M"]],on="location_id").groupby("M").sp.nunique().items()},feeding_location_species=int(bs.F.sum()),holding_or_feeding_location_species=int(bs.FH.sum()),trait_admission=ta)
    print("NPPSD_V21_ADMISSION "+json.dumps(metadata,separators=(",",":"),default=str),flush=True)
    return l,bs,metadata
FIELDS=["survey_id","date","glat","glon","area_bin","fly_bird_method","loc_method","sea_state"]
def setgrid(l,shift):
    a=l.copy();a["glat"]=np.floor(a.lat+shift).astype(int);a["glon"]=np.floor((a.lon360+shift)%360).astype(int)
    a["region"]=((np.floor(a.lat/10)*10).astype(int).astype(str)+"N_"+(np.floor(a.lon360/20)*20).astype(int).astype(str)+"E360")
    a["decade"]=(a.year//10*10).astype(int)
    return a
def summary(v):
    x=np.asarray(v,float);n=len(x)
    if not n:return None
    rng=np.random.default_rng(20261206);bb=x[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(x.mean()),median=float(np.median(x)),interval=np.quantile(bb,[.025,.975]).tolist(),positive=int((x>0).sum()),negative=int((x<0).sum()),zero=int((x==0).sum()))
def gate(q,sign=1):
    return bool(q and q["n"]>=20 and (3*q["positive"]>=2*q["n"] and q["interval"][0]>0 if sign==1 else 3*q["negative"]>=2*q["n"] and q["interval"][1]<0))
def match(a,keys,metrics):
    # Every row is a distinct location (or location-species for feeding).
    g=a.groupby(keys+["M"],dropna=False,sort=True)
    ct=g.size().unstack("M",fill_value=0).reindex(columns=[0,1],fill_value=0)
    keep=ct[(ct[0]>=2)&(ct[1]>=2)]
    if not len(keep):
        return None,dict(input_rows=len(a),total_strata=len(ct),matched_strata=0,matched_rows=0)
    mu=g[metrics].mean().unstack("M").reindex(keep.index)
    delta=pd.DataFrame({k:mu[(k,1)]-mu[(k,0)] for k in metrics})
    delta["n0"]=keep[0];delta["n1"]=keep[1]
    delta=delta.reset_index()
    assert delta[metrics].notna().all().all()
    return delta,dict(input_rows=len(a),total_strata=len(ct),matched_strata=len(delta),matched_rows=int((delta.n0+delta.n1).sum()),M0=int(delta.n0.sum()),M1=int(delta.n1.sum()))
def report(delta,support,metrics,diagnostics=True):
    if delta is None:return dict(support=support,summary={k:None for k in metrics},positive_gate={k:False for k in metrics},negative_gate={k:False for k in metrics})
    by=delta.groupby("survey_id")[metrics].mean();q={k:summary(by[k]) for k in metrics}
    support["surveys"]=len(by);support["dates"]=int(delta.date.nunique())
    out=dict(support=support,summary=q,positive_gate={k:gate(v) for k,v in q.items()},negative_gate={k:gate(v,-1) for k,v in q.items()},survey_scores=by.reset_index().to_dict("records"))
    if diagnostics:
        # Grid-cell representatives are deterministic, used only to group matched strata.
        z=delta.copy();z["region"]=(np.floor(z.glat/10)*10).astype(int).astype(str)+"N_"+(np.floor(z.glon/20)*20).astype(int).astype(str)+"E360"
        z["decade"]=(z.date.str[:4].astype(int)//10)*10
        for g in ("region","decade"):
            groups=[]
            for k,v in z.groupby(g):
                h=v.groupby("survey_id")[metrics].mean()
                groups.append(dict(group=str(k),surveys=len(h),strata=len(v),rows=int((v.n0+v.n1).sum()),status="DESCRIPTIVE" if len(h)>=5 else "LT5_SURVEYS",mean={m:float(h[m].mean()) for m in metrics}))
            out[g]=groups
    return out
def panels(l,bs,shift):
    a=setgrid(l,shift)
    pos=a[a.bird==1];metrics=["S","Sweighted","richness","logdensity"]
    d,s=match(pos,FIELDS,metrics);p=report(d,s,metrics)
    ufields=["bird","surface","underwater","surface_minus_underwater","logdensity"]
    d,s=match(a,FIELDS,ufields);u=report(d,s,ufields)
    x=bs.merge(a[["location_id","M"]+FIELDS],on="location_id",how="inner",validate="many_to_one")
    active=x[x.F==1].groupby("survey_id").agg(n=("F","size"),dates=("date","nunique"))
    active_ids=set(active[(active.n>=10)&(active.dates>=3)].index)
    y=x[x.survey_id.isin(active_ids)]
    d,s=match(y,FIELDS+["sp"],["F","FH"])
    s.update(active_annotation_surveys=len(active_ids),active_location_species=len(y))
    f=report(d,s,["F","FH"])
    return dict(positive_bird_composition=p,unconditional_detection=u,recorded_feeding=f)
def main():
    l,bs,a=prepare()
    p=panels(l,bs,0);q=panels(l,bs,.5)
    out=dict(status="COMPLETED_EXPLORATORY",admission=a,primary=p,shifted=q,primary_positive_gate=p["positive_bird_composition"]["positive_gate"]["S"] and q["positive_bird_composition"]["positive_gate"]["S"],primary_negative_gate=p["positive_bird_composition"]["negative_gate"]["S"] and q["positive_bird_composition"]["negative_gate"]["S"],claim_limit="Recorded co-detection within standardized survey strata; species-average trait, no fish abundance or actual capture; blank feeding code ambiguous; survey IDs are not independent cruises; no causation.")
    Path("nppsd_functional_v21.json").write_text(json.dumps(out,indent=2,default=str))
    def compact(x):
        return {k:{a:b for a,b in v.items() if a!="survey_scores"} for k,v in x.items()}
    print("NPPSD_V21_RESULT "+json.dumps(dict(status=out["status"],admission={k:v for k,v in a.items() if k not in ("trait_admission","mammal_names")},trait_admission={k:v for k,v in a["trait_admission"].items() if k!="traits"},primary=compact(p),shifted=compact(q),primary_positive_gate=out["primary_positive_gate"],primary_negative_gate=out["primary_negative_gate"],claim_limit=out["claim_limit"]),separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
