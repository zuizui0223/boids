"""Public OSF source inventory and data schema; no outcome fitting."""
import csv,hashlib,io,json,re
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from independent_v38_source import get
from cattano_v39 import sheets
M=1024**2
def fetch_json(u):
    assert u.startswith("https://api.osf.io/v2/")
    return json.loads(get(u,2*M))
def inventory(u,depth,out):
    pages=0
    while u and pages<4 and len(out)<40:
        j=fetch_json(u);pages+=1
        for x in j["data"]:
            if len(out)>=40:break
            a=x["attributes"];links=x.get("links",{})
            if a["kind"]=="folder":
                if depth<2:
                    rel=x["relationships"]["files"]["links"]["related"]["href"]
                    inventory(rel,depth+1,out)
                else:out.append(dict(name=a["name"],kind="folder_depth_stop"))
            else:out.append(dict(name=a["name"],path=a.get("materialized_path"),kind=a["kind"],size=a.get("size"),hashes=a.get("extra",{}).get("hashes",{}),download=links.get("download"),id=x["id"]))
        u=j.get("links",{}).get("next")
        if isinstance(u,dict):u=u.get("href")
    return bool(u)
def schema(name,b):
    ext=Path(name).suffix.lower()
    if ext==".xlsx":return {"sheets":{k:dict(header=h,rows=len(r),nonmissing={c:sum(c in x for x in r) for c in h}) for k,(h,r) in sheets(b).items()}}
    s=b.decode("utf-8-sig",errors="strict")
    if ext in (".r",".rmd",".md"):
        return dict(lines=len(s.splitlines()),schema_lines=[x[:300] for x in s.splitlines() if re.search(r"read[._]csv|read[._]table|read_excel|read.delim|read_csv|load\(|filter\(|subset\(|group_by\(|merge\(|join\(|bite|arrival|censor|batch",x,re.I)][:80])
    sample=s[:8192]
    if ext==".csv":
        sep=";" if sample.splitlines()[0].count(";")>sample.splitlines()[0].count(",") else ","
    elif ext in (".tsv",".txt"):sep="\t" if "\t" in sample.splitlines()[0] else ","
    else:return dict(status="UNSUPPORTED_FORMAT")
    rd=csv.reader(io.StringIO(s,newline=""),delimiter=sep);h=next(rd);r=[x for x in rd if any(v.strip() for v in x)]
    cols={}
    for i,k in enumerate(h):
        v=[x[i] for x in r if len(x)>i and x[i].strip().lower() not in ("","na","nan","null")]
        cols[f"{i}:{k}"]=dict(nonmissing=len(v),distinct=len(set(v)))
    return dict(header=h,rows=len(r),widths=dict(Counter(len(x) for x in r)),columns=cols,separator=sep)
def project(node):
    out=dict(status="SOURCE_STOP",node=node)
    try:
        j=fetch_json(f"https://api.osf.io/v2/nodes/{node}/")["data"];out["title"]=j["attributes"]["title"]
        assert j["attributes"]["public"] is True
        a=fetch_json(f"https://api.osf.io/v2/nodes/{node}/files/")["data"]
        root=[v for v in a if v["attributes"]["name"]=="osfstorage"];assert len(root)==1
        u=root[0]["relationships"]["files"]["links"]["related"]["href"]
        f=[];out["paginated_stop"]=inventory(u,0,f);out["inventory"]=f;out["files"]={};total=0
        select=[x for x in f if x.get("kind")=="file" and isinstance(x.get("size"),int) and 0<x["size"]<=5*M and Path(x["name"]).suffix.lower() in (".csv",".tsv",".txt",".xlsx",".r",".rmd",".md")]
        for x in select[:8]:
            if total+x["size"]>20*M:break
            total+=x["size"];v=dict(status="SOURCE_STOP",id=x["id"])
            try:
                url=x["download"];assert url.startswith(("https://files.osf.io/","https://api.osf.io/","https://osf.io/"))
                b=get(url,5*M);assert len(b)==x["size"]
                v.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),md5=hashlib.md5(b).hexdigest())
                for k in ("sha256","md5"):
                    if x["hashes"].get(k):assert v[k]==x["hashes"][k]
                v["provider_hash_verified"]=any(x["hashes"].get(k) for k in ("sha256","md5"))
                v.update(status="BYTES_VERIFIED",schema=schema(x["name"],b))
            except Exception as e:v.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
            out["files"][x["path"] or x["name"]]=v
        out["status"]="METADATA_VERIFIED"
    except Exception as e:out["error"]=type(e).__name__+": "+str(e)[:250]
    return out
def main():
    with ThreadPoolExecutor(max_workers=2) as e:
        a=e.submit(project,"csajg");b=e.submit(project,"75vtn")
        o=dict(status="SOURCE_ONLY",no_fit=True,projects={"csajg":a.result(),"75vtn":b.result()})
    p=Path("predator_guppy_social_return_source_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("GUPPY_SOURCE "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
