"""Bounded source resolution and independent study admission, no outcome scores."""
import io,json,re,hashlib,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from source_v1b import get
from macro_source_v4 import j,article,collection
import fgs_source_v14 as v14
def fgs_repair():
    q=j("https://api.datacite.org/dois/10.5281/zenodo.10258241")["data"]["attributes"]
    related=q.get("relatedIdentifiers",[])
    versions=[x["relatedIdentifier"] for x in related if x.get("relationType")=="HasVersion" and re.fullmatch(r"10\.5281/zenodo\.\d+",x.get("relatedIdentifier",""))]
    assert any("foraging" in z.get("title","").lower() and "seabird" in z.get("title","").lower() for z in q.get("titles",[])),q.get("titles")
    d=dict(title=q["titles"],creators=q.get("creators"),doi=q.get("doi"),url=q.get("url"),related=related,versions=versions)
    print("FGS_DATACITE "+json.dumps(d,separators=(",",":")),flush=True)
    # Prefer the explicitly published version when metadata enumerates only one.
    if len(versions)==1:
        record=int(versions[0].rsplit(".",1)[-1])
    elif not versions:record=10258241
    else:return dict(status="AMBIGUOUS_VERSION_STOP",metadata=d)
    original=v14.j
    # Same official API only; no access-control workaround.
    v14.j=lambda u: original(u.replace("/records/10258241","/records/"+str(record))) if "/records/10258241" in u else original(u)
    try:return dict(metadata=d,record=record,source=v14.fgs())
    finally:v14.j=original
def paper_sources():
    raw=get("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13730644/fullTextXML",5*1024**2,45)
    root=ET.fromstring(raw);refs=[];urls=[]
    for e in root.iter("ref"):
        txt=" ".join(" ".join(e.itertext()).split())
        if re.search("Zenodo|Figshare|video annotation",txt,re.I):
            ids=[v for q in e.iter() for k,v in q.attrib.items() if k.endswith("href")]
            refs.append(dict(id=e.get("id"),text=txt[:900],links=ids))
    ids=sorted(set(re.findall(r"10\.6084/m9\.figshare\.c\.(\d+)",raw.decode("utf-8",errors="replace"))))
    zids=sorted(set(re.findall(r"10\.5281/zenodo\.(\d+)",raw.decode("utf-8",errors="replace"))))
    out=dict(pmc="PMC13730644",sha256=hashlib.sha256(raw).hexdigest(),references=refs,collections=ids,zenodo_ids=zids)
    print("HAWKING_SOURCE_LINKS "+json.dumps(out,separators=(",",":")),flush=True)
    # Only exact publisher collection roster and small non-video supplements.
    if len(ids)==1:out["figshare"]=collection(int(ids[0]))
    return out
def radar():
    a=j("https://api.figshare.com/v2/collections/8715727/articles?page_size=100")
    assert len(a)<100
    out=[]
    for x in a:
        y=j("https://api.figshare.com/v2/articles/"+str(x["id"]))
        out.append(dict(id=y["id"],title=y["title"],doi=y.get("doi"),files=[{k:f.get(k) for k in ("id","name","size","computed_md5")} for f in y.get("files",[])]))
    return out
def main():
    o={"status":"SOURCE_ONLY"}
    for k,fn in (("fgs",fgs_repair),("hawking",paper_sources),("radar",radar)):
        try:o[k]=fn()
        except Exception as e:o[k]=dict(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250])
        print("V14B_"+k.upper()+" "+json.dumps(o[k],separators=(",",":"),default=str),flush=True)
    Path("fgs_source_v14b.json").write_text(json.dumps(o,indent=2,default=str))
if __name__=="__main__":main()
