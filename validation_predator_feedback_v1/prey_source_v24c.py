"""Acquire only the public dataset files advertised by its anonymous page client."""
import csv,hashlib,io,json,re,urllib.request,urllib.parse
from pathlib import Path
from prey_source_v24 import get,schema,MB,ALLOWED
OUT=Path("prey_source_v24c_artifact")
LIST="https://data.mendeley.com/public-api/datasets/bszk9ztryp/files?folder_id=root&version=1&$start=0&$limit=1000"
def main():
    OUT.mkdir(exist_ok=True)
    result=dict(status="SOURCE_SCHEMA_ONLY",no_ecological_scores=True,dataset="10.17632/bszk9ztryp.1",source_list_url=LIST,downloads=[])
    try:
        req=urllib.request.Request(LIST,headers={"Accept":"application/vnd.mendeley-public-dataset.1+json","User-Agent":"Boids public data research/1.0"})
        with urllib.request.urlopen(req,timeout=60) as response:
            raw=response.read(MB+1)
            assert len(raw)<=MB
        (OUT/"advertised_files.json").write_bytes(raw)
        files=json.loads(raw)
        assert isinstance(files,list) and len(files)<1000
        selected=[f for f in files if f.get("filename") in ALLOWED]
        assert len(selected)==len(ALLOWED) and {f["filename"] for f in selected}==ALLOWED
        assert sum(int(f["content_details"]["size"]) for f in selected)<=12*MB
        for f in selected:
            assert f["status"]=="COMPLETED"
            d=f["content_details"];assert int(d["size"])<=3*MB
            published=d["download_url"];u=urllib.parse.urlsplit(published)
            assert u.scheme=="https" and not u.username and not u.password
            # Exactly the hostname substitution performed by the public page's Download anchor.
            url=urllib.parse.urlunsplit((u.scheme,"data.mendeley.com",u.path,u.query,u.fragment))
            b=get(url,3*MB);assert len(b)==int(d["size"])
            digest=hashlib.sha256(b).hexdigest();assert digest==d["sha256_hash"]
            safe=re.sub(r"\\s+","_",f["filename"]);assert Path(safe).name==safe
            (OUT/safe).write_bytes(b)
            result["downloads"].append(dict(name=f["filename"],local_name=safe,id=f["id"],bytes=len(b),sha256=digest,url=url,status="VERIFIED",**schema(b,f["filename"])))
        result["status"]="VERIFIED_SOURCE_TABLES"
    except Exception as e:result.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
    (OUT/"prey_source_v24c.json").write_text(json.dumps(result,indent=2))
    print("PREY_SOURCE_V24C "+json.dumps(result,separators=(",",":")),flush=True)
if __name__=="__main__":main()
