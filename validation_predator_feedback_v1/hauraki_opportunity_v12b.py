"""Hauraki bird-only feeding and richness on exact source-matched event support."""
import json, math
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from hauraki_schema_v11 import workbook,table,s,num
BIRDS=("PUFGAV","PROPAR","ARDGRI","MORSER","ARDBUL","ARDCAR","PTECOO","PELURI","STESTR","MACHAL","LARDOM","PTEGOU","PHAVAR","LARNOV","EUDMIN")
CETS=("DELDEL","TURTRU","BALBRY","BALBON","ORCORC")
KEYS=("Y","R5","D2","logN")
def integer(x):
    z=num(x)
    return int(z) if z is not None and z>=0 and z==int(z) else None
def index(h,k):
    assert h.count(k)==1,(k,h.count(k))
    return h.index(k)
def columns(h,keys):return [index(h,k) for k in keys]
def summary(v):
    a=np.asarray(v,dtype=float);n=len(a)
    if not n:return None
    rng=np.random.default_rng(20261206);bb=a[rng.integers(n,size=(10000,n))].mean(1)
    return dict(n=n,mean=float(a.mean()),interval=np.quantile(bb,[.025,.975]).tolist(),positive=int((a>0).sum()),negative=int((a<0).sum()),loo_min=float((a.sum()-a.max())/(n-1)) if n>1 else None,loo_max=float((a.sum()-a.min())/(n-1)) if n>1 else None)
def gate(q):
    return bool(q and q["n"]>=10 and 3*q["positive"]>=2*q["n"] and q["interval"][0]>0)
def neg_gate(q):
    return bool(q and q["n"]>=10 and 3*q["negative"]>=2*q["n"] and q["interval"][1]<0)
def metric(N,F=None):
    total=sum(N)
    if not total:return None
    o=dict(logN=math.log1p(total),Y=sum(F)/total if F is not None else None)
    if total>=5:
        den=math.comb(total,5)
        o.update(R5=sum(1-(math.comb(total-x,5)/den if total-x>=5 else 0.) for x in N if x),D2=total**2/sum(x*x for x in N))
        assert 1-1e-10<=o["R5"]<=5+1e-10 and 1-1e-10<=o["D2"]<=len(BIRDS)+1e-10
    return o
def average(z,fields):return {k:float(np.mean([r[k] for r in z])) for k in fields}
def by_date(d,fields):
    g=defaultdict(list)
    for r in d:g[r["date"]].append(r)
    v=[dict(date=k,delta=average([r["delta"] for r in z],fields),units=len(z)) for k,z in sorted(g.items())]
    q={f:summary([r["delta"][f] for r in v]) for f in fields}
    return dict(summary=q,positive_gate={f:gate(q[f]) for f in fields},negative_gate={f:neg_gate(q[f]) for f in fields},date_scores=v)
def between(rows,fields):
    g=defaultdict(list)
    for r in rows:g[r["date"],r["boat"]].append(r)
    d=[];stops=[]
    for (date,boat),z in sorted(g.items()):
        a=[r for r in z if r["C"]];b=[r for r in z if not r["C"]]
        if not a or not b:stops.append(dict(date=date,boat=boat,present=len(a),absent=len(b)));continue
        u=average(a,fields);v=average(b,fields)
        d.append(dict(date=date,boat=boat,present=len(a),absent=len(b),delta={k:u[k]-v[k] for k in fields},mean_present=u,mean_absent=v))
    return dict(events=len(rows),present=sum(r["C"] for r in rows),absent=sum(not r["C"] for r in rows),matched_events=sum(r["present"]+r["absent"] for r in d),matched_strata=len(d),strata=d,stops=stops,**by_date(d,fields))
def within(rows,fields):
    d=[];stops=[]
    for ev in rows:
        a=[r for r in ev["scans"] if r["C"]];b=[r for r in ev["scans"] if not r["C"]]
        if min(len(a),len(b))<2:stops.append(dict(code=ev["code"],present=len(a),absent=len(b)));continue
        u=average(a,fields);v=average(b,fields)
        d.append(dict(code=ev["code"],date=ev["date"],present=len(a),absent=len(b),delta={k:u[k]-v[k] for k in fields}))
    return dict(events=len(d),stopped=len(stops),event_scores=d,stops=stops,**by_date(d,fields))
def within_taxa(rows):
    d=[];stops=[];taxa=defaultdict(list)
    for ev in rows:
        z=[]
        for i,t in enumerate(BIRDS):
            a=[r["F"][i]/r["N"][i] for r in ev["scans"] if r["C"] and r["N"][i]>0]
            b=[r["F"][i]/r["N"][i] for r in ev["scans"] if not r["C"] and r["N"][i]>0]
            if min(len(a),len(b))<2:continue
            delta=float(np.mean(a)-np.mean(b));z.append(dict(taxon=t,delta=delta,n_present=len(a),n_absent=len(b)))
            taxa[t].append(dict(code=ev["code"],date=ev["date"],delta={"Y":delta}))
        if not z:stops.append(ev["code"]);continue
        d.append(dict(code=ev["code"],date=ev["date"],delta={"Y":float(np.mean([r["delta"] for r in z]))},taxa=z))
    return dict(events=len(d),stopped=len(stops),event_scores=d,stops=stops,taxon_results={t:dict(events=len(v),**by_date(v,("Y",))) for t,v in sorted(taxa.items())},**by_date(d,("Y",)))
def main():
    wb=workbook();hc,cr=table(wb,"ClusterDATA");assert len(cr)==179
    roster={s(r[0]):dict(zip(hc,r)) for r in cr};assert len(roster)==179
    hm,mr=table(wb,"MASTER (values only)");hb,br=table(wb,"Behaviours")
    gm=defaultdict(list);gb=defaultdict(list)
    for r in mr:
        e=s(r[index(hm,"Code")])
        if e in roster:gm[e].append(r)
    for r in br:
        e=s(r[index(hb,"Code")])
        if e in roster:gb[e].append(r)
    assert set(gm)==set(gb)==set(roster) and sum(map(len,gm.values()))==sum(map(len,gb.values()))==1333
    mi=columns(hm,[k+"_total" for k in BIRDS+CETS])
    bi=columns(hb,[("MORESER" if k=="MORSER" else k)+"_total" for k in BIRDS+CETS])
    fi=columns(hb,[k+("_feeding" if k=="ARDBUL" else "_foraging") for k in BIRDS])
    dti=index(hm,"Date");boi=index(hm,"boat");si=index(hm,"Season");ti=index(hm,"t0 in minutes (m)")
    events=[];initial=[];unrestricted=[];stops=[];scan_stops=Counter();mismatch=Counter();roster_c=Counter();all_c=Counter()
    for e in sorted(roster):
        mm,bb=gm[e],gb[e];assert len(mm)==len(bb)
        dates={s(x[dti])[:10] for x in mm};boats={s(x[boi]) for x in mm};seasons={s(x[si]) for x in mm}
        assert len(dates)==len(boats)==len(seasons)==1 and all(dates) and all(boats)
        meta=dict(code=e,date=next(iter(dates)),boat=next(iter(boats)),season=next(iter(seasons)))
        ma=[[integer(x[i]) for i in mi] for x in mm];ba=[[integer(x[i]) for i in bi] for x in bb]
        c0=[num(roster[e][k]) for k in ("DELDEL","TURTRU","BALBRY")]
        assert all(v is not None and v>=0 for v in c0)
        roster_c[int(any(c0))]+=1
        if any(v is None for a in ma+ba for v in a):
            stops.append(dict(meta,reason="INVALID_TOTAL_IN_EVENT"));continue
        M=np.array(ma);B=np.array(ba);diff=M.max(0)!=B.max(0)
        if diff.any():
            for k,flag in zip(BIRDS+CETS,diff):
                if flag:mismatch[k]+=1
            stops.append(dict(meta,reason="TOTAL_MAX_MISMATCH",taxa=[k for k,f in zip(BIRDS+CETS,diff) if f]));continue
        if any(bool(B[:,len(BIRDS)+CETS.index(k)].max())!=bool(v) for k,v in zip(("DELDEL","TURTRU","BALBRY"),c0)):
            stops.append(dict(meta,reason="CLUSTER_CETACEAN_PRESENCE_MISMATCH"));continue
        C=bool(B[:,len(BIRDS):].max()>0);all_c[int(C)]+=1
        sc=[];un=[]
        for x,a in zip(bb,ba):
            N=a[:len(BIRDS)];F=[integer(x[i]) for i in fi]
            if any(f is None or f>n for f,n in zip(F,N)):
                scan_stops["INVALID_FORAGING_COUNT"]+=1;continue
            if not sum(N):scan_stops["ZERO_BIRD_PANEL"]+=1;continue
            q=metric(N,F);row=dict(q,N=N,F=F,C=bool(sum(a[len(BIRDS):])))
            un.append(row)
            if sum(N)>=5:sc.append(row)
            else:scan_stops["LT5_BIRDS"]+=1
        if un:unrestricted.append(dict(meta,C=C,**average(un,("Y","logN"))))
        if not sc:stops.append(dict(meta,reason="NO_VALID_COMMON_SCAN"));continue
        events.append(dict(meta,C=C,scans=sc,**average(sc,KEYS)))
        z0=[x for x in mm if num(x[ti]) is not None and abs(num(x[ti]))<1e-8]
        if len(z0)==1:
            a=[integer(z0[0][i]) for i in mi];N=a[:len(BIRDS)]
            if sum(N)>=5:
                q=metric(N);initial.append(dict(meta,C=bool(sum(a[len(BIRDS):])),**{k:q[k] for k in ("R5","D2","logN")}))
    assert len(events)+len(stops)==179
    out=dict(status="COMPLETED_EXPLORATORY",source_events=179,source_scans=1333,cluster_fractional_cetacean_cells=sum(num(row[k])!=int(num(row[k])) for row in roster.values() for k in ("DELDEL","TURTRU","BALBRY")),source_dates=len({s(x[dti])[:10] for z in gm.values() for x in z}),bird_panel=list(BIRDS),cetacean_panel=list(CETS),cluster_cetacean_counts=dict(roster_c),max_matched_cetacean_counts=dict(all_c),admitted_events=len(events),admitted_scans=sum(len(e["scans"]) for e in events),admitted_dates=len({e["date"] for e in events}),event_stops=stops,event_stop_counts=dict(Counter(z["reason"] for z in stops)),max_mismatch_taxa=dict(mismatch),scan_stops=dict(scan_stops),between=between(events,KEYS),initial=between(initial,("R5","D2","logN")),unrestricted=between(unrestricted,("Y","logN")),within=within(events,KEYS),same_taxon=within_taxa(events),claim_limit="Observed scans of selected feeding events; cetacean co-occurrence not causal facilitation; 15 bird taxa, no actual prey capture or standardized ocean-wide availability.")
    Path("hauraki_bird_opportunity_v12b.json").write_text(json.dumps(out,indent=2))
    def compact(q):
        return {k:v for k,v in q.items() if k not in ("strata","stops","event_scores","taxon_results")}
    o={k:v for k,v in out.items() if k not in ("between","initial","unrestricted","within","same_taxon","event_stops")}
    for k in ("between","initial","unrestricted","within","same_taxon"):o[k]=compact(out[k])
    o["same_taxon"]["taxon_results"]={k:compact(v) for k,v in out["same_taxon"]["taxon_results"].items()}
    print("HAURAKI_OPPORTUNITY_V12B_RESULT "+json.dumps(o,separators=(",",":")),flush=True)
if __name__=="__main__":main()
