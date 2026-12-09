"""V32b exact supplement schema admission. No biological scores."""
import urllib.request,hashlib,json,csv,io
from collections import Counter
from pathlib import Path
F=[("rsos211171_si_001.R",35320315,658,"1b276ff1d5d5bf227da3ce0d1a24de70"),("rsos211171_si_002.csv",35320318,13257,"db7e4789d6fc40c2e4b2cafaaea26ae7")]
def main():
    out={"status":"SOURCE_ONLY","files":[]}
    for name,i,n,md5 in F:
        rec={"name":name,"file_id":i}
        try:
            with urllib.request.urlopen("https://ndownloader.figshare.com/files/"+str(i),timeout=30) as r:
                b=r.read(n+1)
                rec["http"]=r.status
            assert len(b)==n and hashlib.md5(b).hexdigest()==md5
            rec.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),provider_md5=md5)
            t=b.decode("utf-8-sig")
            if name.endswith(".R"):rec["analysis_code"]=t
            else:
                rows=list(csv.reader(io.StringIO(t)))
                head=rows[0];rec.update(columns=head,rows=len(rows)-1,malformed=sum(len(r)!=len(head) for r in rows[1:]))
                rec["nonempty"]={c:sum(len(r)==len(head) and r[j].strip() not in ("","NA","NaN") for r in rows[1:]) for j,c in enumerate(head)}
                rec["distinct_categorical"]={}
                for j,c in enumerate(head):
                    if any(k in c.lower() for k in ("id","site","colony","species","prey","sex")):
                        v=Counter(r[j] for r in rows[1:] if len(r)==len(head))
                        rec["distinct_categorical"][c]={"n":len(v),"counts":dict(v) if len(v)<=30 else None}
        except Exception as e:rec["stop"]=type(e).__name__+": "+str(e)[:200]
        out["files"].append(rec)
    Path("sutton_v32b_source.json").write_text(json.dumps(out,indent=2))
    print("V32B_SOURCE "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
