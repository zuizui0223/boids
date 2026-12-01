"""Native trajectory schema audit; no response models and no coordinates exported."""
import io, json, re, math, hashlib, zipfile, urllib.request, urllib.error, time
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook
URL="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13175714/supplementaryFiles"
PIN="4480566a4a24ebbb39a1731b084fe206e88a1e6e396b1d046e3f1679b09e7e8f"
PINS={
"3_11-1705Fish trajectory.xlsx":"631b6bd72fdfc1bde403668ce5f0dc63b9fb142c288d41a1390187e0fb668721",
"3_1505Fish trajectory.xlsx":"61b752600c285dec565ca6c63fd612b3f624469498aa9fab2e005727885d1354",
"3_1605Fish trajectory.xlsx":"4a97ea1315e6fe9e0b4ffad472c39bed73c07e98e4516239c9127d9308709440",
"3_1705Fish trajectory.xlsx":"b213652976bf8de962d5bcf8d35ed51cc8d4a897f9ca476dcd2813d404b2c5ff",
"3_11-1505Fish trajectory.xlsx":"c1809d1fb0b60c39186663e371e48c98b28bec5b26893d01226d4a2f3f8227fb",
"3_11-1605Fish trajectory.xlsx":"7b4b501b3d12027cd56926d6c9fa4c778937d5bebab0372a5add257065b15a0a"}
def digest(b): return hashlib.sha256(b).hexdigest()
def num(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def label(x):
    if isinstance(x,str): return x.strip()[:80]
    if num(x): return "<numeric>"
    return None
def get_carp_zip():
    # Transport-only repair: read local pinned archive, or use the official PMC
    # Cloud Service (new 2026 structure). No change to model, inputs or gates.
    # https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/
    import os
    import urllib.parse
    import xml.etree.ElementTree as ET
    cache=Path(os.environ.get("CARP_PINNED_ZIP",".carp_source/ECE3-16-e73659-s001.zip"))
    def get_bounded(url,cap):
        req=urllib.request.Request(url,headers={"User-Agent":"Boids research source audit/1.0 (public archive; no authentication)","Accept":"*/*"})
        with urllib.request.urlopen(req,timeout=25) as f:
            raw=f.read(cap+1)
        if len(raw)>cap: raise ValueError("transport cap exceeded")
        return raw
    if cache.exists():
        b=cache.read_bytes()
        assert digest(b)==PIN,"cached supplement digest mismatch"
        print("Pinned local source",len(b),digest(b),flush=True)
    else:
        # Public anonymous listing; the source basename is published, and only
        # matching bytes with the already frozen SHA256 are admitted.
        origin="https://pmc-oa-opendata.s3.amazonaws.com/"
        query=origin+"?"+urllib.parse.urlencode({"list-type":"2","prefix":"PMC13175714","max-keys":100})
        listing=ET.fromstring(get_bounded(query,2*1024**2))
        if listing.findtext("{*}IsTruncated")=="true":raise RuntimeError("S3 listing truncated")
        keys=[x.text for x in listing.findall(".//{*}Contents/{*}Key") if x.text]
        candidates=[k for k in keys if k.rsplit("/",1)[-1].lower().endswith(".zip")]
        print("Official S3 published ZIP keys",candidates,flush=True)
        if len(candidates)>8:raise RuntimeError("too many ZIP candidates")
        b=None
        for k in candidates:
            raw=get_bounded(origin+urllib.parse.quote(k,safe="/"),8*1024**2)
            print("S3 candidate",k,len(raw),digest(raw),flush=True)
            if digest(raw)==PIN:
                b=raw;break
        if b is None:raise RuntimeError("NO_SHA_MATCH_IN_OFFICIAL_S3")
        # Source local workspace only; no raw commit or artifact redistribution.
        cache.parent.mkdir(parents=True,exist_ok=True)
        cache.write_bytes(b)
    assert digest(b)==PIN
    return b

import argparse,itertools,subprocess
import numpy as np
import pandas as pd
from collections import defaultdict
from pathlib import PurePosixPath
HORIZONS=[1,2,4,8]
AUTHOR='2eb7fdd4172fff870224b7cbc4d7bdb086b5fbf0'
DIAG_ZIP='06f189c79c55f20f418306031e974df796294082f6460dda43f4cbea5e4aed79'
DIAG_JSON='33f7c7230f74eeaa95ce2d1e5707db7b5c09bbac490496c3f1c32a1c7a6ed5f6'
def read_blocks(ws):
    rows=list(ws.values); hit=[]
    for ri,row in enumerate(rows[:5]):
        a=[str(x).strip().lower() if isinstance(x,str) else "" for x in row]
        cc=[i for i in range(len(a)-2) if a[i:i+3]==["t","x","y"]]
        if cc:hit.append((ri,cc))
    assert len(hit)==1 and len(hit[0][1])==6
    ri,cc=hit[0]
    return [np.array([list(map(float,row[k:k+3])) for row in rows[ri+1:] if all(num(v) for v in row[k:k+3])]).reshape(-1,3) for k in cc]
def carp_rows(p):
    if len(p)<11:return None,"TOO_SHORT"
    if np.any(np.diff(p[:,0])<=0):return None,"CLOCK_RESET"
    t=np.arange(2,len(p)-8); ix=t[:,None]+np.arange(-2,9)
    a=p[ix];d=np.diff(a[:,:,1:],axis=1);m=np.linalg.norm(d,axis=-1)
    ok=(np.abs(np.diff(a[:,:,0],axis=1)-.2)<=1e-7).all(1)&(m>0).all(1)&np.isfinite(m).all(1)
    a=a[ok];d=d[ok];m=m[ok]
    if not len(a):return None,"NO_COMMON_HORIZON"
    u=d/m[:,:,None]
    return {"pos":a[:,2,1:],"own":u[:,1],"ys":u[:,np.array(HORIZONS)+1]}, "OK"
def carp_sources():
    b=get_carp_zip();src={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert set(z.namelist())==set(PINS)
        for n in sorted(PINS):
            bb=z.read(n);assert digest(bb)==PINS[n]
            if n.startswith("3_11-"):continue
            w=load_workbook(io.BytesIO(bb),read_only=True,data_only=True)
            for ws in w:
                key=(n,ws.title.strip());assert key not in src
                src[key]=[carp_rows(p) for p in read_blocks(ws)]
    assert len(src)==30
    return src
def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
def triad_rows(p):
    t=np.arange(12,len(p)-48,6);ix=t[:,None]+6*np.arange(-2,9)
    a=p[ix];d=np.diff(a,axis=1);m=np.linalg.norm(d,axis=-1)
    ok=np.isfinite(a).all((1,2,3))&(m>0).all((1,2))&np.isfinite(m).all((1,2))
    a=a[ok];d=d[ok];m=m[ok]
    if len(a)<1000:raise ValueError("TRIAD_COMMON_ANCHOR_STOP")
    u=d/m[:,:,:,None];now=a[:,2];v=u[:,1]
    dist=np.sum((now[:,None,:,:]-now[:,:,None,:])**2,axis=-1)
    i=np.arange(3);dist[:,i,i]=np.inf
    order=np.argsort(dist,axis=2,kind='stable');near=order[:,:,0];far=order[:,:,1]
    assert np.all(near!=i) and np.all(far!=i) and np.all(near!=far)
    idx=np.arange(len(now))[:,None]
    g=(v.sum(1,keepdims=True)-v)/2
    return {"pos":now.reshape(-1,2),"own":v.reshape(-1,2),"global":g.reshape(-1,2),"near":v[idx,near].reshape(-1,2),"far":v[idx,far].reshape(-1,2),"ys":u[:,np.array(HORIZONS)+1].transpose(0,2,1,3).reshape(-1,4,2)}
def triad_sources(repo,diag):
    repo=Path(repo);diag=Path(diag);raw=diag.read_bytes();assert digest(raw)==DIAG_ZIP
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.namelist()==['schema_diagnostic.json'];raw=z.read('schema_diagnostic.json')
    assert digest(raw)==DIAG_JSON
    ref=json.loads(raw);assert ref["author_commit"]==AUTHOR and len(ref["trials"])==58
    assert git(repo,'rev-parse','HEAD')==AUTHOR and git(repo,'rev-parse','v1.0.0^{commit}')==AUTHOR
    p=repo/'Triads.zip';bb=p.read_bytes();a=ref['archives']['Triads.zip']
    assert len(bb)==a['bytes'] and digest(bb)==a['sha256'] and git(repo,'hash-object',str(p.resolve()))==a['git_blob']
    src={};seen=set()
    with zipfile.ZipFile(io.BytesIO(bb)) as z:
        infos=z.infolist();assert sum(x.file_size for x in infos)<=300000000 and len({x.filename for x in infos})==len(infos)
        for m in infos:
            pp=PurePosixPath(m.filename)
            assert not pp.is_absolute() and '..' not in pp.parts and '\\' not in m.filename
            if m.is_dir() or '__MACOSX' in pp.parts or pp.name.startswith('.') or pp.suffix.lower()!='.csv':continue
            assert m.file_size<20000000
            key='Triads.zip/'+m.filename;exp=ref['trials'][key];raw=z.read(m)
            assert digest(raw)==exp['sha256'] and len(raw)==exp['bytes']
            condition=exp['condition'];assert condition in ('Triads-Bright','Triads-Dark') and condition in pp.parts[:-1]
            header=['Frame','Time']+[s for i in range(3) for s in (f'X_Arena0_Ind{i}',f'Y_Arena0_Ind{i}')]
            assert raw.splitlines()[0].decode('utf-8-sig')==exp['header']==';'.join(header)
            d=pd.read_csv(io.BytesIO(raw),sep=';',keep_default_na=False,na_values=['','NA','NaN','nan','N/A'],encoding='utf-8-sig')
            assert list(d.columns)==header
            a=d.apply(pd.to_numeric,errors='raise').to_numpy(float);f=a[:,0];cl=a[:,1];p=a[:,2:].reshape(-1,3,2)
            assert len(a)==exp['rows'] and len(a)>=18000 and np.isfinite(f).all() and np.isfinite(cl).all() and (f==np.round(f)).all() and (np.diff(f)==1).all() and (np.diff(cl)>0).all()
            err=float(np.max(np.abs(cl-cl[0]-(f-f[0])/30)))
            assert err<=.0051 and np.isclose(err,exp['clock_30hz_max_error_seconds'],atol=1e-12,rtol=0)
            assert not np.isinf(p).any() and float(np.isfinite(p).all(-1).mean())==exp['finite_xy_fraction']
            assert key not in seen;seen.add(key)
            src[(condition,key)]=triad_rows(p[:18000])
    assert seen=={k for k,v in ref['trials'].items() if v['condition'].startswith('Triads-')}
    assert Counter(k[0] for k in src)=={'Triads-Bright':9,'Triads-Dark':10}
    return src
def concat(arr):
    return {k:np.concatenate([a[k] for a in arr]) for k in arr[0]}
def heading(v,o):
    return (np.floor(((np.arctan2(v[...,1],v[...,0])+o)%(2*np.pi))/(2*np.pi/8)).astype(int)%8)
def encode(a,med,o):
    h=heading(a["own"],o);p=2*(a["pos"][:,0]>=med[0]).astype(int)+(a["pos"][:,1]>=med[1]).astype(int)
    hp=h*4+p;z={"H":h,"HP":hp}
    if "global" in a:
        g=heading(a["global"],o)
        g[np.linalg.norm(a["global"],axis=1)<=1e-12]=8
        hpg=hp*9+g
        z.update(HPG=hpg,HPGN=hpg*8+heading(a["near"],o),HPGF=hpg*8+heading(a["far"],o))
    return z
def child(idx,y,parent,branch,prior):
    n=len(parent)*branch
    counts=np.bincount(idx*8+y,minlength=n*8).reshape(n,8)
    ps=(counts+prior*np.repeat(parent,branch,axis=0))/(counts.sum(1,keepdims=True)+prior)
    assert np.isfinite(ps).all() and (ps>0).all() and np.allclose(ps.sum(1),1)
    return ps
def score(train,test):
    med=np.median(train["pos"],axis=0);out=[]
    for oi,o in enumerate([0.,np.pi/8]):
        tr=encode(train,med,o);te=encode(test,med,o)
        ys=heading(train["ys"],o);yt=heading(test["ys"],o)
        for j,h in enumerate(HORIZONS):
            y=ys[:,j];target=yt[:,j]
            m0=((np.bincount(y,minlength=8)+.5)/(len(y)+4))[None,:]
            models={"M0":m0}
            models["H"]=child(tr["H"],y,m0,8,16)
            models["HP"]=child(tr["HP"],y,models["H"],4,32)
            if "HPG" in tr:
                models["HPG"]=child(tr["HPG"],y,models["HP"],9,32)
                models["HPGN"]=child(tr["HPGN"],y,models["HPG"],8,32)
                models["HPGF"]=child(tr["HPGF"],y,models["HPG"],8,32)
            loss={k:float(-np.log(p[te[k] if k!='M0' else np.zeros(len(target),dtype=int),target]).mean()) for k,p in models.items()}
            out.append(dict(offset=oi,horizon=h,**loss))
    return out
def tests():
    a=child(np.array([0,0,1]),np.array([0,1,0]),np.ones((1,8))/8,8,16)
    assert np.allclose(a[2:],1/8)
    p=np.column_stack((np.arange(30)*.2,np.arange(30)*.3,np.arange(30)*.4))
    v,_=carp_rows(p);q=p.copy();q[-1,1:]+=1;w,_=carp_rows(q)
    assert np.array_equal(v["pos"],w["pos"]) and np.array_equal(v["own"],w["own"]) and not np.array_equal(v["ys"],w["ys"])
    print("PASS smoothing empty cells and future-target exclusion",flush=True)
def carp_score():
    src=carp_sources();scores=[];stops=[]
    for (f,s),blocks in sorted(src.items()):
        for k,(test,status) in enumerate(blocks):
            row=dict(stratum="carp",file=f,unit=s,block=k+1)
            if test is None:stops.append(dict(row,status=status));continue
            train=[bs[k][0] for (ff,ss),bs in src.items() if ff==f and ss!=s and bs[k][0] is not None]
            nt=len(test['pos']);ntrain=sum(len(a['pos']) for a in train)
            if nt<10 or ntrain<100 or len(train)<5:stops.append(dict(row,status="INSUFFICIENT_SUPPORT",ntest=nt,ntrain=ntrain));continue
            for q in score(concat(train),test):scores.append(dict(row,ntest=nt,ntrain=ntrain,**q))
    assert len(scores)//8+len(stops)==180
    return scores,stops
def triad_score(repo,diag):
    src=triad_sources(repo,diag);scores=[];stops=[]
    for (c,k),test in sorted(src.items()):
        peers=[i for i in sorted(src) if i[0]==c and i[1]!=k];ts=list(itertools.combinations(peers,8));assert len(ts) in (1,9)
        accum=defaultdict(list)
        for ids in ts:
            assert (c,k) not in ids
            for q in score(concat([src[i] for i in ids]),test):accum[q['offset'],q['horizon']].append(q)
        for (o,h),aa in sorted(accum.items()):
            vals={m:float(np.mean([q[m] for q in aa])) for m in aa[0] if m not in ('offset','horizon')}
            scores.append(dict(stratum=c.split('-')[1].lower(),file=c,unit=k,block=1,ntest=len(test['pos']),fits=len(aa),offset=o,horizon=h,**vals))
        print("scored original heldout trial",c,k,len(test['pos']),len(ts),flush=True)
    assert len(scores)==19*8
    return scores,stops
def aggregate(scores):
    panels=['M0','H','HP']+(['HPG','HPGN','HPGF'] if scores and 'HPG' in scores[0] else [])
    grouped=defaultdict(list)
    for q in scores:grouped[q['stratum'],q['file'],q['unit'],q['offset'],q['horizon']].append(q)
    rows=[]
    for (s,f,u,o,h),rr in sorted(grouped.items()):
        p={k:float(np.mean([q[k] for q in rr])) for k in panels}
        p.update(history=p['M0']-p['H'],position=p['H']-p['HP'])
        if 'HPG' in p:p.update(global_gain=p['HP']-p['HPG'],local_gain=p['HPG']-p['HPGN'],assignment=p['HPGF']-p['HPGN'])
        rows.append(dict(stratum=s,file=f,unit=u,offset=o,horizon=h,blocks=len(rr),ntest=sum(q['ntest'] for q in rr),**p))
    endpoints=['history','position']+(['global_gain','local_gain','assignment'] if 'HPG' in panels else [])
    report={};rng=np.random.default_rng(20261201)
    def ci_strat(xs):
        boot=np.concatenate([rng.choice(x,size=(10000,len(x)),replace=True) for x in xs],axis=1).mean(1)
        return np.quantile(boot,[.025,.975]).tolist()
    for stratum in sorted({q['stratum'] for q in rows}):
        report[stratum]={}
        for o in (0,1):
            q=[a for a in rows if a['stratum']==stratum and a['offset']==o]
            groups={h:{(a['file'],a['unit']):a for a in q if a['horizon']==h} for h in HORIZONS}
            keys=sorted(groups[1]);assert all(set(g)==set(keys) for g in groups.values())
            fs=sorted({k[0] for k in keys})
            ds=np.array([groups[1][k]['history']-groups[8][k]['history'] for k in keys])
            ci=ci_strat([ds[[i for i,k in enumerate(keys) if k[0]==f]] for f in fs])
            rr={'units':len(keys),'unit_counts':dict(Counter(k[0] for k in keys)),'anchors':sum(groups[1][k]['ntest'] for k in keys),'history_decay':float(ds.mean()),'positive_decay':int((ds>0).sum()),'decay_interval':ci,'decay_gate':ci[0]>0 and 3*int((ds>0).sum())>=2*len(keys) and (stratum!='carp' or all(sum(k[0]==f for k in keys)>=8 for f in fs)),'horizons':{}}
            for h in HORIZONS:
                g=groups[h]
                rr['horizons'][str(h)]={k:float(np.mean([a[k] for a in g.values()])) for k in panels+endpoints}
                rr['horizons'][str(h)].update({k+'_positive':sum(a[k]>0 for a in g.values()) for k in endpoints})
            report[stratum][str(o)]=rr
    contrasts={}
    if 'bright' in report and 'dark' in report:
        for o in (0,1):
            for h in (1,8):
                for k in ('global_gain','local_gain','assignment'):
                    a=np.array([q[k] for q in rows if q['stratum']=='bright' and q['offset']==o and q['horizon']==h])
                    b=np.array([q[k] for q in rows if q['stratum']=='dark' and q['offset']==o and q['horizon']==h])
                    boot=rng.choice(a,size=(10000,len(a)),replace=True).mean(1)-rng.choice(b,size=(10000,len(b)),replace=True).mean(1)
                    contrasts[f'{o}/{h}/{k}']={'bright':float(a.mean()),'dark':float(b.mean()),'difference':float(a.mean()-b.mean()),'descriptive_interval':np.quantile(boot,[.025,.975]).tolist()}
    return report,contrasts,rows
def main():
    a=argparse.ArgumentParser();a.add_argument('--study',choices=['carp','triad'],required=True);a.add_argument('--source');a.add_argument('--diagnostic');a=a.parse_args()
    tests()
    scores,stops=carp_score() if a.study=='carp' else triad_score(a.source,a.diagnostic)
    report,contrasts,rows=aggregate(scores)
    result=dict(status="COMPLETED_EXPLORATORY",study=a.study,summary=report,light_contrasts=contrasts,scores=scores,units=rows,stops=stops,history_decay_gate=all(v['decay_gate'] for x in report.values() for v in x.values()),source_boundary="Carp native time/blocks not verified biological fish or flow; triad illumination same original 19 trials, no causal isolation. Common-anchor retrospective forecast; no pooled biological effect.")
    Path('horizon_v7_'+a.study+'.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print(json.dumps({k:v for k,v in result.items() if k not in ('scores','units','stops')},indent=2),flush=True)
if __name__=='__main__':main()
