"""V81 source structure only; no biological scores."""
import csv,hashlib,io,json,re,math
from collections import Counter
from pathlib import Path
from independent_v38_source import get
SPEC={
"tidepool":("https://datadocs.bco-dmo.org/file/LAAGpKZFmzMKEr/seaweed_NH4.csv","c4f62d02805d24df0ad29c5654e6b492"),
"galapagos":("https://datadocs.bco-dmo.org/dataset/894169/file/wnLxGQ5TgXVzw8/894169_v2_algal_ash-free_dry_weights.csv",None)}
def audit(u,h):
    b=get(u,2*1024**2)
    md5=hashlib.md5(b).hexdigest()
    if h:assert md5==h,(md5,h)
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd)
    assert rd.fieldnames and r and all(None not in x for x in r)
    labels={}
    for k in rd.fieldnames:
        if re.search("species|treat|nutrient|cage|grazer|date|season|trial|year|pool|station|sample|rep|site|day|month|time|period|phase",k,re.I) and not re.search("weight|biomass|mass|pcent|percent|d15n|cover",k,re.I):
            z=sorted({x[k] for x in r});labels[k]=dict(n_unique=len(z),labels=z[:120])
    return dict(status="HASH_VERIFIED" if h else "PROVIDER_BYTES_HASHED",url=u,bytes=len(b),md5=md5,sha256=hashlib.sha256(b).hexdigest(),rows=len(r),header=rd.fieldnames,labels=labels,missing={k:sum(str(x[k]).strip().lower() in ("","na","nan","nd","none","null") for x in r) for k in rd.fieldnames})
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True,files={})
    for k,(u,h) in SPEC.items():
        try:o["files"][k]=audit(u,h)
        except Exception as e:o["files"][k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v81_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V81_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
