"""V53 independent source admission; no outcome contrasts."""
import csv,hashlib,io,json,math,re,urllib.parse,urllib.error,zipfile
from pathlib import Path
from collections import Counter
from independent_v38_source import get
from cattano_v39 import sheets
MB=1024**2
def digest(b):return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def csv_schema(b):
    try:s=b.decode("utf-8-sig")
    except UnicodeDecodeError:s=b.decode("cp1252")
    rd=csv.reader(io.StringIO(s,newline=""))
    rows=list(rd)
    if not rows:return dict(status="EMPTY")
    header=rows[0]
    return dict(header=header,data_rows=len(rows)-1,widths=dict(Counter(len(r) for r in rows)),nonempty=[sum(len(r)>j and r[j].strip() not in ("","NA","NaN") for r in rows[1:]) for j in range(len(header))])
def xlsx_schema(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:assert sum(i.file_size for i in z.infolist())<=64*MB
    out={}
    for k,(h,r) in sheets(b).items():
        cols=sorted(h)
        q=dict(header=h,n_rows=len(r),nonempty={c:sum(c in x for x in r) for c in cols},distinct={c:len({x[c] for x in r if c in x}) for c in cols})
        if re.search("readme|description|legend|metadata|variable",k,re.I) and len(r)<=80:q["documentation"]=r
        out[k]=q
    return out
def inspect(b,n):
    low=n.lower()
    if low.endswith(".csv"):return csv_schema(b)
    if low.endswith(".xlsx"):return xlsx_schema(b)
    if low.endswith((".zip",".tar",".gz")):
        if low.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                assert sum(i.file_size for i in z.infolist())<=64*MB
                return dict(members=[dict(name=i.filename,size=i.file_size) for i in z.infolist() if not i.is_dir()][:300])
        return dict(status="ARCHIVE_NOT_PARSED")
    return dict(status="NON_TABULAR")
def figshare(id):
    u=f"https://api.figshare.com/v2/articles/{id}"
    d=json.loads(get(u,2*MB))
    files=d["files"];o=dict(status="METADATA_VERIFIED",article=id,title=d["title"],doi=d.get("doi"),license=d.get("license"),files=[dict(name=f["name"],size=f["size"],md5=f.get("computed_md5") or f.get("supplied_md5"),url=f.get("downloadUrl")) for f in files],downloads=[])
    total=0
    for f in o["files"]:
        n=f["name"];size=f["size"];url=f["url"];md5=f["md5"]
        if size>4*MB or total+size>16*MB or not n.lower().endswith((".csv",".xlsx",".tsv",".txt",".zip")) or not md5:continue
        try:
            assert url.startswith("https://")
            b=get(url,4*MB);assert len(b)==size and hashlib.md5(b).hexdigest()==md5;total+=size
            o["downloads"].append(dict(name=n,status="HASH_VERIFIED",**digest(b),schema=inspect(b,n)))
        except Exception as e:
            o["downloads"].append(dict(name=n,status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    return o
def snake():
    n="Udyawer_et_al._2020_Experimental_trial_data.xlsx";url="https://zenodo.org/records/4013920/files/"+urllib.parse.quote(n)+"?download=1"
    b=get(url,2*MB);assert hashlib.md5(b).hexdigest()=="c49ba1a774df8f7342b8705ec921b620"
    return dict(status="HASH_VERIFIED",name=n,url=url,**digest(b),schema=xlsx_schema(b))
def penguin():
    id=21376649;d=json.loads(get(f"https://zenodo.org/api/records/{id}",2*MB))
    fs=[dict(name=f["key"],size=f["size"],checksum=f["checksum"]) for f in d["files"]]
    o=dict(status="METADATA_VERIFIED",title=d["metadata"]["title"],doi=d["metadata"].get("doi"),files=fs)
    matches=[f for f in fs if f["name"].lower().endswith(".csv") and "playback" in f["name"].lower()]
    if len(matches)!=1:return dict(o,download_status="AMBIGUOUS_PLAYBACK_FILES")
    f=matches[0];assert f["size"]<=2*MB and f["checksum"].startswith("md5:")
    b=get(f"https://zenodo.org/records/{id}/files/"+urllib.parse.quote(f["name"])+"?download=1",2*MB)
    assert len(b)==f["size"] and hashlib.md5(b).hexdigest()==f["checksum"][4:]
    return dict(o,download=dict(status="HASH_VERIFIED",name=f["name"],**digest(b),schema=csv_schema(b)))
def main():
    out=dict(status="SOURCE_ONLY",no_fit=True)
    for k,fn in (("koyama_data",lambda:figshare(25024958)),("koyama_supplement",lambda:figshare(26442562)),("sea_snake",snake),("penguin_playback",penguin)):
        try:out[k]=fn()
        except Exception as e:out[k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v53_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("V53_RECEIPT "+json.dumps(out,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
