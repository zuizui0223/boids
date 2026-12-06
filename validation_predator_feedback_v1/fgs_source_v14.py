"""Official Zenodo strategy source structure audit, no new outcome fitting."""
import io,json,hashlib,csv,zipfile,re
from pathlib import Path
from collections import Counter
from source_v1b import get,inspect
from macro_source_v4 import j,verified
MB=1024**2
def schema(raw,name):
    ext=Path(name).suffix.lower()
    if ext in (".csv",".tsv",".txt"):
        for enc in ("utf-8-sig","cp1252"):
            try:s=raw.decode(enc);break
            except UnicodeDecodeError:continue
        l=s.splitlines()
        d=dict(lines=len(l),first_lines=l[:7])
        if l and ext in (".csv",".tsv"):
            try:
                dialect=csv.Sniffer().sniff(s[:16000],delimiters=",;\t")
                rr=list(csv.reader(io.StringIO(s),dialect));h=rr[0]
                d.update(header=h,row_lengths=dict(Counter(len(r) for r in rr)),rows=len(rr)-1)
                # Source categories/labels only; avoid ecological association calculations.
                if len(h)<=15:
                    d["category_vocabulary"]={k:dict(Counter(r[i] for r in rr[1:] if len(r)==len(h)).most_common(50)) for i,k in enumerate(h) if re.search("strategy|guild|method|forag|diet|category|type",k,re.I)}
            except Exception as e:d["parse_stop"]=str(e)[:200]
        return d
    if ext==".zip":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert len(z.infolist())<=300 and sum(i.file_size for i in z.infolist())<=30*MB
            out=[]
            for i in z.infolist():
                if i.is_dir():continue
                assert not i.filename.startswith("/") and ".." not in Path(i.filename).parts
                d=dict(name=i.filename,bytes=i.file_size)
                if i.file_size<=5*MB and Path(i.filename).suffix.lower() in (".csv",".tsv",".txt",".xlsx",".r",".rmd",".md"):
                    b=z.read(i);d["sha256"]=hashlib.sha256(b).hexdigest();d.update(schema(b,i.filename))
                out.append(d)
            return dict(members=out)
    return inspect(raw,name)
def fgs():
    u="https://zenodo.org/api/records/10258241";d=j(u)
    md=d.get("metadata",{});title=md.get("title","")
    assert "foraging" in title.lower() and ("seabird" in title.lower() or "guild" in title.lower()),title
    out=dict(id=d.get("id"),doi=d.get("doi"),conceptdoi=d.get("conceptdoi"),title=title,creators=md.get("creators"),description=md.get("description"),files=[],downloaded=[])
    total=0
    for f in d.get("files",[]):
        row=dict(key=f["key"],size=f["size"],checksum=f.get("checksum"),links=f.get("links"));out["files"].append(row)
        n=f["size"];name=f["key"];ext=Path(name).suffix.lower()
        if not 0<n<=5*MB or total+n>15*MB or ext not in (".csv",".tsv",".txt",".xlsx",".zip",".r",".rmd",".md"):continue
        try:
            url=f["links"].get("self") or f["links"].get("download")
            assert url and url.startswith("https://zenodo.org/")
            raw=get(url,5*MB,60);kind,cs=f["checksum"].split(":",1);sha=verified(raw,n,kind,cs);total+=n
            q=dict(name=name,status="VERIFIED",bytes=n,sha256=sha,**schema(raw,name))
        except Exception as e:q=dict(name=name,status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250])
        out["downloaded"].append(q)
    return out
def paper_audit():
    import xml.etree.ElementTree as ET
    z={}
    for pmc in ("PMC13670078","PMC13678720"):
        try:
            raw=get("https://www.ebi.ac.uk/europepmc/webservices/rest/"+pmc+"/fullTextXML",5*MB,45)
            root=ET.fromstring(raw)
            secs=[]
            for e in root.iter("sec"):
                t=e.find("title");title="".join(t.itertext()) if t is not None else ""
                if re.search("data availability|data accessibility|data and code",title,re.I):
                    secs.append(dict(title=title,text=" ".join(" ".join(e.itertext()).split())[:1800],links=[v for q in e.iter() for k,v in q.attrib.items() if k.endswith("href")]))
            z[pmc]=dict(sha256=hashlib.sha256(raw).hexdigest(),availability=secs,collection_ids=sorted(set(re.findall(r"10\.6084/m9\.figshare\.c\.(\d+)",raw.decode("utf-8",errors="replace")))))
        except Exception as e:z[pmc]=dict(status="SOURCE_STOP",reason=str(e)[:200])
    return z
def main():
    try:f=fgs()
    except Exception as e:f=dict(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250])
    o=dict(status="SOURCE_GATE_ONLY",fgs=f,independent_paper=paper_audit())
    Path("fgs_source_v14.json").write_text(json.dumps(o,indent=2,default=str))
    print("FGS_SOURCE_RESULT "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
