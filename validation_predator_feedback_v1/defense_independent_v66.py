"""V66 source admission for new independent food allocation studies."""
import csv,hashlib,io,json,re,urllib.parse,urllib.error,zipfile
from collections import Counter
from pathlib import Path,PurePosixPath
from independent_v38_source import get
from cattano_v39 import sheets
MB=1024**2
def digest(b):return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def inspect(b,n):
    s=n.lower()
    if s.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            ii=[i for i in z.infolist() if not i.is_dir()];assert sum(i.file_size for i in ii)<=64*MB and len(ii)<=500
            return dict(members=[dict(name=i.filename,size=i.file_size) for i in ii],tables={i.filename:inspect(z.read(i),i.filename) for i in ii if i.file_size<=4*MB and i.filename.lower().endswith((".csv",".tsv",".xlsx")) and "__MACOSX" not in i.filename},readmes={i.filename:z.read(i).decode("utf-8-sig",errors="replace")[:9000] for i in ii if "readme" in i.filename.lower() and i.file_size<=100000 and i.filename.lower().endswith((".md",".txt"))})
    if s.endswith(".xlsx"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:assert sum(i.file_size for i in z.infolist())<=64*MB
        return dict(sheets={k:dict(header=h,rows=len(r),nonempty={c:sum(c in a for a in r) for c in h}) for k,(h,r) in sheets(b).items()})
    if s.endswith((".csv",".tsv")):
        try:t=b.decode("utf-8-sig")
        except UnicodeDecodeError:t=b.decode("cp1252")
        r=list(csv.reader(io.StringIO(t,newline=""),delimiter="\t" if s.endswith(".tsv") else ","))
        return dict(header=r[0],rows=len(r)-1,widths=dict(Counter(len(x) for x in r)),nonempty=[sum(len(x)>i and x[i].strip() not in ("","NA","NaN") for x in r[1:]) for i in range(len(r[0]))])
    if "readme" in s or s.endswith(".md"):return dict(documentation=b.decode("utf-8-sig",errors="replace")[:10000])
    return dict(status="NOT_PARSED")
def zen():
    d=json.loads(get("https://zenodo.org/api/records/14291382",2*MB))
    fs=[dict(name=f["key"],size=f["size"],md5=f["checksum"].removeprefix("md5:"),url="https://zenodo.org/records/14291382/files/"+urllib.parse.quote(f["key"])+"?download=1") for f in d["files"]]
    return files(d["metadata"]["title"],d["metadata"].get("doi"),fs)
def fig():
    d=json.loads(get("https://api.figshare.com/v2/articles/27124326/versions/4",2*MB))
    fs=[dict(name=f["name"],size=f["size"],md5=f.get("computed_md5") or f.get("supplied_md5"),url=f.get("download_url") or f.get("downloadUrl")) for f in d["files"]]
    return files(d["title"],d.get("doi"),fs)
def files(title,doi,fs):
    o=dict(status="METADATA_VERIFIED",title=title,doi=doi,files=fs,downloads=[]);total=0
    for f in fs:
        n=f["name"];s=f["size"]
        if s>8*MB or total+s>24*MB or not n.lower().endswith((".csv",".tsv",".xlsx",".zip",".txt",".md")):continue
        try:
            assert f["url"].startswith("https://") and f["md5"]
            b=get(f["url"],8*MB);h=digest(b);assert h["bytes"]==s and h["md5"]==f["md5"];total+=s
            o["downloads"].append(dict(name=n,status="HASH_VERIFIED",**h,schema=inspect(b,n)))
        except Exception as e:
            o["downloads"].append(dict(name=n,status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    return o
def main():
    out=dict(status="SOURCE_ONLY",no_fit=True)
    for k,fn in (("pollack",zen),("niki",fig)):
        try:out[k]=fn()
        except Exception as e:out[k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v66_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("V66_RECEIPT "+json.dumps(out,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
