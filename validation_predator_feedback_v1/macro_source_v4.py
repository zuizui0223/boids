"""Macro data source admission (official public APIs, no ecological scoring)."""
import io,json,hashlib,csv,re,urllib.request,urllib.parse,zipfile
from pathlib import Path
from collections import Counter
from source_v1b import get,inspect
MB=1024**2
def j(u):return json.loads(get(u,5*MB))
def verified(raw,n,typ,digest):
    assert len(raw)==n,(len(raw),n)
    if typ and digest:
        k=typ.lower().replace("-","")
        assert k in ("md5","sha256","sha1") and hashlib.new(k,raw).hexdigest().lower()==digest.lower()
    return hashlib.sha256(raw).hexdigest()
def inspect_data(b,name):
    if name.lower().endswith((".tab",".tsv",".csv")):
        s=b.decode("utf-8-sig",errors="replace")
        ll=s.splitlines();return dict(header=ll[0][:2000] if ll else "",lines=len(ll),delimiter_counts={x:ll[0].count(x) for x in (",",";","\t")} if ll else {})
    return inspect(b,name)
def dataverse():
    root="https://dataverse.harvard.edu"
    u=root+"/api/datasets/:persistentId/?"+urllib.parse.urlencode({"persistentId":"doi:10.7910/DVN/RSNAJK"})
    d=j(u)["data"];v=d["latestVersion"];fs=v["files"]
    out=dict(persistentId=d.get("persistentUrl"),version=[v.get("versionNumber"),v.get("versionMinorNumber")],files=[],downloaded=[])
    total=0
    for f in fs:
        z=f["dataFile"];n=z.get("filesize",0);name=z["filename"];cs=z.get("checksum",{})
        row=dict(id=z["id"],name=name,size=n,restricted=f.get("restricted"),contentType=z.get("contentType"),checksum=cs,description=f.get("description"),originalFileName=z.get("originalFileName"),originalFileSize=z.get("originalFileSize"))
        out["files"].append(row)
        if f.get("restricted") or not 0<n<=10*MB or total+n>20*MB or not re.search(r"\.(tab|csv|tsv|xlsx|r|rmd|txt|md|zip)$",name,re.I):continue
        try:
            b=get(root+"/api/access/datafile/"+str(z["id"]),10*MB,60);sha=verified(b,n,cs.get("type"),cs.get("value"));total+=len(b)
            row=dict(name=name,id=z["id"],bytes=len(b),sha256=sha,status="VERIFIED",**inspect_data(b,name))
        except Exception as e:row=dict(name=name,status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250])
        out["downloaded"].append(row)
    return out
def article(a):
    y=j("https://api.figshare.com/v2/articles/"+str(a));d=dict(id=a,title=y["title"],doi=y.get("doi"),files=[],downloaded=[])
    total=0
    for f in y.get("files",[]):
        d["files"].append({k:f.get(k) for k in ("id","name","size","downloadUrl","download_url","computed_md5")})
        name=f["name"];n=f["size"]
        if not 0<n<=5*MB or total+n>15*MB or not re.search(r"\.(xlsx|csv|tsv|r|rmd|txt|md|zip)$",name,re.I):continue
        try:
            b=get(f.get("downloadUrl") or f.get("download_url") or "https://api.figshare.com/v2/file/download/"+str(f["id"]),5*MB,60)
            sha=verified(b,n,"md5",f.get("computed_md5"));total+=n
            o=dict(name=name,id=f["id"],bytes=n,sha256=sha,status="VERIFIED",**inspect_data(b,name))
        except Exception as e:o=dict(name=name,status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:200])
        d["downloaded"].append(o)
    return d
def collection(cid):
    z=j(f"https://api.figshare.com/v2/collections/{cid}/articles?page_size=100")
    assert len(z)<100
    return dict(collection=cid,articles=[article(a["id"]) for a in z])
def search_davis():
    u="https://api.figshare.com/v2/articles/search";t="Multi-predator feeding aggregations: understanding dynamic communities through functional niches and demographic analysis tools"
    req=urllib.request.Request(u,data=json.dumps({"search_for":t,"limit":50}).encode(),headers={"Content-Type":"application/json","User-Agent":"Boids source audit/1.0"},method="POST")
    with urllib.request.urlopen(req,timeout=40) as f: a=json.loads(f.read(5*MB))
    related=[x for x in a if "understanding dynamic communities" in x["title"].lower()]
    return dict(query=t,returned=len(a),candidates=[{"id":x["id"],"title":x["title"],"doi":x.get("doi")} for x in a][:30],articles=[article(x["id"]) for x in related[:10]])
def main():
    o={"status":"SOURCE_GATE_ONLY"}
    for k,fn in [("salmon",dataverse),("new_zealand",search_davis),("malaysia",lambda:collection(7305058)),("norwegian_sea",lambda:collection(8699414))]:
        try:o[k]=fn()
        except Exception as e:o[k]={"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:300]}
        print("MACRO_SOURCE_"+k.upper()+" "+json.dumps(o[k],separators=(",",":"),default=str),flush=True)
    Path("macro_source_v4.json").write_text(json.dumps(o,indent=2,default=str))
if __name__=="__main__":main()
