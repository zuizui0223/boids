"""V32 original source acquisition, not biological model fitting.
Phillips: known public archive; stream once, verify provider size and MD5.
Sutton: public metadata and small numerical files only. No raw redistribution.
"""
import hashlib,json,urllib.request,zipfile,io,csv,os,re
from pathlib import Path
from collections import Counter
import pws_v30b_admission as small
def zen(rid):
    j=small.js("https://zenodo.org/api/records/"+str(rid))
    return {"id":j.get("id"),"title":j.get("metadata",{}).get("title"),"doi":j.get("doi"),"license":j.get("metadata",{}).get("license"),"files":[{k:f.get(k) for k in ("key","size","checksum","links")} for f in j.get("files",[])]}
def stream(f,dest,cap):
    if f["size"]>cap:raise ValueError("advertised size exceeds budget")
    h=hashlib.sha256();m=hashlib.md5();n=0
    with urllib.request.urlopen(f["links"]["self"],timeout=45) as r:
        if r.status!=200:raise ValueError("HTTP "+str(r.status))
        with dest.open("wb") as out:
            while True:
                b=r.read(1024**2)
                if not b:break
                n+=len(b)
                if n>cap:raise ValueError("response exceeds budget")
                h.update(b);m.update(b);out.write(b)
    assert n==f["size"] and f["checksum"]=="md5:"+m.hexdigest(),"provider identity mismatch"
    return {"bytes":n,"sha256":h.hexdigest(),"md5":m.hexdigest(),"provider_verified":True}
def inventory(z):
    files=[x for x in z.infolist() if not x.is_dir()]
    listing=[{"name":x.filename,"bytes":x.file_size} for x in files]
    profiles=[]
    # Only small tabular files. Summarize headers and date/effort support, no outcome values.
    for f in files:
        if f.file_size>16*1024**2 or "/._" in f.filename or f.filename.startswith("__MACOSX/"):continue
        if re.search(r"\.(csv|tsv)$",f.filename,re.I):
            b=z.read(f)
            profiles.append({"sha256":hashlib.sha256(b).hexdigest(),**small.attempt(lambda:small.inspect_csv(b,f.filename))})
    return {"file_count":len(files),"members":listing,"small_table_profiles":profiles}
def phillips():
    m=zen(4671120)
    assert m["id"]==4671120 and len(m["files"])==1
    f=m["files"][0]
    assert f["size"]==401427282 and f["checksum"]=="md5:daf3888056a0a73446505ee845edd8d8"
    path=Path("phillips_original.zip")
    r={"metadata":m}
    try:
        r["download"]=stream(f,path,425*1024**2)
        with zipfile.ZipFile(path) as z:
            r["inventory"]=inventory(z)
            # Source README and small analysis scripts: file names only for
            # large data, short text of relevant documentation for schema.
            docs=[]
            for x in z.infolist():
                if x.file_size>80000 or x.is_dir():continue
                if re.search(r"(^|/)(readme|data_dictionary)[^/]*$",x.filename,re.I):
                    docs.append({"name":x.filename,"text":z.read(x).decode("utf-8",errors="replace")[:16000]})
            r["documentation"]=docs
    except Exception as e:r["stop"]=type(e).__name__+": "+str(e)[:250]
    finally:
        path.unlink(missing_ok=True)
    return r
def sutton():
    result={}
    for rid in (6403771,6413352):
        m=small.attempt(lambda rid=rid:zen(rid))
        result[str(rid)]=m
        for f in m.get("files",[]):
            if f["size"]>16*1024**2 or not re.search(r"\.(csv|tsv|xlsx|zip|rds|rdata)$",f["key"],re.I):continue
            dest=Path("sutton_temp")
            o={"name":f["key"]}
            try:
                o.update(stream(f,dest,16*1024**2))
                if f["key"].lower().endswith(".zip"):
                    with zipfile.ZipFile(dest) as z:o["inventory"]=inventory(z)
                elif f["key"].lower().endswith((".csv",".tsv")):o["profile"]=small.inspect_csv(dest.read_bytes(),f["key"])
                elif f["key"].lower().endswith(".xlsx"):
                    import openpyxl
                    w=openpyxl.load_workbook(dest.open("rb"),read_only=True,data_only=True)
                    o["sheets"]=[{"title":s.title,"rows":s.max_row,"columns":s.max_column,"header":list(next(s.values))} for s in w]
            except Exception as e:o["stop"]=type(e).__name__+": "+str(e)[:200]
            finally:dest.unlink(missing_ok=True)
            m.setdefault("profiles",[]).append(o)
    c=small.attempt(lambda:small.js("https://api.figshare.com/v2/collections/6016972/articles?page_size=100"))
    result["collection_articles"]=[{"id":x["id"],"title":x.get("title"),"doi":x.get("doi")} for x in c] if isinstance(c,list) else c
    if isinstance(c,list):
        result["figshare"]= []
        for x in c[:10]:
            j=small.attempt(lambda x=x:small.js("https://api.figshare.com/v2/articles/"+str(x["id"])))
            o={"id":j.get("id"),"title":j.get("title"),"license":j.get("license"),"files":j.get("files"),"error":j.get("error")}
            result["figshare"].append(o)
            for f in j.get("files",[]):
                if f.get("size",0)>16*1024**2 or not re.search(r"\.(csv|tsv|xlsx|zip|r|txt|rdata|rds)$",f["name"],re.I):continue
                try:
                    b=small.get(f["downloadUrl"],16*1024**2)
                    assert len(b)==f["size"]
                    if f.get("computed_md5"):assert hashlib.md5(b).hexdigest()==f["computed_md5"]
                    p={"file":f["name"],"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)}
                    if f["name"].lower().endswith(".zip"):
                        with zipfile.ZipFile(io.BytesIO(b)) as z:p["inventory"]=inventory(z)
                    elif f["name"].lower().endswith((".csv",".tsv")):p["profile"]=small.inspect_csv(b,f["name"])
                    elif f["name"].lower().endswith(".xlsx"):
                        import openpyxl
                        w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
                        p["sheets"]=[{"title":s.title,"rows":s.max_row,"columns":s.max_column,"header":list(next(s.values))} for s in w]
                    elif f["name"].lower().endswith((".r",".txt")):p["text"]=b.decode("utf-8",errors="replace")[:20000]
                    o.setdefault("profiles",[]).append(p)
                except Exception as e:o.setdefault("profiles",[]).append({"file":f["name"],"stop":type(e).__name__+": "+str(e)[:200]})
    return result
def main():
    result={"status":"SOURCE_ONLY","no_biological_fit":True}
    # Print and persist first smaller source before large archive acquisition.
    result["sutton"]=small.attempt(sutton)
    print("V32_SUTTON "+json.dumps(result["sutton"],default=str,separators=(",",":")),flush=True)
    Path("v32_source.json").write_text(json.dumps(result,indent=2,default=str))
    result["phillips"]=small.attempt(phillips)
    print("V32_PHILLIPS "+json.dumps(result["phillips"],default=str,separators=(",",":")),flush=True)
    Path("v32_source.json").write_text(json.dumps(result,indent=2,default=str))
if __name__=="__main__":main()
