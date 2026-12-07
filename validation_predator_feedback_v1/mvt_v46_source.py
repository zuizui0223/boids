"""V46 official source admission; no fitted ecological effects."""
import csv,hashlib,io,json,urllib.parse,urllib.error,zipfile,xml.etree.ElementTree as ET
from pathlib import Path,PurePosixPath
from collections import Counter
from independent_v38_source import get
from cattano_v39 import sheets
def dig(b):return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def safezip(b,cap):
    z=zipfile.ZipFile(io.BytesIO(b));info=z.infolist()
    assert len(info)<=20000 and sum(i.file_size for i in info)<=cap
    assert all(not PurePosixPath(i.filename).is_absolute() and ".." not in PurePosixPath(i.filename).parts for i in info)
    return z,info
def schema(b):
    try:t=b.decode("utf-8-sig")
    except UnicodeDecodeError:t=b.decode("cp1252")
    lines=t.splitlines()
    if not lines:return dict(lines=0)
    sample=lines[:20];sep=max(("\t",",",";"),key=lambda x:sample[0].count(x))
    return dict(lines=len(lines),header=sample[0] if any(c.isalpha() for c in sample[0]) else None,first_row_width=len(sample[0].split(sep)),sample_widths=dict(Counter(len(l.split(sep)) for l in sample)),delimiter=repr(sep))
def wat():
    url="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3924065/supplementaryFiles"
    b=get(url,8*1024**2);z,ii=safezip(b,32*1024**2)
    o=dict(status="ARCHIVE_VERIFIED",url=url,**dig(b),members=[dict(name=i.filename,bytes=i.file_size) for i in ii if not i.is_dir()],tables={})
    for i in ii:
        n=i.filename.lower()
        if i.is_dir() or not n.endswith((".csv",".txt",".tsv",".xlsx",".xls")):continue
        a=z.read(i);q=dig(a)
        if n.endswith(".xlsx"):
            sh=sheets(a);q["sheets"]={k:dict(header=h,n_rows=len(r),nonempty={c:sum(c in x for x in r) for c in h}) for k,(h,r) in sh.items()}
        elif n.endswith(".xls"):q["schema"]="BIFF binary; future parsing required"
        else:q["schema"]=schema(a)
        o["tables"][i.filename]=q
    return o
def chim():
    root="https://datadryad.org";d=json.loads(get(root+"/api/v2/datasets/"+urllib.parse.quote("doi:10.5061/dryad.f0780",safe=""),2*1024**2));vp=d["_links"]["stash:version"]["href"];assert vp.startswith("/api/v2/versions/")
    m=json.loads(get(root+vp+"/files",2*1024**2));files=m["_embedded"]["stash:files"]
    o=dict(status="METADATA_VERIFIED",title=d["title"],version=d.get("versionNumber"),files=[dict(name=f["path"],size=f["size"],digest=f["digest"],download=f["_links"]["stash:download"]["href"]) for f in files],downloads=[])
    for f in sorted(files,key=lambda f:f["size"]):
        if not f["path"].endswith(".txt") or f["size"]>1024**2:continue
        try:
            b=get(root+f["_links"]["stash:download"]["href"],1024**2);assert len(b)==f["size"] and f["digestType"]=="sha-256" and hashlib.sha256(b).hexdigest()==f["digest"]
            o["downloads"].append(dict(name=f["path"],status="HASH_VERIFIED",**dig(b),schema=schema(b)))
        except Exception as e:
            o["downloads"].append(dict(name=f["path"],status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:200]))
        break
    return o
def zeb():
    u="https://zenodo.org/records/1470446/files/data.zip?download=1";b=get(u,75*1024**2);assert hashlib.md5(b).hexdigest()=="542382a5d3a9043734a3c9d617eacba5"
    z,ii=safezip(b,1024**3);members=[i for i in ii if not i.is_dir() and "__MACOSX" not in PurePosixPath(i.filename).parts and not PurePosixPath(i.filename).name.startswith("._")]
    o=dict(status="HASH_VERIFIED",url=u,**dig(b),members=len(members),uncompressed_bytes=sum(i.file_size for i in ii),extensions=dict(Counter(PurePosixPath(i.filename).suffix for i in members)),directories=dict(Counter(str(PurePosixPath(i.filename).parent) for i in members)),examples=[])
    dirs=set()
    for i in members:
        p=PurePosixPath(i.filename);k=str(p.parent)
        if p.suffix.lower() not in (".txt",".csv",".dat") or k in dirs or len(o["examples"])>=20:continue
        dirs.add(k)
        with z.open(i) as r:sample=r.read(8192)
        # Only dimensions/type hints; avoid emitting outcome positions.
        q=schema(sample);q.pop("header",None);q.pop("lines",None)
        o["examples"].append(dict(name=i.filename,bytes=i.file_size,sample_schema=q))
    return o
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True)
    for k,fn in (("watanabe2014",wat),("chimienti2017",chim),("zebrafish",zeb)):
        try:o[k]=fn()
        except Exception as e:o[k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:400])
    p=Path("predator_v46_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V46_RECEIPT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
