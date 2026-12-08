"""New independent joint-hunting source inventory; no outcome scoring."""
import csv,hashlib,io,json,re,urllib.parse,zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from independent_v38_source import get
from cattano_v39 import sheets
MIB=1024**2
def digest(b):
    return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def decode(b):
    try:return b.decode("utf-8-sig")
    except UnicodeDecodeError:return b.decode("cp1252")
def inspect(name,b):
    ext=Path(name).suffix.lower()
    if ext==".xlsx":
        sh=sheets(b)
        return dict(sheets={k:dict(header=h,rows=len(r),nonmissing={i:sum(i in v for v in r) for i in h}) for k,(h,r) in sh.items()})
    if ext in (".csv",".tsv"):
        text=decode(b);assert not text.lstrip().startswith("<")
        rd=csv.reader(io.StringIO(text,newline=""),delimiter="\t" if ext==".tsv" else ",")
        h=next(rd);r=[v for v in rd if any(x.strip() for x in v)]
        return dict(header=h,rows=len(r),widths=dict(Counter(len(v) for v in r)),nonmissing=[sum(i<len(v) and v[i].strip().lower() not in ("","na","nan","null") for v in r) for i in range(len(h))])
    if ext in (".r",".py",".md",".txt"):
        t=decode(b)
        return dict(lines=len(t.splitlines()),schema_lines=[v[:300] for v in t.splitlines() if re.search(r"read.csv|read_excel|read.table|read_csv|read.delim|readRDS|load\(|group_by|left_join|merge\(|subset\(|filter\(|readme|column|web.over|consum|captur|experiment|individual|trial",v,re.I)][:60] if ext in (".r",".py",".md") else [])
    if ext==".zip":
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            m=[v for v in z.infolist() if not v.is_dir()]
            out=dict(members=len(m),uncompressed=sum(v.file_size for v in m),inventory=[dict(name=v.filename,bytes=v.file_size) for v in m[:300]])
            if len(m)>300 or out["uncompressed"]>50*MIB:return dict(out,inspection="INVENTORY_ONLY_LIMIT")
            out["schemas"]={}
            for v in m:
                if v.file_size>5*MIB or Path(v.filename).suffix.lower() not in (".csv",".tsv",".xlsx",".r",".py",".md"):continue
                try:out["schemas"][v.filename]=inspect(v.filename,z.read(v))
                except Exception as e:out["schemas"][v.filename]=dict(error=type(e).__name__+": "+str(e)[:150])
            return out
    return dict(inspection="UNSUPPORTED_FORMAT")
def fetch_figshare():
    out=dict(status="SOURCE_STOP",article=26214830)
    try:
        b=get("https://api.figshare.com/v2/articles/26214830",MIB);j=json.loads(b)
        out.update(title=j["title"],doi=j.get("doi"),version=j.get("version"),metadata_sha256=hashlib.sha256(b).hexdigest(),inventory=[])
        assert j.get("doi","").lower().startswith("10.6084/m9.figshare.26214830")
        for v in j["files"]:
            out["inventory"].append({k:v.get(k) for k in ("id","name","size","computed_md5","supplied_md5","downloadUrl")})
        ext=(".csv",".tsv",".xlsx",".r",".py",".md",".txt")
        selected=[v for v in j["files"] if Path(v["name"]).suffix.lower() in ext and v["size"]<=5*MIB]
        if not selected:
            selected=[v for v in j["files"] if v["name"].lower().endswith(".zip") and v["size"]<=10*MIB][:1]
        out["files"]={};total=0
        for v in selected[:12]:
            if total+v["size"]>20*MIB:break
            total+=v["size"];q=dict(status="SOURCE_STOP",id=v["id"])
            try:
                url="https://ndownloader.figshare.com/files/"+str(v["id"]);assert isinstance(v["id"],int)
                b=get(url,min(10*MIB,v["size"]+1));q.update(digest(b));assert len(b)==v["size"]
                md=v.get("computed_md5") or v.get("supplied_md5");assert md and q["md5"]==md
                q.update(status="HASH_VERIFIED",schema=inspect(v["name"],b))
            except Exception as e:q.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:200])
            out["files"][v["name"]]=q
        out["status"]="METADATA_VERIFIED"
    except Exception as e:out["error"]=type(e).__name__+": "+str(e)[:200]
    return out
def dryad(doi,exact=None):
    out=dict(doi=doi,status="SOURCE_STOP")
    try:
        d=json.loads(get("https://datadryad.org/api/v2/datasets/"+urllib.parse.quote("doi:"+doi,safe=""),MIB))
        assert d.get("identifier")=="doi:"+doi
        v=d["_links"]["stash:version"]["href"];assert v.startswith("/api/v2/versions/")
        out.update(title=d.get("title"),version=v)
        a=json.loads(get("https://datadryad.org"+v+"/files",2*MIB))["_embedded"]["stash:files"]
        files=[dict(path=f["path"],size=f["size"],digest=f.get("digest"),download=f.get("_links",{}).get("stash:download",{}).get("href")) for f in a]
        out["inventory"]=files
        select=[f for f in files if f["size"]<=2*MIB and (f["path"]==exact if exact else Path(f["path"]).suffix.lower() in (".csv",".xlsx",".tsv",".txt"))]
        out["status"]="METADATA_VERIFIED"
        if not select:return out
        f=select[0];out["attempted"]=f["path"]
        assert f["download"].startswith("/api/v2/files/")
        b=get("https://datadryad.org"+f["download"],2*MIB)
        q=digest(b);assert len(b)==f["size"]
        expected=f["digest"]
        assert expected and expected in (q["md5"],q["sha256"]),"provider digest mismatch"
        out.update(status="HASH_VERIFIED",file=q,schema=inspect(f["path"],b))
    except Exception as e:out.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:200])
    return out
def main():
    prior=json.loads(Path(__file__).with_name("joint_hunt_source_20261208_initial.json").read_text())
    assert "401" in prior["herbert_read"]["error"]
    o=dict(status="SOURCE_ONLY",no_fit=True,sampaio=fetch_figshare(),hansen2022=prior["hansen2022"],herbert_read=prior["herbert_read"],preserved_dryad_without_retry=True)
    p=Path("predator_joint_hunt_source_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False))
    print("JOINT_HUNT_SOURCE "+json.dumps(o,separators=(",",":"),ensure_ascii=False,allow_nan=False),flush=True)
if __name__=="__main__":main()
