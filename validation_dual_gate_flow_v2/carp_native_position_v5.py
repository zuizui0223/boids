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
# Retry transient transport only, with the exact successful v2 request headers.
# Never retry auth / rate-limit denial and never relax the published-byte pins.
last=None
for attempt in range(2):
    try:
        req=urllib.request.Request(URL,headers={"User-Agent":"Boids research source audit/1.0 (public archive; no authentication)","Accept":"*/*"})
        with urllib.request.urlopen(req,timeout=35) as f: raw=f.read(8*1024**2+1)
        if len(raw)>8*1024**2: raise ValueError("source exceeds cap")
        with zipfile.ZipFile(io.BytesIO(raw)) as z: b=z.read("ECE3-16-e73659-s001.zip")
        break
    except urllib.error.HTTPError as e:
        if e.code not in {500,502,503,504}: raise
        last=e
    except (TimeoutError,urllib.error.URLError) as e:
        last=e
    print("Transient transport failure",attempt+1,type(last).__name__,str(last),flush=True)
    if attempt==0: time.sleep(2)
else: raise RuntimeError("SOURCE_TRANSPORT_FAILED") from last
assert digest(b)==PIN,"supplement digest mismatch"

import numpy as np
from collections import defaultdict
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

def read_blocks(ws):
    rows=list(ws.values)
    hit=[]
    for ri,row in enumerate(rows[:5]):
        a=[str(x).strip().lower() if isinstance(x,str) else "" for x in row]
        cc=[i for i in range(len(a)-2) if a[i:i+3]==["t","x","y"]]
        if cc: hit.append((ri,cc))
    assert len(hit)==1 and len(hit[0][1])==6
    ri,cc=hit[0]
    return [np.array([list(map(float,row[c:c+3])) for row in rows[ri+1:] if all(num(v) for v in row[c:c+3])]).reshape(-1,3) for c in cc]

def make_rows(p):
    if len(p)<4: return None,"TOO_SHORT"
    if np.any(np.diff(p[:,0])<=0): return None,"CLOCK_RESET"
    X=[];Y=[]
    for i in range(2,len(p)-1):
        if not np.all(np.abs(np.diff(p[i-2:i+2,0])-.2)<=1e-7): continue
        d=np.diff(p[i-2:i+2,1:],axis=0)
        mag=np.linalg.norm(d,axis=1)
        if np.any(mag<=0): continue
        u=d/mag[:,None]
        x,y=p[i,1:]
        X.append([*u[0],*u[1],np.log(mag[0]),np.log(mag[1]),p[i,0]-p[0,0],x,y,x*x,y*y,x*y])
        Y.append(u[2])
    if not X: return None,"NO_CONTIGUOUS_NONZERO"
    a=np.array(X);b=np.array(Y)
    if not np.all(np.isfinite(a)):return None,"NONFINITE"
    return (a,b),"OK"

def fit_predict(trainX,trainY,testX,cols):
    scale=StandardScaler().fit(trainX[:,cols])
    model=Ridge(alpha=10,fit_intercept=True).fit(scale.transform(trainX[:,cols]),trainY)
    return model.predict(scale.transform(testX[:,cols]))

sources={}; admission=[]
with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert set(z.namelist())==set(PINS)
    for n in sorted(PINS):
        bb=z.read(n);assert digest(bb)==PINS[n]
        if n.startswith("3_11-"): continue
        w=load_workbook(io.BytesIO(bb),read_only=True,data_only=True)
        for ws in w:
            key=(n,ws.title.strip());assert key not in sources
            sources[key]=[make_rows(p) for p in read_blocks(ws)]
assert len(sources)==30
scores=[];stops=[]
base=list(range(7));full=list(range(12))
for (f,s),blocks in sources.items():
    for k,(test,status) in enumerate(blocks):
        row={"file":f,"sheet":s,"block":k+1}
        if test is None:stops.append(dict(row,status=status));continue
        tx,ty=test
        train=[bs[k][0] for (ff,ss),bs in sources.items() if ff==f and ss!=s and bs[k][0] is not None]
        ntrain=sum(len(x) for x,y in train)
        if len(tx)<10 or ntrain<100 or len(train)<5:
            stops.append(dict(row,status="INSUFFICIENT_SUPPORT",ntest=len(tx),ntrain=ntrain,train_sheets=len(train)));continue
        x=np.concatenate([a for a,b in train]);y=np.concatenate([b for a,b in train])
        b0=fit_predict(x,y,tx,base);bp=fit_predict(x,y,tx,full)
        ghost=tx.copy();ghost[:,7:]=np.roll(tx[:,7:],len(tx)//2,axis=0)
        bg=fit_predict(x,y,ghost,full)
        loss=lambda p:float(np.mean((p-ty)**2))
        b0,bp,bg=map(loss,[b0,bp,bg])
        scores.append(dict(row,ntest=len(tx),ntrain=ntrain,train_sheets=len(train),B=b0,BP=bp,ghost=bg,gain=b0-bp,ghost_gain=bg-bp))
assert len(scores)+len(stops)==180
by=defaultdict(list)
for row in scores:by[(row["file"],row["sheet"])].append(row)
sheets=[]
for (f,s),rs in sorted(by.items()):
    q={"file":f,"sheet":s,"blocks":len(rs),"rows":sum(r["ntest"] for r in rs)}
    for k in ("B","BP","ghost","gain","ghost_gain"):q[k]=float(np.mean([r[k] for r in rs]))
    sheets.append(q)
files=sorted({f for f,s in sources})
def stats(rs):
    if not rs:return {"n":0}
    return {"n":len(rs),"positive":sum(r["gain"]>0 for r in rs),"ghost_positive":sum(r["ghost_gain"]>0 for r in rs),**{k:float(np.mean([r[k] for r in rs])) for k in ("B","BP","ghost","gain","ghost_gain")}}
byfile={f:stats([q for q in sheets if q["file"]==f]) for f in files}
summary=stats(sheets);summary.update({"admitted_blocks":len(scores),"stopped_blocks":len(stops),"test_rows":sum(q["ntest"] for q in scores),"stop_counts":dict(Counter(q["status"] for q in stops))})
rng=np.random.default_rng(20261130)
if all(v["n"]>0 for v in byfile.values()):
    arrays=[np.array([q["gain"] for q in sheets if q["file"]==f]) for f in files]
    boot=np.concatenate([rng.choice(a,size=(10000,len(a)),replace=True) for a in arrays],axis=1).mean(axis=1)
    summary["descriptive_interval"]=[float(x) for x in np.quantile(boot,[.025,.975])]
    checks={"file_support":all(v["n"]>=8 for v in byfile.values()),"sheet_signs":3*summary["positive"]>=2*summary["n"],"file_signs":sum(v["gain"]>0 for v in byfile.values())>=2,"interval_positive":summary["descriptive_interval"][0]>0}
else: checks={"file_support":False}
out={"status":"NATIVE_POSITION_EXPLORATORY_SUPPORTED" if all(checks.values()) else "NATIVE_POSITION_EXPLORATORY_NOT_SUPPORTED_OR_STOP","source_sha":PIN,"summary":summary,"files":byfile,"checks":checks,"scores":scores,"sheets":sheets,"stops":stops,"claim_boundary":"No biological identity, treatment mapping, independent local flow, social effect, physical coordinates, or new source inferred."}
Path("carp_native_position_v5.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
print(json.dumps({k:out[k] for k in ("status","summary","files","checks","claim_boundary")},indent=2,ensure_ascii=False))
