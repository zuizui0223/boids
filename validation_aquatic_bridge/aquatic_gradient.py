"""Gradient sampling bridge; paired stable-cell layout permutation control.
Observed ever-water graph geometry; all wet schedules and behavior synthetic.
"""
import argparse,json
from pathlib import Path
import numpy as np
from aquatic_graph import simulate,cluster_score,POLICIES
def compare(a,b):
    keys=["stranded_fraction","movement_fraction","clustered_fraction","heldout_gain_nats"]
    out={}
    for k in keys:
        v=[x[k]-y[k] for x,y in zip(a,b) if x[k] is not None and y[k] is not None]
        out[k]={"mean_delta":float(np.mean(v)) if v else None,"n_paired":len(v)}
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--landscapes",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--seeds",type=int,default=12);a=p.parse_args()
    manifest=json.loads((a.landscapes/"manifest.json").read_text());rows=[]
    for item in manifest["landscapes"]:
        with np.load(a.landscapes/item["file"],allow_pickle=False) as f:ids=f["ids"];stable=f["stable"]>0
        for seed in range(20261229,20261229+a.seeds):
            perm=np.random.default_rng(seed+200000).permutation(stable)
            assert perm.sum()==stable.sum()
            for layout,st in [("observed_layout",stable),("permuted_stable_labels",perm)]:
                for pers in [0.,.9]:
                    for policy in POLICIES:
                        counts,stranded,moves,wet=simulate(ids,st,seed,pers,policy)
                        rows.append({"basin":item["basin"],"gradient_stratum":item["cluster"],"seed":seed,"layout":layout,"persistence":pers,"policy":policy,"stranded_fraction":stranded,"movement_fraction":moves,"wet_fraction":wet,**cluster_score(counts)})
    by={(r["basin"],r["seed"],r["layout"],r["persistence"],r["policy"]):r for r in rows}
    paired=[]
    for item in manifest["landscapes"]:
        b=item["basin"]
        for pers in [0.,.9]:
            for policy in POLICIES:
                aa=[by[b,seed,"observed_layout",pers,policy] for seed in range(20261229,20261229+a.seeds)]
                bb=[by[b,seed,"permuted_stable_labels",pers,policy] for seed in range(20261229,20261229+a.seeds)]
                paired.append({"basin":b,"stratum":item["cluster"],"persistence":pers,"policy":policy,**compare(aa,bb)})
    brief=[]
    for pers in [0.,.9]:
        for policy in POLICIES:
            pp=[r for r in paired if r["persistence"]==pers and r["policy"]==policy]
            z={"persistence":pers,"policy":policy,"landscapes":len(pp)}
            for k in ["stranded_fraction","movement_fraction","clustered_fraction","heldout_gain_nats"]:
                v=[r[k]["mean_delta"] for r in pp if r[k]["mean_delta"] is not None]
                z[k]={"mean_landscape_delta":float(np.mean(v)) if v else None,"n_landscapes":len(v),"positive":sum(t>0 for t in v)}
            brief.append(z)
    result={"scope":"Observed aggregate GSW water-cell arrangement versus seed-paired random permutation of stable-cell labels on identical ever-water graph, same stable cell count (not area), hypothetical schedules and behavior. Initial wet locations sampled from each scenario with common seed, not necessarily identical positions. No real fish movement, hydrological connection, mortality or independent empirical replication. HDBSCAN on first-half wet-use profiles; noise retained; later same-agent scoring.","landscapes":len(manifest["landscapes"]),"runs":len(rows),"paired_by_landscape":paired,"summary":brief,"rows":rows}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("AQUATIC_GRADIENT "+json.dumps({"landscapes":result["landscapes"],"runs":len(rows),"summary":brief},allow_nan=False),flush=True)
if __name__=="__main__":main()
