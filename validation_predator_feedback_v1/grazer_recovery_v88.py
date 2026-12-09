"""V88 source-supported seasonal endpoint contrasts, no fits."""
import hashlib,io,json,math,datetime
from collections import defaultdict,Counter
from statistics import mean
from pathlib import Path
from independent_v38_source import get
from cattano_v39 import sheets
from protection_v77 import describe
U="https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0078969.s004&type=supplementary"
SHA="5e39cafa482263fd1d61ed6a3f35cc652e5a405aeafb3d249a5c4fe3dc3f4069"
E=(39892,40259,40616);S=("ON","PG","SC");ARMS=("00","10","01","11")
def num(x,nonnegative=True):
    v=float(x);assert math.isfinite(v) and (not nonnegative or v>=0);return v
def date(x):
    a=num(x);assert a.is_integer();return int(a)
def iso(d):return (datetime.date(1899,12,30)+datetime.timedelta(days=d)).isoformat()
def checked(h,r,expected,n):
    assert [h[k] for k in "ABCDEFGHI"[:len(expected)]]==expected,(h,expected)
    assert len(r)==n
    return [{name:x[col] for col,name in h.items()} for x in r]
def binary(s,p):
    if s in (p+"_con","Control"):return "0"
    if s in (p+"_rem","Removal"):return "1"
    raise ValueError("unrecognized "+p+" label "+s)
def parse_quad(a,cols,datekey=True,signed=False):
    ids={};rows={}
    for r in a:
        s,t,q=r["site"],r["transect"],r["quad"];assert s in S and t.startswith(s)
        u,c=binary(r["urch"],"u"),binary(r["chit"],"c")
        k=(s,t,q);label=u+c
        assert k not in ids or ids[k]==label;ids[k]=label
        d=date(r["date"]) if datekey else 0
        key=k+(d,);assert key not in rows
        rows[key]={name:num(r[name],not signed) for name in cols}
    assert len(ids)==72
    tr=defaultdict(list)
    for (s,t,q),v in ids.items():tr[s,t].append(v)
    assert len(tr)==18 and all(len(v)==4 and len({x[0] for x in v})==1 and Counter(x[1] for x in v)=={"0":2,"1":2} for v in tr.values())
    for s in S:assert Counter(v[0][0] for k,v in tr.items() if k[0]==s)=={"0":3,"1":3}
    dates=sorted({k[-1] for k in rows});assert len(rows)==72*len(dates)
    return ids,rows,dates
def cells(ids,rows,dates,cols):
    o={}
    for s in S:
        for d in dates:
            tr=defaultdict(list)
            for (site,t,q),arm in ids.items():
                if site==s:tr[t,arm].append(rows[site,t,q,d])
            assert len(tr)==12 and all(len(v)==2 for v in tr.values())
            values={a:{k:mean(mean(x[k] for x in v) for (t,b),v in tr.items() if a==b) for k in cols} for a in ARMS}
            o[s,d]=values
    return o
def contrasts(v,k):
    m={a:v[a][k] for a in ARMS}
    return dict(double=m["11"]-m["00"],urchin_only=m["10"]-m["00"],chiton_only=m["01"]-m["00"],interaction=m["11"]-m["10"]-m["01"]+m["00"])
def cover(sh):
    a=checked(*sh["percent cover time series"],["site","transect","quad","urch","chit","period","date","invertebrate","macroalgae"],792)
    cols=("invertebrate","macroalgae")
    ids,r,dates=parse_quad(a,cols);assert len(dates)==11 and all(d in dates for d in E)
    assert all(all(0<=v<=100 for v in x.values()) for x in r.values())
    period={str(d):sorted({x["period"] for x in a if date(x["date"])==d}) for d in dates}
    assert all(len(v)==1 for v in period.values())
    ca=cells(ids,r,dates,cols);results={}
    for k in cols:
        sites={}
        for s in S:
            d={str(j):dict(date=iso(j),cell_means={b:ca[s,j][b][k] for b in ARMS},contrasts=contrasts(ca[s,j],k)) for j in dates}
            adj={}
            for c in ("double","urchin_only","chiton_only","interaction"):
                b,e,l=[d[str(j)]["contrasts"][c] for j in E]
                adj[c]=dict(baseline=b,end=e,recovery=l,baseline_adjusted_end=e-b,baseline_adjusted_recovery=l-b,recovery_shift=l-e,remaining_ratio=(l-b)/(e-b) if e-b>0 else None)
            sites[s]=dict(trajectory=d,endpoints=adj)
        su={c:{k:describe({s:v["endpoints"][c][k] for s,v in sites.items()}) for k in ("baseline_adjusted_end","baseline_adjusted_recovery","recovery_shift")} for c in ("double","urchin_only","chiton_only","interaction")}
        gate=all((z:=v["endpoints"]["interaction"])["baseline_adjusted_end"]>0 and z["recovery_shift"]<0 and abs(z["baseline_adjusted_recovery"])<abs(z["baseline_adjusted_end"]) for v in sites.values())
        results[k]=dict(sites=sites,summary=su,attenuation_gate=gate)
    return ids,dict(status="COMPLETE",n=len(r),quadrats=len(ids),periods=period,dates=[iso(x) for x in dates],results=results)
def annual(sh,base):
    a=checked(*sh["ascid space change"],["site","transect","quad","urch","chit","space.dur","space.aft","ascid.dur","ascid.aft"],72)
    cols=("space.dur","space.aft","ascid.dur","ascid.aft")
    ids,r,ds=parse_quad(a,cols,False,True);assert ids==base
    ca=cells(ids,r,ds,cols);out={}
    for k in cols:
        z={s:dict(cell_means={a:ca[s,0][a][k] for a in ARMS},contrasts=contrasts(ca[s,0],k)) for s in S}
        out[k]=dict(sites=z,summary={c:describe({s:r["contrasts"][c] for s,r in z.items()}) for c in ("double","urchin_only","chiton_only","interaction")})
    return dict(status="COMPLETE",results=out)
def consumer(sh,base):
    a=checked(*sh["urchin density"],["site","transect","treat","period","date","urch.dens"],504)
    ids={};r={}
    for x in a:
        k=(x["site"],x["transect"]);v=binary(x["treat"],"u");assert k not in ids or ids[k]==v;ids[k]=v
        key=k+(date(x["date"]),);assert key not in r;r[key]=num(x["urch.dens"])
    assert len(ids)==18 and len(r)==504 and all(ids[s,t]==v[0] for (s,t,q),v in base.items())
    dates=sorted({k[-1] for k in r});assert len(dates)==28
    periods={str(d):sorted({x["period"] for x in a if date(x["date"])==d}) for d in dates}
    def nearest(ds):
        z=[min(ds,key=lambda x:(abs(x-e),x)) for e in E];assert all(abs(x-e)<=30 for x,e in zip(z,E));return z
    ud=nearest(dates);u={}
    for s in S:
        m={str(d):{arm:mean(r[s,t,d] for (ss,t),v in ids.items() if s==ss and arm==v) for arm in ("0","1")} for d in ud}
        ds=[m[str(d)]["1"]-m[str(d)]["0"] for d in ud];u[s]=dict(means=m,contrast=ds,adjusted_end=ds[1]-ds[0],adjusted_recovery=ds[2]-ds[0],recovery_shift=ds[2]-ds[1])
    c=checked(*sh["chiton density"],["site","transect","quad","urch","chit","period","date","chit.den"],1296)
    ci,cr,cds=parse_quad(c,("chit.den",));assert ci==base and len(cds)==18
    cd=nearest(cds);cc=cells(ci,cr,cd,("chit.den",));z={}
    for s in S:
        m={str(d):{a:mean(cc[s,d][u+a]["chit.den"] for u in ("0","1")) for a in ("0","1")} for d in cd}
        ds=[m[str(d)]["1"]-m[str(d)]["0"] for d in cd];z[s]=dict(means=m,contrast=ds,adjusted_end=ds[1]-ds[0],adjusted_recovery=ds[2]-ds[0],recovery_shift=ds[2]-ds[1])
    return dict(status="COMPLETE",urchin=dict(dates=[iso(d) for d in ud],serial=ud,periods=[periods[str(d)] for d in ud],sites=u),chiton=dict(dates=[iso(d) for d in cd],serial=cd,periods=[sorted({x["period"] for x in c if date(x["date"])==d}) for d in cd],sites=z))
def main():
    b=get(U,8*1024**2);assert hashlib.sha256(b).hexdigest()==SHA
    sh=sheets(b);meta=sh["metadata"][1]
    o=dict(status="COMPLETE_WITH_PANEL_GATES",source_sha256=SHA,metadata=meta)
    try:
        base,o["cover"]=cover(sh)
    except Exception as e:
        base=None;o["cover"]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    if base:
        for k,f in (("annual",annual),("consumer",consumer)):
            try:o[k]=f(sh,base)
            except Exception as e:o[k]=dict(status="SUPPORT_STOP",error=type(e).__name__+": "+str(e))
    p=Path("predator_v88_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V88_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
