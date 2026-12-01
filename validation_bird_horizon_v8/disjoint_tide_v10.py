"""v10 exact v9 cohort, disjoint training IDs and frozen tide component diagnostics."""
import argparse,hashlib,json,tempfile,time
from pathlib import Path
import numpy as np
import run as v8
import state_horizon_v9 as v9
RECEIPT=Path(__file__).with_name("v9_completed_receipt.json")
def features(rows,has_tide):
    z=ORIGINAL_FEATURES(rows,has_tide)
    if has_tide:
        a=np.array([r["tide"][0] for r in rows])
        z["HEIGHT"]=np.column_stack([z["HP"],a[:,0:2]])
        z["PHASE_RATE"]=np.column_stack([z["HP"],a[:,2:4]])
    return z
ORIGINAL_FEATURES=v8.features
def component_stats(a,models,seed):
    ix={m:i for i,m in enumerate(models)};rng=np.random.default_rng(seed)
    boot=a[rng.integers(len(a),size=(10000,len(a)))].mean(1)
    contrasts={}
    for m,n in (("HP","HEIGHT"),("HP","PHASE_RATE"),("HEIGHT","T0"),("PHASE_RATE","T0")):
        d=a[:,:,ix[m]]-a[:,:,ix[n]]
        b=boot[:,:,ix[m]]-boot[:,:,ix[n]]
        contrasts[m+"-"+n]={str(h):{"mean":float(d[:,j].mean()),"interval":np.quantile(b[:,j],[.025,.975]).tolist(),"positive":int((d[:,j]>0).sum()),"n":len(a)} for j,h in enumerate(v8.H)}
    return contrasts
def compact(panel):
    out={k:v for k,v in panel.items() if k!="offsets"};out["offsets"]={}
    for i,rs in panel.get("offsets",{}).items():
        out["offsets"][i]={}
        for k,d in rs.items():
            m=d["models"];a=np.array(d["anonymous_bird_loss_cube"]);w=np.array(d["anonymous_week_loss_cube"])
            out["offsets"][i][k]={g:{z:d[g][z] for z in d[g] if z!="horizons"} for g in ("bird","week")}
            for g in ("bird","week"):
                out["offsets"][i][k][g]["horizons"]={h:{q:v[q] for q in ("history","position","tide","true_vs_best_ghost","loss")} for h,v in d[g]["horizons"].items()}
            out["offsets"][i][k]["components_bird"]=component_stats(a,m,20261201)
            out["offsets"][i][k]["components_week"]=component_stats(w,m,20261202)
    return out
def main(site):
    ref=json.loads(RECEIPT.read_text())["sites"][site]
    assert ref["tide"]["status"]=="COMPLETED"
    path=Path("bird_disjoint_v10_"+site+".json")
    o={"site":site,"status":"SOURCE_ONLY","source":{}}
    try:
        with tempfile.TemporaryDirectory() as folder:
            rows={};rosters={}
            for year in (2010,2011):
                fp=Path(folder)/f"{year}.gz"
                mf=v8.fetch_original(site,year,fp)
                src=ref["summary"]["source"][str(year)]
                assert mf["original_sha256"]==src["GPS_sha256"]
                gr,qa=v8.read_hourly(fp,site);rosters[year]=set(gr)
                rows[year],aa=v9.anchors(gr,year)
                assert len(rows[year])==src["eligible_anchors"] and qa==src["GPS"]
                o["source"][str(year)]={"GPS_sha256":mf["original_sha256"],"roster_n":len(gr),"eligible":len(rows[year])}
            cache=v8.OriginalRwsCache(Path(folder)/"rws",sleeper=time.sleep)
            matched={}
            for year in (2010,2011):
                tide,meta=v8.observed_original_rws_year_cached(cache,v8.STATIONS[site],year)
                assert tide.provenance=="observed" and meta["gauge_rows"]==52561
                sha=hashlib.sha256()
                for t,h in zip(tide.times,tide.heights):sha.update((t.isoformat()+" "+float(h).hex()+"\n").encode())
                assert sha.hexdigest()==ref["summary"]["source"][str(year)]["RWS_canonical_SHA256"]
                o["source"][str(year)]["RWS_canonical_SHA256"]=sha.hexdigest()
                matched[year]=v8.match_tide(rows[year],tide)
            old=ref["tide"]["support"]
            assert (len(matched[2010]),len(matched[2011]))==(old["train"],old["test"])
            tr=v8.filter_birds([r for r in matched[2010] if r["bird"] not in rosters[2011]])
            te=matched[2011]
            assert not ({r["bird"] for r in tr}&rosters[2011])
            o["identity_split"]={"original_2010_roster":len(rosters[2010]),"original_2011_roster":len(rosters[2011]),"roster_overlap":len(rosters[2010]&rosters[2011]),"original_train_anchors":len(matched[2010]),"retained_train_anchors":len(tr),"retained_train_birds":len({r["bird"] for r in tr}),"test_anchors":len(te),"test_birds":len({r["bird"] for r in te}),"train_overlap_any_2011":0}
            print("V10_IDENTITY_SUPPORT "+json.dumps(o["identity_split"]),flush=True)
            v8.features=features
            try:out=v9.panel(tr,te,True)
            finally:v8.features=ORIGINAL_FEATURES
            if out["status"]=="COMPLETED":
                a=np.array(out["offsets"]["0"]["binary"]["anonymous_bird_loss_cube"])
                b=np.array(out["offsets"]["1"]["binary"]["anonymous_bird_loss_cube"])
                assert np.allclose(a,b,rtol=0,atol=1e-10)
                out["binary_offset_invariant"]=True
                out["binary_environment_gate"]=all(v["binary"]["bird"]["environment_gate"] for v in out["offsets"].values())
                out["binary_week_environment_gate"]=all(v["binary"]["week"]["environment_gate"] for v in out["offsets"].values())
            o["panel"]=out;o["status"]=out["status"]
    except (OSError,RuntimeError,ValueError,AssertionError) as e:
        o["status"]="SOURCE_OR_MODEL_STOP";o["reason"]=type(e).__name__+": "+str(e)[:400]
    o["claim_limit"]="Unseen literal tag identities within same historic island and year cohort; no independent population or causal tidal mechanism; native net displacement state is not rest/foraging."
    path.write_text(json.dumps(o,indent=2))
    if "panel" in o:print("V10_RESULT "+json.dumps(compact(o["panel"]),separators=(",",":")),flush=True)
    print("V10_SUMMARY "+json.dumps({k:v for k,v in o.items() if k!="panel"},separators=(",",":")),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",choices=list(v8.STATIONS),required=True);a=p.parse_args();v8.selftest();main(a.site)
