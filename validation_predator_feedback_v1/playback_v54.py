"""V54 paired playback contrast and metadata-only Figshare repair."""
import csv,hashlib,io,json,re,math,urllib.parse,urllib.error,zipfile,xml.etree.ElementTree as ET
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
from independent_v38_source import get
from direct_sources_v53 import csv_schema
SHA="1480671419ace67d8e94d819c758f2954550a7a40cba92ad43fd9ffa392a61a5"
FILE="Data02_AfricanPenguins_playbacks_data.csv"
OUTS=("ResponseYesNo","HeadsUpYesNo","ApproachYesNo","VocalYesNo")
def norm(v):return re.sub(r"[^a-z0-9]","",v.strip().lower())
def ctx(v):
    z=norm(v)
    for k,labels in {"searching":{"searching","search","s","foragingsearching"},"commuting":{"commuting","commute","c","travelling","traveling","travel"},"after_feeding":{"afterfeeding","afterfeed","af","resting","rest","r","postfeeding","after","feedingafter","fed"}}.items():
        if z in labels:return k
    raise ValueError("unknown context "+repr(v))
def cond(t,c):
    a,b=norm(t),norm(c)
    controls={"control","ctrl","wave","waves","c","noise","seawave","seawaves"}
    calls={"call","calls","playback","test","penguin","natural","flat","modulated","twovoice","2voice","two voices","f","m","tv","2v","t"}
    if a in controls or b in controls:
        if a in calls and b in controls and a not in {"playback","test","c"}:raise ValueError("conflicting call label")
        return "control"
    if a in calls or b in calls:return "call"
    raise ValueError("unknown Type/CallType "+repr((t,c)))
def binary(x):
    z=norm(x)
    if z in {"yes","y","1","true"}:return 1
    if z in {"no","n","0","false"}:return 0
    raise ValueError("unknown binary "+repr(x))
def paired_stats(rows,key):
    v=[p["call"][key]-p["control"][key] for p in rows]
    if not v:return None
    return dict(n=len(v),call_yes=sum(p["call"][key] for p in rows),control_yes=sum(p["control"][key] for p in rows),difference=mean(v),call_only=sum(x==1 for x in v),control_only=sum(x==-1 for x in v),both=sum(p["call"][key]==p["control"][key]==1 for p in rows),neither=sum(p["call"][key]==p["control"][key]==0 for p in rows))
def playback():
    b=get("https://zenodo.org/records/21376649/files/"+FILE+"?download=1",2*1024**2);assert len(b)==28879 and hashlib.sha256(b).hexdigest()==SHA
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd);assert len(rows)==278 and all(None not in r and all(v is not None for v in r.values()) for r in rows)
    labels={k:dict(Counter(r[k] for r in rows)) for k in ("Context","Type","CallType")}
    labels.update({k:sorted({r[k] for r in rows}) for k in OUTS})
    groups=defaultdict(dict);errors=[]
    for r in rows:
        try:
            key=(r["Date"],r["expID"]);assert all(k.strip() for k in key)
            c=ctx(r["Context"]);t=cond(r["Type"],r["CallType"])
            assert t not in groups[key]
            n=float(r["Npenguins"]);dist=float(r["Distance"]);assert math.isfinite(n) and n>=1 and n.is_integer() and math.isfinite(dist) and dist>0
            groups[key][t]=dict(context=c,n=n,distance=dist,track=r["PlaybackTrack"],**{k:binary(r[k]) for k in OUTS})
        except Exception as e:errors.append(str(e))
    if errors:return dict(status="SUPPORT_STOP",labels=labels,errors=dict(Counter(errors)))
    assert len(groups)==139
    pairs=[]
    for (date,e),g in sorted(groups.items()):
        assert set(g)=={"call","control"} and g["call"]["context"]==g["control"]["context"]
        pairs.append(dict(date=date,id=e,context=g["call"]["context"],**g))
    byctx={k:[p for p in pairs if p["context"]==k] for k in ("searching","commuting","after_feeding")}
    bydate=defaultdict(list)
    for p in pairs:bydate[p["date"]].append(p)
    primary={}
    for key in OUTS:
        dates={}
        for date,pp in sorted(bydate.items()):
            a=[p for p in pp if p["context"]=="searching"];b=[p for p in pp if p["context"]!="searching"]
            if len(a)<2 or len(b)<2:continue
            z,w=paired_stats(a,key),paired_stats(b,key);dates[date]=dict(search=z,nonsearch=w,difference=z["difference"]-w["difference"])
        v=[q["difference"] for q in dates.values()];loo=[mean(v[:i]+v[i+1:]) for i in range(len(v))] if len(v)>1 else []
        primary[key]=dict(n_dates=len(v),mean=mean(v) if v else None,positive=sum(x>1e-12 for x in v),negative=sum(x< -1e-12 for x in v),ties=sum(abs(x)<=1e-12 for x in v),omission_range=[min(loo),max(loo)] if loo else None,gate=bool(len(v)>=5 and sum(x>1e-12 for x in v)>=math.ceil(2*len(v)/3) and min(loo)>0),by_date=dates)
    separate={}
    for c in ("commuting","after_feeding"):
        q={}
        for key in OUTS:
            v=[]
            for date,pp in sorted(bydate.items()):
                a=[p for p in pp if p["context"]=="searching"];b=[p for p in pp if p["context"]==c]
                if len(a)>=2 and len(b)>=2:v.append(paired_stats(a,key)["difference"]-paired_stats(b,key)["difference"])
            q[key]=dict(n_dates=len(v),mean=mean(v) if v else None,positive=sum(x>1e-12 for x in v))
        separate[c]=q
    overlap={k:{t:dict(n=len(pp),vocal_only=sum(p[t]["VocalYesNo"]==1 and p[t]["ApproachYesNo"]==0 for p in pp),approach_only=sum(p[t]["VocalYesNo"]==0 and p[t]["ApproachYesNo"]==1 for p in pp),both=sum(p[t]["VocalYesNo"]==1 and p[t]["ApproachYesNo"]==1 for p in pp),neither=sum(p[t]["VocalYesNo"]==p[t]["ApproachYesNo"]==0 for p in pp)) for t in ("call","control")} for k,pp in byctx.items()}
    return dict(status="COMPLETE_DESCRIPTIVE",labels=labels,pairs=len(pairs),date_count=len(bydate),date_context_counts={k:dict(Counter(x["context"] for x in v)) for k,v in bydate.items()},by_context={k:{o:paired_stats(v,o) for o in OUTS} for k,v in byctx.items()},overall={k:paired_stats(pairs,k) for k in OUTS},primary_date_contrasts=primary,separate_contexts=separate,overlap=overlap,pair_group_size_mismatch=sum(p["call"]["n"]!=p["control"]["n"] for p in pairs))
def figshare(id):
    d=json.loads(get(f"https://api.figshare.com/v2/articles/{id}",2*1024**2));out=dict(id=id,title=d["title"],doi=d.get("doi"),license=d.get("license"),files=[])
    for f in d["files"]:
        u=f.get("downloadUrl") or f.get("download_url");q=dict(id=f.get("id"),name=f["name"],size=f["size"],md5=f.get("computed_md5") or f.get("supplied_md5"),url=u,metadata_keys=sorted(f))
        try:
            assert isinstance(u,str) and u.startswith("https://") and q["size"]<=4*1024**2 and q["md5"]
            b=get(u,4*1024**2);assert len(b)==q["size"] and hashlib.md5(b).hexdigest()==q["md5"]
            q.update(status="HASH_VERIFIED",sha256=hashlib.sha256(b).hexdigest())
            if q["name"].endswith(".csv"):q["schema"]=csv_schema(b)
            if q["name"].endswith(".docx"):
                ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                with zipfile.ZipFile(io.BytesIO(b)) as z:
                    assert sum(i.file_size for i in z.infolist())<32*1024**2
                    root=ET.fromstring(z.read("word/document.xml"))
                q["table_schema"]=[]
                for i,t in enumerate(root.findall(".//w:tbl",ns)):
                    rows=t.findall("w:tr",ns)
                    if rows:
                        h=["".join(x.text or "" for x in c.findall(".//w:t",ns)) for c in rows[0].findall("w:tc",ns)]
                        q["table_schema"].append(dict(index=i,rows=len(rows),header=h))
        except Exception as e:q.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
        out["files"].append(q)
    return out
def main():
    o=dict(status="COMPLETE",playback=playback(),koyama=[])
    for id in (25024958,26442562):
        try:o["koyama"].append(figshare(id))
        except Exception as e:o["koyama"].append(dict(id=id,status="SOURCE_STOP",error=str(e)[:250]))
    p=Path("predator_v54_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False))
    print("V54_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False,allow_nan=False),flush=True)
if __name__=="__main__":main()
