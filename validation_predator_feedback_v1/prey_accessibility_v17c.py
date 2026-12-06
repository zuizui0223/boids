"""Direct prey geometry reanalysis plus independent paired survey source gates."""
import csv,io,json,hashlib,math,re,zipfile,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import openpyxl
from source_v1b import get,inspect
from macro_source_v4 import j,verified
MB=1024**2
def number(x):
    try:q=float(x);return q if math.isfinite(q) else None
    except (TypeError,ValueError):return None
def ratios(x):
    x=np.asarray(x,dtype=float);assert len(x)>0 and np.all(x>0)
    return dict(n=len(x),median_ratio=float(np.median(x)),geometric_mean_ratio=float(np.exp(np.log(x).mean())),mean_log2_ratio=float(np.log2(x).mean()),quantiles_ratio=np.quantile(x,[0,.25,.75,1]).tolist(),above_one=int((x>1).sum()),equal_one=int((x==1).sum()),below_one=int((x<1).sum()))
def malaysia():
    raw=get("https://api.figshare.com/v2/file/download/47274208",MB,50)
    assert len(raw)==23428 and hashlib.sha256(raw).hexdigest()=="6b3983b0811f8e5469deba2e435609bb534d037bac2038db6ab57c7c712faca4" and hashlib.md5(raw).hexdigest()=="c075bb556a09d0dd8377cba22bebaae5"
    wb=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    rd=[list(x) for x in wb["ReadME"].values if any(v is not None for v in x)]
    print("MALAYSIA_README "+json.dumps(rd,default=str,separators=(",",":")),flush=True)
    o=dict(status="COMPLETED_DESCRIPTIVE",sha256=hashlib.sha256(raw).hexdigest(),readme=rd,source_schools_reported=5,school_ID_status="NO_SCHOOL_ID_IN_THREE_COLUMNS",panels={})
    for name,times,nt in (("H1",[-3.5,-3,-2.5,-2,-1.5,-1,-.5,0],32),("H2",[-2,-1,0,1,2],32)):
        rows=list(wb[name].values);h=[str(x).lower() for x in rows[0]]
        assert h==["id","time","polygon"],h
        g=defaultdict(dict)
        for row in rows[1:]:
            if not any(x is not None for x in row):continue
            i,t,a=map(number,row);assert i is not None and i==int(i) and t in times and (a is None or a>=0)
            assert t not in g[int(i)]
            g[int(i)][t]=a
        assert len(g)==nt and all(set(x)==set(times) for x in g.values()),(name,len(g),Counter(len(v) for v in g.values()))
        good=[];stops=[]
        for k,v in sorted(g.items()):
            if any(v[t] is None or v[t]<=0 for t in times):stops.append(dict(ID=k,missing_or_nonpositive_times=[t for t in times if v[t] is None or v[t]<=0]));continue
            good.append((k,v))
        assert all(v[times[0]]==1 for _,v in good),("EARLIEST_BASELINE_REPLAY",name)
        out=dict(source_attacks=len(g),complete_positive_attacks=len(good),stops=stops,times=times,baseline_values=dict(Counter(str(v[times[0]]) for k,v in good)),trajectory={str(t):ratios([v[t]/v[times[0]] for _,v in good]) for t in times},raw_attacks=[dict(ID=k,area=[v[t] for t in times]) for k,v in sorted(g.items())])
        if name=="H2":
            out["post_attack_2_vs_0"]=ratios([v[2]/v[0] for _,v in good])
            out["pairwise_available_trajectory"]={str(t):ratios([v[t]/v[-2] for v in g.values() if v[t] is not None and v[t]>0 and v[-2] is not None and v[-2]>0]) for t in times}
            out["pairwise_available_post_attack_2_vs_0"]=ratios([v[2]/v[0] for v in g.values() if v[2] is not None and v[2]>0 and v[0] is not None and v[0]>0])
            out["still_above_baseline_at_2"]=sum(v[2]>v[-2] for _,v in good)
            # Does expansion remain above baseline after attenuation? keep all signs.
            out["peak_time_counts"]=dict(Counter(str(max(times,key=lambda t:v[t])) for _,v in good))
            out["return_pattern_counts"]=dict(Counter("EXPANDED_THEN_CONTRACTED_BUT_ABOVE_BASE" if v[0]>v[-2] and v[0]>v[2]>v[-2] else "OTHER" for _,v in good))
        o["panels"][name]=out
    h3=list(wb["H3"].values);hh=[str(x).lower() for x in h3[0]]
    assert hh==["id","time","polygon"],hh
    a=[list(x) for x in h3[1:] if any(v is not None for v in x)]
    assert len(a)==31
    o["H3_structure"]=dict(rows=len(a),unique_IDs=len({r[0] for r in a}),times_range=[min(float(r[1]) for r in a),max(float(r[1]) for r in a)],headers=hh)
    o["claim_limit"]="Attack-level descriptive ratios only, five source fish schools without school-ID mapping. Area proxy, no independent attacks, no capture or causal estimate."
    return o
def schema(raw,name):
    ext=Path(name).suffix.lower()
    if ext in (".xlsx",".xlsm"):
        w=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        return dict(sheets=[dict(name=x.title,rows=x.max_row,columns=x.max_column,first_rows=[list(r) for r in __import__("itertools").islice(x.values,5)]) for x in w])
    if ext in (".csv",".tsv",".txt"):
        try:s=raw.decode("utf-8-sig")
        except UnicodeDecodeError:s=raw.decode("cp1252")
        return dict(lines=len(s.splitlines()),first_lines=s.splitlines()[:6])
    return dict(status="FORMAT_NOT_INSPECTED")
def ascension():
    pmc="PMC8285945";url="https://www.ebi.ac.uk/europepmc/webservices/rest/"+pmc+"/fullTextXML"
    raw=get(url,5*MB,45);root=ET.fromstring(raw)
    supp=[]
    for e in root.iter():
        if e.tag.split("}")[-1] in ("supplementary-material","media"):
            v={"tag":e.tag,"id":e.get("id"),"text":" ".join(" ".join(e.itertext()).split())[:400],"links":[x for q in e.iter() for k,x in q.attrib.items() if k.endswith("href")]}
            if v["links"]:supp.append(v)
    o=dict(pmc=pmc,xml_sha256=hashlib.sha256(raw).hexdigest(),supplement_links=supp)
    print("ASCENSION_SUPPLEMENT_ROSTER "+json.dumps(o,separators=(",",":")),flush=True)
    # Europe PMC provides OA supplementary archive via documented API.
    try:
        raw=get("https://www.ebi.ac.uk/europepmc/webservices/rest/"+pmc+"/supplementaryFiles",15*MB,60)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert len(z.infolist())<=200 and sum(x.file_size for x in z.infolist())<=50*MB
            out=[]
            for x in z.infolist():
                if x.is_dir():continue
                assert not x.filename.startswith("/") and ".." not in Path(x.filename).parts
                r=dict(name=x.filename,bytes=x.file_size)
                if x.file_size<=10*MB and Path(x.filename).suffix.lower() in (".xlsx",".xlsm",".csv",".tsv",".txt"):
                    bb=z.read(x);r.update(sha256=hashlib.sha256(bb).hexdigest(),**schema(bb,x.filename))
                out.append(r)
            o.update(status="VERIFIED_ARCHIVE",archive_bytes=len(raw),archive_sha256=hashlib.sha256(raw).hexdigest(),members=out)
    except Exception as e:o.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
    return o
def newfoundland():
    root="https://datadryad.org";d=j(root+"/api/v2/datasets/"+urllib.parse.quote("doi:10.5061/dryad.jq2bvq8k8",safe=""))
    v=j(urllib.parse.urljoin(root,d["_links"]["stash:version"]["href"]))
    q=j(urllib.parse.urljoin(root,v["_links"]["stash:files"]["href"]));fs=q["_embedded"]["stash:files"]
    o=dict(title=d.get("title"),version=v.get("versionNumber"),files=fs,downloaded=[])
    total=0
    for f in fs:
        if f["size"]>5*MB or total+f["size"]>15*MB or Path(f["path"]).suffix.lower() not in (".csv",".tsv",".xlsx",".txt",".md"):continue
        try:
            b=get(urllib.parse.urljoin(root,f["_links"]["stash:download"]["href"]),5*MB,45);sha=verified(b,f["size"],f.get("digestType"),f.get("digest"));total+=len(b)
            r=dict(name=f["path"],status="VERIFIED",bytes=len(b),sha256=sha,**schema(b,f["path"]))
        except Exception as e:
            r=dict(name=f["path"],status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:200])
        o["downloaded"].append(r)
        if "HTTP Error 401" in r.get("reason","") or "HTTP Error 403" in r.get("reason",""):break
    return o
def main():
    o=malaysia()
    assert o["panels"]["H1"]["complete_positive_attacks"]==32
    assert o["panels"]["H2"]["complete_positive_attacks"]==29
    a=o["panels"]["H1"];b=o["panels"]["H2"]
    o["status"]="COMPLETED_DESCRIPTIVE"
    Path("prey_accessibility_v17c.json").write_text(json.dumps(o,indent=2,default=str))
    print("V17C_MALAYSIA_RESULT "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
