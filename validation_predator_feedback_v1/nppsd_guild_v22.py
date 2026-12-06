"""NPPSD direct mammal taxon contrasts, with disjoint survey/region composition transfer."""
import json, math, itertools
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
import pandas as pd
import nppsd_functional_v21 as old

# Exact source scientific names, not name inference. SMM Committee on Taxonomy 2026.
G={
"D":["Phocoenoides dalli","Delphinus delphis","Lagenorhynchus obliquidens","Phocoena phocoena","Orcinus orca","Grampus griseus","Lissodelphis borealis","Delphinus capensis","Tursiops truncatus","Globicephala macrorhynchus","Pseudorca crassidens","Stenella coeruleoalba","Stenella longirostris"],
"B":["Megaptera novaeangliae","Balaenoptera physalus","Eschrichtius robustus","Balaenoptera acutorostrata","Balaenoptera musculus","Balaena mysticetus","Balaenoptera borealis"],
"P":["Callorhinus ursinus","Zalophus californianus","Phoca vitulina","Eumetopias jubatus","Odobenus rosmarus","Erignathus barbatus","Phoca largha","Pusa hispida","Mirounga angustirostris","Histriophoca fasciata","Arctocephalus townsendi"]}
MAP={s:g for g,v in G.items() for s in v}
BROAD={"Phocidae (Family)":"P","Eumetopias (Genus)":"P","Delphinidae (Family)":"D","Phocoenidae (Family)":"D","Mysticeti (Suborder)":"B","Balaenoptera (Genus)":"B"}
EXCLUDE={"Orcinus orca","Grampus griseus","Globicephala macrorhynchus","Pseudorca crassidens","Odobenus rosmarus"}
PAIRS=[("D","P"),("B","P"),("D","B")]
MET=["S","Sweighted","richness","logdensity"]
def prepare():
    data=old.acquire()
    saved=old.acquire
    try:
        old.acquire=lambda:data
        l,bs,a=old.prepare()
    finally:old.acquire=saved
    assert (len(l),len(bs),a["trait_bird_species"],a["trait_bird_locations"],a["mammal_locations"])==(415896,265771,55,164248,23908),a
    m=data["O"]
    m=m[m.location_id.isin(l.location_id)&m.on_off_tx.eq("ON")&m.secondary_behavior.ne("Dead")].merge(data["T"],on="species_code",how="left",validate="many_to_one")
    m=m[m.taxa=="Mammal"].copy()
    m["sp_name"]=m.scientific_name.str.strip()
    m["valid_water"]=m.is_valid.eq("1")&m.primary_behavior.eq("Water")
    m["n"]=pd.to_numeric(m.number,errors="coerce")
    assert np.isfinite(m.n).all() and m.n.gt(0).all()
    observed=set(m.loc[m.valid_water,"sp_name"])
    assert set(MAP)<=observed,sorted(set(MAP)-observed)
    assert m.loc[m.valid_water,"location_id"].nunique()==23908
    a["mammal_source_taxonomy"]=m.groupby(["sp_name","is_valid","primary_behavior"],dropna=False).agg(records=("location_id","size"),locations=("location_id","nunique")).reset_index().to_dict("records")
    del data,m["n"]
    return l,bs,m,a
def classify(l,m,mode):
    mp=MAP.copy()
    if mode=="broad":mp.update(BROAD)
    if mode=="restricted":
        for sp in EXCLUDE:mp.pop(sp)
    g=m.sp_name.map(mp).fillna("OTHER").where(m.valid_water,"OTHER")
    x=pd.DataFrame({"location_id":m.location_id,"group":g})
    z=x.groupby("location_id").group.agg(["first","nunique"])
    z["guild"]=z["first"].where(z["nunique"]==1,"MIXED")
    res=l.merge(z[["guild"]],on="location_id",how="left",validate="one_to_one")
    res["guild"]=res.guild.fillna("N0")
    return res,dict(location_counts={k:int(v) for k,v in res.guild.value_counts().items()},bird_positive_counts={k:int(v) for k,v in res.loc[res.bird==1,"guild"].value_counts().items()},mapped_names={s:g for s,g in sorted(mp.items())},mammal_record_counts=g.value_counts().to_dict())
def stratum_summary(z,metrics):
    if len(z)==0:return dict(n_strata=0,summary={},gate={})
    d=z.groupby("survey_id",sort=True)[metrics].mean()
    q={k:old.summary(d[k]) for k in metrics}
    return dict(n_strata=len(z),surveys=len(d),summary=q,positive_gate={k:old.gate(v) for k,v in q.items()},negative_gate={k:old.gate(v,-1) for k,v in q.items()})
def transfer(delta,cols):
    # The spatial region is based on the matched grid-cell representative.
    z=delta.copy()
    z["region"]=(np.floor(z.glat/10)*10).astype(int).astype(str)+"N_"+(np.floor(z.glon/20)*20).astype(int).astype(str)+"E360"
    sr=z.groupby(["region","survey_id"],sort=True)[cols].mean().reset_index()
    regions=sorted(sr.region.unique());results=[];stops=[];used=set()
    for g in regions:
        te=sr[sr.region==g];ids=set(te.survey_id)
        tr=sr[(sr.region!=g)&(~sr.survey_id.isin(ids))]
        d=dict(region=g,test_surveys=len(ids),training_surveys=int(tr.survey_id.nunique()),training_regions=int(tr.region.nunique()),strata=int((z.region==g).sum()))
        if len(ids)<3 or tr.survey_id.nunique()<15 or tr.region.nunique()<3:
            stops.append(dict(d,reason="SUPPORT"));continue
        v=tr.groupby("region")[cols].mean().mean().to_numpy(float);norm=float(np.linalg.norm(v))
        if norm<=1e-10:
            stops.append(dict(d,reason="ZERO_TRAIN_DIRECTION"));continue
        y=te[cols].mean().to_numpy(float)
        proj=float(np.dot(v/norm,y))
        results.append(dict(d,score=proj,train_norm=norm,test_norm=float(np.linalg.norm(y))))
        used.update(ids)
    q=old.summary([v["score"] for v in results])
    ok=bool(q and q["n"]>=6 and len(used)>=20 and 3*q["positive"]>=2*q["n"] and q["interval"][0]>0)
    return dict(regions_available=len(regions),heldout_survey_union=len(used),summary=q,positive_gate=ok,folds=results,stops=stops)
def panel(l,bs,shift,mode,include_transfer=True):
    a=old.setgrid(l,shift)
    pos=a[(a.bird==1)&a.guild.isin(["D","B","P"])].copy()
    # Presence share per bird species, not individual abundance or zero-filled nonobservations.
    z=bs[bs.location_id.isin(pos.location_id)][["location_id","sp"]].copy()
    species=sorted(bs.sp.unique());assert len(species)==55
    C=z.assign(v=1.).pivot(index="location_id",columns="sp",values="v").reindex(columns=species,fill_value=0).fillna(0)
    C=C.div(C.sum(axis=1),axis=0)
    assert np.max(np.abs(C.sum(axis=1).to_numpy()-1))<1e-10
    cols=["bird_%02d"%i for i in range(len(species))]
    C.columns=cols
    pos=pos.merge(C.reset_index(),on="location_id",how="inner",validate="one_to_one")
    assert len(pos)==len(C)
    fields=old.FIELDS
    count=pos.groupby(fields+["guild"],sort=True,dropna=False).size().unstack("guild",fill_value=0).reindex(columns=["D","B","P"],fill_value=0)
    allthree=count[(count>=2).all(axis=1)]
    ans=dict(three_group_support=dict(strata=len(allthree),locations=int(allthree.sum().sum())),pairs={})
    for hi,lo in PAIRS:
        q=pos[pos.guild.isin([hi,lo])].copy()
        q["M"]=q.guild.eq(hi).astype(int)
        d,s=old.match(q,fields,MET+cols)
        name=hi+"_minus_"+lo
        if d is None:
            ans["pairs"][name]=dict(support=s,status="STOP_NO_COMMON_STRATA");continue
        assert np.max(abs(d[cols].sum(axis=1)))<1e-10
        f=stratum_summary(d,MET)
        # All species retained; no selective test.
        shares=d.groupby("survey_id")[cols].mean().mean().to_numpy(float)
        f["species_share_deltas"]={sp:float(v) for sp,v in zip(species,shares)}
        f["support"]=s;f["support"]["dates"]=int(d.date.nunique());f["support"]["surveys"]=int(d.survey_id.nunique())
        f["transfer"]=transfer(d,cols) if include_transfer else {"status":"NOT_RUN_SENSITIVITY"}
        ans["pairs"][name]=f
    # Descriptive reference comparisons on own support, not pooled controls.
    ufields=["bird","surface","underwater","surface_minus_underwater","logdensity"]
    ans["reference"]={}
    for g in ("D","B","P"):
        q=a[a.guild.isin([g,"N0"])].copy();q["M"]=q.guild.eq(g).astype(int)
        d,s=old.match(q,fields,ufields)
        ans["reference"][g+"_minus_N0"]={"support":s,**stratum_summary(d if d is not None else pd.DataFrame(),ufields)}
    return ans
def main():
    l,bs,m,a=prepare()
    out=dict(status="COMPLETED_EXPLORATORY",admission={k:v for k,v in a.items() if k!="trait_admission"},modes={})
    for mode in ("strict","broad","restricted"):
        z,adm=classify(l,m,mode)
        print("V22_ADMISSION "+json.dumps(dict(mode=mode,admission=adm),default=str,separators=(",",":")),flush=True)
        out["modes"][mode]=dict(admission=adm,main=panel(z,bs,0,mode),shifted=panel(z,bs,.5,mode))
    s=out["modes"]["strict"]
    def passes(p):
        return p["pairs"].get("D_minus_P",{}).get("transfer",{}).get("positive_gate",False)
    out["primary_transfer_gate"]=passes(s["main"]) and passes(s["shifted"])
    out["claim_limit"]="Same-context recorded bird assemblages conditional on positive bird detection; relative composition, not fish abundance, foraging mode, prey-mediated causal facilitation or independent cruises."
    Path("nppsd_guild_v22.json").write_text(json.dumps(out,indent=2,default=str))
    def compact(q):
        return {k:{a:b for a,b in v.items() if a not in ("species_share_deltas",)} for k,v in q.items()}
    log=dict(status=out["status"],admission={k:v for k,v in out["admission"].items() if k not in ("mammal_names","mammal_source_taxonomy")},primary_transfer_gate=out["primary_transfer_gate"],modes={})
    for mode,v in out["modes"].items():
        log["modes"][mode]={"admission":{k:x for k,x in v["admission"].items() if k!="mapped_names"}}
        for grid in ("main","shifted"):
            q=v[grid];z={}
            for k,p in q["pairs"].items():
                z[k]={a:b for a,b in p.items() if a!="species_share_deltas"}
                # Retain complete share vector in artifact, print it once for primary strict panels.
                if mode=="strict" and "species_share_deltas" in p:z[k]["species_share_deltas"]=p["species_share_deltas"]
            log["modes"][mode][grid]=dict(three_group_support=q["three_group_support"],pairs=z,reference=q["reference"])
    print("NPPSD_V22_RESULT "+json.dumps(log,default=str,separators=(",",":")),flush=True)
if __name__=="__main__":main()
