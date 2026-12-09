"""V79 separate dose response and host-cost proxy panels, hash-pinned."""
import math,json
from collections import Counter,defaultdict
from statistics import mean
from pathlib import Path
from protection_v77 import table,count,describe
from shoal_transfer_v45 import fit,summary
SPECS={
"excretion":("CBC2018_ExcretionExperiment_data.csv","77fa8611137638ce815243e0b358eba72b54ebcd254702a691940987511afa29"),
"observations":("CBC2018_Observations_data.csv","769ea3a98e2c3f0d3a1502ee0de80e6e6baae4df77d0f07e385113cb5c1d9504"),
"condition":("CBC2018_FishBodyCondition_data.csv","5c6364047e189a0121454d84371d87be0d44e86979f77ee8a8b1092a24305cbe")}
def number(v,positive=False):
    x=float(v);assert math.isfinite(x) and (x>0 if positive else x>=0);return x
def excretion(a):
    assert len(a)==90 and len({(r["Date"],r["Mysids_L"],r["Replicate"]) for r in a})==90
    cells=defaultdict(list)
    for r in a:
        d=count(r["Mysids_L"]);assert d in (0,100,200)
        cells[r["Date"],d].append({k:number(r[k]) for k in ("P_mgL","NH3N_mgL")})
    dates=sorted({g for g,_ in cells});assert len(dates)==6 and len(cells)==18 and all(len(x)==5 for x in cells.values())
    results={}
    for k in ("P_mgL","NH3N_mgL"):
        means={g:{str(d):mean(r[k] for r in cells[g,d]) for d in (0,100,200)} for g in dates}
        contrasts={key:describe({g:fn(v) for g,v in means.items()}) for key,fn in (
            ("first",lambda v:v["100"]-v["0"]),("second",lambda v:v["200"]-v["100"]),
            ("total",lambda v:v["200"]-v["0"]),("curvature",lambda v:v["200"]-2*v["100"]+v["0"]))}
        monotone=all(contrasts[x]["positive"]==6 and contrasts[x]["omission_range"][0]>0 for x in ("first","second"))
        loss={m:{} for m in ("I","L","C")};prediction={}
        for g in dates:
            train={d:mean(r[k] for j in dates if j!=g for r in cells[j,d]) for d in (0,100,200)}
            intercept=mean(train.values());slope=(train[200]-train[0])/2
            ps={"I":{d:intercept for d in train},"L":{d:intercept+slope*(d/100-1) for d in train},"C":train};prediction[g]=ps
            for m,p in ps.items():loss[m][g]=mean((r[k]-p[d])**2 for d in (0,100,200) for r in cells[g,d])
        gains={x+"-"+y:summary({g:loss[x][g]-loss[y][g] for g in dates}) for x,y in (("I","L"),("I","C"),("L","C"))}
        z=gains["L-C"];gate=z["positive"]>=4 and z["omission_range"][0]>0
        results[k]=dict(means_by_date=means,pooled_means={str(d):mean(r[k] for g in dates for r in cells[g,d]) for d in (0,100,200)},contrasts=contrasts,monotone_gate=monotone,mse={m:mean(v.values()) for m,v in loss.items()},mse_by_date=loss,predictions=prediction,gains=gains,curvature_prediction_gate=gate)
    return dict(status="COMPLETE",dates=dates,containers=90,results=results)
def observe(a):
    assert len(a)==60 and len({r["StegastesGroupNumber"] for r in a})==60
    rr=[];mismatch=[]
    fields=("TotalChases","ChasesFromMysids","ChasesFromTurf","StegastesBitesOnFarm","StegastesStrikesAtMysids")
    for r in a:
        g=r["TerritoryType"];assert g in ("Mysids","NoMysids") and count(r["TerritoryTypeOneOrZero"])==int(g=="Mysids")
        q={k:count(r[k]) for k in fields}
        if q["TotalChases"]!=q["ChasesFromMysids"]+q["ChasesFromTurf"]:mismatch.append(dict(id=r["StegastesGroupNumber"],counts=q))
        size=number(r["StegastesSizeCM"],True);n=count(r["StegastesGroupSize"]);assert n>=1
        rr.append(dict(q,status=g,cell=str(n)+"_"+str(sum(size>=v for v in (7,9))),id=r["StegastesGroupNumber"]))
    assert Counter(x["status"] for x in rr)=={"Mysids":30,"NoMysids":30}
    def panel(x):
        v={g:{k:mean(r[k] for r in x if r["status"]==g) for k in fields} for g in ("Mysids","NoMysids")}
        diff={k:v["Mysids"][k]-v["NoMysids"][k] for k in fields}
        if not mismatch:assert abs(diff["TotalChases"]-diff["ChasesFromMysids"]-diff["ChasesFromTurf"])<1e-10
        return dict(means=v,difference=diff)
    pooled=panel(rr);cells={}
    for g in sorted({r["cell"] for r in rr}):
        x=[r for r in rr if r["cell"]==g];n=Counter(r["status"] for r in x)
        cells[g]=dict(counts=dict(n),eligible=all(n[t]>=3 for t in ("Mysids","NoMysids")))
        if cells[g]["eligible"]:cells[g].update(panel(x))
    eligible=[v for v in cells.values() if v["eligible"]]
    return dict(status="COMPLETE",n=60,component_mismatches=mismatch,pooled=pooled,cells=cells,eligible_cells=len(eligible),equal_cell_difference={k:mean(v["difference"][k] for v in eligible) for k in fields} if eligible else None,matched_n=sum(sum(v["counts"].values()) for v in eligible))
def condition(a):
    assert len(a)==60 and len({r["Fish"] for r in a})==60
    rr=[]
    for r in a:
        g=r["TerritoryType"];assert g in ("Mysid","NoMysids")
        h=int(g=="Mysid");assert count(r["TerritoryTypeYesOrNo"])==h
        sl=number(r["SL"],True);tw=number(r["TW"],True);lw=number(r["LW"],True);assert lw<tw
        y=number(r["HSI"]);z=100*lw/tw
        rr.append(dict(id=r["Fish"],date=r["Date"],host=h,sl=sl,y=y,z=z,delta=y-z))
    assert Counter(r["host"] for r in rr)=={0:30,1:30}
    dates=sorted({r["date"] for r in rr});assert len(dates)==5
    def panel(a):
        out={}
        for h in (0,1):
            v=[r for r in a if r["host"]==h];out[str(h)]=dict(n=len(v),**{k:mean(r[k] for r in v) if v else None for k in ("y","z","sl")})
        return out
    by={g:panel([r for r in rr if r["date"]==g]) for g in dates};pooled=panel(rr);eligible=[g for g,v in by.items() if min(x["n"] for x in v.values())>=3]
    out=dict(status="SUPPORT_STOP",pooled=pooled,date_counts=by,eligible_dates=eligible,HSI_audit=dict(max_abs_error=max(abs(r["delta"]) for r in rr),n_abs_error_gt_point0051=sum(abs(r["delta"])>.0051 for r in rr),mean_error=mean(r["delta"] for r in rr)))
    if len(eligible)<3:return out
    contrasts={k:describe({g:by[g]["1"][k]-by[g]["0"][k] for g in eligible}) for k in ("y","z")}
    a=[(r["date"],r["y"],dict(logSL=math.log(r["sl"]),host=r["host"])) for r in rr if r["date"] in eligible]
    results={}
    for lam in (.001,.01,.1):
        loss={m:{} for m in ("B","BH")};coef={};errors=[]
        for g in eligible:
            tr=[r for r in a if r[0]!=g];te=[r for r in a if r[0]==g]
            for m,c in (("B",["logSL"]),("BH",["logSL","host"])):
                f,b,e=fit(tr,c,lam);errors.append(e)
                loss[m][g]=mean((f(x)-y)**2 for _,y,x in te)
                if m=="BH":coef[g]=b[-1]
        results[str(lam)]=dict(mse={m:mean(v.values()) for m,v in loss.items()},gain=summary({g:loss["B"][g]-loss["BH"][g] for g in eligible}),host_coef=coef,max_normal_eq_error=max(errors))
    q=results["0.01"]["gain"];gate=all(v["gain"]["mean"]>0 for v in results.values()) and q["positive"]>=math.ceil(2*len(eligible)/3) and q["omission_range"][0]>0
    return dict(out,status="COMPLETE",contrasts=contrasts,model_n=len(a),gate=gate,results=results)
def main():
    panels={}
    for k,f in (("excretion",excretion),("observations",observe),("condition",condition)):
        try:panels[k]=f(table(*SPECS[k]))
        except Exception as e:panels[k]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    o=dict(status="COMPLETE_WITH_PANEL_GATES",panels=panels)
    p=Path("predator_v79_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V79_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
