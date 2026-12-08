"""Targeted 2021 OSF folder extension, source only."""
import re,json,hashlib
from pathlib import Path
from guppy_social_return_source_20261208 import fetch_json,schema,get,M
def main():
    out=dict(status="SOURCE_STOP",no_fit=True,inventory=[],files={})
    try:
        a=fetch_json("https://api.osf.io/v2/nodes/csajg/files/")["data"]
        root=[v for v in a if v["attributes"]["name"]=="osfstorage"];assert len(root)==1
        def href(v):return v["relationships"]["files"]["links"]["related"]["href"]
        def ls(u):
            z=[]
            for _ in range(4):
                if not u:break
                j=fetch_json(u);z.extend(j["data"])
                u=j.get("links",{}).get("next")
                if isinstance(u,dict):u=u.get("href")
            assert not u,"pagination limit";return z
        data=[x for x in ls(href(root[0])) if x["attributes"]["name"]=="Data & Code"];assert len(data)==1
        def walk(u,depth):
            for x in ls(u):
                a=x["attributes"];n=a["name"]
                if a["kind"]=="folder":
                    if n in ("New Data","Source Data","Data") and depth<4:walk(href(x),depth+1)
                    else:out["inventory"].append(dict(name=n,kind="folder_stop"))
                else:out["inventory"].append(dict(name=n,path=a.get("materialized_path"),kind="file",size=a.get("size"),hashes=a.get("extra",{}).get("hashes",{}),download=x.get("links",{}).get("download"),id=x["id"]))
                assert len(out["inventory"])<=60
        walk(href(data[0]),1)
        # Source filenames specified in author code, no outcomes inspected.
        code=get("https://osf.io/download/3vknx/",M);assert hashlib.sha256(code).hexdigest()=="d0474da537e95fe89aab0e3b00bddfee3e54323bbc2d5c6342b2dc30bf87c544"
        txt=code.decode("utf-8-sig")
        names=set(re.findall(r'read\.(?:csv|table)\(\s*["\']([^"\']+)["\']',txt))
        out["author_read_names"]=sorted(names)
        out["code_semantics"]=[v[:350] for v in txt.splitlines() if re.search(r"read\.csv\(|Nr.Present =|Presence =|Bite =|PROBLEMCODE =|BatchID =|Observation.id =|Subject =|Individual.ID =|RESPONSE =|Treatment.batch =|^\s*- .*bite|^\s*- .*arriv|^\s*- .*fish|^\s*- .*problem",v,re.I)][:120]
        order=["TRIALS2018.csv","EVENTS2018.csv","TRIALS1.csv","TrialEvents_R1P234.csv"]
        selected=[x for x in out["inventory"] if x.get("kind")=="file" and x["name"] in names and x["size"]<=5*M and x["size"]>0]
        selected.sort(key=lambda x:(order.index(x["name"]) if x["name"] in order else 4,x["name"]))
        total=0
        for x in selected[:8]:
            if total+x["size"]>20*M:break
            total+=x["size"];v=dict(status="SOURCE_STOP",id=x["id"])
            try:
                u=x["download"];assert u.startswith(("https://osf.io/","https://files.osf.io/","https://api.osf.io/"))
                b=get(u,5*M);assert len(b)==x["size"]
                v.update(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
                assert any(x["hashes"].get(k) for k in ("md5","sha256"))
                for k in ("md5","sha256"):
                    if x["hashes"].get(k):assert v[k]==x["hashes"][k]
                v.update(status="HASH_VERIFIED",schema=schema(x["name"],b))
            except Exception as e:v.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
            out["files"][x["path"]]=v
        out["status"]="METADATA_VERIFIED"
    except Exception as e:out["error"]=type(e).__name__+": "+str(e)[:250]
    p=Path("predator_guppy_depth_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("GUPPY_DEPTH "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
