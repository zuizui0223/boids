"""V42 frozen shoal-level geometry reanalysis; stdlib only."""
import csv,hashlib,io,json,math,urllib.parse
from itertools import combinations
from statistics import mean,median
from pathlib import Path
from collections import Counter
from independent_v38_source import get
from cattano_v39 import sheets
ROOT="https://zenodo.org/records/5009708/files/"
WORKBOOKS={"clear":("fish positions - clear.xlsx","c5df3b77209991765bb2686df9b2563a","b684c28ab352dc25d6420a35d578e0a0a11db7bdc7bbcd7bf94d4e4d0e911c7b"),"turbid":("fish positions - turbid.xlsx","3f48d6bdbc3c3cb451620f16ceba0f09","02cc76d753d45a872cf7dadd1f715b4872cc0e0a01cf397026a86f434be6d35b")}
CSV={"number of neighbours.csv":"5db765e992011c9363ae68fe55ae0fde","response latencies.csv":"13307a0aa9114de392c46c9a0fd3cf86"}
def obtain(name,md5,sha=None):
    b=get(ROOT+urllib.parse.quote(name)+"?download=1")
    assert hashlib.md5(b).hexdigest()==md5
    h=hashlib.sha256(b).hexdigest()
    if sha:assert h==sha
    return b,h
def num(x):
    v=float(x);assert math.isfinite(v);return v
def metrics(p):
    ds={(i,j):math.dist(p[i],p[j]) for i,j in combinations(range(len(p)),2)}
    assert len(ds)==45
    G=mean(ds.values())
    L=mean(min(ds[min(i,j),max(i,j)] for j in range(10) if j!=i) for i in range(10))
    assert G>0 and L>0
    return dict(G=G,L=L,GL=G/L)
def shoal(header,rows):
    cols=[chr(i) for i in range(ord("A"),ord("U")+1)]
    expected=["Time"]+[f"{k}{i}" for i in range(1,11) for k in ("x","y")]
    assert [header[k] for k in cols]==expected
    assert len(rows)>=2
    t=[num(r["A"]) for r in rows]
    assert all(a<b for a,b in zip(t,t[1:]))
    def point(r):return [(num(r[cols[2*i+1]]),num(r[cols[2*i+2]])) for i in range(10)]
    first,last=metrics(point(rows[0])),metrics(point(rows[-1]))
    change={k:math.log(last[k]/first[k]) for k in first}
    assert abs(change["GL"]-(change["G"]-change["L"]))<1e-10
    return dict(n_rows=len(rows),time_start=t[0],time_end=t[-1],first=first,last=last,change=change)
def summarize(x):
    loo=[mean(x[:i]+x[i+1:]) for i in range(len(x))] if len(x)>1 else []
    return dict(n=len(x),mean=mean(x),median=median(x),positive=sum(v>0 for v in x),negative=sum(v<0 for v in x),zero=sum(v==0 for v in x),omission_range=[min(loo),max(loo)] if loo else None)
def main():
    data={};source={};excluded=[]
    for condition,(name,md5,sha) in WORKBOOKS.items():
        b,h=obtain(name,md5,sha);source[condition]=dict(name=name,bytes=len(b),sha256=h)
        sh=sheets(b);assert set(sh)=={f"Shoal {i}" for i in range(1,13)}
        data[condition]={}
        for key,(header,rows) in sh.items():
            try:data[condition][key]=shoal(header,rows)
            except Exception as e:excluded.append(dict(condition=condition,shoal=key,reason=type(e).__name__+": "+str(e)[:200]))
    common=sorted(set(data["clear"])&set(data["turbid"]),key=lambda k:int(k.split()[-1]))
    by_shoal={s:{k:data["turbid"][s]["change"][k]-data["clear"][s]["change"][k] for k in ("G","L","GL")} for s in common}
    contrasts={k:summarize([r[k] for r in by_shoal.values()]) for k in ("G","L","GL")} if common else {}
    averages={c:{k:mean([v["change"][k] for s,v in data[c].items() if s in common]) for k in ("G","L","GL")} for c in data} if common else {}
    schema=[]
    for name,md5 in CSV.items():
        try:
            b,h=obtain(name,md5);rows=list(csv.reader(io.StringIO(b.decode("utf-8-sig"),newline="")))
            schema.append(dict(name=name,sha256=h,bytes=len(b),header=rows[0],widths=dict(Counter(len(r) for r in rows)),rows=len(rows),label_columns=[dict(index=i,labels=sorted({r[i] for r in rows[1:] if len(r)>i and any(ch.isalpha() for ch in r[i])})[:50]) for i in range(len(rows[0]))]))
        except Exception as e:schema.append(dict(name=name,status="STOP",error=type(e).__name__+": "+str(e)[:200]))
    out=dict(status="COMPLETE_DESCRIPTIVE" if len(common)==12 else "SUPPORT_STOP",sources=source,excluded=excluded,n_pairs=len(common),by_condition=data,paired_differences=by_shoal,contrasts=contrasts,mean_log_changes=averages,primary_consistency=bool(len(common)==12 and contrasts["G"]["positive"]>=9 and contrasts["G"]["omission_range"][0]>0),csv_schema=schema)
    p=Path("predator_v42_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("V42_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
