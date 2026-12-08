"""Source-only 2021 BORIS aggregated event file inventory."""
import json,hashlib,re
from pathlib import Path
from guppy_social_return_source_20261208 import fetch_json,schema,get,M
def href(v):return v["relationships"]["files"]["links"]["related"]["href"]
def ls(u):
    z=[]
    for _ in range(4):
        if not u:break
        j=fetch_json(u);z.extend(j["data"])
        u=j.get("links",{}).get("next")
        if isinstance(u,dict):u=u.get("href")
    assert not u and len(z)<=100,"inventory limit";return z
def pick(rows,name):
    x=[v for v in rows if v["attributes"]["name"]==name];assert len(x)==1,name;return x[0]
def main():
    out=dict(status="SOURCE_STOP",no_fit=True,inventory=[],files={})
    try:
        root=pick(fetch_json("https://api.osf.io/v2/nodes/csajg/files/")["data"],"osfstorage")
        node=root
        for n in ("Data & Code","Data","Source Data","BORIS aggregated events"):
            node=pick(ls(href(node)),n)
        for x in ls(href(node)):
            a=x["attributes"];out["inventory"].append(dict(name=a["name"],kind=a["kind"],size=a.get("size"),path=a.get("materialized_path"),hashes=a.get("extra",{}).get("hashes",{}),download=x.get("links",{}).get("download"),id=x["id"]))
        code=get("https://osf.io/download/3vknx/",M);assert hashlib.sha256(code).hexdigest()=="d0474da537e95fe89aab0e3b00bddfee3e54323bbc2d5c6342b2dc30bf87c544"
        txt=code.decode("utf-8-sig")
        lines=txt.splitlines()
        out["code_semantics"]=[v[:400] for v in lines if re.search(r"files.to.read|read_excel|^\s*- .*Observation.id|^\s*- .*Start|^\s*- .*Stop|^\s*- .*Subject|^\s*- .*Behavior|^\s*- .*Duration|^\s*- .*120|filter\(.*120|Start.trial.sec|first.fish.rel|Start\.\.s\.|Stop\.\.s\.",v,re.I)][:150]
        chosen=[x for x in out["inventory"] if x["kind"]=="file" and isinstance(x["size"],int) and 0<x["size"]<=5*M and Path(x["name"]).suffix.lower() in (".xlsx",".csv",".tsv")]
        total=0
        for x in chosen[:8]:
            if total+x["size"]>20*M:break
            total+=x["size"];v=dict(status="SOURCE_STOP")
            try:
                u=x["download"];assert u.startswith(("https://osf.io/","https://files.osf.io/","https://api.osf.io/"))
                b=get(u,5*M);assert len(b)==x["size"]
                v.update(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
                assert any(x["hashes"].get(k) for k in ("md5","sha256"))
                for k in ("md5","sha256"):
                    if x["hashes"].get(k):assert v[k]==x["hashes"][k]
                v.update(status="HASH_VERIFIED",schema=schema(x["name"],b))
            except Exception as e:v.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
            out["files"][x["name"]]=v
        out["status"]="METADATA_VERIFIED"
    except Exception as e:out["error"]=type(e).__name__+": "+str(e)[:250]
    p=Path("predator_guppy_boris_source_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    print("GUPPY_BORIS "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
