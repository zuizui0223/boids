"""V44 source-only admission of meta-analysis and independent collective-motion data."""
import csv,hashlib,io,json,urllib.parse,urllib.error,zipfile,xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from independent_v38_source import get,NS
from cattano_v39 import sheets
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),md5=hashlib.md5(b).hexdigest())
def xlsx(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert sum(i.file_size for i in z.infolist())<40*1024**2
    sh=sheets(b)
    return {k:dict(header=h,n_rows=len(r),nonempty={c:sum(c in row for row in r) for c in sorted(h)}) for k,(h,r) in sh.items()}
def csvschema(b):
    s=b.decode("utf-8-sig")
    rows=list(csv.reader(io.StringIO(s,newline="")))
    return dict(header=rows[0],rows=len(rows),widths=dict(Counter(len(r) for r in rows)))
def trycall(fn):
    try:return fn()
    except Exception as e:return dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:400])
def wiley():
    u="https://onlinelibrary.wiley.com/doi/suppl/10.1111/brv.13111/supinfo/brv13111-sup-0001-TableS1.xlsx"
    b=get(u,2*1024**2)
    return dict(status="WORKBOOK_VERIFIED",url=u,**digest(b),sheets=xlsx(b))
def zenfile(record,name,md5,readme=False):
    u=f"https://zenodo.org/records/{record}/files/"+urllib.parse.quote(name)+"?download=1"
    b=get(u,2*1024**2);assert hashlib.md5(b).hexdigest()==md5
    q=dict(status="HASH_VERIFIED",name=name,url=u,**digest(b))
    if readme:q["readme"]=b.decode("utf-8-sig")
    elif name.endswith(".xlsx"):q["sheets"]=xlsx(b)
    elif name.endswith(".csv"):q["schema"]=csvschema(b)
    return q
def ward():
    spec={"README_for_Groupdata.csv":"3b1e5bc4ba3e26cf2328d597f6788cf7","Groupdata.xlsx":"a18fa8d909e21019cf517190a07f6620","Position and distance to centroid.xlsx":"ed1a5cb1ddd0c56645a4ba34480b0c3b","FocaltoNearNeighbourDifferences.xlsx":"7e4e8dee0dafd7824ffc435bfe0f8ece"}
    return {n:trycall(lambda:zenfile(4965332,n,h,"README" in n)) for n,h in spec.items()}
def macgregor():
    u="https://zenodo.org/api/records/5490572";raw=get(u,2*1024**2);d=json.loads(raw)
    files=[dict(name=f["key"],size=f["size"],checksum=f["checksum"]) for f in d["files"]]
    out=dict(status="METADATA_VERIFIED",title=d["metadata"]["title"],doi=d["metadata"].get("doi"),files=files,downloads={})
    for f in files:
        n=f["name"]
        if n.lower().endswith(".csv") and f["size"]<=2*1024**2 and f["checksum"].startswith("md5:"):
            out["downloads"][n]=trycall(lambda:zenfile(5490572,n,f["checksum"][4:],"readme" in n.lower()))
    return out
def swanson():
    root="https://datadryad.org"
    u=root+"/api/v2/datasets/"+urllib.parse.quote("doi:10.5061/dryad.x0k6djj0f",safe="")
    d=json.loads(get(u,2*1024**2));vp=d["_links"]["stash:version"]["href"];assert vp.startswith("/api/v2/versions/")
    m=json.loads(get(root+vp+"/files",2*1024**2));files=m["_embedded"]["stash:files"]
    out=dict(status="METADATA_VERIFIED",title=d["title"],version=d.get("versionNumber"),files=[dict(name=f["path"],size=f["size"],digest=f["digest"],digestType=f["digestType"],download=f["_links"]["stash:download"]["href"]) for f in files],downloads=[])
    for name in ("README_compiled_data.md","README_experiment_log.md","experiment_log.csv","compiled_data.csv"):
        f=next((x for x in files if x["path"]==name),None)
        if not f:continue
        try:
            path=f["_links"]["stash:download"]["href"];assert path.startswith("/api/v2/files/")
            b=get(root+path,2*1024**2);assert len(b)==f["size"] and f["digestType"]=="sha-256" and hashlib.sha256(b).hexdigest()==f["digest"]
            q=dict(status="HASH_VERIFIED",name=name,**digest(b))
            if name.endswith(".md"):q["readme"]=b.decode("utf-8-sig")
            else:q["schema"]=csvschema(b)
            out["downloads"].append(q)
        except Exception as e:
            out["downloads"].append(dict(name=name,status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    return out
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True)
    for k,fn in (("tiddy",wiley),("ward",ward),("macgregor",macgregor),("swanson",swanson)):o[k]=trycall(fn)
    p=Path("predator_v44_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V44_RECEIPT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
