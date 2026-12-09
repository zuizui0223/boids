"""V82 cross-factorial standing stock and paired isotope enrichment summaries."""
import csv,hashlib,io,json,math
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
from independent_v38_source import get
from protection_v77 import describe
U1="https://datadocs.bco-dmo.org/dataset/894169/file/wnLxGQ5TgXVzw8/894169_v2_algal_ash-free_dry_weights.csv"
H1="bdd45a228ef9feff5e9aa3ade382781d99be858acbcb0e3b051a6afd836708f5"
U2="https://datadocs.bco-dmo.org/file/LAAGpKZFmzMKEr/seaweed_NH4.csv"
H2="30ca07ac251d67de2e142bf009e1a3ed1ba52f6de13627d37df4bf362c2cb0a5"
TREAT=("All Present","None Present","Procedural","Urchins Only")
def load(u,h,n):
    b=get(u,2*1024**2);assert hashlib.sha256(b).hexdigest()==h
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));a=list(rd)
    assert len(a)==n and all(None not in r for r in a)
    return [{k:v.strip() for k,v in r.items()} for r in a]
def numeric(x,missing=False,nonnegative=True):
    if missing and x.lower() in ("","na","nan","nd","none","null"):return None
    v=float(x);assert math.isfinite(v) and (not nonnegative or v>=0);return v
def galapagos():
    a=load(U1,H1,512)
    assert len({(r["Trial"],r["Cage"]) for r in a})==512
    trials=sorted({r["Trial"] for r in a});assert len(trials)==8
    labels=sorted({r["N"] for r in a})
    if set(labels)!={"N+","No N"}:return dict(status="SOURCE_STOP",N_labels=labels)
    assert {r["Treatment"] for r in a}==set(TREAT)
    cells=defaultdict(list);counts=Counter();missing=[];audit=[]
    for r in a:
        g=(r["Trial"],r["Treatment"],r["N"]);counts[g]+=1
        x=numeric(r["Dry_weight"],True)
        if x is None:missing.append(list((r["Trial"],r["Cage"],r["Treatment"],r["N"])));continue
        cells[g].append(x)
        f=numeric(r["Foil_cup_weight"],True);w=numeric(r["Sample_and_foil_cup_weight"],True)
        if f is not None and w is not None:audit.append(abs(x-(w-f)))
    assert len(counts)==64 and all(v==8 for v in counts.values())
    eligible=[t for t in trials if all(len(cells[t,c,n])>=5 for c in TREAT for n in ("N+","No N"))]
    data={};summaries={}
    for scale,fn in (("raw_g",lambda x:x),("log1p_g",math.log1p)):
        rows={}
        for t in eligible:
            m={c:{n:mean(fn(x) for x in cells[t,c,n]) for n in ("No N","N+")} for c in TREAT}
            eff={c:m[c]["N+"]-m[c]["No N"] for c in TREAT}
            z={"interaction_none_all":eff["None Present"]-eff["All Present"],"interaction_none_procedural":eff["None Present"]-eff["Procedural"],"interaction_procedural_all":eff["Procedural"]-eff["All Present"]}
            for n in ("No N","N+"):
                z["exclusion_"+n]=m["None Present"][n]-m["All Present"][n]
                z["procedural_"+n]=m["Procedural"][n]-m["All Present"][n]
            rows[t]=dict(cell_means=m,nutrient=eff,contrasts=z)
        data[scale]=rows
        if rows:
            summaries[scale]={"nutrient":{c:describe({t:z["nutrient"][c] for t,z in rows.items()}) for c in TREAT},"contrasts":{c:describe({t:z["contrasts"][c] for t,z in rows.items()}) for c in next(iter(rows.values()))["contrasts"]},"cell_means":{c:{n:mean(z["cell_means"][c][n] for z in rows.values()) for n in ("No N","N+")} for c in TREAT}}
    q=summaries.get("raw_g",{}).get("contrasts",{}).get("interaction_none_all",{})
    gate=len(eligible)>=6 and q["positive"]>=math.ceil(.75*len(eligible)) and q["omission_range"][0]>0
    return dict(status="COMPLETE_DESCRIPTIVE",primary_gate=gate,source_rows=512,valid_mass=512-len(missing),missing=missing,eligible_trials=eligible,excluded_trials=sorted(set(trials)-set(eligible)),cell_counts={ "|".join(k):len(cells[k]) for k in sorted(counts)},raw_weight_audit=dict(n=len(audit),max_abs_error=max(audit) if audit else None,errors_gt_point002=sum(v>.002 for v in audit)),data=data,summaries=summaries)
def tidepool():
    a=load(U2,H2,54)
    assert set(r["species"] for r in a)=={"Corallina_vancouveriensis","Prionitis_sternbergii"}
    assert set(r["treatment"] for r in a)=={"pre","control","removal"}
    baseline=defaultdict(list);post=defaultdict(list);station_treat=defaultdict(set);audit=Counter()
    for r in a:
        y=numeric(r["d15N"],False,False);s=r["species"];t=r["treatment"];date=r["date"]
        assert len(date)==8 and date.isdigit()
        if t=="pre":baseline[s].append(y)
        else:
            assert r["station"] not in ("","none","nd","NA")
            post[s,r["station"],date,t].append(y);station_treat[r["station"]].add(t)
        audit[s+"|"+t+"|"+date]+=1
    assert all(len(z)==1 for z in station_treat.values()) and all(baseline.values())
    out={}
    for s in sorted(baseline):
        b=baseline[s];rows={}
        for t in ("control","removal"):
            cells={ (p,date):mean(v) for (sp,p,date,tr),v in post.items() if sp==s and tr==t}
            dates=sorted({date for p,date in cells});z={}
            for date in dates:
                values=[y for (p,j),y in cells.items() if j==date]
                z[date]=dict(n_pools=len(values),mean=mean(values),above_baseline_max=sum(y>max(b) for y in values))
            rows[t]=z
        out[s]=dict(pre_n=len(b),pre_mean=mean(b),pre_max=max(b),date_summaries=rows)
    s="Prionitis_sternbergii";dates=sorted({date for sp,p,date,t in post if sp==s});assert len(dates)>=2
    early,late=dates[0],dates[-1];base=mean(baseline[s]);bmax=max(baseline[s]);paired={}
    for t in ("control","removal"):
        a0={p:mean(v) for (sp,p,date,tr),v in post.items() if sp==s and date==early and tr==t};a1={p:mean(v) for (sp,p,date,tr),v in post.items() if sp==s and date==late and tr==t}
        pp=sorted(set(a0)&set(a1));rows={}
        for p in pp:
            x,y=a0[p],a1[p];rows[p]=dict(early=x,late=y,early_excess=x-base,late_excess=y-base,late_above_pre_max=y>bmax,change=y-x,excess_ratio=(y-base)/(x-base) if x>base else None)
        paired[t]=dict(n=len(pp),support=len(pp)>=3,early_n=len(a0),late_n=len(a1),pools=rows,early_mean=mean(a0[p] for p in pp) if pp else None,late_mean=mean(a1[p] for p in pp) if pp else None,late_above_pre_max=sum(r["late_above_pre_max"] for r in rows.values()),mean_excess_ratio=mean(r["excess_ratio"] for r in rows.values() if r["excess_ratio"] is not None) if any(r["excess_ratio"] is not None for r in rows.values()) else None)
    return dict(status="COMPLETE_DESCRIPTIVE",sample_counts=dict(audit),species=out,early=early,late=late,paired=paired,repeated_cells={"|".join(k):len(v) for k,v in post.items() if len(v)>1})
def main():
    panels={}
    for k,f in (("galapagos",galapagos),("tidepool",tidepool)):
        try:panels[k]=f()
        except Exception as e:panels[k]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    o=dict(status="COMPLETE_WITH_PANEL_GATES",panels=panels)
    p=Path("predator_v82_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V82_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
