"""Historical station-centered RiverATLAS quarterly water simulations and matched nulls."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from aquatic_monthly_matched import simulate,metrics,POLICIES
from aquatic_dynamic_access import reachable
pa=argparse.ArgumentParser();pa.add_argument("--shard",type=int,required=True);pa.add_argument("--out",type=Path,required=True);a=pa.parse_args()
q=pd.read_csv("network_frame/network_quarters.csv");s=pd.read_csv("network_states/reach_states.csv");assert not s.duplicated(["reach_id","month"]).any()
s=s.set_index(["reach_id","month"]).state
networks=sorted(q.network.unique())[a.shard::24];rows=[];coverage=[]
for net in networks:
    with np.load(Path("station_network/networks")/net,allow_pickle=False) as z:ids=z["ids"];edges=z["edges"];length=z["edge_km"];root=int(z["root"])
    for quarter in q[q.network.eq(net)].quarter_months:
        months=quarter.split(";");assert len(months)==3
        st=s.reindex(pd.MultiIndex.from_product([ids,months],names=["reach_id","month"])).fillna(-1).to_numpy(np.int8).reshape(len(ids),3).T
        known=st>=0;wet=st==1;initial=np.flatnonzero(wet[0])
        eligibility=bool(known.mean()>=.65 and known.mean(1).min()>=.4 and len(initial)>=2 and wet.any(0).sum()>=5 and len(edges)>=5)
        coverage.append({"network":net,"quarter_months":quarter,"known_fraction":float(known.mean()),"min_month_coverage":float(known.mean(1).min()),"wet_fraction":float(wet.sum()/max(known.sum(),1)),"initial_wet":len(initial),"eligible":eligibility})
        if not eligibility:continue
        for seed in [20261229,20261230]:
            rng=np.random.default_rng(seed+200000);perm=np.arange(len(ids))
            # Preserve first month and exact reach-specific missingness history.
            keys=[(int(st[0,i]),*map(bool,known[:,i])) for i in range(len(ids))]
            groups={}
            for i,k in enumerate(keys):groups.setdefault(k,[]).append(i)
            for group in groups.values():perm[group]=rng.permutation(group)
            sp=st[:,perm];assert np.array_equal(sp[0],st[0]) and np.array_equal(sp<0,st<0)
            for arm,states in [("actual",st),("spatial",sp),("temporal",st[[0,2,1]])]:
                lo=reachable(states,edges,4,False);hi=reachable(states,edges,4,True)
                for policy in POLICIES:
                    c,stranded,moves,km,unknown,active=simulate(ids,edges,length,states,initial,seed,policy,substeps=12)
                    visit=c[:,:,root].sum()/max(c.sum(),1)
                    rows.append({"network":net,"quarter_months":quarter,"seed":seed,"arm":arm,"policy":policy,"movement":moves,"distance_per_month":km*12,"stranded":stranded,"unknown":unknown,"active_movement":active,"root_visit_fraction":float(visit),"reach_final_lower":lo["reach_final"],"reach_final_upper":hi["reach_final"],**metrics(c)})
    print("NETWORK_QUARTER_BOIDS "+json.dumps({"shard":a.shard,"network":net,"rows":len(rows)}),flush=True)
a.out.mkdir(exist_ok=True,parents=True)
pd.DataFrame(coverage,columns=["network","quarter_months","known_fraction","min_month_coverage","wet_fraction","initial_wet","eligible"]).to_csv(a.out/"coverage.csv",index=False)
pd.DataFrame(rows,columns=["network","quarter_months","seed","arm","policy","movement","distance_per_month","stranded","unknown","active_movement","root_visit_fraction","reach_final_lower","reach_final_upper","individual_gain","clusters","clustered_fraction","heldout_gain_nats","scored_agents"]).to_csv(a.out/"runs.csv",index=False)
