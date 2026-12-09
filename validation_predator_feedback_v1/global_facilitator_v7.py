"""Verified global waterbird disturbance-feeding documented role overlap."""
import json,random,itertools,math
from pathlib import Path
from collections import defaultdict,Counter
from macro_schema_v6 import source
import numpy as np
MISSING={"","NA","N/A","None","Unknown","unknown","nan"}
def good(x):return x not in MISSING
def clean(r):return {k:str(v).strip() for k,v in r.items()}
def rarefy(rows,level):
    g={q:defaultdict(set) for q in ("fish","mammal")}
    for r in rows:g[r["guild"]][r["citation"]].add(r[level])
    n=min(map(len,g.values()));a=list(g["fish"].values());b=list(g["mammal"].values())
    if n<2:return dict(status="SOURCE_SUPPORT_STOP",fish_citations=len(a),mammal_citations=len(b))
    rng=random.Random(20261206);v=[]
    for i in range(10000):
        x=set().union(*rng.sample(a,n));y=set().union(*rng.sample(b,n))
        v.append([len(x),len(y),len(x&y),len(x&y)/len(x|y)])
    z=np.array(v,dtype=float)
    return dict(status="DESCRIPTIVE",citations_per_guild=n,fish_citations=len(a),mammal_citations=len(b),means=dict(zip(("fish_breadth","mammal_breadth","shared","Jaccard"),z.mean(0).tolist())),intervals=dict(zip(("fish_breadth","mammal_breadth","shared","Jaccard"),np.quantile(z,[.025,.975],axis=0).T.tolist())))
def metrics(rows,level):
    g={q:[r for r in rows if r["guild"]==q] for q in ("fish","mammal")}
    sets={k:{r[level] for r in z} for k,z in g.items()}
    a,b=sets["fish"],sets["mammal"];shared=a&b
    def support(s):
        p={q:[r for r in rows if r[level]==s and r["guild"]==q] for q in g}
        same=[];diff=[];cross=[]
        for f,m in itertools.product(p["fish"],p["mammal"]):
            if good(f["realm"]) and good(m["realm"]):
                if f["realm"]==m["realm"]:
                    same.append(f["realm"])
                    if f["citation"]!=m["citation"]:diff.append(f["realm"])
                elif f["citation"]!=m["citation"]:cross.append((f["realm"],m["realm"]))
        return dict(name=s,same_realms=sorted(set(same)),distinct_citation_same_realms=sorted(set(diff)),distinct_citation_other_realm=sorted(set(cross)))
    ss=[support(s) for s in sorted(shared)]
    return dict(fish_species=len(a),mammal_species=len(b),both=len(shared),union=len(a|b),jaccard=len(shared)/len(a|b) if a|b else None,shared_same_realm=sum(bool(s["same_realms"]) for s in ss),shared_same_realm_distinct_citation=sum(bool(s["distinct_citation_same_realms"]) for s in ss),shared_other_realm_distinct_citation=sum(bool(s["distinct_citation_other_realm"]) for s in ss),shared_details=ss,guilds={q:dict(records=len(z),citations=len({r["citation"] for r in z}),facilitator_species=len({r["disturbing_sp"] for r in z}),bird_facilitator_pairs=len({(r[level],r["disturbing_sp"]) for r in z})) for q,z in g.items()})
def panel(rr,habitats):
    raw=[];stop=Counter()
    for r in rr:
        if r["habitat"] not in habitats:continue
        guild=None
        if r["disturbance"]=="fish" and r["class_ds"] in ("Actinopterygii","Chondrichthyes"):guild="fish"
        if r["disturbance"]=="aquatic mammal" and r["class_ds"]=="Mammalia":guild="mammal"
        if guild is None:continue
        if r["diet_rs"]!="piscivore" or r["diet_ds"]!="piscivore":stop["NOT_BOTH_PISCIVORE"]+=1;continue
        if not all(good(r[k]) for k in ("citation","responding_sp","family_rs","disturbing_sp")):stop["MISSING_ID"]+=1;continue
        raw.append(dict(r,guild=guild))
    keys=("citation","realm","habitat","responding_sp","disturbing_sp","guild")
    rows=list({tuple(r[k] for k in keys):r for r in raw}.values())
    by=defaultdict(list)
    for r in rows:
        if good(r["realm"]):by[r["realm"]].append(r)
    d={}
    for k,v in sorted(by.items()):
        z=metrics(v,"responding_sp");z["rarefaction"]=rarefy(v,"responding_sp");d[k]=z
    return dict(habitats=habitats,raw=len(raw),unique=len(rows),excluded=dict(stop),missing_realm=sum(not good(r["realm"]) for r in rows),species=metrics(rows,"responding_sp"),families=metrics(rows,"family_rs"),realms=d,rarefaction_admitted_realms=sum(z["rarefaction"]["status"]=="DESCRIPTIVE" for z in d.values()))
def main():
    rr=[clean(r) for r in source()];assert len(rr)==2103 and len({r["citation"] for r in rr})==327
    out=dict(status="COMPLETED_DESCRIPTIVE",source_rows=len(rr),primary=panel(rr,["marine"]),coastal_sensitivity=panel(rr,["marine","coastal"]),inland_diagnostic=panel(rr,["freshwater","wetland"]),claim_limit="Literature-recorded associations conditional on sampled citations and taxonomic labels, not species dependence, true absences, actual prey school observations or causal facilitation.")
    Path("global_facilitator_overlap_v7.json").write_text(json.dumps(out,indent=2))
    print("GLOBAL_FACILITATOR_RESULT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
