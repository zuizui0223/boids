"""V30 source-only, bounded acquisition of USGS PWS paired survey candidates.
No biological outcome modeling, no raw data export. Only public advertised URLs.
"""
import csv, gzip, hashlib, io, json, re, urllib.request, urllib.parse, zipfile
from collections import Counter
from pathlib import Path
from datetime import datetime
import xml.etree.ElementTree as ET

BASE="https://www.sciencebase.gov/catalog/"
PARENT="6440a8b7d34ee8d4ade775a4"
MAX_TOTAL=96*1024**2
spent=0
requests=[]
cache={}
def get(url,cap=8*1024**2):
    global spent
    if url in cache: return cache[url]
    if urllib.parse.urlsplit(url).scheme!="https": raise ValueError("HTTPS required")
    entry={"url":url,"limit":cap}
    requests.append(entry)
    try:
        if spent>=MAX_TOTAL: raise ValueError("total byte budget")
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"PWS-research-source-audit/1.0"}),timeout=25) as r:
            entry["http"]=r.status
            entry["final_url"]=r.geturl()
            if int(r.headers.get("Content-Length") or 0)>min(cap,MAX_TOTAL-spent):
                raise ValueError("advertised response too large")
            b=r.read(min(cap,MAX_TOTAL-spent)+1)
            spent+=len(b)
            if len(b)>cap or spent>MAX_TOTAL: raise ValueError("byte limit")
        entry.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),status="OK")
        cache[url]=b
        return b
    except Exception as e:
        entry.update(status="STOP",error=type(e).__name__+": "+str(e)[:200])
        raise
def js(u): return json.loads(get(u))
def clean_files(x):
    return [{k:f.get(k) for k in ("name","size","url","downloadUri","contentType","checksum")} for f in x.get("files",[])]
def ident(x):
    return {"id":x.get("id"),"title":x.get("title"),"summary":str(x.get("summary") or "")[:1200],"files":clean_files(x),"webLinks":x.get("webLinks",[])}
def metadata(raw):
    root=ET.fromstring(raw)
    def tag(e): return e.tag.split("}")[-1].lower()
    out=[]
    for e in root.iter():
        if tag(e)=="attr":
            d={tag(x):(x.text or "").strip() for x in e}
            if d.get("attrlabl"):
                out.append({k:v[:1000] for k,v in d.items() if k in ("attrlabl","attrdef","attrdefs")})
    return {"fields":out,"time_related_text":[(e.text or "").strip()[:600] for e in root.iter() if tag(e) in ("begdate","enddate","caldate","timeinfo","current","progress","logic","complete") and (e.text or "").strip()][:50]}
def inspect_csv(raw,name):
    # Do not emit observation rows or animal outcome values.
    try: s=raw.decode("utf-8-sig"); enc="utf-8-sig"
    except UnicodeDecodeError: s=raw.decode("cp1252"); enc="cp1252"
    sample=s[:12000]
    try: dialect=csv.Sniffer().sniff(sample,delimiters=",;\t")
    except csv.Error: dialect=csv.excel
    it=csv.reader(io.StringIO(s,newline=""),dialect)
    header=next(it)
    if len(header)<2: return {"name":name,"status":"UNRECOGNIZED_TABLE","header":header[:10]}
    header=[x.strip() for x in header]
    selected={i:x for i,x in enumerate(header) if re.search(r"date|time|latitude|longitude|lat(?:itude)?[ _]|lon(?:gitude)?[ _]|^lat$|^lon$|^long$|transect|station|trip|effort|record.?type|data.?type|depth|nasc|frequency|interval|distance|^sv$",x,re.I)}
    datecols={i:x for i,x in selected.items() if re.search(r"date|time",x,re.I)}
    date_examples={x:[] for x in datecols.values()}
    years={x:Counter() for x in datecols.values()}
    nonempty=Counter(); numeric=Counter(); invalid=0;n=0
    for row in it:
        if not any(row): continue
        if len(row)!=len(header): invalid+=1;continue
        n+=1
        for i,k in selected.items():
            if row[i].strip() not in ("","NA","NaN","NULL"): nonempty[k]+=1
        for i,k in datecols.items():
            v=row[i].strip()
            if not v: continue
            if len(date_examples[k])<3 and v not in date_examples[k]: date_examples[k].append(v[:80])
            m=re.search(r"(?<!\d)(20(?:1[0-9]|2[0-9]))(?!\d)",v)
            if m: years[k][m.group(1)]+=1
    return {"name":name,"encoding":enc,"columns":header,"rows":n,"malformed_width_rows":invalid,"candidate_fields":list(selected.values()),"nonempty_candidate_counts":dict(nonempty),"date_time_examples":date_examples,"printed_year_token_counts":{k:dict(v) for k,v in years.items()}}
def inspect_file(f,cap):
    u=f.get("downloadUri") or f.get("url")
    if not u: return {"name":f.get("name"),"status":"NO_ADVERTISED_DOWNLOAD"}
    raw=get(u,cap)
    name=f["name"]
    result={"name":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"tables":[]}
    if name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members=[x for x in z.infolist() if not x.is_dir()]
            result["archive_members"]=[{"name":x.filename,"bytes":x.file_size} for x in members][:300]
            candidates=[x for x in members if re.search(r"\.(csv|tsv|txt)$",x.filename,re.I) and not x.filename.startswith("__MACOSX/") and x.file_size<=24*1024**2]
            for x in candidates[:4]:
                result["tables"].append(inspect_csv(z.read(x),x.filename))
    elif name.lower().endswith(".gz"):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as fz:
            b=fz.read(24*1024**2+1)
        if len(b)<=24*1024**2: result["tables"].append(inspect_csv(b,name))
    else: result["tables"].append(inspect_csv(raw,name))
    return result
def attempt(fn):
    try: return fn()
    except Exception as e: return {"status":"STOP","error":type(e).__name__+": "+str(e)[:250]}
def main():
    out={"status":"SOURCE_ONLY","parent_id":PARENT,"doi":"10.5066/F74J0C9Z","metadata_year_overlap":[2014,2019],"no_biological_fit":True,"no_raw_redistribution":True}
    out["parent"]=attempt(lambda:ident(js(BASE+"item/"+PARENT+"?format=json")))
    children=attempt(lambda:js(BASE+"items?parentId="+PARENT+"&format=json&max=30"))
    out["children"]=[]
    for item in children.get("items",[]):
        out["children"].append(attempt(lambda item=item:ident(js(BASE+"item/"+item["id"]+"?format=json"))))
    if not out["children"]: out["child_list_stop"]=children
    for key,term,xmlid in [("birds","Marine Bird and Mammal Survey Data","ASC103"),("acoustic","Hydroacoustic Survey Data","ASC102")]:
        # Distinct official metadata resource, not an alternate data-download route.
        out[key+"_fgdc"]=attempt(lambda xmlid=xmlid:metadata(get("https://data.usgs.gov/datacatalog/metadata/USGS."+xmlid+".xml")))
        matches=[x for x in out["children"] if x.get("id")=={"birds":"66da077dd34eef5af66d5445","acoustic":"66da6b18d34eef5af66d56ef"}[key] and term in str(x.get("title") or "")]
        if len(matches)!=1:
            out[key]={"status":"STOP","matching_children":len(matches)};continue
        item=matches[0]
        files=[x for x in item["files"] if re.search(r"\.(csv|tsv|zip|gz)$",str(x.get("name")),re.I)]
        print("V30B_FILES "+key+" "+json.dumps(item["files"],separators=(",",":")),flush=True)
        print("V30B_FIELDS "+key+" "+json.dumps(out[key+"_fgdc"],separators=(",",":")),flush=True)
        def size(f):
            try:return int(f.get("size"))
            except (ValueError,TypeError):return 10**15
        # Bird table: smallest candidate with full file <=64 MiB; never assume
        # header/coverage until inspected. Acoustic: one small advertised
        # candidate per named overlap year where possible, capped at six files.
        if key=="birds":
            eligible=sorted([x for x in files if size(x)<=64*1024**2],key=lambda f:(size(f),str(f["name"])))
            chosen=eligible[:1];cap=64*1024**2
        else:
            eligible=sorted([x for x in files if size(x)<=8*1024**2],key=lambda f:(size(f),str(f["name"])))
            chosen=[]
            for year in range(2014,2020):
                subset=[f for f in eligible if str(year) in f["name"] and f not in chosen]
                if subset: chosen.append(subset[0])
            if not chosen: chosen=eligible[:2]
            cap=8*1024**2
        out[key]={"child_id":item["id"],"file_count":len(files),"eligible_count":len(eligible),"selection": [f["name"] for f in chosen],"profiles":[attempt(lambda f=f:inspect_file(f,cap)) for f in chosen]}
    z=attempt(lambda:js("https://zenodo.org/api/records/4671120"))
    out["phillips_zenodo"]={"id":z.get("id"),"title":z.get("metadata",{}).get("title"),"doi":z.get("doi"),"files":[{"key":f.get("key"),"size":f.get("size"),"checksum":f.get("checksum"),"links":f.get("links")} for f in z.get("files",[])],"stop":z.get("error")}
    out["requests"]=requests
    out["bytes_read"]=spent
    out["join_status"]="NOT_TESTED: catalog and bounded schema profiles only; verify actual UTC, transect/effort, fish-specific measurement and contemporaneous overlap before any outcome join"
    Path("pws_v30b_admission.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    # Compact receipt in log; complete file in artifact.
    print("V30_RECEIPT "+json.dumps({k:v for k,v in out.items() if k not in ("children","birds_fgdc","acoustic_fgdc","parent","requests")},separators=(",",":")),flush=True)
    print("V30_INVENTORY "+json.dumps([{"title":x.get("title"),"id":x.get("id"),"n_files":len(x.get("files",[]))} for x in out["children"]]),flush=True)
    print("V30_REQUESTS "+json.dumps(requests,separators=(",",":")),flush=True)
if __name__=="__main__":main()
