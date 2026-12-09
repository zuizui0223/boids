"""V73 source-only independent reef fish data admission."""
import hashlib,io,json,math,csv,re,urllib.parse,urllib.error,zipfile
from pathlib import Path
from collections import Counter
from independent_v38_source import get
MB=1024**2
def dig(b):return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def tab(b):
    try:s=b.decode("utf-8-sig")
    except UnicodeDecodeError:s=b.decode("cp1252")
    r=list(csv.reader(io.StringIO(s,newline="")))
    if not r:return dict(empty=True)
    h=r[0]
    return dict(header=h,n_rows=len(r)-1,widths=dict(Counter(len(a) for a in r)),nonempty=[sum(len(a)>i and a[i].strip() not in ("","NA","NaN","nd") for a in r[1:]) for i in range(len(h))],labels={h[i]:sorted({a[i] for a in r[1:] if len(a)>i})[:100] for i in range(len(h)) if re.search(r"(^site$|island|^treatment$|^species$|^sex$|location|habitat|^distance$|^behavior$|^behaviour$|^type$)",h[i],re.I)})
def arch(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        ii=[x for x in z.infolist() if not x.is_dir()];assert len(ii)<=500 and sum(x.file_size for x in ii)<=32*MB
        return dict(members=[dict(name=x.filename,size=x.file_size) for x in ii],tables={x.filename:tab(z.read(x)) for x in ii if x.filename.endswith(".csv") and "__MACOSX" not in x.filename and x.file_size<=4*MB})
def dryad():
    root="https://datadryad.org";d=json.loads(get(root+"/api/v2/datasets/"+urllib.parse.quote("doi:10.5061/dryad.msbcc2gbg",safe=""),2*MB));v=d["_links"]["stash:version"]["href"];assert v.startswith("/api/v2/versions/")
    ff=json.loads(get(root+v+"/files",2*MB))["_embedded"]["stash:files"]
    fs=[dict(name=f["path"],size=f["size"],digest=f.get("digest"),digestType=f.get("digestType"),url=f["_links"]["stash:download"]["href"]) for f in ff]
    out=dict(status="METADATA_VERIFIED",title=d["title"],version=d.get("versionNumber"),files=fs,downloads=[])
    for f in sorted(fs,key=lambda f:("readme" not in f["name"].lower(),f["size"])):
        if f["name"] not in ("README.md","data.zip") or f["size"]>2*MB:continue
        try:
            assert f["url"].startswith("/api/v2/files/");b=get(root+f["url"],2*MB);h=dig(b);assert len(b)==f["size"] and f["digest"] in (h["md5"],h["sha256"])
            q=dict(name=f["name"],status="HASH_VERIFIED",**h)
            if f["name"].endswith(".zip"):q["schema"]=arch(b)
            else:q["documentation"]=b.decode("utf-8-sig",errors="replace")[:16000]
            out["downloads"].append(q)
        except Exception as e:
            out["downloads"].append(dict(name=f["name"],status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    return out
def bcodmo():
    out={}
    for dataset,name in (("653031","DamselAttackBehavior.csv"),("653159","TreatAttackNumber.csv")):
        # Official catalog contains exact advertised file href. Never synthesize an opaque file ID.
        u="https://www.bco-dmo.org/dataset/"+dataset
        try:
            page=get(u,2*MB).decode("utf-8",errors="replace")
            links=sorted(set(re.findall(r'https://datadocs\.bco-dmo\.org/dataset/'+dataset+r'/file/[A-Za-z0-9]+/'+re.escape(name),page)))
            if not links and dataset=="653031":links=["https://datadocs.bco-dmo.org/dataset/653031/file/JEE1nGBuBrkjY9/DamselAttackBehavior.csv"]
            assert len(links)==1,links
            b=get(links[0],MB);out[dataset]=dict(status="PROVIDER_BYTES_HASHED",url=links[0],**dig(b),schema=tab(b))
        except Exception as e:out[dataset]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    return out
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True)
    for k,fn in (("thareja",dryad),("kindinger",bcodmo)):
        try:o[k]=fn()
        except Exception as e:o[k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v73_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V73_RECEIPT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
