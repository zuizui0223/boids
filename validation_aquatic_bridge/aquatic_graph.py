"""Graph-constrained aquatic extension of v12 private reinforcement and social choice.
Observed water-cell geometry is input; wet/dry schedules, agents and rewards are synthetic.
Not a hydrologic flow graph, not literal Reynolds motor forces, not fish calibration.
"""
import argparse,json
from pathlib import Path
import numpy as np
from sklearn.cluster import HDBSCAN
N=32
STEPS=160
POLICIES={"neutral":(False,False),"memory":(True,False),"local_social":(False,True),"both":(True,True)}
def neighbors(ids):
    ids=np.asarray(ids,np.int64);assert len(set(ids.tolist()))==len(ids)
    mp={int(k):i for i,k in enumerate(ids)}
    rows=[]
    for k in ids:
        k=int(k);x=k%36000
        cand=[k,k-36000,k+36000,k-x+(x-1)%36000,k-x+(x+1)%36000]
        rows.append(np.array([mp[v] for v in cand if v in mp],np.int64))
    return rows
def wet_schedule(stable,seed,persistence,steps=STEPS):
    rng=np.random.default_rng(seed);n=len(stable)
    wet=np.empty((steps,n),bool);wet[0]=stable|(rng.random(n)<.6)
    for t in range(1,steps):
        keep=rng.random(n)<persistence
        wet[t]=stable|np.where(keep,wet[t-1],rng.random(n)<.6)
    return wet
def simulate(ids,stable,seed,persistence,policy,n=N,steps=STEPS):
    adj=neighbors(ids);m=len(ids);assert np.any(stable) and np.any(~stable)
    wet=wet_schedule(stable,seed+100000,persistence,steps)
    rng=np.random.default_rng(seed);pos=rng.choice(np.flatnonzero(wet[0]),size=n)
    q=np.zeros((n,m));counts=np.zeros((2,n,m),np.int32);stranded=0;moves=0
    memory,social=POLICIES[policy]
    for t in range(steps):
        old=pos.copy();noise=-np.log(-np.log(np.clip(rng.random((n,m)),1e-12,1-1e-12)))
        if memory:q*=.94
        for i,k in enumerate(old):
            if not wet[t,k]:
                stranded+=1
                continue
            cand=adj[k][wet[t,adj[k]]]
            util=3.6*q[i,cand] if memory else np.zeros(len(cand))
            if social:
                peers=old[(np.arange(n)!=i)&np.isin(old,adj[k])]
                if len(peers):util=util+2*np.array([(peers==v).mean() for v in cand])
            v=cand[np.argmax(util/.72+noise[i,cand])]
            pos[i]=v;moves+=int(v!=k)
            if memory:q[i,v]=.45+.55*q[i,v]
            counts[int(t>=steps//2),i,v]+=1
        assert all(v in adj[k] for k,v in zip(old,pos))
    return counts,stranded/(n*steps),moves/(n*steps),float(wet.mean())
def cluster_score(counts):
    train,test=counts;ok=train.sum(1)>0
    labels=np.full(len(train),-1,int)
    if ok.sum()>=8:
        z=np.sqrt(train[ok]/train[ok].sum(1,keepdims=True))
        labels[ok]=HDBSCAN(min_cluster_size=4,min_samples=2,allow_single_cluster=False).fit_predict(z)
    pooled=train.sum(0);k=len(pooled)
    base=(pooled+.5)/(pooled.sum()+.5*k)
    gains=[]
    for i,lab in enumerate(labels):
        if test[i].sum()==0:continue
        if lab<0:p=base
        else:
            v=train[labels==lab].sum(0);p=(v+.5)/(v.sum()+.5*k)
        gains.append(float(test[i]@np.log(p/base)/test[i].sum()))
    return {"clusters":len(set(labels)-{-1}),"clustered_fraction":float((labels>=0).mean()),"heldout_gain_nats":float(np.mean(gains)) if gains else None,"scored_agents":len(gains)}
def main():
    p=argparse.ArgumentParser();p.add_argument("--landscapes",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--seeds",type=int,default=12);a=p.parse_args()
    manifest=json.loads((a.landscapes/"manifest.json").read_text());rows=[]
    if not manifest["landscapes"]:
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps({"status":"NO_ELIGIBLE_LANDSCAPES","rows":[]})+"\n");print("AQUATIC_BRIDGE NO_ELIGIBLE_LANDSCAPES");return
    for item in manifest["landscapes"]:
        with np.load(a.landscapes/item["file"]) as f:ids=f["ids"];stable=f["stable"]>0
        for seed in range(20261229,20261229+a.seeds):
            for pers in [0.,.9]:
                for policy in POLICIES:
                    counts,stranded,moves,wet=simulate(ids,stable,seed,pers,policy)
                    rows.append({"basin":item["basin"],"landscape_cluster":item["cluster"],"seed":seed,"persistence":pers,"policy":policy,"stranded_fraction":stranded,"movement_fraction":moves,"wet_fraction":wet,**cluster_score(counts)})
    by={(r["basin"],r["seed"],r["persistence"],r["policy"]):r for r in rows}
    paired=[]
    for item in manifest["landscapes"]:
        for pers in [0.,.9]:
            for policy in ["memory","local_social","both"]:
                rr=[(by[item["basin"],seed,pers,policy],by[item["basin"],seed,pers,"neutral"]) for seed in range(20261229,20261229+a.seeds)]
                paired.append({"basin":item["basin"],"cluster":item["cluster"],"persistence":pers,"policy":policy,"delta_stranded":float(np.mean([a["stranded_fraction"]-b["stranded_fraction"] for a,b in rr])),"delta_clustered":float(np.mean([a["clustered_fraction"]-b["clustered_fraction"] for a,b in rr])),"delta_heldout_gain":float(np.mean([a["heldout_gain_nats"]-b["heldout_gain_nats"] for a,b in rr if a["heldout_gain_nats"] is not None and b["heldout_gain_nats"] is not None])) if any(a["heldout_gain_nats"] is not None and b["heldout_gain_nats"] is not None for a,b in rr) else None})
    summary={"scope":"Observed aggregate water-cell geometry; hypothetical temporal schedules, identical synthetic agents, private reinforcement and local social imitation adapted from v12; no realized fish route, demography, or Reynolds force claim. HDBSCAN only on first-half wet-use profiles; second-half score conditional on same agents; noise pooled; unsupported scores missing.","landscapes":len(manifest["landscapes"]),"rows":rows,"paired_by_landscape":paired}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    print("AQUATIC_BRIDGE "+json.dumps({"landscapes":summary["landscapes"],"runs":len(rows),"by_policy":{p:{"mean_stranded":float(np.mean([r["stranded_fraction"] for r in rows if r["policy"]==p])),"mean_clustered":float(np.mean([r["clustered_fraction"] for r in rows if r["policy"]==p])),"mean_heldout_gain":float(np.mean([r["heldout_gain_nats"] for r in rows if r["policy"]==p and r["heldout_gain_nats"] is not None])) if any(r["policy"]==p and r["heldout_gain_nats"] is not None for r in rows) else None} for p in POLICIES}}))
if __name__=="__main__":main()
