"""Independent source-only checks; no biological contrasts."""
import csv,hashlib,io,json,re,urllib.request,urllib.error,urllib.parse,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main","r":"http://schemas.openxmlformats.org/officeDocument/2006/relationships","p":"http://schemas.openxmlformats.org/package/2006/relationships"}
def get(url,cap=1024**2):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Boids public data research/1.0","Accept":"*/*"}),timeout=40) as r:
        n=r.headers.get("Content-Length");assert not n or int(n)<=cap
        b=r.read(cap+1);assert len(b)<=cap;return b
def cattano():
    url="https://zenodo.org/records/14713984/files/"+urllib.parse.quote("Cattano et al._Zenovo.xlsx")+"?download=1"
    b=get(url);md5=hashlib.md5(b).hexdigest();assert md5=="3b9ce97439796e9b8cfd5512f5be6f9b"
    out=dict(status="HASH_VERIFIED",url=url,bytes=len(b),md5=md5,sha256=hashlib.sha256(b).hexdigest(),sheets=[])
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert sum(i.file_size for i in z.infolist())<8*1024**2
        ss=[]
        if "xl/sharedStrings.xml" in z.namelist():
            ss=["".join(t.text or "" for t in si.findall(".//m:t",NS)) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si",NS)]
        rel={r.get("Id"):r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        for sh in ET.fromstring(z.read("xl/workbook.xml")).findall(".//m:sheet",NS):
            target=rel[sh.get("{"+NS["r"]+"}id")]
            path=target.lstrip("/") if target.startswith("/") else "xl/"+target
            root=ET.fromstring(z.read(path));rows=[]
            for row in root.findall(".//m:sheetData/m:row",NS):
                d={}
                for c in row.findall("m:c",NS):
                    v=c.find("m:v",NS);value=v.text if v is not None else None
                    if c.get("t")=="s" and value is not None:value=ss[int(value)]
                    if c.get("t")=="inlineStr":value="".join(t.text or "" for t in c.findall(".//m:t",NS))
                    if value is not None and value!="":d[re.match(r"[A-Z]+",c.get("r"))[0]]=value
                if d:rows.append((int(row.get("r")),d))
            # Report only first nonempty row as candidate column header and structure; no numeric outcome values.
            if rows:
                n,h=rows[0];data=[r for _,r in rows[1:]]
                cols=sorted(set(h)|set(k for r in data for k in r),key=lambda k:(len(k),k))
                q=dict(sheet=sh.get("name"),header_row=n,header=h,nonempty_rows=len(rows),data_rows=len(data),nonempty={k:sum(k in r for r in data) for k in cols},candidate_ids={k:len({r[k] for r in data if k in r}) for k in cols if re.search(r"site|station|video|trial|replic|date|time of day|(^| )id($| )|location|method|species|condition|treatment|shark|predator",h.get(k,""),re.I) and not re.search(r"latency|time between|duration|count|number of",h.get(k,""),re.I)})
                out["sheets"].append(q)
            else:out["sheets"].append(dict(sheet=sh.get("name"),status="EMPTY"))
    return out
def li():
    url="https://datadryad.org/api/v2/datasets/"+urllib.parse.quote("doi:10.5061/dryad.k6djh9w8j",safe="")
    b=get(url);d=json.loads(b)
    return dict(status="METADATA_ONLY",url=url,sha256=hashlib.sha256(b).hexdigest(),title=d.get("title"),identifier=d.get("identifier"),links=d.get("_links"),versionNumber=d.get("versionNumber"),version=d.get("version"),publicationDate=d.get("publicationDate"),license=d.get("license"))
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True)
    for n,fn in (("cattano",cattano),("li",li)):
        try:o[n]=fn()
        except Exception as e:o[n]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v38_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V38_RECEIPT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
