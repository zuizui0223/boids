"""Capture-only secondary panel; no earlier fits rerun."""
import hashlib,json
from pathlib import Path
from aquatic_functional_response_20261208 import download,csvrows,H,FILES,panel
NAME="Portalier_et_al_2021_Predator_Prey_Interactions.csv"
def main():
    b,meta=download(NAME,FILES[NAME])
    assert hashlib.sha256(b).hexdigest()=="5615e83d2529b3c39159f04c9dc14ccab3948c26b874849d3c112c88552ad3ff"
    h,r=csvrows(b);assert h==H and len(r)==482
    assert sum(x["predation.trait"]=="capture.probability" and x["trait.unit"]=="dimensionless" for x in r)==76
    p=panel(r,{"capture.probability"},{"dimensionless"},True)
    o=dict(status=p["status"],source=meta,analysis=p,no_prior_refits=True)
    path=Path("predator_aquatic_capture_results");path.mkdir(exist_ok=False);(path/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("CAPTURE_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
