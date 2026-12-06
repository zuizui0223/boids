"""Official public source gate for direct bird/fish predator interactions."""
import json,hashlib,urllib.request,urllib.parse,io,csv,zipfile,re
from pathlib import Path
from collections import Counter
import openpyxl
MB=1024**2
def get(url,cap,timeout=35):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Boids source integrity research/1.0","Accept":"*/*"}),timeout=timeout) as r:
        n=r.headers.get("Content-Length")
        if n and int(n)>cap:raise ValueError("SIZE_CAP")
        b=r.read(cap+1)
        if len(b)>cap:raise ValueError("SIZE_CAP")
        return b
def j(url):return json.loads(get(url,3*MB))
def digest(raw):return hashlib.sha256(raw).hexdigest()
def sheet_schema(raw):
    wb=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    out=[]
    for ws in wb:
        # Expose source headers and cell type patterns, not quantitative biological effect.
        rr=ws.iter_rows(values_only=True)
        sample=list(__import__("itertools").islice(rr,5))
        out.append(dict(sheet=ws.title,max_row=ws.max_row,max_column=ws.max_column,headers=[str(v) if v is not None else None for v in sample[0]] if sample else [],first_rows_structure=[[type(v).__name__ for v in x] for x in sample[1:]],categorical_examples=[{str(i+1):v[:100] for i,v in enumerate(x) if isinstance(v,str) and len(v)<101} for x in sample[1:3]]))
    return out
def inspect(raw,name):
    ext=Path(name).suffix.lower()
    if ext==".xlsx":return dict(sheets=sheet_schema(raw))
    if ext==".zip":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert sum(i.file_size for i in z.infolist())<=30*MB and len(z.infolist())<=300
            rows=[]
            for i in z.infolist():
                if i.is_dir():continue
                assert not i.filename.startswith("/") and ".." not in Path(i.filename).parts
                d=dict(name=i.filename,bytes=i.file_size)
                if Path(i.filename).suffix.lower() in (".csv",".tsv",".xlsx",".r",".txt",".md") and i.file_size<=5*MB:
                    b=z.read(i);d["sha256"]=digest(b);d.update(inspect(b,i.filename))
                rows.append(d)
            return dict(members=rows)
    if ext in (".csv",".tsv") or name in ("PerAttack","PerScene"):
        s=raw.decode("utf-8-sig",errors="replace");lines=s.splitlines()
        return dict(header=lines[0][:1200] if lines else "",lines=len(lines),delimiter_counts={k:lines[0].count(k) for k in (",",";","\t") } if lines else {})
    if ext in (".r",".rmd",".txt",".md",".py"):
        s=raw.decode("utf-8-sig",errors="replace")
        return dict(lines=len(s.splitlines()),schema_lines=[{"line":i+1,"text":l[:250]} for i,l in enumerate(s.splitlines()) if re.search(r"read[._]|read_excel|load\(|column|sheet|success|capture|wave|attack|time|site|sequence",l,re.I)][:35])
    return dict(status="FORMAT_NOT_INSPECTED")
def figshare(cid):
    a=[]
    for page in range(1,6):
        q=j(f"https://api.figshare.com/v2/collections/{cid}/articles?page={page}&page_size=100")
        a+=q
        if len(q)<100:break
    assert len({x["id"] for x in a})==len(a)
    out=[];total=0
    for x in a:
        y=j(f'https://api.figshare.com/v2/articles/{x["id"]}')
        row=dict(id=y["id"],title=y["title"],doi=y.get("doi"),license=y.get("license"),files=[],downloaded=[])
        for f in y.get("files",[]):
            row["files"].append({k:f.get(k) for k in ("id","name","size","downloadUrl","download_url","computed_md5","supplied_md5")})
            name=f["name"];ext=Path(name).suffix.lower()
            if not(ext in (".xlsx",".csv",".tsv",".r",".rmd",".txt",".md",".zip") and f["size"]<=5*MB and total+f["size"]<=25*MB and not re.search(r"video|movie|figures|audio",name,re.I)):continue
            try:
                url=f.get("downloadUrl") or f.get("download_url") or ("https://api.figshare.com/v2/file/download/"+str(f["id"]))
                b=get(url,5*MB)
                assert len(b)==f["size"]
                md5=hashlib.md5(b).hexdigest()
                assert not f.get("computed_md5") or md5==f["computed_md5"]
                total+=len(b)
                p=dict(name=name,id=f["id"],bytes=len(b),sha256=digest(b),md5=md5,status="VERIFIED",**inspect(b,name))
            except Exception as e:p=dict(name=name,status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
            row["downloaded"].append(p)
        out.append(row)
        print("FIGSHARE_ARTICLE "+json.dumps(row,separators=(",",":"),default=str),flush=True)
    return dict(collection=cid,articles=out,downloaded_bytes=total)
def dryad():
    base="https://datadryad.org";a=j(base+"/api/v2/datasets/"+urllib.parse.quote("doi:10.5061/dryad.jv5f8",safe=""))
    v=j(urllib.parse.urljoin(base,a["_links"]["stash:version"]["href"]));q=j(urllib.parse.urljoin(base,v["_links"]["stash:files"]["href"]))
    fs=q["_embedded"]["stash:files"];assert len(fs)==q.get("total",len(fs))
    o=dict(title=a.get("title"),version=v.get("versionNumber"),files=fs,downloaded=[])
    for f in fs:
        if f.get("size",MB)>2*MB:continue
        try:
            b=get(urllib.parse.urljoin(base,f["_links"]["stash:download"]["href"]),2*MB)
            assert len(b)==f["size"]
            if f.get("digestType") in ("md5","sha-256"):assert hashlib.new(f["digestType"].replace("-",""),b).hexdigest()==f["digest"]
            p=dict(name=f["path"],bytes=len(b),sha256=digest(b),status="VERIFIED",**inspect(b,f["path"]))
        except Exception as e:p=dict(name=f["path"],status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:200])
        o["downloaded"].append(p)
    return o
def main():
    o={"status":"SOURCE_GATE_ONLY"}
    for k,f in [("fish_bird_2025",lambda:figshare(7669647)),("fish_bird_2026",lambda:figshare(8424186)),("gannet_2016",lambda:{"status":"PRIOR_HTTP401_STOP"})]:
        try:o[k]=f()
        except Exception as e:o[k]={"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:300]}
    Path("predator_source_v1.json").write_text(json.dumps(o,indent=2,default=str))
    print("PREDATOR_SOURCE_V1B_RESULT "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
