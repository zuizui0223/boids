"""V53 original-source admission, no biological outcome scores."""
import csv,hashlib,io,json,re,urllib.parse
from pathlib import Path
from collections import Counter
from independent_v38_source import get
ELIFE="https://cdn.elifesciences.org/articles/48429/"
FILES={
"Butterflyfish benthic availability data.csv":"ba193d5b43a48bf983a24292228237a9",
"Butterflyfish feeding data.csv":"c3b952b25e92aa4b72f1a5c9b8405988",
"Butterflyfish movement data.csv":"3478fe8ec11b4e11240af54c2db449cb",
"Coral key for benthic availability data.csv":"db65d86eb032df11af0afb4ad4b525de",
"Coral key for bites data.csv":"eb3ae1d56db4fedb7ba7776248865602",
"Lamont et al code for Figure 4.R":"7b1ae44c1193c3608f7decd891e8b68a",
"Lamont et al code for Figure 5.R":"9aa64dd274a5fcdaa1ff5b4e2f1dceeb",
"Lamont et al code for Figure 6.R":"134f9d6343abf1ae6d3cbb999d8b0841"}
def decode(b):
    try:return b.decode("utf-8-sig")
    except UnicodeDecodeError:return b.decode("cp1252")
def digest(b):
    return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def inspect_csv(b):
    s=decode(b);assert not s.lstrip().startswith("<"),"not CSV"
    rd=csv.reader(io.StringIO(s,newline=""));h=next(rd)
    rows=[r for r in rd if any(v.strip() for v in r)]
    bad=sum(len(r)!=len(h) for r in rows)
    assert bad==0 and len(set(h))==len(h) and rows
    def missing(v):return v.strip().lower() in ("","na","nan","null","n/a")
    cols={}
    for i,k in enumerate(h):
        v=[r[i] for r in rows if not missing(r[i])]
        q=dict(nonmissing=len(v),distinct=len(set(v)))
        if re.search(r"^(experiment|condition|group|treatment|habitat|site|siteid|site_id|day|session|species|action|choice|subject|rat|animal|patchtype|patch_type|coral|coraltype|coral_type)$",k.strip(),re.I) and len(set(v))<=40:
            q["labels"]=dict(sorted(Counter(v).items()))
        cols[k]=q
    return dict(rows=len(rows),header=h,malformed_rows=bad,columns=cols)
def inspect_code(b):
    # Source semantics only: include relevant column/filter/read/aggregation lines.
    s=decode(b)
    return [x[:350] for x in s.splitlines() if re.search(r"read[._]csv|read\.table|group_by|filter\(|subset\(|aggregate\(|merge\(|join\(|patch|travel|trial|harvest|foray",x,re.I)][:80]
def entry(url,md5=None,cap=1024**2):
    q=dict(url=url,status="SOURCE_STOP")
    try:
        b=get(url,cap);q.update(digest(b))
        if md5:assert q["md5"]==md5,"provider MD5 mismatch"
        q["status"]="HASH_VERIFIED" if md5 else "PUBLISHER_BYTES_HASHED"
        if re.search(r"\.csv(?:\?|$)",url,re.I):q["schema"]=inspect_csv(b)
        else:q["source_code_lines"]=inspect_code(b)
    except Exception as e:q.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
    return q
def main():
    out=dict(status="SOURCE_ONLY",no_fit=True)
    try:
        meta=get("https://api.crossref.org/works/10.7554/eLife.48429.005")
        d=json.loads(meta)["message"];out["kane_metadata"]=dict(status="VERIFIED_METADATA",doi=d.get("DOI"),title=d.get("title"),url=d.get("URL"),resource=d.get("resource"),sha256=hashlib.sha256(meta).hexdigest())
    except Exception as e:out["kane_metadata"]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
    out["kane"]={n:entry(ELIFE+n,cap=20*1024**2) for n in ("elife-48429-fig1-data1-v2.csv","elife-48429-code1-v2.r")}
    out["lamont"]={n:entry("https://zenodo.org/records/17408240/files/"+urllib.parse.quote(n)+"?download=1",md5) for n,md5 in FILES.items()}
    p=Path("predator_v53_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False))
    print("V53_RESULT "+json.dumps(out,separators=(",",":"),ensure_ascii=False,allow_nan=False),flush=True)
if __name__=="__main__":main()
