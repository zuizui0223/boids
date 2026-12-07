"""V35 official Zenodo small-source schema gate, no ecological model."""
import csv,hashlib,io,json,re,urllib.request,urllib.error
from pathlib import Path
CAP=2*1024**2
FILES={"README.md":"e6a9c5fb8813030add979f7599fbf408",
       "Prey_captures_summary_Nov_2022.csv":"6cdfd16f74640b07ce4b5e4b5465f159"}
def get(name):
    url="https://zenodo.org/records/8245099/files/"+name+"?download=1"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Boids public data research/1.0"}),timeout=35) as r:
        if r.headers.get("Content-Length") and int(r.headers["Content-Length"])>CAP:raise ValueError("SIZE_CAP")
        b=r.read(CAP+1)
    if len(b)>CAP:raise ValueError("SIZE_CAP")
    if hashlib.md5(b).hexdigest()!=FILES[name]:raise ValueError("MD5_MISMATCH")
    q=dict(name=name,bytes=len(b),md5=FILES[name],sha256=hashlib.sha256(b).hexdigest(),status="HASH_VERIFIED")
    s=b.decode("utf-8-sig")
    if name.endswith(".md"):
        q["readme"]=s
    else:
        rd=csv.DictReader(io.StringIO(s));rows=list(rd);cols=rd.fieldnames or []
        q.update(rows=len(rows),columns=cols,malformed=sum(None in x or any(v is None for v in x.values()) for x in rows),
                 nonempty={k:sum(x.get(k) not in (None,"","NA","NaN","N/A") for x in rows) for k in cols})
        keys=[k for k in cols if re.search(r"(^|[^a-z])(id|bird|year|colony|site|deployment|date|individual)([^a-z]|$)",k,re.I)]
        q["key_candidates"]={k:{"distinct":len({x.get(k) for x in rows if x.get(k) not in (None,"","NA","NaN","N/A")})} for k in keys}
    return q
def main():
    out={"status":"SOURCE_ONLY","no_fit":True,"record":8245099,"files":[]}
    for k in FILES:
        try:out["files"].append(get(k))
        except Exception as e:
            out["files"].append({"name":k,"status":"SOURCE_STOP","error":str(e)[:350]})
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403):break
    p=Path("petrovski_v35_results");p.mkdir(exist_ok=False)
    (p/"receipt.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("V35_RECEIPT "+json.dumps(out,ensure_ascii=False,separators=(",",":")),flush=True)
if __name__=="__main__":main()
