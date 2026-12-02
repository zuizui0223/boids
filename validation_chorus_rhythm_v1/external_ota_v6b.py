"""Bounded public provider source metadata/structure checks only."""
import io,json,zipfile,hashlib,csv,re,urllib.request,urllib.parse,urllib.error,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
MB=1024**2
def get(url,cap,timeout=30):
    req=urllib.request.Request(url,headers={"User-Agent":"Boids research source audit/1.0","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=timeout) as f:
        size=f.headers.get("Content-Length")
        if size is not None and int(size)>cap:raise ValueError("DECLARED_CAP")
        raw=f.read(cap+1)
        if len(raw)>cap:raise ValueError("CAP")
        return raw
def digest(b):return hashlib.sha256(b).hexdigest()
def apiurl(href):
    u=urllib.parse.urljoin("https://datadryad.org",href)
    if urllib.parse.urlparse(u).hostname!="datadryad.org":raise ValueError("unexpected API hostname")
    return u
def jget(url):return json.loads(get(url,2*MB))
def filemeta(d):
    return {k:d.get(k) for k in ("path","size","digest","digestType","mimeType","_links") if k in d}
def verify(raw,f):
    if isinstance(f.get("size"),int) and len(raw)!=f["size"]:raise ValueError("PROVIDER_SIZE_DRIFT")
    h=f.get("digest");kind=str(f.get("digestType","")).lower().replace("-","")
    if h and kind in ("sha256","sha1","md5"):
        if hashlib.new(kind,raw).hexdigest().lower()!=h.lower():raise ValueError("PROVIDER_DIGEST_DRIFT")
        return kind
    return None
def dryad(doi,names,cap_total):
    u="https://datadryad.org/api/v2/datasets/"+urllib.parse.quote("doi:"+doi,safe="")
    a=jget(u)
    href=a["_links"]["stash:version"]["href"];v=jget(apiurl(href))
    fl=jget(apiurl(v["_links"]["stash:files"]["href"]));files=list(fl["_embedded"]["stash:files"])
    total=fl.get("total",len(files));pages=1;page=fl
    print("FILE_LIST_STRUCTURE",doi,total,len(files),list(fl.get("_links",{})),flush=True)
    while len(files)<total:
        href=next((page.get("_links",{}).get(k,{}).get("href") for k in ("next","stash:next") if page.get("_links",{}).get(k,{}).get("href")),None)
        if not href or pages>=10:raise ValueError("PAGINATED_FILE_LIST_STOP")
        page=jget(apiurl(href));files.extend(page["_embedded"]["stash:files"]);pages+=1
    if len(files)!=total or len({f["path"] for f in files})!=len(files):raise ValueError("FILE_LIST_ROSTER_STOP")
    o={"doi":doi,"title":a.get("title"),"version":v.get("versionNumber"),"files":[filemeta(f) for f in files],"downloaded":{}}
    print("DRYAD_METADATA "+json.dumps(o,separators=(",",":")),flush=True)
    total=0
    for name,cap in names.items():
        ff=[f for f in files if f["path"]==name]
        if len(ff)!=1: o["downloaded"][name]={"status":"NO_EXACT_FILE"};continue
        f=ff[0]
        if f.get("size",cap+1)>cap or total+f.get("size",cap+1)>cap_total:
            o["downloaded"][name]={"status":"SIZE_STOP"};continue
        try:
            href=f["_links"]["stash:download"]["href"]
            raw=get(apiurl(href),cap,90 if name.endswith(".zip") else 30);total+=len(raw)
            p={"status":"BYTES_VERIFIED","bytes":len(raw),"sha256":digest(raw),"provider_digest_type":verify(raw,f)}
            if name.endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    inf=z.infolist()
                    assert sum(i.file_size for i in inf)<=600*MB and len({i.filename for i in inf})==len(inf)
                    assert not any(i.filename.startswith("/") or ".." in Path(i.filename).parts for i in inf)
                    p["members"]=len(inf);p["suffix_counts"]=dict(Counter(Path(i.filename).suffix.lower() for i in inf if not i.is_dir()))
                    p["uncompressed_bytes"]=sum(i.file_size for i in inf)
                    p["member_sample"]=[{"name":i.filename,"size":i.file_size} for i in inf if not i.is_dir()][:16]
                    headers=Counter();rows=Counter();examples=[]
                    for i in inf:
                        if Path(i.filename).suffix.lower()!=".csv" or i.is_dir():continue
                        with z.open(i) as stream:
                            first=stream.readline(8192).decode("utf-8-sig",errors="replace").strip()
                            headers[first[:400]]+=1
                            n=0
                            for line in stream:n+=1
                            rows[str(n)]+=1
                            if len(examples)<4:examples.append({"name":i.filename,"header":first[:400],"data_rows":n})
                    p["csv_header_counts"]=dict(headers.most_common(12));p["csv_row_count_distribution"]=dict(rows);p["csv_examples"]=examples
            elif name.endswith(".R"):
                lines=raw.decode("utf-8-sig",errors="replace").splitlines()
                p["n_lines"]=len(lines)
                # Inspect authored definitions/inputs only, not values of biological outcomes.
                p["schema_code_lines"]=[{"line":i+1,"text":s[:300]} for i,s in enumerate(lines) if re.search(r"read.csv|list.files|write.csv|sunset|sunrise|chorus.start|chorus.end|14:00|16:00|as.POSIX",s,re.I)][:60]
            elif name.endswith(".csv"):
                reader=csv.reader(io.StringIO(raw.decode("utf-8-sig",errors="replace")))
                p["header"]=next(reader,[]);p["rows"]=sum(1 for _ in reader)
            o["downloaded"][name]=p
            print("DRYAD_FILE "+json.dumps({"name":name,**p},separators=(",",":")),flush=True)
        except Exception as e:
            o["downloaded"][name]={"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:250]}
    return o
def afcc():
    root="https://imos-data.s3.amazonaws.com/"
    prefix="Curtin_University/Fish_Chorus_Catalogue/Australian_Fish_Chorus_Catalogue_2005-2023_20240703/"
    q=root+"?"+urllib.parse.urlencode({"list-type":"2","prefix":prefix,"delimiter":"/","max-keys":1000})
    raw=get(q,4*MB);x=ET.fromstring(raw);assert x.findtext("{*}IsTruncated")!="true"
    files=[{"key":i.findtext("{*}Key"),"size":int(i.findtext("{*}Size"))} for i in x.findall(".//{*}Contents")]
    o={"prefix":prefix,"files":files,"folders":[a.text for a in x.findall(".//{*}CommonPrefixes/{*}Prefix")][:30],"csv":{}}
    print("AFCC_LIST "+json.dumps(o,separators=(",",":")),flush=True)
    for f in files:
        k=f["key"];name=k.rsplit("/",1)[-1]
        if not name.lower().endswith(".csv"):continue
        if f["size"]>5*MB:continue
        raw=get(root+urllib.parse.quote(k,safe="/"),5*MB)
        assert len(raw)==f["size"]
        reader=csv.reader(io.StringIO(raw.decode("utf-8-sig",errors="replace")));header=next(reader,[]);n=sum(1 for _ in reader)
        o["csv"][name]={"bytes":len(raw),"sha256":digest(raw),"header":header,"data_rows":n}
    return o
def main():
    o={"status":"STRUCTURE_ONLY_NO_ECOLOGICAL_SCORES"}
    for name,fn in [("ota",lambda:dryad("10.5061/dryad.zkh1893qn",{"chorustime_auto4.R":MB,"file_names2.csv":MB,"kashima_csvs3_TL2.zip":100*MB},105*MB))]:
        try:o[name]=fn()
        except Exception as e:o[name]={"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:300]}
    Path("external_source_v6.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("EXTERNAL_GATE "+json.dumps(o,separators=(",",":")),flush=True)
if __name__=="__main__":main()
