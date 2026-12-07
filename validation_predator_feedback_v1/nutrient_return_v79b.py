"""V79b schema only."""
import json,math,re
from collections import Counter,defaultdict
from pathlib import Path
from protection_v77 import table,raw,RMD,SHAR
from nutrient_return_v79 import SPECS
def classify(v):
    try:
        x=float(v)
        if not math.isfinite(x):return "nonfinite"
        if x<0:return "negative"
        return "valid"
    except ValueError:return "token:"+v
def main():
    a=table(*SPECS["excretion"]);b=table(*SPECS["observations"])
    ex=dict(n=len(a),density_labels=sorted({r["Mysids_L"] for r in a}),cell_counts=dict(Counter(r["Date"]+"|"+r["Mysids_L"] for r in a)),unique_date_dose_rep=len({(r["Date"],r["Mysids_L"],r["Replicate"]) for r in a}),numeric_status={k:dict(Counter(classify(r[k]) for r in a)) for k in ("Mysids_L","P_mgL","NH3N_mgL")})
    fields=("TotalChases","ChasesFromMysids","ChasesFromTurf","StegastesBitesOnFarm","StegastesStrikesAtMysids","StegastesSizeCM","StegastesGroupSize","TerritoryTypeOneOrZero")
    ob=dict(n=len(b),status_counts=dict(Counter(r["TerritoryType"] for r in b)),numeric_status={g:{k:dict(Counter(classify(r[k]) for r in b if r["TerritoryType"]==g)) for k in fields} for g in sorted({r["TerritoryType"] for r in b})},complete_component_rows=0,component_mismatch_ids=[])
    for r in b:
        keys=fields[:3]
        if all(classify(r[k])=="valid" for k in keys):
            ob["complete_component_rows"]+=1
            if float(r[keys[0]])!=float(r[keys[1]])+float(r[keys[2]]):ob["component_mismatch_ids"].append(r["StegastesGroupNumber"])
    lines=raw(RMD,SHAR).splitlines()
    doc=[dict(line=i+1,text=x) for i,x in enumerate(lines) if re.search(r"\+\s*(Date|Replicate|Mysids_L|P_mgL|NH3N_mgL|TerritoryType|ChasesFromMysids|ChasesFromTurf|TotalChases|StegastesStrikesAtMysids|StegastesBitesOnFarm|StegastesSizeCM|StegastesGroupSize):",x)]
    o=dict(status="SOURCE_AUDIT_ONLY",excretion=ex,observations=ob,codebook=doc)
    p=Path("predator_v79b_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V79B_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
