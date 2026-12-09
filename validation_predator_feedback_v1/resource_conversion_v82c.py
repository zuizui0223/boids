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
    assert len(counts)==64 and all(6<=v<=10 for v in counts.values())
    assert all(sum(v for (j,c,n),v in counts.items() if j==t)==64 for t in trials)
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
    assert {r["species"] for r in a}=={"Corallina_vancouveriensis","Prionitis_sternbergii"}
    pre=[numeric(r["d15N"],False,False) for r in a if r["species"]=="Corallina_vancouveriensis" and r["treatment"]=="pre"]
    assert len(pre)==6
    cor={}
    for t in ("control","removal"):
        z=[numeric(r["d15N"],False,False) for r in a if r["species"]=="Corallina_vancouveriensis" and r["treatment"]==t and r["date"]=="20110716"]
        assert len(z)==4
        cor[t]=dict(n=len(z),mean=mean(z),above_unpaired_pre_max=sum(x>max(pre) for x in z))
    rows={};dates=("20110713","20110716","20110717","20110719","20110722")
    for r in a:
        if r["species"]!="Prionitis_sternbergii":continue
        k=(r["treatment"],r["station"],r["date"]);assert k not in rows and k[0] in ("control","removal") and k[2] in dates
        rows[k]=numeric(r["d15N"],False,False)
    assert len(rows)==40
    by={}
    for t in ("control","removal"):
        pools=sorted({s for tr,s,d in rows if tr==t});assert len(pools)==4
        q={}
        for s in pools:
            z={j:rows[t,s,j] for j in dates}
            q[s]=dict(values=z,late_minus_first=z[dates[-1]]-z[dates[0]],late_minus_july16=z[dates[-1]]-z[dates[1]],july16_minus_first=z[dates[1]]-z[dates[0]])
        by[t]=dict(n=4,pools=q,date_means={j:mean(x["values"][j] for x in q.values()) for j in dates},late_above_first=sum(x["late_minus_first"]>0 for x in q.values()),late_below_july16=sum(x["late_minus_july16"]<0 for x in q.values()),late_minus_first=describe({s:x["late_minus_first"] for s,x in q.items()}),late_minus_july16=describe({s:x["late_minus_july16"] for s,x in q.items()}))
    return dict(status="COMPLETE_CALENDAR_DATE_CONTRAST",prionitis_explicit_pre_missing=True,dates=list(dates),prionitis=by,corallina=dict(pre_n=len(pre),pre_mean=mean(pre),pre_max=max(pre),july16=cor))
def main():
    panels={}
    for k,f in (("galapagos",galapagos),("tidepool",tidepool)):
        try:panels[k]=f()
        except Exception as e:panels[k]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    o=dict(status="COMPLETE_WITH_PANEL_GATES",prior_V82_stops_preserved=True,panels=panels)
    p=Path("predator_v82c_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V82C_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
