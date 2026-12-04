"""Exact annual-window phase tests on AFCC v7b cohort."""
import hashlib,json,random,itertools
from pathlib import Path
from collections import defaultdict,Counter
from functools import lru_cache
import numpy as np
from afcc_seasonal_v7 import load,stats,boot
REF=Path(__file__).with_name("afcc_seasonal_v7b_receipt.json")
def seed(s):return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8],"little")
def rotations(r):
    a=sorted(set(tuple(np.roll(r,k).tolist()) for k in range(12)))
    assert all(sum(q)==sum(r) and sum(q[i]*q[i-1] for i in range(12))==sum(int(r[i])*int(r[i-1]) for i in range(12)) for q in a)
    return a
def metrics(a):
    a=np.asarray(a,dtype=np.int64);r=a.sum(-1);i,j=np.triu_indices(a.shape[-2],1)
    ov=np.sum(a[...,i,:]*a[...,j,:],axis=-1)
    return np.mean(ov/12,axis=-1),np.var(ov/np.minimum(r[...,i],r[...,j]),axis=-1)
def alignment(z,label):
    rs=[np.asarray(rotations(r),dtype=np.int8) for r in z];n=10000
    rng=np.random.default_rng(seed("AFCCv9A:"+label))
    a=np.stack([r[rng.integers(len(r),size=n)] for r in rs],axis=1)
    obs=float(metrics(z)[0]);v,_=metrics(a);r=z.sum(1);i,j=np.triu_indices(len(r),1)
    exp=float(np.mean(r[i]*r[j]/144));sd=float(v.std())
    assert abs(float(v.mean())-exp)<=max(1e-12,5*sd/np.sqrt(n))
    return dict(observed=obs,null_mean=exp,delta=obs-exp,mc_mean=float(v.mean()),null_sd=sd,lower_tail=float(np.mean(v<=obs+1e-12)),upper_tail=float(np.mean(v>=obs-1e-12)))
class Cap(Exception):pass
def counter(z,state_cap=150000,transition_cap=1800000):
    n=len(z);target=tuple(np.sum(z,axis=0).tolist())
    rs=[rotations(r) for r in z]
    allowed=[ [r for r in a if all(0<=target[j]-r[j]<=n-1 for j in range(12))] for a in rs]
    order=sorted(range(n),key=lambda i:(len(allowed[i]),-sum(z[i]),i))
    opts=[allowed[i] for i in order]
    assert all(opts)
    mins=np.zeros((n+1,12),dtype=int);maxs=mins.copy()
    for i in range(n-1,-1,-1):
        mins[i]=mins[i+1]+np.min(opts[i],axis=0);maxs[i]=maxs[i+1]+np.max(opts[i],axis=0)
    lo=[tuple(x.tolist()) for x in mins];hi=[tuple(x.tolist()) for x in maxs]
    counts={"states":0,"transitions":0}
    @lru_cache(maxsize=None)
    def dp(i,res):
        counts["states"]+=1
        if counts["states"]>state_cap:raise Cap("DP_STATE_CAP")
        if any(x<l or x>h for x,l,h in zip(res,lo[i],hi[i])):return 0
        if i==n:return 1
        total=0
        for a in opts[i]:
            counts["transitions"]+=1
            if counts["transitions"]>transition_cap:raise Cap("DP_TRANSITION_CAP")
            nxt=tuple(x-y for x,y in zip(res,a))
            if any(x<l or x>h for x,l,h in zip(nxt,lo[i+1],hi[i+1])):continue
            total+=dp(i+1,nxt)
        return total
    return target,opts,order,dp,counts
def conditional(z,label,draws=4000):
    target,opts,order,dp,counts=counter(z)
    try:total=dp(0,target)
    except Cap as e:return dict(status=str(e),**counts)
    assert total>=1
    base=dict(feasible_count=str(total),**counts)
    if total==1:return dict(status="CONDITIONAL_DEGENERATE_STOP",reason="ONE_FEASIBLE_CONFIGURATION",**base)
    rng=random.Random(seed("AFCCv9B:"+label));a=np.empty((draws,len(z),12),dtype=np.int8)
    # Precomputed exact transition distributions (DP counts) are reused.
    @lru_cache(maxsize=None)
    def branches(i,res):
        b=[]
        for r in opts[i]:
            nxt=tuple(x-y for x,y in zip(res,r))
            if any(v<0 for v in nxt):continue
            k=dp(i+1,nxt)
            if k:b.append((r,nxt,k))
        return tuple(b)
    # Avoid creating extra infeasible cached states at sampling: DP used same suffix bounds.
    # All positive paths are already visited by dp(0,target); use explicit suffix bounds.
    # branches may query infeasible states, so count only during initial DP and hard-stop if cap trips.
    try:
        for j in range(draws):
            res=target
            for i,k in enumerate(order):
                bb=branches(i,res);den=sum(v[2] for v in bb);u=rng.randrange(den)
                for r,nxt,weight in bb:
                    if u<weight:
                        a[j,k]=r;res=nxt;break
                    u-=weight
            assert not any(res)
    except Cap as e:return dict(status=str(e),phase="SAMPLING",feasible_count=str(total),**counts)
    assert np.all(a.sum(axis=1)==z.sum(axis=0)) and np.all(a.sum(axis=2)==z.sum(axis=1))
    assert np.all(np.sum(a*np.roll(a,1,axis=2),axis=2)==np.sum(z*np.roll(z,1,axis=1),axis=1))
    # Exact rotation membership, not merely number of runs.
    for i,r in enumerate(z):
        permitted=set(rotations(r));assert all(tuple(row.tolist()) in permitted for row in np.unique(a[:,i,:],axis=0))
    oo,hh=metrics(z);v,h=metrics(a)
    assert np.max(np.abs(v-oo))<1e-12
    sd=float(h.std())
    q=dict(feasible_count=str(total),**counts,observed=float(hh),null_mean=float(h.mean()),delta=float(hh-h.mean()),null_sd=sd,draws=draws,raw_overlap_invariant=True,lower_tail=float(np.mean(h<=hh+1e-12)),upper_tail=float(np.mean(h>=hh-1e-12)))
    if sd<=1e-12:return dict(status="CONDITIONAL_DEGENERATE_STOP",reason="INVARIANT_H",**q)
    return dict(status="EVALUATED",**q)
def summarize(values):
    q=boot(values)
    if q is None:return dict(summary=None,gate=False,direction="NOT_ESTIMATED")
    a=np.array(values);n=len(a);pos=q["positive"];neg=q["negative"]
    q["loo_max"]=float((a.sum()-a.min())/(n-1)) if n>1 else None
    direction="POSITIVE" if q["mean"]>0 else "NEGATIVE" if q["mean"]<0 else "ZERO"
    gate=bool(n>=10 and ((3*pos>=2*n and q["interval"][0]>0 and q["loo_min"]>0) or (3*neg>=2*n and q["interval"][1]<0 and q["loo_max"]<0)))
    return dict(summary=q,gate=gate,direction=direction)
def selftest():
    x=np.array([[1,1,0,0,0,0,0,0,0,0,0,0],[0,1,1,0,0,0,0,0,0,0,0,0],[0,0,1,1,0,0,0,0,0,0,0,0]],dtype=np.int8)
    target,opts,order,dp,counts=counter(x)
    brute=sum(tuple(np.sum(a,axis=0).tolist())==target for a in itertools.product(*[rotations(r) for r in x]))
    assert dp(0,target)==brute and brute>1
    assert abs(metrics(x)[0]*12*3-sum(c*(c-1)/2 for c in target))<1e-12
    q=conditional(x,"SYNTHETIC_TEST",draws=200)
    assert q.get("raw_overlap_invariant") is True
    print("PASS synthetic exact count and overlap invariance",brute,flush=True)
def main():
    selftest();prior=json.loads(REF.read_text());ref={x["label"]:x for x in prior["label_deltas"]}
    h,rows=load("AFCC_seasonal_presence.csv")
    assert h==["Location","Label","Chorus ID","J","F","M","A","M","J","J","A","S","O","N","D"]
    assert len(rows)==301 and len({(r[1],r[2]) for r in rows})==301 and len({r[1] for r in rows})==80
    assert dict(Counter(v.strip() for r in rows for v in r[3:]))==prior["monthly_codes"]
    by=defaultdict(list)
    for r in rows:
        if r[1] in ref and all(v.strip() in ("0","1") for v in r[3:]):by[r[1]].append([int(v.strip()) for v in r[3:]])
    assert set(by)==set(ref) and len(by)==17
    out=[];total=variable=0
    for label,rr in sorted(by.items()):
        x=np.array(rr,dtype=np.int8);r=x.sum(1);c=x.sum(0);vr=(r>0)&(r<12);vc=(c>0)&(c<len(x));p=ref[label]
        assert len(x)==p["complete"] and int(vr.sum())==p["variable_rows"] and int(vc.sum())==p["variable_columns"]
        assert abs(stats(x,vr)[0]-p["observed"])<1e-12
        z=x[vr];a=alignment(z,label);b=conditional(z,label)
        out.append(dict(label=label,complete=len(x),variable=len(z),alignment=a,conditional=b));total+=len(x);variable+=len(z)
        print("PHASE_LABEL",label,a["delta"],b["status"],b.get("delta"),flush=True)
    assert total==108 and variable==91
    o=dict(status="COMPLETED_EXPLORATORY",v7b_observed_replay=True,complete_rows=total,variable_rows=variable,labels=len(out),alignment=summarize([r["alignment"]["delta"] for r in out]),conditional=summarize([r["conditional"]["delta"] for r in out if r["conditional"]["status"]=="EVALUATED"]),conditional_status_counts=dict(Counter(r["conditional"]["status"] for r in out)),rows=out,claim_limit="Annual catalogue window alignment, exact conditional pair heterogeneity; no within-month activity, species identities, direct competition, or endogenous clocks.")
    Path("afcc_phase_organization_v9.json").write_text(json.dumps(o,indent=2))
    print("AFCC_PHASE_RESULT "+json.dumps(o,separators=(",",":")),flush=True)
if __name__=="__main__":main()
