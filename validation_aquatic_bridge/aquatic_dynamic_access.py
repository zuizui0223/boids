"""Matched initial monthly river experiment: movement opportunity and time-respecting access."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from aquatic_monthly_matched import simulate, connectivity, metrics, POLICIES

def reachable(states,edges,budget,allow_unknown):
    # Each destination stores a bitset of initially observed-wet origin nodes.
    # A continuous path must occupy allowed nodes at every month boundary.
    n=states.shape[1];adj=[[] for _ in range(n)]
    for i,j in edges:adj[i].append(int(j));adj[j].append(int(i))
    origins=np.flatnonzero(states[0]==1)
    initial={int(i):1<<k for k,i in enumerate(origins)}
    p=[initial.get(i,0) for i in range(n)];ever=p.copy();monthly=[];surv=[]
    def union(x):
        z=0
        for y in x:z|=y
        return z
    for s in states:
        ok=s!=0 if allow_unknown else s==1
        p=[x if ok[i] else 0 for i,x in enumerate(p)]
        for _ in range(budget):
            q=p.copy()
            for i in np.flatnonzero(ok):
                z=p[i]
                for j in adj[i]:z|=p[j]
                q[i]=z
            if q==p:break
            p=q
        ever=[x|y for x,y in zip(ever,p)]
        monthly.append(sum(x.bit_count() for x in p)/len(origins));surv.append(union(p).bit_count()/len(origins))
    return {"reach_final":monthly[-1],"reach_mean":float(np.mean(monthly)),"reach_ever":sum(x.bit_count() for x in ever)/len(origins),"continuous_survival":surv[-1]}
def main():
    pa=argparse.ArgumentParser();pa.add_argument("--landscapes",type=Path,required=True);pa.add_argument("--shard",type=int,required=True);pa.add_argument("--out",type=Path,required=True);a=pa.parse_args()
    m=json.loads((a.landscapes/"manifest.json").read_text());selected=m["landscapes"][a.shard::24]
    rows=[];graph=[]
    for item in selected:
        with np.load(a.landscapes/item["file"],allow_pickle=False) as z:
            ids=z["ids"];edges=z["edges"];length=z["edge_km"];s=z["states"]
        initial=np.flatnonzero(s[0]==1);assert len(initial)
        for seed in range(20261229,20261232):
            rng=np.random.default_rng(seed+200000);perm=np.arange(len(ids))
            for k in [-1,0,1]:
                ix=np.flatnonzero(s[0]==k);perm[ix]=rng.permutation(ix)
            order=np.concatenate([[0],rng.permutation(np.arange(1,12)),rng.permutation(np.arange(12,24)),rng.permutation(np.arange(24,36))])
            for layout,z in [("actual",s),("permuted",s[:,perm])]:
                for timing,st in [("actual",z),("permuted",z[order])]:
                    assert np.array_equal(st[0],s[0])
                    for budget in [1,4,12]:
                        g0=reachable(st,edges,budget,False);g1=reachable(st,edges,budget,True)
                        assert all(g0[k]<=g1[k]+1e-10 for k in g0)
                        key={"basin":item["basin"],"seed":seed,"layout":layout,"timing":timing,"budget":budget}
                        graph.append({**key,**{k+"_lower":v for k,v in g0.items()},**{k+"_upper":v for k,v in g1.items()}})
                        for policy in POLICIES:
                            c,stopped,moves,km,unknown,active=simulate(ids,edges,length,st,initial,seed,policy,substeps=budget)
                            rows.append({**key,"policy":policy,"stranded":stopped,"movement":moves,"distance_km":km,"unknown":unknown,"active_movement":active,"distance_per_month":km*budget,"movement_per_month":moves*budget,**metrics(c)})
        print("DYNAMIC_ACCESS_BASIN "+json.dumps({"basin":item["basin"],"runs":len(rows)}),flush=True)
    a.out.mkdir(exist_ok=True,parents=True)
    pd.DataFrame(rows,columns=["basin","seed","layout","timing","budget","policy","stranded","movement","distance_km","unknown","active_movement","distance_per_month","movement_per_month","individual_gain","clusters","clustered_fraction","heldout_gain_nats","scored_agents"]).to_csv(a.out/"runs.csv",index=False)
    pd.DataFrame(graph,columns=["basin","seed","layout","timing","budget"]+[k+"_"+b for b in ["lower","upper"] for k in ["reach_final","reach_mean","reach_ever","continuous_survival"]]).to_csv(a.out/"graph.csv",index=False)
if __name__=="__main__":main()
