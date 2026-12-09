"""Post-result support audit only; no new effect fits or outcome-based regrouping."""
import json,math
from pathlib import Path
from collections import defaultdict,Counter
from salmon_audit_v8 import raw_sources,corrected,s,num,canonical
from salmon_transparency_v9 import admit,block,SPEC
def main():
    rows,ad=admit();prior=json.loads(Path(__file__).with_name("salmon_transparency_v9_receipt.json").read_text())
    assert len(rows)==prior["primary"]["fish"] and sum(r["y"] for r in rows)==prior["primary"]["wounded"]
    assert len({r["id"] for r in rows})==prior["primary"]["hauls"]
    by=defaultdict(list)
    for r in rows:by[block(r,"space")].append(r)
    v=[]
    for k,z in sorted(by.items()):
        v.append(dict(block=list(k),fish=len(z),hauls=len({r["id"] for r in z}),wounds=sum(r["y"] for r in z),wound_hauls=len({r["id"] for r in z if r["y"]}),wound_years=dict(Counter(r["year"] for r in z if r["y"])),lat_range=[min(r["lat"] for r in z),max(r["lat"] for r in z)],lon360_range=[min(r["lon"] for r in z),max(r["lon"] for r in z)]))
    assert {tuple(x["block"]):(x["fish"],x["hauls"],x["wounds"]) for x in v}=={tuple(x["block"]):(x["test"]["fish"],x["test"]["hauls"],x["test"]["wounded"]) for x in prior["primary"]["space"]["heldout"]+prior["primary"]["space"]["stops"]}
    # Independently re-audit all original wound codes, outside analysis cohort too.
    catch,fish,meta=raw_sources();corrected(catch);C={s(x["ID_code"]):x for x in catch}
    ids={x["id"] for x in rows};wids={x["id"] for x in rows if x["y"]}
    strata=defaultdict(lambda:dict(fish=0,hauls=set(),codes=Counter(),exam=Counter(),mammal_record_hauls=set(),years=Counter()))
    for x in fish:
        k=s(x["ID_code"]);y=C[k]
        if s(x["Species"]) not in SPEC or s(x["Gear"])!="Purse_seine" or s(y["Gear"])!="Purse_seine" or s(y["Haul_Effectivness"])!="1_Excellent":continue
        for typ,condition in (("all_four_species_excellent_purse",True),("with_measured_secchi",num(y["Secchi_meters"]) is not None and num(y["Secchi_meters"])>0),("within_admitted_hauls",k in ids),("within_wound_recorded_hauls",k in wids)):
            if not condition:continue
            la,lm,lo,om=[num(y[f]) for f in ("Lat_deg","Lat_min","Long_deg","Long_min")]
            if any(z is None for z in (la,lm,lo,om)) or s(y["Hemisphere"]) not in ("E","W"):g="INVALID_COORD"
            else:g=str((math.floor((la+lm/60)/5),math.floor((((lo+om/60)*(-1 if s(y["Hemisphere"])=="W" else 1))%360)/10)))
            for q in ("all",g):
                d=strata[typ,q];d["fish"]+=1;d["hauls"].add(k);d["codes"][s(x["Injury"])]+=1;d["exam"][s(x["Exam_location"])]+=1
                if s(y["Mammals"]):d["mammal_record_hauls"].add(k)
                if s(x["Injury"])=="Unknown_predator_wound":d["years"][s(y["Year"])]+=1
    a=[]
    for (p,g),d in sorted(strata.items()):
        a.append(dict(panel=p,block=g,fish=d["fish"],hauls=len(d["hauls"]),codes=dict(d["codes"]),exam=dict(d["exam"]),mammal_record_hauls=len(d["mammal_record_hauls"]),wound_year_counts=dict(d["years"])))
    out=dict(status="SUPPORT_AUDIT_ONLY",v9_replay=True,primary_blocks=v,raw_context=a,claim_limit="No new slope fitting; geographic concentration may reflect biological patterns or nonstandard wound recording. Blank is not verified examined negative; mammal blank not absence.")
    Path("salmon_wound_support_v10.json").write_text(json.dumps(out,indent=2))
    print("SALMON_WOUND_SUPPORT_RESULT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
