"""V82b exact source key and numeric admissibility audit only."""
import json,math
from pathlib import Path
from collections import Counter,defaultdict
from resource_conversion_v82 import load,U1,H1,U2,H2
def kind(x):
    try:
        v=float(x)
        return "negative" if v<0 else "valid" if math.isfinite(v) else "nonfinite"
    except Exception:return "token:"+x
def main():
    a=load(U1,H1,512);b=load(U2,H2,54)
    c=Counter((r["Trial"],r["Cage"]) for r in a)
    cells=Counter((r["Trial"],r["Treatment"],r["N"]) for r in a)
    valid=Counter((r["Trial"],r["Treatment"],r["N"]) for r in a if kind(r["Dry_weight"])=="valid")
    gal=dict(keys=len(c),duplicate_keys={ "|".join(k):v for k,v in c.items() if v>1},N_labels=sorted({r["N"] for r in a}),treatment_labels=sorted({r["Treatment"] for r in a}),cells={"|".join(k):v for k,v in sorted(cells.items())},valid_cells={"|".join(k):v for k,v in sorted(valid.items())},numeric={k:dict(Counter(kind(r[k]) for r in a)) for k in ("Dry_weight","Foil_cup_weight","Sample_and_foil_cup_weight")})
    ti=dict(cells={"|".join(k):v for k,v in sorted(Counter((r["species"],r["treatment"],r["date"],r["station"]) for r in b).items())},numeric=dict(Counter(kind(r["d15N"]) for r in b)),pre_by_species=dict(Counter(r["species"] for r in b if r["treatment"]=="pre")),treatment_by_station={k:sorted({r["treatment"] for r in b if r["station"]==k}) for k in sorted({r["station"] for r in b})})
    o=dict(status="SOURCE_ONLY",galapagos=gal,tidepool=ti)
    p=Path("predator_v82b_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2))
    print("V82B_RESULT "+json.dumps(o,separators=(",",":")),flush=True)
if __name__=="__main__":main()
