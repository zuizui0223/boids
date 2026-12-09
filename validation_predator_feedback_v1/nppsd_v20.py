"""NPPSD exact public source resolution, metadata and effort audit (no association fitting)."""
import csv,io,json,hashlib,math,re,urllib.parse,urllib.request,xml.etree.ElementTree as ET,zipfile,gzip
from pathlib import Path
from collections import Counter,defaultdict
import pandas as pd
from source_v1b import get
from macro_source_v4 import j
MB=1024**2
DOI="10.5066/F7WQ01T3"
FILES=["Locations_NPPSDv4.1.csv","Observations_NPPSDv4.1.csv","SpeciesTaxonomy_NPPSDv4.1.csv","Dataset_Contributor_Information_NPPSDv4.1.csv"]
def meta():
    raw=get("https://data.usgs.gov/datacatalog/metadata/USGS.ASC29.xml",2*MB,45)
    sha=hashlib.sha256(raw).hexdigest()
    assert sha=="288311ec01e40ea25e5defd3c6419ac556fef42e6818a8c219de7741334d9f8f",("METADATA_CHANGED",sha)
    root=ET.fromstring(raw)
    fields={}
    for entity in root.findall(".//detailed"):
        table=entity.findtext("enttyp/enttypl")
        fields[table]={}
        for a in entity.findall("attr"):
            name=a.findtext("attrlabl")
            fields[table][name]=dict(definition=a.findtext("attrdef"),enumerated=[dict(value=e.findtext("edomv"),definition=e.findtext("edomvd")) for e in a.findall(".//edom")])
    return dict(sha256=sha,fields=fields)
def resolve():
    links=[]
    ids=[]
    try:
        req=urllib.request.Request("https://doi.org/"+DOI,headers={"User-Agent":"Boids research source audit"})
        with urllib.request.urlopen(req,timeout=30) as q:
            u=q.geturl();links.append(u)
            m=re.search(r"sciencebase\.gov/catalog/item/([a-f0-9]{24})",u)
            if m:ids.append(m.group(1))
    except Exception as e:links.append(type(e).__name__+": "+str(e)[:200])
    query="https://www.sciencebase.gov/catalog/items?"+urllib.parse.urlencode({"q":"North Pacific Pelagic Seabird Database (NPPSD)","format":"json","max":30})
    try:
        z=j(query)
        for a in z.get("items",[]):
            if "North Pacific Pelagic Seabird Database" in a.get("title",""):
                ids.append(a["id"])
    except Exception as e:links.append(type(e).__name__+": "+str(e)[:200])
    out=[]
    for id in dict.fromkeys(ids):
        a=j("https://www.sciencebase.gov/catalog/item/"+id+"?format=json")
        f=[{k:x.get(k) for k in ("name","size","url","downloadUri","checksum","contentType")} for x in a.get("files",[])]
        out.append(dict(id=id,title=a.get("title"),identifiers=a.get("identifiers"),webLinks=a.get("webLinks"),files=f))
    return dict(links=links,candidates=out)
def fetch_file(f):
    n=f.get("size")
    assert isinstance(n,int) and 0<n<=256*MB
    url=f.get("downloadUri") or f.get("url")
    assert url and url.startswith("https://www.sciencebase.gov/")
    raw=get(url,256*MB,150)
    assert len(raw)==n,(len(raw),n)
    cs=f.get("checksum") or {}
    kind=cs.get("type","").lower().replace("-","")
    if kind and cs.get("value"):
        assert kind in ("md5","sha256","sha1")
        assert hashlib.new(kind,raw).hexdigest().lower()==cs["value"].lower()
    return raw
def collect(items):
    matches=[x for x in items if all(any(f["name"]==name for f in x["files"]) for name in FILES)]
    if len(matches)==1:
        fset=[next(f for f in matches[0]["files"] if f["name"]==name) for name in FILES]
    else:
        z=[(x,f) for x in items for f in x["files"] if f.get("name","").lower().endswith(".zip") and ("nppsd" in f["name"].lower() or "seabird" in f["name"].lower())]
        if len(z)!=1:return dict(status="NO_UNIQUE_EXACT_FILESET",match_items=len(matches),archive_candidates=[dict(id=x["id"],name=f["name"],size=f["size"]) for x,f in z]),{}
        fset=[z[0][1]]
    total=sum(f["size"] for f in fset);assert total<=512*MB
    sources={};tables={}
    for f in fset:
        name=f["name"];print("NPPSD_ACQUIRE "+json.dumps(dict(name=name,bytes=f["size"])),flush=True)
        raw=fetch_file(f);sources[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),checksum=f.get("checksum"))
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                assert sum(x.file_size for x in z.infolist())<=1024*MB and len(z.infolist())<=100
                for x in z.infolist():
                    assert not x.filename.startswith("/") and ".." not in Path(x.filename).parts
                    k=Path(x.filename).name
                    if k in FILES:
                        assert k not in tables
                        q=z.read(x);sources[k]=dict(bytes=len(q),sha256=hashlib.sha256(q).hexdigest(),member=x.filename)
                        tables[k]=pd.read_csv(io.BytesIO(q),dtype=str,keep_default_na=False,encoding="utf-8-sig")
        else:
            tables[name]=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False,encoding="utf-8-sig")
        del raw
    assert set(tables)==set(FILES),list(tables)
    return dict(status="VERIFIED_TABLES",sources=sources),tables
def freq(df,c):
    return {str(k):int(v) for k,v in df[c].value_counts(dropna=False).items()}
def audit(t):
    L,O,S,D=[t[k] for k in FILES]
    expected={"location_id","survey_id","modified_platform_type","modified_survey_type","local_date_time","survey_target","fly_bird_method","loc_method","latitude","longitude","transect_width","sea_state","weather","sample_area"}
    assert expected<=set(L)
    assert {"obs_id","location_id","species_code","primary_behavior","secondary_behavior","number","density","on_off_tx"}<=set(O)
    assert {"species_code","scientific_name","is_valid","taxa"}<=set(S)
    assert {"survey_id"}<=set(D)
    out=dict(rows={k:len(v) for k,v in t.items()},headers={k:list(v) for k,v in t.items()},keys=dict(location_duplicate=int(L.location_id.duplicated().sum()),location_empty=int((L.location_id=="").sum()),observation_duplicate=int(O.obs_id.duplicated().sum()),observation_empty=int((O.obs_id=="").sum()),taxonomy_duplicate=int(S.species_code.duplicated().sum()),survey_duplicate=int(D.survey_id.duplicated().sum()),orphan_observation_rows=int((~O.location_id.isin(L.location_id)).sum()),unmatched_species_rows=int((~O.species_code.isin(S.species_code)).sum()),unmatched_location_surveys=int((~L.survey_id.isin(D.survey_id)).sum())),locations={k:freq(L,k) for k in ["modified_platform_type","modified_survey_type","survey_target","fly_bird_method","loc_method","sea_state","weather"]},observations={k:freq(O,k) for k in ["primary_behavior","secondary_behavior","on_off_tx"]},taxonomy={k:freq(S,k) for k in ["is_valid","taxa"]})
    for k in ["latitude","longitude","sample_area","transect_width"]:
        q=pd.to_numeric(L[k],errors="coerce")
        out["locations"][k]=dict(finite=int(q.notna().sum()),positive=int((q>0).sum()),min=float(q.min()),max=float(q.max()))
    q=pd.to_numeric(O.number,errors="coerce");out["observations"]["number"]=dict(finite=int(q.notna().sum()),positive=int((q>0).sum()),zero=int((q==0).sum()),negative=int((q<0).sum()))
    out["locations"]["time_example"]=L.local_date_time.head(3).tolist()
    out["locations"]["survey_target_by_type"]=[dict(survey_target=str(k[0]),survey_type=str(k[1]),platform=str(k[2]),locations=int(v)) for k,v in L.groupby(["survey_target","modified_survey_type","modified_platform_type"]).size().items()]
    out["surveys"]=int(L.survey_id.nunique())
    return out
def main():
    out=dict(status="SOURCE_ONLY")
    try:out["metadata"]=meta()
    except Exception as e:out["metadata"]=dict(status="STOP",reason=type(e).__name__+": "+str(e)[:300])
    # Print metadata definitions in receipt, compact selected fields in log.
    print("NPPSD_DEFINITIONS "+json.dumps({k:{f:d for f,d in v.items() if f in ("survey_target","modified_survey_type","modified_platform_type","sample_area","primary_behavior","secondary_behavior","on_off_tx","taxa","is_valid","local_date_time")} for k,v in out.get("metadata",{}).get("fields",{}).items()},separators=(",",":")),flush=True)
    try:
        out["resolution"]=resolve();print("NPPSD_RESOLUTION "+json.dumps(out["resolution"],separators=(",",":"),default=str),flush=True)
        out["admission"],t=collect(out["resolution"]["candidates"])
        if t:out["audit"]=audit(t)
    except Exception as e:out["admission"]=dict(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:500])
    Path("nppsd_v20.json").write_text(json.dumps(out,indent=2,default=str))
    print("NPPSD_V20_RESULT "+json.dumps({k:v for k,v in out.items() if k!="metadata"},separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
