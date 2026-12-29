"""RiverATLAS reach graph extension. Actual topology, synthetic wet schedules and policies."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
from aquatic_graph import wet_schedule,cluster_score
POLICIES={"neutral":(False,False),"both":(True,True)}
def simulate(ids,edges,edge_km,stable,seed,persistence,policy,n=24,steps=120):
    m=len(ids);adj=[{i:0.} for i in range(m)]
    for (i,j),w in zip(edges,edge_km):
        assert i!=j and w>0
        adj[i][j]=float(w);adj[j][i]=float(w)
    width=max(map(len,adj));A=np.full((m,width),-1,int);D=np.zeros((m,width))
    for i,v in enumerate(adj):
        for j,(node,w) in enumerate(sorted(v.items())):A[i,j]=node;D[i,j]=w
    wet=wet_schedule(stable,seed+100000,persistence,steps)
    rng=np.random.default_rng(seed);pos=rng.choice(np.flatnonzero(wet[0]),size=n)
    q=np.zeros((n,m));counts=np.zeros((2,n,m),np.int32);stranded=moves=0;travel=0.
    ii=np.arange(n);peer=~np.eye(n,dtype=bool);memory,social=POLICIES[policy]
    for t in range(steps):
        old=pos.copy();cand=A[old];ix=np.maximum(cand,0);active=wet[t,old]
        eligible=(cand>=0)&wet[t,ix]&active[:,None]
        if memory:q*=.94
        util=(3.6*q[ii[:,None],ix] if memory else np.zeros(cand.shape))-.2*D[old]
        if social:
            nbors=((cand[:,:,None]==old[None,None,:])&peer[:,None,:]).sum(2)
            util+=2*nbors/np.maximum(1,nbors.sum(1,keepdims=True))
        noise=-np.log(-np.log(np.clip(rng.random(cand.shape),1e-12,1-1e-12)))
        choice=np.argmax(np.where(eligible,util/.72+noise,-np.inf),axis=1)
        pos=np.where(active,ix[ii,choice],old)
        travel+=float(D[old,choice][active].sum())
        assert np.all((~active)|wet[t,pos])
        if memory:q[ii[active],pos[active]]=.45+.55*q[ii[active],pos[active]]
        counts[int(t>=steps//2),ii[active],pos[active]]+=1
        stranded+=int((~active).sum());moves+=int((pos!=old).sum())
    assert counts.sum()+stranded==n*steps
    return counts,stranded/(n*steps),moves/(n*steps),travel/(n*steps)
def metrics(c):
    train,test=c;k=train.shape[1]
    pooled=train.sum(0);base=(pooled+.5)/(pooled.sum()+.5*k)
    gains=[]
    for i in range(len(train)):
        if test[i].sum()>0:
            p=(train[i]+.5)/(train[i].sum()+.5*k)
            gains.append(float(test[i]@np.log(p/base)/test[i].sum()))
    return {"individual_gain":float(np.mean(gains)) if gains else None,**cluster_score(c)}
def main():
    p=argparse.ArgumentParser();p.add_argument("--landscapes",type=Path,required=True);p.add_argument("--shard",type=int,required=True);p.add_argument("--shards",type=int,default=24);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    manifest=json.loads((a.landscapes/"manifest.json").read_text())
    rows=[];selected=manifest["landscapes"][a.shard::a.shards]
    for item in selected:
        with np.load(a.landscapes/item["file"],allow_pickle=False) as f:ids=f["ids"];stable=f["stable"]>0;edges=f["edges"];edge_km=f["edge_km"]
        for seed in range(20261229,20261232):
            perm=np.random.default_rng(seed+200000).permutation(stable);assert perm.sum()==stable.sum()
            for layout,st in [("observed",stable),("permuted",perm)]:
                for pers in [0.,.9]:
                    for policy in POLICIES:
                        c,stranded,moves,km=simulate(ids,edges,edge_km,st,seed,pers,policy)
                        rows.append({"basin":item["basin"],"seed":seed,"layout":layout,"persistence":pers,"policy":policy,"stranded":stranded,"movement":moves,"distance_km":km,**metrics(c)})
        print("AQUATIC_BASIN_DONE "+json.dumps({"basin":item["basin"],"rows":len(rows)}),flush=True)
    a.out.mkdir(exist_ok=True,parents=True)
    cols=["basin","seed","layout","persistence","policy","stranded","movement","distance_km","individual_gain","clusters","clustered_fraction","heldout_gain_nats","scored_agents"]
    pd.DataFrame(rows,columns=cols).to_csv(a.out/"runs.csv",index=False)
    (a.out/"summary.json").write_text(json.dumps({"shard":a.shard,"expected_basins":[v["basin"] for v in selected],"runs":len(rows)},indent=2)+"\n")
if __name__=="__main__":main()
