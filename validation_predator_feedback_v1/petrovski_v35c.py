"""V35b frozen matched encounter summaries, standard library only."""
import csv,hashlib,io,json,math,re,urllib.request
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
URL="https://zenodo.org/records/8245099/files/Prey_captures_summary_Nov_2022.csv?download=1"
SHA="9b6043a20b6a0e0d5ce7adbb52b6deb0bfbc451c27d2eb77b1f8aa031a652357"
def norm(v):return " ".join(re.sub(r"[-_]+"," ",v.strip().lower()).split())
FISH=set(map(norm,["anchovy","southern anchovy","pilchard","australian pilchard","sprat","sandy sprat","juvenile clupeoid","juvenile clupeoids","juvenile clupeiformes","juvenile clupeiform","larval fish","bellowsfish","bellows fish"]))
SCHOOL=set(map(norm,["school","schooling","school low density","school med density","school medium density","school high density","school low","school med","school medium","school high"]))
def state(v):
    n=norm(v)
    if n in SCHOOL or n in ("school low density (sl)","school med density (sm)","school high density (sh)"):return "school"
    if n in ("single","solitary"):return "single"
    try:
        a=float(n)
        if a==1:return "single"
        if a in (2,3,4,5):return "intermediate"
    except ValueError:pass
    return "unrecognized"
def aggregate(groups,minimum):
    out=[]
    for (bird,prey),g in sorted(groups.items()):
        if min(len(g["school"]),len(g["single"]))<minimum:continue
        a,b=g["school"],g["single"]
        out.append(dict(bird=bird,prey=prey,school=len(a),single=len(b),
            differences={k:mean(x[k] for x in a)-mean(x[k] for x in b) for k in a[0]}))
    by=defaultdict(list)
    for x in out:by[x["bird"]].append(x["differences"])
    if not out:return dict(strata=[],n_birds=0,gate=False,results={})
    keys=out[0]["differences"]
    per={bird:{k:mean(x[k] for x in z) for k in keys} for bird,z in by.items()}
    result={}
    for k in keys:
        v=[p[k] for p in per.values()]
        loo=[mean(v[:i]+v[i+1:]) for i in range(len(v))] if len(v)>1 else []
        result[k]=dict(mean=mean(v),positive=sum(z>0 for z in v),negative=sum(z<0 for z in v),zero=sum(z==0 for z in v),
                       omission_range=[min(loo),max(loo)] if loo else None)
    return dict(strata=out,n_birds=len(per),gate=len(per)>=5,by_bird=per,results=result)
def main():
    with urllib.request.urlopen(URL,timeout=40) as r:b=r.read(319551)
    assert len(b)==319550 and hashlib.sha256(b).hexdigest()==SHA and hashlib.md5(b).hexdigest()=="6cdfd16f74640b07ce4b5e4b5465f159"
    rows=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
    assert len(rows)==2078 and all(None not in r and all(v is not None for v in r.values()) for r in rows)
    cols=["id2","Colony","Prey.type2","Prey.abundance","Strike","Handling","Chase.strike.time.sec","Handling.time.sec","Total.Foraging.time.sec"]
    assert all(c in rows[0] for c in cols)
    colony=Counter(norm(x["Colony"]) for x in rows)
    assert set(colony)<={"gi","gabo island","lb","london bridge"} and len(colony)==2
    gi=[x for x in rows if norm(x["Colony"]) in ("gi","gabo island")]
    assert gi and len(gi)<len(rows)
    # Eligibility uses source labels and observed strike; no outcome filtering.
    prey_counts=Counter(x["Prey.type2"] for x in gi);abundance_counts=Counter(x["Prey.abundance"] for x in gi)
    groups=defaultdict(lambda:{"school":[],"single":[]})
    exclusions=Counter();handling_counts=Counter();n_eligible=0
    for x in gi:
        assert x["id2"].strip()
        if norm(x["Prey.type2"]) not in FISH:exclusions["noneligible_prey"]+=1;continue
        s=state(x["Prey.abundance"])
        if s not in ("school","single"):exclusions[s]+=1;continue
        strike,handling,approach,ht,total=[float(x[k]) for k in cols[4:]]
        assert all(math.isfinite(v) and v>=0 for v in (strike,handling,approach,ht,total))
        assert strike.is_integer() and handling.is_integer()
        if strike==0:exclusions["no_strike_annotation"]+=1;continue
        handling_counts[str(int(handling>0))]+=1;n_eligible+=1
        groups[(x["id2"],x["Prey.type2"])][s].append({"log_approach":math.log1p(approach),"approach_seconds":approach,"handling_observed":float(handling>0),"log_handling":math.log1p(ht),"log_total":math.log1p(total)})
    assert n_eligible+sum(exclusions.values())==len(gi)
    pri=aggregate(groups,2);sens=aggregate(groups,1)
    out=dict(status="COMPLETE" if pri["gate"] else "SUPPORT_STOP",sha256=SHA,source_rows=len(rows),source_id_labels=len({r["id2"] for r in rows}),colony_counts=dict(colony),gi_rows=len(gi),gi_ids=len({r["id2"] for r in gi}),gi_prey_labels=dict(prey_counts),gi_abundance_labels=dict(abundance_counts),exclusions=dict(exclusions),eligible_rows=n_eligible,handling_annotation_counts=dict(handling_counts),primary=pri,sensitivity=sens)
    p=Path("petrovski_v35c_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V35C_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
