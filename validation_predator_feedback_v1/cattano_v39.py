"""V39 predeclared descriptive arithmetic from exact workbook."""
import csv,hashlib,io,json,math,urllib.request,urllib.parse,urllib.error,zipfile,xml.etree.ElementTree as ET
from collections import Counter,defaultdict
from statistics import mean,median
from pathlib import Path
from independent_v38_source import get,NS
URL="https://zenodo.org/records/14713984/files/"+urllib.parse.quote("Cattano et al._Zenovo.xlsx")+"?download=1"
SHA="b11a0832c6ab6408ac11cfd2156af28ea5f34d1beac56e024d8309154cec422b"
def sheets(b):
    out={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        ss=[]
        if "xl/sharedStrings.xml" in z.namelist():
            ss=["".join(t.text or "" for t in si.findall(".//m:t",NS)) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si",NS)]
        rel={r.get("Id"):r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        for sh in ET.fromstring(z.read("xl/workbook.xml")).findall(".//m:sheet",NS):
            target=rel[sh.get("{"+NS["r"]+"}id")];path=target.lstrip("/") if target.startswith("/") else "xl/"+target
            rows=[]
            for row in ET.fromstring(z.read(path)).findall(".//m:sheetData/m:row",NS):
                d={}
                for c in row.findall("m:c",NS):
                    v=c.find("m:v",NS);val=v.text if v is not None else None
                    if c.get("t")=="s" and val is not None:val=ss[int(val)]
                    if c.get("t")=="inlineStr":val="".join(t.text or "" for t in c.findall(".//m:t",NS))
                    if val is not None and val!="":d["".join(x for x in c.get("r") if x.isalpha())]=val.strip()
                if d:rows.append(d)
            out[sh.get("name")]=(rows[0],rows[1:])
    return out
def groups(rows,key):
    d=defaultdict(list)
    for r in rows:d[r[key]].append(r)
    return dict(sorted(d.items()))
def binflag(x):
    k=x.lower().strip()
    if k in ("y","yes"):return 1
    if k in ("n","no"):return 0
    return None
def binary(rows,exposure,outcome):
    out={}
    for a in (0,1):
        x=[binflag(r[outcome]) for r in rows if binflag(r[exposure])==a and binflag(r[outcome]) is not None]
        out[str(a)]=dict(n=len(x),events=sum(x),fraction=mean(x) if x else None)
    if all(out[a]["n"] for a in ("0","1")):out["difference"]=out["1"]["fraction"]-out["0"]["fraction"]
    return out
def numeric(x):
    v=float(x);assert math.isfinite(v);return v
def meta(rows):
    return dict(n=len(rows),unique_observation_ids=len({r["A"] for r in rows}),duplicate_id_rows=len(rows)-len({r["A"] for r in rows}),conditions=dict(Counter(r.get("D",r.get("C")) for r in rows)))
def countstats(rows):
    c=[numeric(r["G"]) for r in rows];t=[numeric(r["H"]) for r in rows];rate=[numeric(r["I"]) for r in rows]
    assert all(v>=0 and v.is_integer() for v in c) and all(v>0 for v in t)
    return dict(n=len(rows),events=sum(c),seconds=sum(t),rate_per_second=sum(c)/sum(t),mean_row_rate=mean([a/b for a,b in zip(c,t)]),max_source_rate_error=max(abs(a/b-z) for a,b,z in zip(c,t,rate)),n_rate_error_gt_1e_4=sum(abs(a/b-z)>1e-4 for a,b,z in zip(c,t,rate)))
def time_stats(rows):
    x=[numeric(r["D"]) for r in rows];assert all(v>=0 for v in x)
    return dict(n=len(x),mean=mean(x),median=median(x),minimum=min(x),maximum=max(x))
def li_inventory():
    url="https://datadryad.org/api/v2/versions/169962/files"
    try:
        b=get(url);d=json.loads(b);return dict(status="METADATA_ONLY",url=url,sha256=hashlib.sha256(b).hexdigest(),metadata=d)
    except Exception as e:return dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
def main():
    b=get(URL);assert len(b)==19742 and hashlib.sha256(b).hexdigest()==SHA
    sh=sheets(b);assert set(sh)=={"School formation (BRUV)","Schooling events (DOV)","Time schooling formation (DOV)"}
    bh,br=sh["School formation (BRUV)"];dh,dv=sh["Schooling events (DOV)"];th,tr=sh["Time schooling formation (DOV)"]
    assert len(br)==54 and len(dv)==49 and len(tr)==21
    assert bh["E"]=="Shadowing (Y:Yes; N:No)" and bh["F"]=="Blue runner attack (Y:Yes; N:No)" and "Prey school formation" in bh["G"]
    assert dh["G"]=="#school formations" and dh["H"]=="Observation (sec.)"
    assert "Time between predator approach" in th["D"]
    eligible=[r for r in br if binflag(r["F"])==1 and binflag(r["E"]) is not None and binflag(r["G"]) is not None]
    byyear={k:binary(v,"E","G") for k,v in groups(eligible,"B").items()}
    support=[v["difference"] for v in byyear.values() if v["0"]["n"]>=2 and v["1"]["n"]>=2]
    out=dict(status="COMPLETE_DESCRIPTIVE",sha256=SHA,bruv=dict(meta=meta(br),label_counts={k:dict(Counter(r[k] for r in br)) for k in ("B","C","D","E","F","G")},eligible=len(eligible),primary=binary(eligible,"E","G"),by_year=byyear,equal_year_difference=mean(support) if support else None,n_year_support=len(support),attack_annotation=binary(br,"E","F")),dov_count=dict(meta=meta(dv),label_counts={k:dict(Counter(r[k] for r in dv)) for k in ("B","C","D","E","F")},by_condition={k:countstats(v) for k,v in groups(dv,"D").items()},by_year={k:{a:countstats(z) for a,z in groups(v,"D").items()} for k,v in groups(dv,"B").items()}),dov_latency=dict(n=len(tr),unique_observation_ids=len({r["A"] for r in tr}),by_condition={k:time_stats(v) for k,v in groups(tr,"C").items()}),li=li_inventory())
    p=Path("predator_v39_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False))
    print("V39_RESULT "+json.dumps(out,separators=(",",":"),ensure_ascii=False,allow_nan=False),flush=True)
if __name__=="__main__":main()
