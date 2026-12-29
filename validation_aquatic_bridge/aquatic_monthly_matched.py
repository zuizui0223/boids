"""RiverATLAS reach graph extension. Actual topology and observed monthly water-detection states."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
from aquatic_riveratlas import metrics
POLICIES={"neutral":(False,False),"both":(True,True)}
def simulate(ids,edges,edge_km,states,initial,seed,policy,n=24,substeps=4):
    m=len(ids);adj=[{i:0.} for i in range(m)]
    for (i,j),w in zip(edges,edge_km):
        assert i!=j and w>0
        adj[i][j]=float(w);adj[j][i]=float(w)
    width=max(map(len,adj));A=np.full((m,width),-1,int);D=np.zeros((m,width))
    for i,v in enumerate(adj):
        for j,(node,w) in enumerate(sorted(v.items())):A[i,j]=node;D[i,j]=w
    wet=np.repeat(states==1,substeps,axis=0); known=np.repeat(states>=0,substeps,axis=0); steps=len(wet)
    rng=np.random.default_rng(seed);pos=rng.choice(initial,size=n)
    q=np.zeros((n,m));counts=np.zeros((2,n,m),np.int32);stranded=unknown=moves=0;travel=0.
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
        unknown+=int((~known[t,old]).sum());stranded+=int((known[t,old]&~active).sum());moves+=int((pos!=old).sum())
    assert counts.sum()+stranded+unknown==n*steps
    return counts,stranded/(n*steps-unknown) if unknown<n*steps else None,moves/(n*steps),travel/(n*steps),unknown/(n*steps), moves/counts.sum() if counts.sum() else None

def connectivity(states,edges):
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    adjacency=[];lcc=[]
    for s in states:
        wet=s==1; known=s>=0; i,j=edges.T
        ok=known[i]&known[j]; both=wet[i]&wet[j]
        if ok.any(): adjacency.append(both.sum()/ok.sum())
        if wet.any():
            a=csr_matrix((np.ones(both.sum()),(i[both],j[both])),shape=(len(s),len(s)))
            _,labels=connected_components(a,directed=False)
            lcc.append(np.bincount(labels[wet]).max()/wet.sum())
    return {"wet_adjacency":float(np.mean(adjacency)) if adjacency else None,"wet_lcc":float(np.mean(lcc)) if lcc else None}
def main():
    p=argparse.ArgumentParser();p.add_argument("--landscapes",type=Path,required=True);p.add_argument("--shard",type=int,required=True);p.add_argument("--shards",type=int,default=24);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    manifest=json.loads((a.landscapes/"manifest.json").read_text())
    rows=[];selected=manifest["landscapes"][a.shard::a.shards]
    for item in selected:
        with np.load(a.landscapes/item["file"],allow_pickle=False) as f:
            ids=f["ids"];edges=f["edges"];edge_km=f["edge_km"];states=f["states"]
        assert states.shape==(36,len(ids)) and np.isin(states,[-1,0,1]).all()
        initial=np.flatnonzero(states[0]==1);assert len(initial)
        for seed in range(20261229,20261232):
            rng=np.random.default_rng(seed+200000)
            perm=np.arange(len(ids))
            for state in [-1,0,1]:
                ix=np.flatnonzero(states[0]==state);perm[ix]=rng.permutation(ix)
            order=np.concatenate([[0],rng.permutation(np.arange(1,12)),rng.permutation(np.arange(12,24)),rng.permutation(np.arange(24,36))])
            assert np.array_equal(states[0,perm],states[0]) and order[0]==0
            assert np.array_equal(np.sort(states,axis=1),np.sort(states[:,perm],axis=1))
            for layout,sp in [("actual",states),("permuted",states[:,perm])]:
                for timing,st in [("actual",sp),("permuted",sp[order])]:
                    assert np.array_equal(st[0],states[0])
                    geom=connectivity(st,edges)
                    for policy in POLICIES:
                        c,stranded,moves,km,unknown,active_move=simulate(ids,edges,edge_km,st,initial,seed,policy)
                        rows.append({"basin":item["basin"],"seed":seed,"layout":layout,"timing":timing,"policy":policy,"stranded":stranded,"movement":moves,"distance_km":km,"unknown":unknown,"active_movement":active_move,**geom,**metrics(c)})
        print("MONTHLY_AGENT_BASIN "+json.dumps({"basin":item["basin"],"rows":len(rows)}),flush=True)
    a.out.mkdir(exist_ok=True,parents=True)
    cols=["basin","seed","layout","timing","policy","stranded","movement","distance_km","unknown","active_movement","wet_adjacency","wet_lcc","individual_gain","clusters","clustered_fraction","heldout_gain_nats","scored_agents"]
    pd.DataFrame(rows,columns=cols).to_csv(a.out/"runs.csv",index=False)
    (a.out/"summary.json").write_text(json.dumps({"shard":a.shard,"expected_basins":[v["basin"] for v in selected],"runs":len(rows)},indent=2)+"\n")
if __name__=="__main__":main()
