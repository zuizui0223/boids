"""AFCC v13 regional rain climatology and fixed tropical-regime interactions."""
import hashlib,json,math
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from netCDF4 import Dataset,num2date
import afcc_sst_phase_v12 as v12
import afcc_photoperiod_v11 as v11
from afcc_seasonal_v7 import load,boot
from external_source_v6 import get
REF=Path(__file__).with_name("afcc_sst_phase_v12_receipt.json")
URL="https://downloads.psl.noaa.gov/Datasets/gpcp/precip.mon.ltm.1991-2020.nc"
FB="https://psl.noaa.gov/thredds/fileServer/Datasets/gpcp/precip.mon.ltm.1991-2020.nc"
MODELS={"U":(),"E":(0,),"ED":(0,1),"ET":(0,2),"EDT":(0,1,2),"EP":(0,3),"EDP":(0,1,3),"EDTP":(0,1,2,3),"EDTPG":(0,1,2,3,4,5,6)}
def fetch():
    errs=[]
    for u in (URL,FB):
        try:
            raw=get(u,2*1024**2,timeout=60)
            assert len(raw)==677810,(len(raw),"CATALOG_BYTES")
            meta=dict(url=u,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),transport_errors=errs)
            print("GPCP_SOURCE "+json.dumps(meta),flush=True)
            return raw,meta
        except Exception as e:
            errs.append(dict(url=u,error=type(e).__name__+": "+str(e)[:250]))
            print("GPCP_TRANSPORT_STOP "+json.dumps(errs[-1]),flush=True)
    raise RuntimeError(str(errs))
def extract(raw,sites):
    with Dataset("gpcp.nc",memory=raw) as nc:
        p=nc["precip"];n=nc["valid_yr_count"];lat=np.asarray(nc["lat"][:],dtype=float);lon=np.asarray(nc["lon"][:],dtype=float);t=nc["time"]
        months=[int(x.month) for x in num2date(t[:],t.units,calendar=getattr(t,"calendar","standard"))]
        assert months==list(range(1,13)) and p.shape==n.shape==(12,72,144) and p.dimensions==n.dimensions==("time","lat","lon")
        assert p.units=="mm/day" and np.allclose(abs(np.diff(lat)),2.5) and np.allclose(np.diff(lon),2.5)
        assert "1991" in t.climo_period and "2020" in t.climo_period
        meta=dict(title=getattr(nc,"title",None),period=t.climo_period,shape=list(p.shape),units=p.units,months=months)
        a=np.ma.filled(p[:].astype(float),np.nan);k=np.ma.filled(n[:].astype(float),np.nan)
        valid=np.all(np.isfinite(a)&(a>=0)&(a<=100)&np.isfinite(k)&(k>=25)&(k<=30),axis=0)
        out=[];stops=[]
        for site in sites:
            la=site["lat"];lo=site["lon"]%360
            d=v12.distance(la,lo,lat[:,None],lon[None,:]);i,j=np.unravel_index(np.argmin(d),d.shape)
            if not valid[i,j] or d[i,j]>200:
                stops.append(dict(label=site["label"],reason="NEAREST_GRID_INVALID_OR_DISTANT"));continue
            ir=np.argsort(lat);ls=lat[ir];b=int(np.searchsorted(ls,la));c=int(np.searchsorted(lon,lo))
            assert 0<b<len(ls) and 0<c<len(lon)
            i0,i1=ir[b-1],ir[b];j0,j1=c-1,c;fy=(la-lat[i0])/(lat[i1]-lat[i0]);fx=(lo-lon[j0])/(lon[j1]-lon[j0])
            inds=[(i0,j0),(i0,j1),(i1,j0),(i1,j1)];w=[(1-fy)*(1-fx),(1-fy)*fx,fy*(1-fx),fy*fx]
            assert min(w)>=-1e-12 and abs(sum(w)-1)<1e-12
            bilinear=np.sum([wt*a[:,ii,jj] for (ii,jj),wt in zip(inds,w)],axis=0).tolist() if all(valid[ii,jj] for ii,jj in inds) else None
            q=a[:,i,j]
            out.append(dict(site,precip=q.tolist(),precip_bilinear=bilinear,precip_cell_lat=float(lat[i]),precip_cell_lon=float(lon[j]),precip_distance_km=float(d[i,j]),precip_valid_years=k[:,i,j].astype(int).tolist(),precip_range=float(np.ptp(q)),precip_cv=float(q.std()/q.mean()) if q.mean()>0 else None,tropical=abs(la)<=23.43928))
    return out,stops,meta
def make_rows(sites,by,bilinear=False):
    rows=[]
    for s in sites:
        for r in by[s["label"]]:
            if not 0<r.sum()<12:continue
            q=v12.candidates(r,s)
            z=sorted({tuple(np.roll(r,k).tolist()) for k in range(12)})
            a=np.array(z);p=(a@np.asarray(s["precip_bilinear"] if bilinear else s["precip"]))/r.sum()
            p-=p.mean()
            X=np.column_stack([q["X"][:,:3],p]);G=int(s["tropical"])
            q["X"]=np.column_stack([X,X[:,1:]*G]);q["tropical"]=bool(G)
            assert q["X"].shape==(q["n"],7) and np.all(np.isfinite(q["X"])) and np.max(np.abs(q["X"].mean(0)))<1e-10
            rows.append(q)
    return rows
def panel(rows,shift):
    cells=defaultdict(list)
    for r in rows:cells[v11.block(r,shift)].append(r)
    nlab=len({r["label"] for r in rows});nb=len(cells)
    support={}
    for g in (False,True):
        sub=[r for r in rows if r["tropical"]==g]
        support[str(g)]=dict(labels=len({r["label"] for r in sub}),blocks=len({v11.block(r,shift) for r in sub}),entries=len(sub))
    if nb<3:return dict(status="SUPPORT_STOP",labels=nlab,blocks=nb,regimes=support,gates={"rain":False,"regime":False})
    out=[]
    for key,test in sorted(cells.items()):
        train=[r for k,v in cells.items() if k!=key for r in v]
        w=v12.weights(test,shift);L={m:float(w@v12.fit_predict(train,test,ids,shift)[0]) for m,ids in MODELS.items()}
        out.append(dict(block=list(key),labels=len({r["label"] for r in test}),entries=len(test),loss=L))
    gains={a+"-"+b:boot([r["loss"][a]-r["loss"][b] for r in out]) for a,b in (("U","E"),("E","ED"),("E","ET"),("ED","EDT"),("E","EP"),("ED","EDP"),("EDT","EDTP"),("EDTP","EDTPG"),("U","EDTPG"))}
    def gate(key):
        q=gains[key];return bool(nlab>=10 and nb>=6 and 3*q["positive"]>=2*nb and q["interval"][0]>0)
    rg=all(s["labels"]>=5 and s["blocks"]>=3 for s in support.values())
    return dict(status="EVALUATED",labels=nlab,blocks=nb,entries=len(rows),regimes=support,gates=dict(rain=gate("EDT-EDTP"),regime=rg and gate("EDTP-EDTPG")),gains=gains,mean_loss={m:float(np.mean([r["loss"][m] for r in out])) for m in MODELS},heldout=out,full_fit_coefficients={m:v12.fit_predict(rows,rows,ids,shift)[1] for m,ids in MODELS.items()})
def replay(rows,ref,shift):
    cells=defaultdict(list)
    for r in rows:cells[v11.block(r,shift)].append(r)
    old={tuple(r["block"]):r for r in ref["heldout"]}
    assert set(cells)==set(old)
    diffs=[]
    for key,test in sorted(cells.items()):
        train=[r for k,v in cells.items() if k!=key for r in v]
        assert len(test)==old[key]["entries"] and len({r["label"] for r in test})==old[key]["labels"]
        for m in ("ED","EDT"):
            val=float(v12.weights(test,shift)@v12.fit_predict(train,test,MODELS[m],shift)[0])
            diffs.append(abs(val-old[key]["loss"][m]))
    assert max(diffs)<1e-8, max(diffs)
    return max(diffs)
def main():
    ref=json.loads(REF.read_text());sites=ref["admission"]["sites"]
    assert ref["status"]=="COMPLETED_EXPLORATORY" and len(sites)==26 and ref["source"]["sha256"]=="5bcb7c974b5e440466d477d209b02fa538a41f173cebe9611ab6e729c130c346"
    h,rr=load("AFCC_seasonal_presence.csv");assert len(rr)==301
    by=defaultdict(list)
    for r in rr:
        if all(v.strip() in ("0","1") for v in r[3:]):by[r[1]].append(np.array([int(v.strip()) for v in r[3:]],dtype=int))
    for s in sites:assert len(by[s["label"]])==s["complete"] and abs(np.mean([r.sum() for r in by[s["label"]]])-s["breadth"])<1e-12
    assert sum(len(by[s["label"]]) for s in sites)==121
    # Replay old baseline before the new climate dataset is fetched.
    prior=[v12.candidates(r,s) for s in sites for r in by[s["label"]] if 0<r.sum()<12]
    assert len(prior)==99 and len({r["label"] for r in prior})==25
    q=[replay(prior,ref["main"],0),replay(prior,ref["shifted"],2.5)]
    print("V12_REPLAY "+json.dumps(q),flush=True)
    raw,source=fetch();admitted,stops,meta=extract(raw,sites)
    print("GPCP_ADMISSION "+json.dumps(dict(source=source,metadata=meta,sites=admitted,stops=stops),separators=(",",":")),flush=True)
    a=make_rows(admitted,by);strict=[s for s in admitted if s["precip_bilinear"] is not None];b=make_rows(strict,by,True)
    m=panel(a,0);sh=panel(a,2.5);bm=panel(b,0);bs=panel(b,2.5)
    # Compare nearest-cell model on identical bilinear support.
    near=make_rows(strict,by);nm=panel(near,0);ns=panel(near,2.5)
    assert [r["label"] for r in near]==[r["label"] for r in b]
    breadth=v11.panel([dict(s,amp=s["precip_range"]) for s in admitted],0) if admitted else {}
    out=dict(status="COMPLETED_EXPLORATORY",source=source,metadata=meta,v12_replay=q,sites=admitted,stops=stops,main=m,shifted=sh,bilinear=bm,bilinear_shifted=bs,nearest_matched_bilinear=nm,nearest_matched_bilinear_shifted=ns,breadth_rain_range=breadth,primary_rain_gate=bool(m["gates"]["rain"] and sh["gates"]["rain"]),regime_gate=bool(m["gates"]["regime"] and sh["gates"]["regime"]),bilinear_rain_gate=bool(bm["gates"]["rain"] and bs["gates"]["rain"]),bilinear_regime_gate=bool(bm["gates"]["regime"] and bs["gates"]["regime"]),claim_limit="Coarse regional rainfall climatology and astronomical latitude regime, not local runoff, salinity, endogenous clocks, or causal mechanisms.")
    Path("afcc_rain_regime_v13.json").write_text(json.dumps(out,indent=2))
    compact={k:v for k,v in out.items() if k!="sites"}
    for k in ("main","shifted","bilinear","bilinear_shifted","nearest_matched_bilinear","nearest_matched_bilinear_shifted"):compact[k]={z:v for z,v in out[k].items() if z!="heldout"}
    compact["site_summary"]=[{k:s[k] for k in ("label","lat","lon","tropical","precip_cell_lat","precip_cell_lon","precip_distance_km","precip_range","precip_cv","precip","precip_bilinear")} for s in admitted]
    print("AFCC_RAIN_RESULT "+json.dumps(compact,separators=(",",":")),flush=True)
if __name__=="__main__":main()
