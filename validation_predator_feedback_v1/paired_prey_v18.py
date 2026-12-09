"""Official source admission for co-observed prey fields and seabird behavior."""
import json,io,hashlib,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from macro_source_v4 import article,collection,j,get,verified,inspect_data
MB=1024**2
def fig():
    a=article(8040728)
    assert a["id"]==8040728
    return a
def usgs():
    base="https://www.sciencebase.gov/catalog/"
    # Public catalog parent item; metadata inventory only for potentially large data.
    a=j(base+"item/61a1a21ad34eb622f69743c4?format=json")
    ch=j(base+"items?parentId=61a1a21ad34eb622f69743c4&format=json&max=30")
    def item(x):
        return dict(id=x.get("id"),title=x.get("title"),summary=x.get("summary"),files=[{k:f.get(k) for k in ("name","size","url","downloadUri","contentType","checksum")} for f in x.get("files",[])],webLinks=x.get("webLinks",[]))
    out=dict(parent=item(a),children=[])
    for x in ch.get("items",[]):
        q=j(base+"item/"+x["id"]+"?format=json")
        out["children"].append(item(q))
    return out
def nppsd():
    raw=get("https://data.usgs.gov/datacatalog/metadata/USGS.ASC29.xml",5*MB,40)
    root=ET.fromstring(raw)
    urls=sorted(set((x.text or "").strip() for x in root.iter() if x.tag.split("}")[-1] in ("onlink","networkr","linkage") and (x.text or "").strip()))
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),urls=urls,entities=[dict(label=e.findtext("enttyp/enttypl"),fields=[a.findtext("attrlabl") for a in e.findall("attr")]) for e in root.findall(".//detailed")])
def main():
    o=dict(status="SOURCE_ONLY")
    for k,f in (("penguin_prey",fig),("penguin_herding",lambda:collection(4516280)),("nppsd",nppsd),("cook_inlet",usgs)):
        try:o[k]=f()
        except Exception as e:o[k]=dict(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
        print("V18_"+k.upper()+" "+json.dumps(o[k],separators=(",",":"),default=str),flush=True)
    Path("paired_prey_v18.json").write_text(json.dumps(o,indent=2,default=str))
if __name__=="__main__":main()
