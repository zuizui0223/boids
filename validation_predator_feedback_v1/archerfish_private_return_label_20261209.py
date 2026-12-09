"""Archerfish label audit, no outcome cross-tabulation or scores."""
import csv,hashlib,io,json,re
from pathlib import Path
from collections import Counter
from independent_v38_source import get
FILES={"data":("https://osf.io/download/v3yps/",576374,"7eb1da462ced0015306205cb45de90c4684d65e946afbe163841d1026ad8691b"),"code":("https://osf.io/download/7qj6y/",22337,"0d677b65b5d9b7f30e67e79d1594a75e1ea775518efdcddcab8c00adf8922322"),"readme":("https://osf.io/download/us3h9/",1553,"d6b8bced8ae2ac4b75d16090cc6eb0f6fccf1e3e478f0ae285fe074406709e02")}
def source(k):
    u,n,h=FILES[k];b=get(u,1024**2);assert len(b)==n and hashlib.sha256(b).hexdigest()==h
    return b.decode("utf-8-sig")
def load():
    r=csv.reader(io.StringIO(source("data"),newline=""));h=next(r);a=[v for v in r if any(x.strip() for x in v)]
    print("CSV_STRUCTURE "+json.dumps(dict(header=h,rows=len(a),widths=dict(Counter(map(len,a))),last_blank=sum(not v[-1].strip() for v in a))),flush=True)
    assert len(h)==19 and len(set(h))==19 and len(a)==3324
    assert all(len(v)==20 and not v[-1].strip() for v in a),"extra nonempty or irregular fields"
    return [dict(zip(h,v[:-1])) for v in a]
def main():
    a=load();c=source("code").splitlines()
    key=["ID","Session","TSNumber","Time"]
    o=dict(status="SOURCE_ONLY",no_fit=True,readme=source("readme"),labels={k:sorted({r[k] for r in a}) for k in ("ShotHit","WhoEats","Competition","groupsize","NNDistance","NNPosition")},group_count=len({r["ID"] for r in a}),session_count=len({(r["ID"],r["Session"]) for r in a}),key_unique=len({tuple(r[k] for k in key) for r in a}),code=[dict(line=i+1,text=v[:400]) for i,v in enumerate(c) if re.search(r"fishdata\s*[<-=]|fishdata.comp|WhoEats|TSNumber.*157|complete.cases|na.omit|NNDisPos|ShotHit",v,re.I)][:120])
    p=Path("predator_archerfish_label_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("ARCHERFISH_LABEL "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
