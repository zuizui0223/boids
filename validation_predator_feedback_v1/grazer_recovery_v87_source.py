"""V87 source schema audit, no response summaries."""
import csv,hashlib,io,json,re,html,zipfile
from collections import Counter
from pathlib import Path
from independent_v38_source import get
from cattano_v39 import sheets
MB=1024**2
U="https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0078969.s004&type=supplementary"
def digest(b):return dict(bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def elahi():
    b=get(U,8*MB)
    with zipfile.ZipFile(io.BytesIO(b)) as z:assert sum(x.file_size for x in z.infolist())<=64*MB
    out={}
    for key,(h,r) in sheets(b).items():
        cols=sorted(set(h)|{k for x in r for k in x},key=lambda k:(len(k),k))
        labels={}
        for k in cols:
            name=h.get(k,"")
            if re.search("date|time|site|transect|quadrat|treat|remov|year|month|period|pair|id|group",name,re.I):
                a=sorted({x[k] for x in r if k in x});labels[k]=dict(n=len(a),labels=a[:100])
        out[key]=dict(header=h,rows=len(r),nonempty={k:sum(k in x for x in r) for k in cols},labels=labels,first_row_text={k:v for k,v in (r[0] if r else {}).items() if not re.fullmatch(r"[-+]?[0-9.]+",v)})
    return dict(status="PUBLISHER_BYTES_HASHED",url=U,**digest(b),sheets=out)
def moorea():
    url="https://www.bco-dmo.org/dataset/1000908"
    page=get(url,2*MB).decode("utf-8",errors="replace")
    links=sorted(set(html.unescape(x) for x in re.findall(r'https://datadocs\.bco-dmo\.org/dataset/1000908/file/[A-Za-z0-9]+/[^"\s<>]+\.csv',page,re.I)))
    if len(links)!=1:return dict(status="SOURCE_STOP",advertised_csvs=links)
    b=get(links[0],8*MB);rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd);assert rd.fieldnames and rows and all(None not in r for r in rows)
    labels={k:dict(n=len(z),labels=z[:100]) for k in rd.fieldnames if re.search("date|time|block|plot|trt|treat|sample",k,re.I) for z in [sorted({r[k] for r in rows})]}
    return dict(status="PROVIDER_BYTES_HASHED",url=links[0],**digest(b),header=rd.fieldnames,rows=len(rows),labels=labels)
def main():
    o=dict(status="SOURCE_ONLY",files={})
    for name,f in (("elahi",elahi),("moorea",moorea)):
        try:o["files"][name]=f()
        except Exception as e:o["files"][name]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
    p=Path("predator_v87_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V87_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
