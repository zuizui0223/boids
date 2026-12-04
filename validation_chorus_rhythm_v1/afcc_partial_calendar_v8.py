"""Partial-calendar sensitivity; preserve exact observed month mask, never infer missing absence."""
import hashlib,json
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from afcc_seasonal_v7 import load,stats,chain,boot
def main():
    h,rows=load("AFCC_seasonal_presence.csv")
    assert h==["Location","Label","Chorus ID","J","F","M","A","M","J","J","A","S","O","N","D"]
    assert all(len(r)==15 for r in rows) and len({(r[1],r[2]) for r in rows})==301
    groups=defaultdict(list);excluded=Counter();codes=Counter()
    for r in rows:
        q=tuple(v.strip() for v in r[3:]);codes.update(q)
        if not all(v in ("0","1","2","3") for v in q):excluded["UNRECOGNIZED_CODE"]+=1;continue
        mask=tuple(v in ("0","1") for v in q);n=sum(mask)
        if n==12:excluded["COMPLETE_CALENDAR"]+=1;continue
        if n<6:excluded["LT6_VALID_MONTHS"]+=1;continue
        groups[r[1],mask].append(q)
    rec=[];stop=[]
    for (label,mask),rows in sorted(groups.items()):
        m=np.asarray(mask);n=int(m.sum());adj=int((m&np.roll(m,1)).sum())
        d=dict(label=label,valid_month_mask="".join("1" if k else "0" for k in m),available_months=n,adjacent_observed_pairs=adj,rows=len(rows))
        if len(rows)<3 or adj<3:
            stop.append(dict(d,reason="MASK_SUPPORT_STOP"));continue
        x=np.array([[int(v=="1") for v in r] for r in rows],dtype=np.int8)
        assert not np.any(x[:,~m])
        r=x.sum(1);c=x.sum(0);vr=(r>0)&(r<n);vc=m&(c>0)&(c<len(x))
        d.update(variable_rows=int(vr.sum()),variable_columns=int(vc.sum()))
        if vr.sum()<2 or vc.sum()<4:
            stop.append(dict(d,reason="VARIABLE_MARGIN_STOP"));continue
        if not any((x[i]>x[j]).any() and (x[i]<x[j]).any() for i in range(len(x)) for j in range(i)):
            stop.append(dict(d,reason="NO_NONTRIVIAL_SWITCH"));continue
        obs=stats(x,vr);seed=int.from_bytes(hashlib.sha256(("AFCCv8:"+label+":"+d["valid_month_mask"]).encode()).digest()[:8],"little")
        rs=[chain(x,vr,seed+i) for i in range(4)];v=np.concatenate([z[0] for z in rs]);mov=[z[1] for z in rs];sd=float(v[:,0].std());cr=float(np.ptp([z[0][:,0].mean() for z in rs]))
        d.update(observed=obs[0],null_mean=float(v[:,0].mean()),null_sd=sd,delta=float(obs[0]-v[:,0].mean()),move_rates=mov,chain_mean_range=cr)
        if sd<=1e-12 or cr>.5*sd or min(mov)<.01:stop.append(dict(d,reason="NULL_DIAGNOSTIC_STOP"))
        else:rec.append(d)
        print("PARTIAL_STRATUM",label,d["valid_month_mask"],len(rows),d["delta"],flush=True)
    by=defaultdict(list)
    for d in rec:by[d["label"]].append(d["delta"])
    dd={k:float(np.mean(v)) for k,v in by.items()};q=boot(list(dd.values()))
    gate=bool(q and q["n"]>=10 and 3*q["positive"]>=2*q["n"] and q["interval"][0]>0 and q["loo_min"]>0)
    out=dict(status="COMPLETED_PARTIAL_CALENDAR_SENSITIVITY",source_rows=301,source_labels=len({r[1] for r in load("AFCC_seasonal_presence.csv")[1]}),monthly_codes=dict(codes),excluded_rows=dict(excluded),mask_groups=len(groups),eligible_partial_rows=sum(len(v) for v in groups.values()),admitted_rows=sum(v["rows"] for v in rec),admitted_strata=len(rec),admitted_labels=len(by),label_deltas=dd,summary=q,gate=gate,admitted=rec,stops=stop,claim_limit="Partial observed-month coherence only, not missing-month absence or unbiased annual activity; same original catalogue.")
    Path("afcc_partial_calendar_v8.json").write_text(json.dumps(out,indent=2))
    print("AFCC_PARTIAL_RESULT "+json.dumps({**{k:v for k,v in out.items() if k not in ("admitted","stops")},"stop_counts":dict(Counter(r["reason"] for r in stop))},separators=(",",":")),flush=True)
if __name__=="__main__":main()
