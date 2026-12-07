"""V58 source-only resource competition audit."""
import csv,hashlib,io,json,math,re,urllib.parse,urllib.error,zipfile
from pathlib import Path
from collections import Counter
from independent_v38_source import get
from cattano_v39 import sheets
MB=1024**2
def digest(b):return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def inspect(b,name):
    if name.lower().endswith(".xlsx"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:assert sum(i.file_size for i in z.infolist())<64*MB
        out={}
        for k,(h,r) in sheets(b).items():
            cols=sorted(h,key=lambda c:(len(c),c))
            out[k]=dict(header=h,n_rows=len(r),nonempty={c:sum(c in x for x in r) for c in cols},distinct={c:len({x[c] for x in r if c in x}) for c in cols})
        return dict(sheets=out)
    try:s=b.decode("utf-8-sig")
    except UnicodeDecodeError:s=b.decode("cp1252")
    if name.lower().endswith(".csv"):
        r=list(csv.reader(io.StringIO(s,newline="")));return dict(header=r[0],rows=len(r)-1,widths=dict(Counter(len(x) for x in r)))
    return dict(readme=s[:16000])
def dryad(doi):
    root="https://datadryad.org";d=json.loads(get(root+"/api/v2/datasets/"+urllib.parse.quote("doi:"+doi,safe=""),2*MB))
    vp=d["_links"]["stash:version"]["href"];assert vp.startswith("/api/v2/versions/")
    m=json.loads(get(root+vp+"/files",2*MB));fs=m["_embedded"]["stash:files"]
    o=dict(status="METADATA_VERIFIED",title=d["title"],version=d.get("versionNumber"),files=[dict(name=f["path"],size=f["size"],digest=f.get("digest"),digestType=f.get("digestType"),download=f["_links"]["stash:download"]["href"]) for f in fs],downloads=[])
    for f in sorted(o["files"],key=lambda f:(not "readme" in f["name"].lower(),f["size"])):
        if f["size"]>2*MB or not f["name"].lower().endswith((".csv",".xlsx",".txt",".md")):continue
        try:
            assert f["download"].startswith("/api/v2/files/")
            b=get(root+f["download"],2*MB);assert len(b)==f["size"]
            actual=digest(b);h=f["digest"]
            if len(h)==64:assert actual["sha256"]==h
            elif len(h)==32:assert actual["md5"]==h
            else:raise ValueError("unknown digest")
            q=dict(name=f["name"],status="HASH_VERIFIED",**actual,schema=inspect(b,f["name"]));o["downloads"].append(q)
        except Exception as e:
            o["downloads"].append(dict(name=f["name"],status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    return o
def dog():
    u="https://phaidra.vetmeduni.ac.at/api/object/o%3A3909/download";b=get(u,2*MB)
    return dict(status="REPOSITORY_BYTES_HASHED",url=u,**digest(b),schema=inspect(b,"dogs.xlsx"))
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True)
    for k,fn in (("schons",lambda:dryad("10.5061/dryad.51c59zw93")),("naman",lambda:dryad("10.5061/dryad.17c6c77")),("dogs",dog)):
        try:o[k]=fn()
        except Exception as e:o[k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
    p=Path("predator_v58_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V58_RECEIPT "+json.dumps(o,ensure_ascii=False,separators=(",",":")),flush=True)
if __name__=="__main__":main()
