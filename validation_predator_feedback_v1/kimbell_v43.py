"""V43 paired group summary of verified latency and local cohesion CSVs."""
import csv,hashlib,io,json,math,urllib.parse
from pathlib import Path
from collections import defaultdict
from statistics import mean,median
from independent_v38_source import get
ROOT="https://zenodo.org/records/5009708/files/"
FILES={"cohesion":("number of neighbours.csv","5db765e992011c9363ae68fe55ae0fde","e1aaeb673c839ccb321a602bb0d86ec19f8d02c5717cd435df05e6a6ee224aa8"),"latency":("response latencies.csv","13307a0aa9114de392c46c9a0fd3cf86","e39cebb0733398ed824bbbe611bb77a8fb0a27862bfe4d7ff4c0011ce4df2e16")}
def rows(key,head,n):
    name,md5,sha=FILES[key];b=get(ROOT+urllib.parse.quote(name)+"?download=1")
    assert hashlib.md5(b).hexdigest()==md5 and hashlib.sha256(b).hexdigest()==sha
    r=list(csv.reader(io.StringIO(b.decode("utf-8-sig"),newline="")))
    assert r[0]==head and len(r)==n+1 and all(len(x)==len(head) for x in r)
    return r[1:]
def number(x):
    v=float(x);assert math.isfinite(v);return v
def water(x):
    k=x.strip().lower();assert k in ("clear","turbid");return k
def summary(x):
    loo=[mean(x[:i]+x[i+1:]) for i in range(len(x))]
    return dict(mean=mean(x),median=median(x),positive=sum(v>0 for v in x),negative=sum(v<0 for v in x),zero=sum(v==0 for v in x),omission_range=[min(loo),max(loo)])
def rank(x):
    z=sorted(x);return [(z.index(v)+len(z)-z[::-1].index(v)+1)/2 for v in x]
def rho(x,y):
    a,b=rank(x),rank(y);ma,mb=mean(a),mean(b)
    den=math.sqrt(sum((v-ma)**2 for v in a)*sum((v-mb)**2 for v in b))
    return sum((v-ma)*(w-mb) for v,w in zip(a,b))/den if den>0 else None
def main():
    c=defaultdict(dict);l=defaultdict(dict)
    for w,s,i,t,v in rows("cohesion",["water","shoal","individual","Time","cohesion"],480):
        k=(water(w),s.strip(),t.strip());assert t.strip() in ("Before","After")
        assert i.strip() and i.strip() not in c[k]
        v=number(v);assert 0<=v<=9 and v.is_integer();c[k][i.strip()]=int(v)
    for w,s,i,v,extra in rows("latency",["Water","Shoal","Individual","Latency",""],240):
        assert not extra.strip()
        k=(water(w),s.strip());assert i.strip() and i.strip() not in l[k]
        n=None if v.strip().lower() in ("","na","nan") else number(v)
        assert n is None or n>=0
        l[k][i.strip()]=n
    shoals=sorted({s for w,s in l});assert len(shoals)==12
    assert set(l)=={(w,s) for w in ("clear","turbid") for s in shoals}
    assert set(c)=={(w,s,t) for w in ("clear","turbid") for s in shoals for t in ("Before","After")}
    assert all(len(x)==10 for x in l.values()) and all(len(x)==10 for x in c.values())
    panel={};pair={}
    for s in shoals:
        panel[s]={}
        for w in ("clear","turbid"):
            a=list(l[w,s].values());resp=[x for x in a if x is not None]
            bef=mean(c[w,s,"Before"].values());aft=mean(c[w,s,"After"].values())
            panel[s][w]=dict(n=10,nonresponse=sum(x is None for x in a),F=sum(x is None for x in a)/10,before=bef,after=aft,D=aft-bef,median_latency=median(resp) if resp else None)
        a,b=panel[s]["clear"],panel[s]["turbid"]
        pair[s]={k:b[k]-a[k] for k in ("F","before","after","D")}
        pair[s]["median_latency"]=b["median_latency"]-a["median_latency"] if a["median_latency"] is not None and b["median_latency"] is not None else None
    contrasts={k:summary([v[k] for v in pair.values() if v[k] is not None]) for k in ("F","before","after","D","median_latency")}
    x=[v["F"] for v in pair.values()];y=[-v["D"] for v in pair.values()]
    z=rho(x,y);loo=[rho(x[:i]+x[i+1:],y[:i]+y[i+1:]) for i in range(len(x))]
    valid=[v for v in loo if v is not None]
    out=dict(status="COMPLETE_DESCRIPTIVE",n_shoals=len(shoals),panel=panel,paired=pair,contrasts=contrasts,nonresponse_totals={w:sum(p[w]["nonresponse"] for p in panel.values()) for w in ("clear","turbid")},group_means={w:{k:mean([p[w][k] for p in panel.values() if p[w][k] is not None]) for k in ("F","before","after","D","median_latency")} for w in ("clear","turbid")},spearman_nonresponse_vs_cohesion_loss=dict(rho=z,loo=loo,range=[min(valid),max(valid)] if valid else None))
    p=Path("predator_v43_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V43_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
