"""NPPSD common-anchor co-detection across sampled spatial scales."""
import json,math
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
import nppsd_functional_v21 as old

R=6371.0088
MET=["bird","logdensity","surface","underwater","surface_minus_underwater"]
LONG_LABELS=["self","near","far","near_minus_self","far_minus_self","far_minus_near"]
SHORT_LABELS=["self","short","short_minus_self"]
def prepare():
    data=old.acquire()
    saved=old.acquire
    try:
        old.acquire=lambda:data
        l,bs,a=old.prepare()
    finally:old.acquire=saved
    assert (len(l),len(bs),a["trait_bird_species"],a["trait_bird_locations"],a["mammal_locations"])==(415896,265771,55,164248,23908),a
    t=data["L"][["location_id","local_date_time"]]
    l=l.merge(t,on="location_id",validate="one_to_one")
    dt=pd.to_datetime(l.local_date_time,format="%Y-%m-%d %H:%M:%S",errors="raise")
    l["seconds"]=(dt.dt.hour*3600+dt.dt.minute*60+dt.dt.second).astype(int)
    assert (dt.dt.strftime("%Y-%m-%d")==l.date).all()
    ad={k:v for k,v in a.items() if k not in ("trait_admission","mammal_names")}
    ad["duplicate_survey_date_coordinate_timestamp_rows"]=int(l.duplicated(["survey_id","date","lat","lon","seconds"],keep=False).sum())
    ad["admitted_noon_timestamp_locations"]=int(l.seconds.eq(12*3600).sum())
    return l,ad
def coords(lat,lon):
    a,b=np.deg2rad(lat),np.deg2rad(lon)
    return np.column_stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
def edges(lat,lon,t):
    v=coords(lat,lon)
    p=cKDTree(v).query_pairs(2*np.sin(50/(2*R))+1e-12,output_type="ndarray")
    if not len(p):return tuple(np.array([],dtype=d) for d in (int,int,float,float,int,int))
    i,j=p.T
    d=2*R*np.arcsin(np.clip(np.linalg.norm(v[i]-v[j],axis=1)/2,0,1))
    h=np.abs(t[i]-t[j])/3600
    good=(d>1e-8)&(d<=50+1e-8)&(h>0)&(h<=4)
    i,j,d,h=i[good],j[good],d[good],h[good]
    s=np.concatenate([i,j]);k=np.concatenate([j,i])
    d=np.tile(d,2);h=np.tile(h,2)
    lag=np.ceil(h).astype(int)-1
    band=np.where(d<=1+1e-8,0,np.where(d<=10+1e-8,1,2))
    assert ((lag>=0)&(lag<4)).all()
    return s,k,d,h,lag,band
def aggregate(n,y,s,k,lag,band,which,allowed=None):
    take=band==which
    if allowed is not None:take &=allowed
    index=s[take]*4+lag[take]
    cnt=np.bincount(index,minlength=n*4).reshape(n,4)
    sums=np.column_stack([np.bincount(index,weights=y[k[take],j],minlength=n*4) for j in range(y.shape[1])]).reshape(n,4,y.shape[1])
    out=np.divide(sums,cnt[:,:,None],out=np.zeros_like(sums,dtype=float),where=cnt[:,:,None]>0)
    return cnt,out
def contrast(Y,M,ix):
    assert np.sum(M[ix]==1)>=2 and np.sum(M[ix]==0)>=2
    return Y[ix[M[ix]==1]].mean(axis=0)-Y[ix[M[ix]==0]].mean(axis=0)
def make_result(rows,stops,links,labels,anchor_ids,anchor_records):
    if not rows:return dict(status="SUPPORT_STOP",stops=dict(stops),matched_strata=0,matched_anchors=0)
    values=[a+"__"+m for a in labels for m in MET]
    df=pd.DataFrame(rows)
    ss=df.groupby("survey_id",sort=True)[values].mean()
    q={c:old.summary(ss[c]) for c in values}
    lg={}
    for b,arr in links.items():
        if arr:
            x=np.concatenate(arr,axis=0)
            lg[b]=dict(directed_links=len(x),median_distance_km=float(np.median(x[:,0])),median_abs_time_hours=float(np.median(x[:,1])))
    support=dict(matched_strata=len(df),matched_anchors=int((df.n0+df.n1).sum()),unique_anchor_ids=len(anchor_ids),M0=int(df.n0.sum()),M1=int(df.n1.sum()),surveys=len(ss),dates=int(df.date.nunique()),time_bin_counts={str(k):int(v) for k,v in df.groupby("lag")[["n0","n1"]].sum().sum(axis=1).items()})
    assert support["matched_anchors"]==len(anchor_ids)==len(anchor_records)
    return dict(status="EVALUATED",support=support,stops=dict(stops),links=lg,summary=q,positive_gate={k:old.gate(v) for k,v in q.items()},negative_gate={k:old.gate(v,-1) for k,v in q.items()},survey_scores=ss.reset_index().to_dict("records"),stratum_scores=df.to_dict("records"),matched_anchor_records=anchor_records)
def panels(l,shift):
    a=old.setgrid(l,shift)
    rows={q:[] for q in ("main","m0_neighbors","short")}
    stops={q:Counter() for q in rows}
    links={q:defaultdict(list) for q in rows}
    anchors={q:set() for q in rows}
    anchor_records={q:[] for q in rows}
    group_fields=old.FIELDS
    yall=a[MET].to_numpy(float);mall=a.M.to_numpy(int)
    lat=a.lat.to_numpy(float);lon=a.lon.to_numpy(float);times=a.seconds.to_numpy(int)
    ids=a.location_id.to_numpy()
    assert np.isfinite(yall).all()
    groups=a.groupby(group_fields,sort=True,dropna=False).indices
    for key,ix in groups.items():
        n=len(ix);M=mall[ix]
        if n<4 or M.sum()<2 or n-M.sum()<2:
            for q in rows:stops[q]["anchor_group_lt2_each_arm"]+=1
            continue
        Y=yall[ix]
        s,k,d,h,lag,band=edges(lat[ix],lon[ix],times[ix])
        if not len(s):
            for q in rows:stops[q]["no_positive_distance_time_links"]+=1
            continue
        nc,ny=aggregate(n,Y,s,k,lag,band,1);fc,fy=aggregate(n,Y,s,k,lag,band,2)
        ok=(nc>=2)&(fc>=2)
        eligible=ok.any(axis=1)
        chosen=np.where(eligible,np.argmax(ok,axis=1),-1)
        stops["main"]["anchors_no_common_lag_support"]+=int((~eligible).sum())
        # M0-only neighbors recomputed on the SAME chosen lag, no outcome-based lag reselection.
        ac,ay=aggregate(n,Y,s,k,lag,band,1,M[k]==0)
        bc,by=aggregate(n,Y,s,k,lag,band,2,M[k]==0)
        sc,sy=aggregate(n,Y,s,k,lag,band,0)
        def add(q,ix0,t0,metrics,labels,which,allowed=None):
            if len(ix0)<4 or M[ix0].sum()<2 or len(ix0)-M[ix0].sum()<2:
                stops[q]["lag_stratum_lt2_each_arm"]+=1
                return False
            val=contrast(metrics,M,ix0)
            z={name:(value.item() if isinstance(value,np.generic) else value) for name,value in zip(group_fields,key)}
            z.update(stratum_id=len(rows[q]),lag=int(t0)+1,n0=int((M[ix0]==0).sum()),n1=int((M[ix0]==1).sum()))
            for j,a0 in enumerate(labels):
                for m,v in zip(MET,val[j]):z[a0+"__"+m]=float(v)
            rows[q].append(z)
            anchors[q].update(ids[ix[ix0]])
            anchor_records[q].extend(dict(location_id=str(ids[ix[j]]),M=int(M[j]),stratum_id=z["stratum_id"]) for j in ix0)
            mask=np.isin(s,ix0)&(lag==t0)
            if allowed is not None:mask &=allowed
            for label,b in which:
                u=mask&(band==b)
                if u.any():links[q][label].append(np.column_stack([d[u],h[u]]))
            return True
        for t in range(4):
            u=np.flatnonzero(chosen==t)
            if not len(u):continue
            def longval(nv,fv):
                return np.stack([Y,nv,fv,nv-Y,fv-Y,fv-nv],axis=1)
            if add("main",u,t,longval(ny[:,t],fy[:,t]),LONG_LABELS,[("near",1),("far",2)]):
                w=u[(ac[u,t]>=2)&(bc[u,t]>=2)]
                stops["m0_neighbors"]["main_anchors_lost_neighbor_support"]+=len(u)-len(w)
                add("m0_neighbors",w,t,longval(ay[:,t],by[:,t]),LONG_LABELS,[("near",1),("far",2)],M[k]==0)
        u=np.flatnonzero(sc[:,0]>=2)
        stops["short"]["anchors_lt2_short_neighbors"]+=n-len(u)
        add("short",u,0,np.stack([Y,sy[:,0],sy[:,0]-Y],axis=1),SHORT_LABELS,[("short",0)])
    o={}
    for q in rows:
        o[q]=make_result(rows[q],stops[q],links[q],SHORT_LABELS if q=="short" else LONG_LABELS,anchors[q],anchor_records[q])
        matched=a[a.location_id.isin(anchors[q])]
        o[q]["matched_sampling_audit"]=dict(
            noon_timestamp_locations=int(matched.seconds.eq(12*3600).sum()),
            duplicate_coordinate_timestamp_rows=int(matched.duplicated(["survey_id","date","lat","lon","seconds"],keep=False).sum()),
            duplicate_full_context_coordinate_timestamp_rows=int(matched.duplicated(group_fields+["lat","lon","seconds"],keep=False).sum()))
    o["total_context_strata"]=len(groups)
    return o
def synthetic_test():
    # Equator points at 0,5,20km, 30/40 min; verify band/time coding and exclusion of same time.
    lat=np.zeros(4);lon=np.rad2deg(np.array([0.,5.,20.,.5])/R)
    t=np.array([0,1800,2400,0])
    s,k,d,h,lag,b=edges(lat,lon,t)
    assert ((s==0)&(k==1)&(b==1)&(lag==0)).any()
    assert ((s==0)&(k==2)&(b==2)&(lag==0)).any()
    assert not ((s==0)&(k==3)).any()
    y=np.arange(4)[:,None].astype(float)
    c,a=aggregate(4,y,s,k,lag,b,1)
    assert c[0,0]==1 and a[0,0,0]==1
    # An empty band/filter must still have floating-point means (NumPy may
    # return integer bincount arrays even when an empty weights array is float).
    yy=np.column_stack([y[:,0],2*y[:,0]])
    for which,allowed in ((0,None),(1,np.zeros(len(s),dtype=bool))):
        empty_count,empty_mean=aggregate(4,yy,s,k,lag,b,which,allowed)
        assert not empty_count.any() and not empty_mean.any()
        assert np.issubdtype(empty_mean.dtype,np.floating)
        assert empty_mean.shape==(4,4,2)
    empty_count,empty_mean=aggregate(4,yy,s[:0],k[:0],lag[:0],b[:0],1)
    assert not empty_count.any() and np.isfinite(empty_mean).all()
    return "PASS"
def main():
    test=synthetic_test()
    l,a=prepare()
    p=panels(l,0);q=panels(l,.5)
    def passes(x):
        g=x["main"].get("positive_gate",{})
        return g.get("far__bird",False) and g.get("far_minus_self__bird",False)
    out=dict(status="COMPLETED_EXPLORATORY",synthetic_test=test,admission=a,primary=p,shifted=q,primary_joint_gate=bool(passes(p) and passes(q)),claim_limit="Sampled segment-centre/start distances and absolute local time offsets, not animal distances or causal interaction; common effort contexts, overlapping neighborhoods, survey ID descriptive inference, no direct fish or feeding measures.")
    Path("nppsd_distance_v23.json").write_text(json.dumps(out,indent=2,default=str))
    def compact(x):return {k:({a:b for a,b in v.items() if a not in ("survey_scores","stratum_scores","matched_anchor_records")} if isinstance(v,dict) else v) for k,v in x.items()}
    print("NPPSD_V23_RESULT "+json.dumps(dict(out,primary=compact(p),shifted=compact(q)),separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
