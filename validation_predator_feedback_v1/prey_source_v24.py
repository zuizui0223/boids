"""Bounded public source admission; no ecological effect estimation."""
import csv,hashlib,html,io,json,re,urllib.request,urllib.parse,urllib.error
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
OUT=Path("prey_source_v24_artifact")
MB=1024**2
ALLOWED={"data README.txt","final_fig1dat.csv","final_fig3dat.csv","final_movedat.csv","final_reltoselfdat.csv","final_sizedat.csv"}
def get(url,cap=3*MB):
    if urllib.parse.urlsplit(url).scheme!="https":raise ValueError("HTTPS_REQUIRED")
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Boids public data research/1.0","Accept":"*/*"}),timeout=60) as r:
        n=r.headers.get("Content-Length")
        if n and int(n)>cap:raise ValueError("SIZE_CAP")
        b=r.read(cap+1)
        if len(b)>cap:raise ValueError("SIZE_CAP")
        return b
def sha(b):return hashlib.sha256(b).hexdigest()
def keep(name,b):
    dest=OUT/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
    return dict(name=name,bytes=len(b),sha256=sha(b))
def schema(b,name):
    if not name.lower().endswith(".csv"):return {}
    s=b.decode("utf-8-sig")
    rows=list(csv.DictReader(io.StringIO(s)))
    fields=list(rows[0]) if rows else []
    out=dict(rows=len(rows),columns=fields)
    idcols=[c for c in fields if re.search(r"pike|trial|attack|attempt|id|experiment|session|survey|date|time|station|transect",c,re.I)]
    out["key_candidates"]={c:dict(nonempty=sum(x[c] not in ("","NA","NaN") for x in rows),unique=len({x[c] for x in rows if x[c] not in ("","NA","NaN")}),examples=sorted({x[c] for x in rows if x[c] not in ("","NA","NaN")})[:8]) for c in idcols}
    return out
def dictionaries(v):
    if isinstance(v,dict):
        yield v
        for x in v.values():yield from dictionaries(x)
    elif isinstance(v,list):
        for x in v:yield from dictionaries(x)
def strings(v):
    if isinstance(v,str):yield v
    elif isinstance(v,dict):
        for x in v.values():yield from strings(x)
    elif isinstance(v,list):
        for x in v:yield from strings(x)
def mendeley():
    url="https://data.mendeley.com/datasets/bszk9ztryp/1"
    raw=get(url);s=raw.decode("utf-8")
    assert "bszk9ztryp" in s and ("Predator" in s or "predator" in s)
    out=dict(status="PUBLIC_PAGE_VERIFIED",source=url,page=keep("mendeley_public_page.html",raw),parsed_states=[],advertised_files=[],downloads=[])
    states=[]
    for match in re.finditer(r"<script([^>]*)>(.*?)</script>",s,re.S|re.I):
        attrs,txt=match.groups()
        if re.search(r'application/(?:ld\+)?json|__NEXT_DATA__',attrs):
            try:states.append(json.loads(html.unescape(txt)))
            except json.JSONDecodeError:pass
        for m in re.finditer(r"(?:window\.)?(?:INITIAL_STATE|__INITIAL_STATE__|__PRELOADED_STATE__)\s*=\s*",txt):
            try:states.append(json.JSONDecoder().raw_decode(txt[m.end():])[0])
            except json.JSONDecodeError:pass
    out["parsed_states"]=[type(x).__name__ for x in states]
    candidates={}
    for state in states:
        for d in dictionaries(state):
            names=[d.get(k) for k in ("name","filename","file_name","path","title")]
            names=[n for n in names if isinstance(n,str) and n in ALLOWED]
            if names:candidates[names[0]]=d
    for name,d in candidates.items():
        out["advertised_files"].append(dict(name=name,metadata=d))
        urls=sorted(set(x.replace("\\/","/") for x in strings(d) if x.startswith("https://")))
        # Download only an explicitly labelled file URL, not arbitrary page or API links.
        fav=[]
        for z in dictionaries(d):
            for k,v in z.items():
                if k in ("download_url","downloadUrl","downloadUri","contentUrl") and isinstance(v,str) and v.startswith("https://"):fav.append(v)
        if len(set(fav))!=1:
            out["downloads"].append(dict(name=name,status="NO_UNIQUE_ADVERTISED_DOWNLOAD",urls=urls));continue
        u=fav[0]
        try:
            b=get(u);q=keep("mendeley/"+name,b);q.update(schema(b,name));q["status"]="DOWNLOADED";q["url"]=u
            for z in dictionaries(d):
                for k,v in z.items():
                    if k in ("sha256","sha256_hash") and isinstance(v,str) and re.fullmatch("[0-9a-fA-F]{64}",v):assert sha(b)==v.lower()
                    if k in ("md5","md5_hash") and isinstance(v,str) and re.fullmatch("[0-9a-fA-F]{32}",v):assert hashlib.md5(b).hexdigest()==v.lower()
            out["downloads"].append(q)
        except Exception as e:
            out["downloads"].append(dict(name=name,status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    out["filename_context"]=[]
    if not candidates:
        for name in sorted(ALLOWED):
            p=s.find(name)
            if p>=0:out["filename_context"].append(dict(name=name,context=s[max(0,p-200):p+800]))
    return out
def cook():
    prev=json.loads((ROOT/"paired_prey_v18_receipt.json").read_text())
    child=next(c for c in prev["cook_inlet"]["children"] if c["id"]=="66216789d34e7eb9eb7f95de")
    out=dict(id=child["id"],title=child["title"],files=[])
    for f in child["files"]:
        if not f["name"].endswith((".csv",".xml")):continue
        try:
            b=get(f["url"]);assert len(b)==f["size"]
            assert hashlib.md5(b).hexdigest()==f["checksum"]["value"]
            q=keep("cook_inlet/"+f["name"],b);q.update(schema(b,f["name"]));q["status"]="VERIFIED";q["md5"]=hashlib.md5(b).hexdigest()
            out["files"].append(q)
        except Exception as e:
            out["files"].append(dict(name=f["name"],status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    return out
def main():
    OUT.mkdir(exist_ok=True)
    out=dict(status="SOURCE_SCHEMA_ONLY",no_ecological_scores=True)
    for key,fun in (("pike_shiner",mendeley),("cook_inlet",cook)):
        try:out[key]=fun()
        except Exception as e:out[key]=dict(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
    (OUT/"prey_source_v24.json").write_text(json.dumps(out,indent=2))
    print("PREY_SOURCE_V24 "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
