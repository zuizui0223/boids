"""V71 nutritional state and worker attendance; no cross-sheet ID linkage."""
import hashlib,json,math
from collections import Counter
from pathlib import Path
from statistics import mean
from independent_v38_source import get
from cattano_v39 import sheets
from shoal_transfer_v45 import fit,summary
URL="https://media.springernature.com/original/springer-static/esm/art%3A10.1186%2Fs12862-023-02117-x/MediaObjects/12862_2023_2117_MOESM3_ESM.xlsx"
SHA="8872084feefd77350a0ee41fb1d03e98cc9aad159e692d8d8fdfe01ffee84331"
def parse(sh):
    a=sh[" Sheet 3"][1];b=sh["Sheet 6"][1]
    assert [a[0][k] for k in "ABCDEF"]==["ColonyID","Year","Season","PrefeedingTreatment","TestingTreatment","NumberOfAnts"]
    assert [b[0][k] for k in "ABCDEFG"]==["ColonyPairID","Year","Season","PrefeedingTreatment","FoodValue","LevelOfCompromise","WorkerNumber"]
    a,b=a[1:],b[1:];assert len(a)==140 and len(b)==55
    assert len({r["A"] for r in a})==140 and len({r["A"] for r in b})==55
    out={"uncontested_tuna":[],"uncontested_honey":[],"contested_tuna":[]}
    for name,rows in (("uncontested",a),("contested",b)):
        for r in rows:
            year,season,pre=r["B"],r["C"],r["D"].lower()
            assert year in ("2019-2020","2020-2021") and season in ("Early","Late") and pre in ("honey","tuna")
            g=year+"_"+season
            if name=="uncontested":
                food=r["E"].lower();assert food in ("honey","tuna");w=float(r["F"])
            else:
                food="tuna";assert r["E"]==("High" if pre=="honey" else "Low");w=float(r["G"]);assert w.is_integer()
            assert math.isfinite(w) and w>=0
            out[name+"_"+food].append((g,math.log1p(w),dict(year=int(year=="2020-2021"),late=int(season=="Late"),H=int(pre=="honey"),raw=w)))
    assert [len(out[k]) for k in out]==[70,70,55]
    return out
def evaluate(a):
    groups=sorted({g for g,_,_ in a});d={}
    for g in groups:
        d[g]={}
        for h in (0,1):
            r=[(y,x) for k,y,x in a if k==g and x["H"]==h]
            d[g][str(h)]=dict(n=len(r),logmean=mean(y for y,_ in r) if r else None,rawmean=mean(x["raw"] for _,x in r) if r else None)
    o=dict(n=len(a),groups=groups,by_stratum=d)
    if len(groups)!=4 or any(sum(v["n"] for v in z.values())<5 or min(v["n"] for v in z.values())==0 for z in d.values()):
        return dict(o,status="SUPPORT_STOP",gate=False)
    contrast={g:d[g]["1"]["logmean"]-d[g]["0"]["logmean"] for g in groups}
    result={};errs=[]
    for lam in (.001,.01,.1):
        losses={"B":{},"BH":{}};coef={}
        for g in groups:
            tr=[r for r in a if r[0]!=g];te=[r for r in a if r[0]==g]
            for m,cols in (("B",["year","late"]),("BH",["year","late","H"])):
                f,b,e=fit(tr,cols,lam);errs.append(e)
                losses[m][g]=mean((f(x)-y)**2 for _,y,x in te)
                if m=="BH":coef[g]=b[-1]
        q=summary({g:losses["B"][g]-losses["BH"][g] for g in groups})
        assert abs(q["mean"]-(mean(losses["B"].values())-mean(losses["BH"].values())))<1e-10
        result[str(lam)]=dict(mse={m:mean(v.values()) for m,v in losses.items()},gain=q,H_coefficients=coef)
    q=result["0.01"]["gain"];gate=all(v["gain"]["mean"]>0 for v in result.values()) and q["positive"]>=3 and q["omission_range"][0]>0
    return dict(o,status="COMPLETE",gate=gate,log_contrast=summary(contrast),results=result,max_normal_eq_error=max(errs))
def main():
    b=get(URL,4*1024**2);assert len(b)==28389 and hashlib.sha256(b).hexdigest()==SHA
    panels={k:evaluate(v) for k,v in parse(sheets(b)).items()}
    a=panels["uncontested_tuna"];h=panels["uncontested_honey"];inter=None
    if a["status"]==h["status"]=="COMPLETE" and a["groups"]==h["groups"]:
        inter=summary({g:a["log_contrast"]["by_group"][g]-h["log_contrast"]["by_group"][g] for g in a["groups"]})
    o=dict(status="COMPLETE_DESCRIPTIVE",sha256=SHA,panels=panels,uncontested_food_specificity=inter)
    p=Path("predator_v71_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V71_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
