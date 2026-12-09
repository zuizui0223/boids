"""V40 official Dryad advertised file gate; no outcome scores."""
import csv,hashlib,io,json,urllib.request,urllib.error
from pathlib import Path
from independent_v38_source import get
FILES=[(1404194,"README_for_Li_et_al_data.txt",5318,"0be9929f79d7902c0cd02294ec85dc5ca464337f55434d60a878663ac66aa32c"),(1404193,"Li_et_al_Exp1_rivulus_attack.csv",2134,"1c7e261efb0eada988198fcbc29aaac255477092beee0a828fe31e4b91f306d2")]
def main():
    out=dict(status="SOURCE_ONLY",no_fit=True,files=[])
    for id,name,size,sha in FILES:
        try:
            url=f"https://datadryad.org/api/v2/files/{id}/download"
            b=get(url,65536);assert len(b)==size and hashlib.sha256(b).hexdigest()==sha
            q=dict(id=id,name=name,bytes=size,sha256=sha,status="HASH_VERIFIED")
            s=b.decode("utf-8-sig")
            if name.endswith(".txt"):q["readme"]=s
            else:
                rd=csv.DictReader(io.StringIO(s));rows=list(rd);cols=rd.fieldnames
                q.update(rows=len(rows),columns=cols,malformed=sum(None in r or any(v is None for v in r.values()) for r in rows),nonempty={k:sum(r.get(k) not in ("",None,"NA") for r in rows) for k in cols})
            out["files"].append(q)
        except Exception as e:
            out["files"].append(dict(id=id,name=name,status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:200]))
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    p=Path("predator_v40_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("V40_RESULT "+json.dumps(out,ensure_ascii=False,separators=(",",":")),flush=True)
if __name__=="__main__":main()
