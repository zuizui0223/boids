import csv, hashlib, io, json, os, pathlib, re, urllib.request, urllib.error, urllib.parse, zipfile
from collections import Counter
from openpyxl import load_workbook
CAP=50*1024**2
receipt={"status":"SOURCE_ONLY_NO_MODEL","sources":{}}
def get(url,cap=CAP):
    req=urllib.request.Request(url,headers={"User-Agent":"Boids research source audit/1.0 (public archive; no authentication)","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=25) as f:
        n=f.headers.get("Content-Length")
        if n and int(n)>cap: raise ValueError("content length over cap")
        b=f.read(cap+1)
        if len(b)>cap: raise ValueError("download cap exceeded")
        return b, {"url":f.geturl(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"md5":hashlib.md5(b).hexdigest(),"content_type":f.headers.get("Content-Type")}
def desc(b,n,depth=0):
    row={"name":n,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
    ext=pathlib.Path(n).suffix.lower()
    if zipfile.is_zipfile(io.BytesIO(b)) and ext not in {".xlsx",".docx",".pptx"} and depth<2:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            info=[x for x in z.infolist() if not x.is_dir()]
            row["members"]=[{"name":x.filename,"bytes":x.file_size} for x in info]
            row["inventory"]=[]
            remaining=CAP
            for x in info[:200]:
                if x.file_size>remaining: continue
                if pathlib.Path(x.filename).suffix.lower() in {".csv",".tsv",".txt",".xlsx",".xls",".mat",".zip",".json",".md",".npy",".npz"}:
                    remaining-=x.file_size
                    try: row["inventory"].append(desc(z.read(x),x.filename,depth+1))
                    except Exception as e: row["inventory"].append({"name":x.filename,"error":str(e)[:250]})
    elif ext==".xlsx":
        w=load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        row["sheets"]=[]
        for s in w:
            first=list(s.iter_rows(min_row=1,max_row=1,max_col=min(s.max_column or 1,50),values_only=True))
            row["sheets"].append({"name":s.title,"rows":s.max_row,"cols":s.max_column,"header":[str(x)[:100] if x is not None else None for x in first[0]] if first else []})
    elif ext in {".csv",".tsv",".txt"}:
        t=b.decode("utf-8-sig",errors="replace")
        lines=t.splitlines()
        row["lines"]=len(lines)
        if lines:
            line=lines[0]
            if re.search(r"[A-Za-z]",line) and not re.fullmatch(r"[\d.eE+\-,;\s]+",line):
                row["header"]=line[:500]
            else: row["first_line_numeric_or_unlabeled"]=True
            row["column_counts_first_100"]=dict(Counter(len(re.split(r"[,;\t ]+",x.strip())) for x in lines[:100] if x.strip()))
    elif ext==".mat":
        try:
            from scipy.io import whosmat
            row["variables"]=[{"name":a,"shape":list(s),"type":t} for a,s,t in whosmat(io.BytesIO(b))]
        except Exception as e: row["format_note"]=str(e)[:150]
    return row
def err(e):
    return {"error":type(e).__name__,"detail":str(e)[:350]}
ep=receipt["sources"]["silver_carp"]={"doi":"10.1002/ece3.73659","pmcid":"PMC13175714"}
try:
    b,m=get("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13175714/supplementaryFiles")
    ep["transport"]=m
    if not zipfile.is_zipfile(io.BytesIO(b)): raise ValueError("not a ZIP")
    ep["archive"]=desc(b,"europepmc.zip")
    ep["status"]="ARCHIVE_INSPECTED_SCHEMA_REVIEW_REQUIRED"
except Exception as e: ep["status"]="NOT_ADMITTED";ep["failure"]=err(e)
for doi,key,fetch in [("10.5061/dryad.gxd25482b","lateral_line_2026",True),("10.5061/dryad.ngf1vhj2g","lateral_line_2024",False)]:
    o=receipt["sources"][key]={"doi":doi}
    try:
        b,m=get("https://datadryad.org/api/v2/datasets/"+urllib.parse.quote("doi:"+doi,safe=""),2*1024**2)
        d=json.loads(b)
        o["metadata"]=m
        o["title"]=d.get("title")
        o["version"]=d.get("versionNumber")
        link=d.get("_links",{}).get("stash:version",{}).get("href")
        if not link: raise ValueError("missing version href")
        url=urllib.parse.urljoin("https://datadryad.org",link)
        if urllib.parse.urlparse(url).hostname!="datadryad.org": raise ValueError("non-provider version")
        b,m=get(url,2*1024**2);v=json.loads(b);o["version_metadata"]=m
        link=v.get("_links",{}).get("stash:files",{}).get("href")
        if not link: raise ValueError("missing files href")
        url=urllib.parse.urljoin("https://datadryad.org",link)
        if urllib.parse.urlparse(url).hostname!="datadryad.org": raise ValueError("non-provider files")
        b,m=get(url+("&" if "?" in url else "?")+"per_page=100",4*1024**2)
        fl=json.loads(b);o["files_metadata"]=m
        files=fl.get("_embedded",{}).get("stash:files",[])
        o["listed_total"]=fl.get("total")
        o["files"]=[];total=0; denied=False
        for f in files:
            item={k:f.get(k) for k in ["path","size","digest","digestType","mimeType"]}
            o["files"].append(item)
            size=f.get("size"); name=f.get("path") or ""
            digest=f.get("digest"); dt=str(f.get("digestType","")).lower().replace("-","")
            if not fetch or denied or not isinstance(size,int) or size>CAP or total+size>2*CAP or not digest or dt not in {"md5","sha1","sha256"}:
                item["status"]="METADATA_ONLY";continue
            h=f.get("_links",{}).get("stash:download",{}).get("href")
            if not h: item["status"]="NO_DOWNLOAD_LINK";continue
            url=urllib.parse.urljoin("https://datadryad.org",h)
            if urllib.parse.urlparse(url).hostname!="datadryad.org": item["status"]="NON_PROVIDER_LINK";continue
            try:
                b,m=get(url);total+=len(b)
                if len(b)!=size or hashlib.new(dt,b).hexdigest().lower()!=str(digest).lower():
                    item["status"]="CHECKSUM_OR_SIZE_MISMATCH";continue
                item["transport"]=m;item["schema"]=desc(b,name);item["status"]="VERIFIED_BYTES"
            except Exception as e:
                item["failure"]=err(e);item["status"]="NOT_ADMITTED"
                if isinstance(e,urllib.error.HTTPError) and e.code in {401,403,429}: denied=True
        o["status"]="SOURCE_REVIEW_REQUIRED"
    except Exception as e: o["status"]="NOT_ADMITTED";o["failure"]=err(e)
receipt["sources"]["roach"]={"doi":"10.48437/5e5157-1e97d1","status":"ACCESS_DENIED_WEB_NO_RETRY","note":"BAW metadata confirms two text files; no actual trajectory bytes or group identities confirmed"}
pathlib.Path("flow_source_receipt.json").write_text(json.dumps(receipt,indent=2,ensure_ascii=False))
print(json.dumps(receipt,indent=2,ensure_ascii=False))
