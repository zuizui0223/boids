"""V70 stratified held-out escalation diagnostic."""
import hashlib,json,math
from collections import Counter,defaultdict
from statistics import mean
from pathlib import Path
import numpy as np
from scipy.special import expit
from independent_v38_source import get
from cattano_v39 import sheets
from fish_allocation_v65 import logfit
from shoal_transfer_v45 import summary
URL="https://media.springernature.com/original/springer-static/esm/art%3A10.1186%2Fs12862-023-02117-x/MediaObjects/12862_2023_2117_MOESM3_ESM.xlsx"
SHA="8872084feefd77350a0ee41fb1d03e98cc9aad159e692d8d8fdfe01ffee84331"
def integer(s):
    v=float(s);assert math.isfinite(v) and v>=0 and v.is_integer();return int(v)
def load():
    b=get(URL,4*1024**2);assert len(b)==28389 and hashlib.sha256(b).hexdigest()==SHA
    sh=sheets(b)
    a=sh["Sheet 6"][1];c=sh["Sheet 7"][1]
    assert [a[0][k] for k in "ABCDEFG"]==["ColonyPairID","Year","Season","PrefeedingTreatment","FoodValue","LevelOfCompromise","WorkerNumber"]
    assert [c[0][k] for k in "ABCDEFGH"]==["ColonyPairID","Year","Season","FoodValue","WorkerNumber","NumberOfGrapplingAnts","NumberOfNotGrapplingAnts","Rate"]
    a,c=a[1:],c[1:];assert len(a)==55 and len(c)==18
    assert len({r["A"] for r in a})==55 and len({r["A"] for r in c})==18
    matched={r["A"]:r for r in c};assert set(matched)<{r["A"] for r in a}
    rows=[];rate_errors=[]
    for r in a:
        id=r["A"];yr=r["B"];se=r["C"];value=r["E"];w=integer(r["G"]);comp=integer(r["F"])
        assert yr in ("2019-2020","2020-2021") and se in ("Early","Late") and value in ("High","Low") and comp in (0,1,2)
        assert r["D"]==("honey" if value=="High" else "tuna")
        esc=int(id in matched);g=0
        if esc:
            v=matched[id];assert (v["B"],v["C"],v["D"],integer(v["E"]))==(yr,se,value,w)
            g=integer(v["F"]);ng=integer(v["G"]);assert g>0 and g+ng==w and w>0
            er=abs(float(v["H"])-g/w);rate_errors.append(er)
        x=dict(year=int(yr=="2020-2021"),late=int(se=="Late"),comp1=int(comp==1),comp2=int(comp==2),workers=math.log1p(w),high=int(value=="High"))
        rows.append(dict(g=yr+"_"+se,y=esc,features=x,id=id,worker=w,grapplers=g,value=value))
    assert sum(r["y"] for r in rows)==18
    return rows,dict(pairs=len(rows),escalated=sum(r["y"] for r in rows),max_reported_rate_error=max(rate_errors),rate_errors_over_1e_6=sum(v>1e-6 for v in rate_errors))
def evaluate(rows):
    groups=sorted(set(r["g"] for r in rows));d={g:{} for g in groups}
    for g in groups:
        for v in ("High","Low"):
            a=[r for r in rows if r["g"]==g and r["value"]==v]
            d[g][v]=dict(n=len(a),escalated=sum(r["y"] for r in a),mean_workers=mean(r["worker"] for r in a) if a else None,mean_grapplers=mean(r["grapplers"] for r in a) if a else None,risk=mean(r["y"] for r in a) if a else None)
    desc={}
    for k in ("mean_workers","mean_grapplers","risk"):
        v={g:d[g]["High"][k]-d[g]["Low"][k] for g in groups if d[g]["High"]["n"] and d[g]["Low"]["n"]}
        desc[k]=summary(v) if len(v)>1 else dict(by_group=v)
    out=dict(groups=groups,stratum_counts=d,descriptive=desc)
    if len(groups)<4 or any(sum(v["n"] for v in d[g].values())<5 or min(v["n"] for v in d[g].values())<1 for g in groups):return dict(out,status="SUPPORT_STOP",reason="stratum support",gate=False)
    S=["year","late","comp1","comp2"];M={"S":S,"N":S+["workers"],"V":S+["high"],"NV":S+["workers","high"]};pairs=[("N","NV"),("S","V"),("S","N"),("S","NV"),("V","NV")];results={};errors=[]
    for lam in (.001,.01,.1):
        loss={m:{} for m in M};brier={m:{} for m in M};coef={m:{} for m in M}
        for g in groups:
            tr=[r for r in rows if r["g"]!=g];te=[r for r in rows if r["g"]==g]
            assert len({r["y"] for r in tr})==2
            y=np.array([r["y"] for r in te],float)
            for m,cols in M.items():
                f,b,e=logfit(tr,cols,lam);z=np.array([f(r) for r in te]);errors.append(e)
                loss[m][g]=float(np.mean(np.logaddexp(0,z)-y*z));brier[m][g]=float(np.mean((expit(z)-y)**2));coef[m][g]=dict(zip(cols,b))
        contrasts={a+"-"+b:summary({g:loss[a][g]-loss[b][g] for g in groups}) for a,b in pairs}
        for a,b in pairs:assert abs(contrasts[a+"-"+b]["mean"]-(mean(loss[a].values())-mean(loss[b].values())))<1e-10
        results[str(lam)]=dict(logloss={m:mean(v.values()) for m,v in loss.items()},brier={m:mean(v.values()) for m,v in brier.items()},contrasts=contrasts,coefficients=coef,positive_high=sum(v["high"]>0 for v in coef["NV"].values()))
    q=results["0.01"]["contrasts"]["N-NV"];gate=all(v["contrasts"]["N-NV"]["mean"]>0 for v in results.values()) and q["positive"]>=math.ceil(.75*len(groups)) and q["omission_range"][0]>0
    return dict(out,status="COMPLETE",gate=gate,results=results,max_gradient=max(errors))
def main():
    # Known positive slope and sign check on separate synthetic rows.
    tr=[dict(g=str(i),y=int(i>=2),features={"x":i}) for i in range(4)];f,b,e=logfit(tr,["x"],.01);assert b[0]>0 and f(tr[0])<0<f(tr[-1])
    rows,audit=load();out=dict(status="COMPLETE_DESCRIPTIVE",synthetic="PASS",sha256=SHA,audit=audit,analysis=evaluate(rows))
    p=Path("predator_v70_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V70_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
