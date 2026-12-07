"""V49 fixed-anchor zebrafish geometry, future directional-order prediction."""
import hashlib,io,json,math,re,zipfile
from pathlib import Path,PurePosixPath
from itertools import combinations
from collections import Counter
from statistics import mean
from independent_v38_source import get
from shoal_transfer_v45 import fit,summary
SHA="03a754d8e6d9084bd8944540189c65a20d63644063e127bf586feb5c4eacdfe0"
MODELS={"B":["P","S","center"],"BL":["P","S","center","L"],"BG":["P","S","center","G"],"BLG":["P","S","center","L","G"]}
PAIRS=[("BL","BLG"),("B","BL"),("B","BG"),("BL","BG"),("BG","BLG")]
def motion(a,b):
    d=[(q[0]-p[0],q[1]-p[1]) for p,q in zip(a,b)]
    s=[math.hypot(x,y) for x,y in d]
    if min(s)<=0:return None
    return math.hypot(mean(x/z for (x,y),z in zip(d,s)),mean(y/z for (x,y),z in zip(d,s))),mean(s)
def geom(p):
    cx=mean(x for x,y in p);cy=mean(y for x,y in p)
    n=len(p);ds={(i,j):math.dist(p[i],p[j]) for i,j in combinations(range(n),2)}
    L=mean(min(ds[min(i,j),max(i,j)] for j in range(n) if j!=i) for i in range(n))
    G=math.sqrt(mean((x-cx)**2+(y-cy)**2 for x,y in p))
    if n==2:assert abs(L-2*G)<1e-12
    return L,G,math.hypot(cx-.5,cy-.5)
def trial(z,i,n):
    anchors=[15+225*k for k in range(240)];want={j for a in anchors for j in (a-15,a,a+60,a+75)}
    sampled={}
    with z.open(i) as f:
        h=f.readline().decode("utf-8-sig").strip().split();expected=["#","TimeStep"]+[k for j in range(n) for k in (f"fish{j}X",f"fish{j}Y",f"direction{j}")]
        assert h==expected
        count=0
        for j,line in enumerate(f):
            v=list(map(float,line.split()))
            assert len(v)==1+3*n and abs(v[0]-j/15)<.0011
            p=[(v[1+3*k],v[2+3*k]) for k in range(n)]
            assert all(0<=x<=1 and 0<=y<=1 for x,y in p)
            if j in want:sampled[j]=p
            count+=1
    assert count==54001 and len(sampled)==len(want)
    rows=[];audit=Counter()
    for a in anchors:
        x=motion(sampled[a-15],sampled[a]);y=motion(sampled[a+60],sampled[a+75])
        if x is None:audit["current_stationary"]+=1;continue
        if y is None:audit["future_stationary"]+=1;continue
        L,G,c=geom(sampled[a])
        if min(L,G)<=0:audit["zero_geometry"]+=1;continue
        rows.append((i.filename,y[0],dict(P=x[0],S=math.log(x[1]),center=c,L=math.log(L),G=math.log(G))))
    audit["admitted"]=len(rows);assert sum(audit.values())==240
    return rows,dict(audit)
def evaluate(rows):
    groups=sorted(set(g for g,_,_ in rows))
    if len(groups)<6:return dict(status="SUPPORT_STOP",groups=len(groups))
    results={}
    for lam in (.001,.01,.1):
        loss={m:{} for m in MODELS}
        for g in groups:
            tr=[r for r in rows if r[0]!=g];te=[r for r in rows if r[0]==g]
            for m,c in MODELS.items():
                f,b,e=fit(tr,c,lam)
                loss[m][g]=mean((f(x)-y)**2 for _,y,x in te)
        results[str(lam)]=dict(mse={m:mean(v.values()) for m,v in loss.items()},contrasts={a+"-"+b:summary({g:loss[a][g]-loss[b][g] for g in groups}) for a,b in PAIRS})
    gate=all(v["contrasts"]["BL-BLG"]["mean"]>0 for v in results.values()) and results["0.01"]["contrasts"]["BL-BLG"]["positive"]>=math.ceil(2*len(groups)/3)
    return dict(status="COMPLETE",groups=len(groups),n_rows=len(rows),gate=gate,results=results)
def main():
    assert motion([(0.,0.),(1.,0.)],[(1.,0.),(2.,0.)])==(1.,1.)
    assert motion([(0.,0.),(1.,0.)],[(1.,0.),(0.,0.)])[0]==0
    b=get("https://zenodo.org/records/1470446/files/data.zip?download=1",75*1024**2);assert len(b)==66405345 and hashlib.sha256(b).hexdigest()==SHA
    panels={};counts=Counter();aud={};excluded=[]
    source=json.loads(Path(__file__).with_name("zebrafish_v47_source_receipt.json").read_text())
    allowed={p for g in source["grouped"].values() for p in g["paths"] if p.endswith(".txt") and "__MACOSX" not in PurePosixPath(p).parts and not PurePosixPath(p).name.startswith("._")}
    assert len(allowed)==52
    seen=set()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        data={n:[] for n in (2,3,5,7,10)}
        for i in z.infolist():
            p=PurePosixPath(i.filename);m=re.fullmatch(r"(2|3|5|7|10)AB",p.parent.name)
            if i.filename not in allowed:continue
            assert m and p.suffix.lower()==".txt" and i.filename not in seen
            seen.add(i.filename)
            n=int(m.group(1));counts[n]+=1
            try:r,q=trial(z,i,n);aud[i.filename]=q
            except Exception as e:excluded.append(dict(file=i.filename,reason=type(e).__name__+": "+str(e)));continue
            if len(r)<60:excluded.append(dict(file=i.filename,reason="fewer than 60 eligible anchors"));continue
            data[n].extend(r)
        assert seen==allowed and dict(counts)=={2:10,3:12,5:10,7:12,10:8}
    for n,r in data.items():panels[str(n)]=evaluate(r)
    out=dict(status="COMPLETE_DESCRIPTIVE",sha256=SHA,counts=dict(counts),excluded=excluded,audit=aud,panels=panels,n_primary_sizes_passing=sum(panels[str(n)].get("gate",False) for n in (3,5,7,10)))
    p=Path("predator_v49_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    def compact(q):
        a={k:v for k,v in q.items() if k!="results"}
        a["results"]={lam:dict(mse=v["mse"],contrasts={c:{k:w for k,w in z.items() if k!="by_group"} for c,z in v["contrasts"].items()},primary_by_group=v["contrasts"]["BL-BLG"]["by_group"]) for lam,v in q.get("results",{}).items()}
        return a
    out["panels"]={n:compact(v) for n,v in panels.items()};out.pop("audit")
    print("V49_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
