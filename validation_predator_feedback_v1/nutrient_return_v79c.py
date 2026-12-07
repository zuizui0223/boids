"""V79c distinct equal-cell estimand and recorded common-endpoint accounting."""
import math,json
from collections import Counter,defaultdict
from statistics import mean
from pathlib import Path
from nutrient_return_v79 import SPECS,number
from protection_v77 import table,count,describe
from shoal_transfer_v45 import summary
def excretion(a):
    assert len(a)==90 and len({(r["Date"],r["Mysids_L"],r["Replicate"]) for r in a})==90
    cells=defaultdict(list)
    for r in a:
        d=count(r["Mysids_L"]);assert d in (0,100,200)
        cells[r["Date"],d].append({k:number(r[k]) for k in ("P_mgL","NH3N_mgL")})
    dates=sorted({g for g,_ in cells});assert len(dates)==6 and len(cells)==18 and all(4<=len(x)<=6 for x in cells.values())
    results={}
    for k in ("P_mgL","NH3N_mgL"):
        means={g:{str(d):mean(r[k] for r in cells[g,d]) for d in (0,100,200)} for g in dates}
        contrasts={key:describe({g:fn(v) for g,v in means.items()}) for key,fn in (
            ("first",lambda v:v["100"]-v["0"]),("second",lambda v:v["200"]-v["100"]),
            ("total",lambda v:v["200"]-v["0"]),("curvature",lambda v:v["200"]-2*v["100"]+v["0"]))}
        mono=all(contrasts[x]["positive"]==6 and contrasts[x]["omission_range"][0]>0 for x in ("first","second"))
        loss={m:{} for m in ("I","L","C")};prediction={}
        for g in dates:
            train={d:mean(means[j][str(d)] for j in dates if j!=g) for d in (0,100,200)}
            intercept=mean(train.values());slope=(train[200]-train[0])/2
            ps={"I":{d:intercept for d in train},"L":{d:intercept+slope*(d/100-1) for d in train},"C":train};prediction[g]=ps
            for m,p in ps.items():loss[m][g]=mean(mean((r[k]-p[d])**2 for r in cells[g,d]) for d in (0,100,200))
        gains={x+"-"+y:summary({g:loss[x][g]-loss[y][g] for g in dates}) for x,y in (("I","L"),("I","C"),("L","C"))}
        z=gains["L-C"];gate=z["positive"]>=4 and z["omission_range"][0]>0
        results[k]=dict(means_by_date=means,equal_date_means={str(d):mean(means[g][str(d)] for g in dates) for d in (0,100,200)},pooled_means={str(d):mean(r[k] for g in dates for r in cells[g,d]) for d in (0,100,200)},contrasts=contrasts,monotone_gate=mono,mse={m:mean(v.values()) for m,v in loss.items()},mse_by_date=loss,predictions=prediction,gains=gains,curvature_prediction_gate=gate)
    return dict(status="COMPLETE_NEW_ESTIMAND",dates=dates,containers=90,cell_counts={g:{str(d):len(cells[g,d]) for d in (0,100,200)} for g in dates},results=results)
def observations(a):
    assert len(a)==60 and len({r["StegastesGroupNumber"] for r in a})==60
    rr=[];mismatch=[];host_mysid=[];host_strike=[]
    fields=("TotalChases","ChasesFromTurf","StegastesBitesOnFarm","ResidualChases")
    for r in a:
        g=r["TerritoryType"];assert g in ("Mysids","NoMysids") and count(r["TerritoryTypeOneOrZero"])==int(g=="Mysids")
        q={k:count(r[k]) for k in fields[:3]};q["ResidualChases"]=q["TotalChases"]-q["ChasesFromTurf"]
        assert q["ResidualChases"]>=0
        if g=="Mysids":
            host_mysid.append(count(r["ChasesFromMysids"]));host_strike.append(count(r["StegastesStrikesAtMysids"]))
            if q["ResidualChases"]!=host_mysid[-1]:mismatch.append(r["StegastesGroupNumber"])
        else:assert r["ChasesFromMysids"]==r["StegastesStrikesAtMysids"]=="na"
        s=number(r["StegastesSizeCM"],True);n=count(r["StegastesGroupSize"]);assert n>=1
        rr.append(dict(q,status=g,cell=str(n)+"_"+str(sum(s>=v for v in (7,9))),id=r["StegastesGroupNumber"]))
    assert Counter(r["status"] for r in rr)=={"Mysids":30,"NoMysids":30}
    def panel(x):
        v={g:{k:mean(r[k] for r in x if r["status"]==g) for k in fields} for g in ("Mysids","NoMysids")}
        diff={k:v["Mysids"][k]-v["NoMysids"][k] for k in fields}
        assert abs(diff["TotalChases"]-diff["ChasesFromTurf"]-diff["ResidualChases"])<1e-10
        return dict(means=v,difference=diff)
    pooled=panel(rr);cells={}
    for g in sorted({r["cell"] for r in rr}):
        x=[r for r in rr if r["cell"]==g];n=Counter(r["status"] for r in x)
        cells[g]=dict(counts=dict(n),eligible=all(n[t]>=3 for t in ("Mysids","NoMysids")))
        if cells[g]["eligible"]:cells[g].update(panel(x))
    eligible=[v for v in cells.values() if v["eligible"]]
    return dict(status="COMPLETE_COMMON_ENDPOINTS",n=60,host_component_mismatch=mismatch,host_recorded_swarm_chase_mean=mean(host_mysid),host_recorded_mysid_strike_mean=mean(host_strike),nonhost_nonzero_residual=sum(r["ResidualChases"]!=0 for r in rr if r["status"]=="NoMysids"),pooled=pooled,cells=cells,eligible_cells=len(eligible),equal_cell_difference={k:mean(v["difference"][k] for v in eligible) for k in fields} if eligible else None,matched_n=sum(sum(v["counts"].values()) for v in eligible))
def main():
    panels={}
    for k,f in (("excretion",excretion),("observations",observations)):
        try:panels[k]=f(table(*SPECS[k]))
        except Exception as e:panels[k]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    o=dict(status="COMPLETE_WITH_PANEL_GATES",prior_V79_stops_preserved=True,HSI_rerun=False,panels=panels)
    p=Path("predator_v79c_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V79C_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
