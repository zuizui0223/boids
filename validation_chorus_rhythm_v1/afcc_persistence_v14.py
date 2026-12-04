"""v14: independent persistence conditional on margins; no pair-interaction term."""
import json,hashlib,math,itertools,random
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from scipy.optimize import minimize_scalar
from afcc_seasonal_v7 import load,stats
REF=Path(__file__).with_name("afcc_seasonal_v7b_receipt.json")
GEO=Path(__file__).with_name("afcc_photoperiod_v11_receipt.json")
def energy(a,k):
    return (a&((a<<1)|(a>>(k-1)))).bit_count()
def masks(x):
    return [sum(int(v)<<i for i,v in enumerate(r)) for r in x]
def bits(x):
    while x:
        a=x&-x;yield a;x^=a
def contrasts(x):
    k=x.shape[1];a=masks(x);d=[]
    for i,j in itertools.combinations(range(len(a)),2):
        u=a[i]&~a[j];v=a[j]&~a[i]
        e=energy(a[i],k)+energy(a[j],k)
        for m in bits(u):
            for n in bits(v):
                z=m|n
                d.append(e-energy(a[i]^z,k)-energy(a[j]^z,k))
    return np.asarray(d,dtype=int)
def score(d,beta):return float(np.logaddexp(0,-beta*d).mean())
def group(rows,shift):
    g=defaultdict(list)
    for q in rows:
        key=q["label"] if shift is None else (math.floor((q["lat"]+shift)/5),math.floor((q["lon"]+shift)/5))
        g[key].append(q)
    return g
def fit(groups):
    def f(b):
        return float(np.mean([np.mean([score(q["d"],b) for q in z]) for z in groups.values()])+.025*b*b)
    m=minimize_scalar(f,bounds=(-4,4),method="bounded",options={"xatol":1e-12})
    assert m.success and np.isfinite(m.x)
    return float(m.x)
def summary(vals):
    a=np.asarray(vals);n=len(a)
    if not n:return None
    rng=np.random.default_rng(20261204);b=a[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(a.mean()),interval=np.quantile(b,[.025,.975]).tolist(),positive=int((a>0).sum()),negative=int((a<0).sum()),loo_min=float((a.sum()-a.max())/(n-1)) if n>1 else None)
def gate(q,nlab):
    return bool(q and nlab>=10 and q["n"]>=6 and 3*q["positive"]>=2*q["n"] and q["interval"][0]>0)
def panel(rows,shift):
    g=group(rows,shift);out=[];betas={}
    for key,test in sorted(g.items()):
        b=fit({k:v for k,v in g.items() if k!=key})
        val=[]
        for q in test:
            lab=q["label"];loss=score(q["d"],b);betas[lab]=b
            val.append(dict(label=lab,beta=b,contexts=len(q["d"]),loss=loss,gain=math.log(2)-loss))
        out.append(dict(block=list(key) if isinstance(key,tuple) else key,beta=b,labels=val,gain=float(np.mean([r["gain"] for r in val]))))
    s=summary([q["gain"] for q in out])
    return dict(labels=len(rows),blocks=len(g),summary=s,gate=gate(s,len(rows)),heldout=out),betas
def seed(s):return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8],"little")
def sample(x,beta,ss,n=31000,burn=1000,thin=30):
    k=x.shape[1];a=masks(x);N=len(a);r=[q.bit_count() for q in a]
    vr=[i for i,v in enumerate(r) if 0<v<k];c=tuple(np.sum(x,axis=0));E=sum(energy(q,k) for q in a);rng=random.Random(ss);choose=rng.randrange;val=[];moves=0
    for t in range(n):
        i=choose(N);j=choose(N-1)
        if j>=i:j+=1
        u=a[i]&~a[j];v=a[j]&~a[i]
        if u and v:
            ex=u|v;common=a[i]&a[j]
            # Uniformly choose allocation of exclusive positives, symmetric on pair.
            z=sum(rng.sample(list(bits(ex)),u.bit_count()))
            aa=common|z;bb=common|(ex^z)
            if aa!=a[i]:
                delta=energy(aa,k)+energy(bb,k)-energy(a[i],k)-energy(a[j],k)
                if beta*delta>=0 or rng.random()<math.exp(beta*delta):
                    a[i]=aa;a[j]=bb;E+=delta;moves+=1
        if t>=burn and (t-burn)%thin==0:
            assert [q.bit_count() for q in a]==r and tuple(sum((q>>m)&1 for q in a) for m in range(k))==c
            assert E==sum(energy(q,k) for q in a)
            T=sum(energy(a[i],k)/r[i] for i in vr)/len(vr)
            val.append((T,E))
    return np.asarray(val),moves/n
def selftest():
    # Exact small matrix distribution, row+column margins and pair overlap fixed.
    x=np.array([[1,1,0,0],[0,1,1,0],[1,0,0,1]],dtype=np.int8)
    r=x.sum(1);col=x.sum(0);choices=[list(itertools.combinations(range(4),int(z))) for z in r]
    states=[]
    for qs in itertools.product(*choices):
        a=np.zeros((3,4),dtype=np.int8)
        for i,v in enumerate(qs):a[i,list(v)]=1
        if np.array_equal(a.sum(0),col):states.append(a)
    assert len(states)>1
    en=np.array([sum(energy(q,4) for q in masks(a)) for a in states]);assert np.ptp(en)>0
    overlaps=[sum(int(a[i]@a[j]) for i,j in itertools.combinations(range(3),2)) for a in states]
    assert len(set(overlaps))==1 and overlaps[0]==sum(int(v)*(int(v)-1)//2 for v in col)
    weights=np.exp(en-en.max());weights/=weights.sum();ex=float(weights@en)
    ix={a.tobytes():i for i,a in enumerate(states)}
    pairs=0
    for a in states:
        A=sum(energy(q,4) for q in masks(a))
        for i,j in itertools.combinations(range(3),2):
            for m,n in itertools.combinations(range(4),2):
                z=a[np.ix_([i,j],[m,n])]
                if np.all(z.sum(0)==1) and np.all(z.sum(1)==1):
                    b=a.copy();b[np.ix_([i,j],[m,n])]=1-z
                    delta=A-sum(energy(q,4) for q in masks(b))
                    assert abs(math.log(weights[ix[a.tobytes()]]/weights[ix[b.tobytes()]])-delta)<1e-12
                    pairs+=1
    q,move=sample(x,1.,seed("AFCCv14:SYNTHETIC"),n=61000,burn=1000,thin=10)
    est=float(q[:,1].mean());se=float(q[:,1].std()/math.sqrt(len(q)))
    assert abs(est-ex)<=max(.1,5*se)
    out=dict(states=len(states),checkerboard_odds_checks=pairs,pair_overlap_invariant=overlaps[0],exact_energy=ex,sampled_energy=est,move_rate=move,uniform_energy=float(en.mean()))
    print("V14_SELFTEST "+json.dumps(out),flush=True)
    return out
def main():
    st=selftest();ref=json.loads(REF.read_text());geo=json.loads(GEO.read_text());ref={r["label"]:r for r in ref["label_deltas"]};geo={r["label"]:r for r in geo["rows"]}
    h,raw=load("AFCC_seasonal_presence.csv");assert len(raw)==301 and len({r[1] for r in raw})==80
    assert Counter(v.strip() for r in raw for v in r[3:])=={"0":1023,"1":1537,"2":100,"3":952}
    by=defaultdict(list)
    for r in raw:
        if r[1] in ref and all(v.strip() in ("0","1") for v in r[3:]):by[r[1]].append([int(v.strip()) for v in r[3:]])
    assert len(by)==17 and set(by)==set(ref)
    rows=[]
    for label,rr in sorted(by.items()):
        a=np.array(rr,dtype=np.int8);v=(a.sum(1)>0)&(a.sum(1)<12);p=ref[label]
        assert len(a)==p["complete"] and int(v.sum())==p["variable_rows"] and abs(stats(a,v)[0]-p["observed"])<1e-12
        d=contrasts(a);assert len(d)>0
        row=dict(label=label,x=a,d=d,observed=p["observed"],uniform=p["null_mean"],n=len(a),variable=int(v.sum()))
        if label in geo:row.update(lat=geo[label]["lat"],lon=geo[label]["lon"])
        rows.append(row)
    assert sum(q["n"] for q in rows)==108 and sum(q["variable"] for q in rows)==91
    g=[q for q in rows if "lat" in q];assert len(g)==16
    a,betas=panel(g,0);b,_=panel(g,2.5);ll,_=panel(rows,None)
    print("V14_ORIENTATION "+json.dumps(dict(main=a,shifted=b,labelout=ll),separators=(",",":")),flush=True)
    sims=[];stops=[]
    for q in g:
        lab=q["label"];beta=betas[lab]
        rs=[sample(q["x"],beta,seed("AFCCv14:"+lab+":"+str(j))) for j in range(4)]
        v=np.concatenate([z[0] for z in rs]);moves=[z[1] for z in rs];sd=float(v[:,0].std());cr=float(np.ptp([z[0][:,0].mean() for z in rs]))
        p=float(v[:,0].mean())
        d=dict(label=lab,lat=q["lat"],lon=q["lon"],beta=beta,observed=q["observed"],uniform=q["uniform"],predicted=p,move_rates=moves,null_sd=sd,chain_mean_range=cr,error_gain=abs(q["observed"]-q["uniform"])-abs(q["observed"]-p))
        if sd<=1e-12 or cr>.5*sd or min(moves)<.01:stops.append(dict(d,status="SIM_DIAGNOSTIC_STOP"))
        else:sims.append(d)
        print("V14_SIM_LABEL "+json.dumps(d,separators=(",",":")),flush=True)
    sg=group(sims,0);gains=[float(np.mean([q["error_gain"] for q in z])) for z in sg.values()]
    s=summary(gains)
    avg=lambda field:float(np.mean([np.mean([q[field] for q in z]) for z in sg.values()])) if sg else None
    sim=dict(labels=len(sims),blocks=len(sg),summary=s,gate=gate(s,len(sims)),observed=avg("observed"),uniform=avg("uniform"),predicted=avg("predicted"),rows=sims,stops=stops)
    out=dict(status="COMPLETED_EXPLORATORY",source_replay=True,synthetic_selftest=st,main=a,shifted=b,labelout=ll,primary_gate=a["gate"] and b["gate"],simulation=sim,claim_limit="Conditional model of catalogue binary patterns. No observed individual transitions, no causal interaction or endogenous clock inference. Shared pair overlap cancels on fixed column margins.")
    Path("afcc_persistence_v14.json").write_text(json.dumps(out,indent=2))
    print("AFCC_PERSISTENCE_RESULT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
