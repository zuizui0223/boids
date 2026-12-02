"""AFCC shape-conditioned seasonal phase forecast using original NOAA climatology."""
import hashlib,json,math,tempfile
from datetime import date
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from netCDF4 import Dataset,num2date
from scipy.optimize import minimize
from scipy.special import logsumexp
import afcc_photoperiod_v11 as v11
from afcc_seasonal_v7 import load,boot
from external_source_v6 import get
REF=Path(__file__).with_name("afcc_photoperiod_v11_receipt.json")
URL="https://downloads.psl.noaa.gov/Datasets/noaa.oisst.v2.highres/sst.mon.ltm.1991-2020.nc"
FALLBACK="https://psl.noaa.gov/thredds/fileServer/Datasets/noaa.oisst.v2.highres/sst.mon.ltm.1991-2020.nc"
MODELS={"U":(),"E":(0,),"ED":(0,1),"ET":(0,2),"EDT":(0,1,2),"EDT2":(0,1,2,3)}
def fetch():
    errors=[]
    for u in (URL,FALLBACK):
        try:
            raw=get(u,60*1024**2,timeout=90)
            assert len(raw)==45945542,(len(raw),"CATALOG_BYTES")
            print("SST_SOURCE",u,len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
            return raw,dict(url=u,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),transport_errors=errors)
        except Exception as e:
            errors.append(dict(url=u,error=type(e).__name__+": "+str(e)[:200]));print("SST_TRANSPORT_STOP",errors[-1],flush=True)
    raise RuntimeError(str(errors))
def geometry(lat):
    days=np.array([date(2001,m,15).timetuple().tm_yday for m in range(1,13)])
    dec=np.deg2rad(23.43928)*np.sin(2*np.pi*(days-80)/365.2425)
    return 24/np.pi*np.arccos(-np.tan(np.deg2rad(lat))*np.tan(dec))
def distance(lat,lon,a,b):
    p=np.deg2rad(lat);q=np.deg2rad(a);d=np.deg2rad(b-lon)
    x=np.sin((q-p)/2)**2+np.cos(p)*np.cos(q)*np.sin(d/2)**2
    return 6371*2*np.arcsin(np.sqrt(np.clip(x,0,1)))
def extract(raw,rows):
    out=[];stops=[]
    with Dataset("oisst.nc",memory=raw) as nc:
        v=nc["sst"];k=nc["valid_yr_count"];lat=np.asarray(nc["lat"][:]);lon=np.asarray(nc["lon"][:])
        t=nc["time"];months=[int(x.month) for x in num2date(t[:],t.units,calendar=getattr(t,"calendar","standard"))]
        assert months==list(range(1,13)),months
        assert v.dimensions==k.dimensions==("time","lat","lon") and v.shape==k.shape==(12,720,1440)
        assert str(v.units).lower() in ("degc","degrees_celsius","degree_celsius"),v.units
        assert np.allclose(np.abs(np.diff(lat)),.25) and np.allclose(np.diff(lon),.25)
        meta=dict(shape=list(v.shape),units=v.units,months=months,climo_period=getattr(t,"climo_period",None),title=getattr(nc,"title",None),source=getattr(nc,"source",None))
        assert "1991" in str(meta["climo_period"]) and "2020" in str(meta["climo_period"]),meta
        for row in rows:
            la=row["lat"];lo=row["lon"]%360
            i=np.flatnonzero(abs(lat-la)<=1.);j=np.flatnonzero(abs(lon-lo)<=1.)
            a=np.ma.filled(v[:,i[0]:i[-1]+1,j[0]:j[-1]+1].astype(float),np.nan);c=np.ma.filled(k[:,i[0]:i[-1]+1,j[0]:j[-1]+1].astype(float),np.nan)
            x,y=np.meshgrid(lat[i],lon[j],indexing="ij");d=distance(la,lo,x,y)
            valid=np.all(np.isfinite(a)&(a>=-3)&(a<=45)&np.isfinite(c)&(c>=25)&(c<=30),axis=0)&(d<=50)
            if not valid.any():stops.append(dict(label=row["label"],reason="NO_WET_CELL_WITHIN_50KM"));continue
            ij=np.unravel_index(np.argmin(np.where(valid,d,np.inf)),d.shape);s=a[:,ij[0],ij[1]];n=c[:,ij[0],ij[1]]
            out.append(dict(row,sst=s.tolist(),sst_range=float(np.ptp(s)),sst_mean=float(s.mean()),cell_lat=float(x[ij]),cell_lon=float(y[ij]),distance_km=float(d[ij]),valid_yr_count=n.astype(int).tolist(),daylight=geometry(la).tolist()))
    return out,stops,meta
def candidates(r,site):
    z=sorted({tuple(np.roll(r,k).tolist()) for k in range(12)})
    assert len(z)>=2 and tuple(r.tolist()) in z
    a=np.array(z);q=np.column_stack([np.log1p(site["monthly_days"]),site["daylight"],site["sst"],np.square(site["sst"])])
    X=(a@q)/r.sum();X-=X.mean(axis=0)
    return dict(label=site["label"],lat=site["lat"],lon=site["lon"],X=X,obs=z.index(tuple(r.tolist())),n=len(z))
def weights(rows,shift):
    g=defaultdict(Counter)
    for r in rows:g[v11.block(r,shift)][r["label"]]+=1
    w=np.array([1/(len(g)*len(g[v11.block(r,shift)])*g[v11.block(r,shift)][r["label"]]) for r in rows])
    assert abs(w.sum()-1)<1e-10
    return w
def arrays(rows,ids):
    a=np.zeros((len(rows),12,len(ids)));mask=np.zeros((len(rows),12),dtype=bool);obs=[]
    for i,r in enumerate(rows):
        n=r["n"];a[i,:n]=r["X"][:,list(ids)];mask[i,:n]=True;obs.append(r["obs"])
    return a,mask,np.array(obs)
def fit_predict(train,test,ids,shift):
    if not ids:return np.array([math.log(x["n"]) for x in test]),[]
    a,m,o=arrays(train,ids);b,mm,oo=arrays(test,ids);w=weights(train,shift)
    scale=np.sqrt(np.sum(w[:,None]*(a*a).sum(axis=1)/m.sum(axis=1)[:,None],axis=0));scale=np.where(scale>1e-10,scale,1.)
    a=a/scale;b=b/scale;idx=np.arange(len(a));target=a[idx,o]
    def fun(beta):
        u=np.where(m,a@beta,-np.inf);lse=logsumexp(u,axis=1);pr=np.exp(u-lse[:,None]);loss=np.sum(w*(lse-target@beta))+.025*(beta@beta)
        grad=np.sum(w[:,None]*(np.einsum("ij,ijk->ik",pr,a)-target),axis=0)+.05*beta
        return loss,grad
    f=minimize(fun,np.zeros(len(ids)),jac=True,method="L-BFGS-B",options=dict(maxiter=1000,ftol=1e-12,gtol=1e-8))
    assert f.success and np.isfinite(f.x).all(),str(f.message)
    u=np.where(mm,b@f.x,-np.inf);score=logsumexp(u,axis=1)-u[np.arange(len(test)),oo]
    return score,f.x.tolist()
def panel(rows,shift):
    cells=defaultdict(list)
    for r in rows:cells[v11.block(r,shift)].append(r)
    nlab=len({r["label"] for r in rows});nblocks=len(cells)
    if nblocks<3:return dict(status="SOURCE_SUPPORT_STOP",labels=nlab,blocks=nblocks,entries=len(rows),gate=False)
    out=[]
    for cell,test in sorted(cells.items()):
        train=[r for k,v in cells.items() if k!=cell for r in v]
        w=weights(test,shift);L={m:float(w@fit_predict(train,test,ids,shift)[0]) for m,ids in MODELS.items()}
        out.append(dict(block=list(cell),labels=len({r["label"] for r in test}),entries=len(test),loss=L))
    gains={}
    for a,b in (("U","E"),("E","ED"),("E","ET"),("ED","ET"),("ED","EDT"),("ET","EDT"),("EDT","EDT2")):
        gains[a+"-"+b]=boot([r["loss"][a]-r["loss"][b] for r in out])
    q=gains["ED-EDT"];gate=bool(nlab>=10 and nblocks>=6 and 3*q["positive"]>=2*nblocks and q["interval"][0]>0)
    coeff={m:fit_predict(rows,rows,ids,shift)[1] for m,ids in MODELS.items()}
    return dict(status="EVALUATED",labels=nlab,blocks=nblocks,entries=len(rows),gate=gate,gains=gains,mean_loss={m:float(np.mean([r["loss"][m] for r in out])) for m in MODELS},heldout=out,full_fit_standardized_coefficients=coeff)
def main():
    ref=json.loads(REF.read_text());src=ref["rows"]
    h,rr=load("AFCC_seasonal_presence.csv");assert len(rr)==301
    by=defaultdict(list)
    for r in rr:
        if all(v.strip() in ("0","1") for v in r[3:]):by[r[1]].append(np.array([int(v.strip()) for v in r[3:]],dtype=int))
    assert len(src)==26 and sum(len(by[s["label"]]) for s in src)==121
    for s in src:
        r=by[s["label"]];assert len(r)==s["complete"] and abs(np.mean([x.sum() for x in r])-s["breadth"])<1e-12
    raw,source=fetch();sites,stops,meta=extract(raw,src)
    print("SST_ADMISSION "+json.dumps(dict(source=source,metadata=meta,sites=sites,stops=stops),separators=(",",":")),flush=True)
    def rows_for(s):return [candidates(r,x) for x in s for r in by[x["label"]] if 0<r.sum()<12]
    strict=[s for s in sites if s["distance_km"]<=25.]
    a=panel(rows_for(sites),0);b=panel(rows_for(sites),2.5);c=panel(rows_for(strict),0);d=panel(rows_for(strict),2.5)
    breadth=v11.panel([dict(s,amp=s["sst_range"]) for s in sites],0)
    o=dict(status="COMPLETED_EXPLORATORY",source=source,metadata=meta,admitted_sites=sites,stops=stops,main=a,shifted=b,strict=c,strict_shifted=d,breadth_SST_range=breadth,primary_gate=bool(a["gate"] and b["gate"]),strict_gate=bool(c["gate"] and d["gate"]),claim_limit="Conditional rotation skill of surface-temperature climatology, not actual bottom water or causal cues; original catalogue, not independent replication.")
    Path("afcc_sst_phase_v12.json").write_text(json.dumps(o,indent=2))
    compact={**{k:v for k,v in o.items() if k!="admitted_sites"},"n_admitted_sites":len(sites),"n_strict_sites":len(strict),"site_summary":[{k:s[k] for k in ("label","sst_range","sst_mean","distance_km","lat","lon")} for s in sites]}
    print("AFCC_SST_PHASE_RESULT "+json.dumps(compact,separators=(",",":")),flush=True)
if __name__=="__main__":main()
