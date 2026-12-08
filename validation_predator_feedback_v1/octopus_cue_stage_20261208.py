"""Octopus bait and fish-strike information, held-out subject two-stage test."""
import csv,io,hashlib,json,math
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
import numpy as np
from scipy.special import expit
from independent_v38_source import get
from shoal_transfer_v45 import fit,summary
from fish_allocation_v65 import logfit
SHA="55caa023a9107a5b45e811d37042e6ef720b7ce48b5ee243089307f0352fb125"
MD5="bbb61d5fc2e2b397c6e923de7395f99d"
HEADER=["day_dive","status","octopus reaction","seconds on structure","fish_attack","individual"]
MODELS={"I":[],"B":["bait"],"C":["cue"],"BC":["bait","cue"]}
PAIRS=[("I","B"),("I","C"),("I","BC"),("B","BC"),("C","BC")]
def binary(v):
    s=v.strip().lower()
    if s in ("yes","y","true","1"):return 1
    if s in ("no","n","false","0"):return 0
    raise ValueError("unrecognized binary label")
def bait(v):
    s=v.strip().lower()
    if s in ("full","baited"):return 1
    if s in ("empty","unbaited"):return 0
    raise ValueError("unrecognized bait label")
def missing(v):return v.strip().lower() in ("","na","nan","null")
def load():
    b=get("https://ndownloader.figshare.com/files/47518094",1024**2)
    assert len(b)==5294 and hashlib.md5(b).hexdigest()==MD5 and hashlib.sha256(b).hexdigest()==SHA
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd)
    assert rd.fieldnames==HEADER and len(r)==113 and all(None not in x and all(v is not None for v in x.values()) for x in r)
    return r
def parse(rows):
    audit=Counter();meta={"source_rows":len(rows),"labels":{k:sorted(set(r[k] for r in rows)) for k in ("status","fish_attack","octopus reaction")},"individuals":len({r["individual"] for r in rows}),"day_dive_labels":len({r["day_dive"] for r in rows}),"individual_day_counts":{g:len({r["day_dive"] for r in rows if r["individual"]==g}) for g in sorted({r["individual"] for r in rows})}}
    a=[];d=[];cells=defaultdict(Counter)
    try:
        for r in rows:
            g=r["individual"].strip();day=r["day_dive"].strip();assert g and day
            f=bait(r["status"]);c=binary(r["fish_attack"]);y={"interaction":1,"nothing":0}[r["octopus reaction"].strip().lower()]
            feat=dict(bait=f,cue=c);a.append(dict(g=g,y=y,features=feat))
            z=cells[f"{f}|{c}"];z["n"]+=1;z["reaction"]+=y
            s=r["seconds on structure"]
            if missing(s):audit["duration_missing"]+=1;continue
            t=float(s);assert math.isfinite(t) and t>=0
            audit["duration_nonmissing"]+=1
            if not y:audit["duration_nonreaction"]+=1;continue
            if t<=0:audit["duration_zero"]+=1;continue
            if t>=300:audit["duration_cap_or_long"]+=1;continue
            d.append(dict(g=g,y=math.log1p(t),features=feat));z["duration_admitted"]+=1;audit["duration_admitted"]+=1
    except Exception as e:return dict(status="SOURCE_STOP",meta=meta,error=type(e).__name__+": "+str(e)),[],[]
    assert audit["duration_nonmissing"]==65
    return dict(status="PARSED",meta=meta,audit=dict(audit),cells={k:dict(v) for k,v in sorted(cells.items())}),a,d
def evaluate(rows,stage):
    counts=Counter(r["g"] for r in rows);groups=sorted(g for g,n in counts.items() if n>=2);rows=[r for r in rows if r["g"] in groups]
    varying={k:sum(len({r["features"][k] for r in rows if r["g"]==g})>1 for g in groups) for k in ("bait","cue")}
    support=dict(admitted_rows=len(rows),group_counts=dict(counts),eligible_groups=len(groups),varying_groups=varying)
    if len(groups)<8 or min(varying.values())<5:return dict(support,status="SUPPORT_STOP")
    if stage=="initiation" and any(len({r["y"] for r in rows if r["g"]!=g})<2 for g in groups):return dict(support,status="SUPPORT_STOP",reason="training class absent")
    primary="B-BC" if stage=="initiation" else "C-BC";out={}
    for lam in (.001,.01,.1):
        losses={m:{} for m in MODELS};coefs={m:{} for m in MODELS}
        for g in groups:
            tr=[r for r in rows if r["g"]!=g];te=[r for r in rows if r["g"]==g]
            for m,cols in MODELS.items():
                if stage=="initiation":
                    f,b,e=logfit(tr,cols,lam);z=np.array([f(r) for r in te]);y=np.array([r["y"] for r in te])
                    losses[m][g]=float(np.mean(np.logaddexp(0,z)-y*z))
                else:
                    f,b,e=fit([(r["g"],r["y"],r["features"]) for r in tr],cols,lam)
                    losses[m][g]=mean((f(r["features"])-r["y"])**2 for r in te)
                assert e<1e-8
                coefs[m][g]=dict(zip(cols,b))
        gns={a+"-"+b:summary({g:losses[a][g]-losses[b][g] for g in groups}) for a,b in PAIRS}
        m={k:mean(v.values()) for k,v in losses.items()}
        for k,v in gns.items():
            a,b=k.split("-");assert abs(v["mean"]-(m[a]-m[b]))<1e-10
        out[str(lam)]=dict(loss=m,gains=gns,coef=coefs)
    p=out["0.01"]["gains"][primary];gate=all(v["gains"][primary]["mean"]>0 for v in out.values()) and p["positive"]>=math.ceil(2*len(groups)/3) and p["omission_range"][0]>0
    return dict(support,status="COMPLETE",primary=primary,gate=gate,results=out)
def main():
    # Known-truth label and generic logistic/linear solver checks.
    assert binary("YES")==1 and binary("0")==0 and bait("full")==1 and bait("Empty")==0
    r=[dict(g=str(i),y=int(i>=2),features={"x":float(i)}) for i in range(4)]
    p,b,e=logfit(r,["x"],.01);assert b[0]>0 and p(r[0])<0<p(r[-1])
    q,b,e=fit([("a",1.,{"x":0.}),("b",3.,{"x":1.}),("c",5.,{"x":2.})],["x"],.01);assert abs(q({"x":1.})-3)<1e-10
    x=load();audit,a,d=parse(x);o=dict(status=audit["status"],sha256=SHA,source_audit=audit,synthetic="PASS",no_prior_refit=True)
    if audit["status"]=="PARSED":
        o["panels"]={"initiation":evaluate(a,"initiation"),"duration":evaluate(d,"duration")}
        o["joint_gate"]=all(v.get("gate",False) for v in o["panels"].values())
        o["status"]="COMPLETE_DESCRIPTIVE"
    p=Path("predator_octopus_cue_stage_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("OCTOPUS_CUE_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
