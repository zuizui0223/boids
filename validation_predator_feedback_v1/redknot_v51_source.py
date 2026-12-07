"""V51 verified source structure, no biological scores."""
import hashlib,io,json,zipfile,urllib.parse,re
from pathlib import Path
from collections import Counter
from independent_v38_source import get
from cattano_v39 import sheets
SPEC={"patches.xlsx":"05aa120e5961d4556856de300f430316","benthos.xlsx":"d7270da5582e8b9ff5150a884b57df2c"}
def audit(name,md5):
    url="https://zenodo.org/records/4997794/files/"+urllib.parse.quote(name)+"?download=1"
    b=get(url,2*1024**2);assert hashlib.md5(b).hexdigest()==md5
    with zipfile.ZipFile(io.BytesIO(b)) as z:assert sum(i.file_size for i in z.infolist())<64*1024**2
    q=dict(status="HASH_VERIFIED",name=name,bytes=len(b),md5=md5,sha256=hashlib.sha256(b).hexdigest(),sheets={})
    for sh,(h,r) in sheets(b).items():
        cols=sorted(set(h)|set(k for row in r for k in row),key=lambda k:(len(k),k))
        item=dict(header=h,n_rows=len(r),nonempty={c:sum(c in x for x in r) for c in cols},distinct={c:len({x[c] for x in r if c in x}) for c in cols},widths=dict(Counter(len(x) for x in r)))
        if len(r)<=100 and re.search(r"readme|description|explanation|legend|column|metadata|variable",sh,re.I):item["documentation_rows"]=r
        q["sheets"][sh]=item
    return q
def main():
    out=dict(status="SOURCE_ONLY",no_fit=True,files={})
    for n,h in SPEC.items():
        try:out["files"][n]=audit(n,h)
        except Exception as e:out["files"][n]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v51_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("V51_RECEIPT "+json.dumps(out,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
