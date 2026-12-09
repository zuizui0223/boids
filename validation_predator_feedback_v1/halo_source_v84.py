"""V84 official original table admission, no effect scores."""
import csv,hashlib,io,json,re,html,urllib.parse
from pathlib import Path
from collections import Counter
from independent_v38_source import get
MB=1024**2
SPEC={"vegetation":("987227","https://datadocs.bco-dmo.org/dataset/987227/file/wnL6k81tLVvzQl/987227_v1_kaneohe-bay-halos-vegetation.csv"),"nutrients":("987232","https://datadocs.bco-dmo.org/dataset/987232/file/xoMWlrQhPX425A/987232_v1_kaneohe-bay-halos-nutrients.csv"),"fish":("985611",None),"temperature":("987237",None)}
def fetch(id,url):
    if url is None:
        page=get("https://www.bco-dmo.org/dataset/"+id,2*MB).decode("utf-8",errors="replace")
        links=sorted(set(html.unescape(s) for s in re.findall(r'https://datadocs\.bco-dmo\.org/dataset/'+id+r'/file/[A-Za-z0-9]+/[^"\s<>]+\.csv',page,re.I)))
        primary=[s for s in links if "/"+id+"_v1_" in s]
        if len(primary)!=1:return dict(status="SOURCE_STOP",advertised_csvs=links[:20])
        url=primary[0]
    b=get(url,2*MB);rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd)
    assert rd.fieldnames and rows and all(None not in r for r in rows)
    fields=rd.fieldnames;labels={}
    for k in fields:
        if re.search(r"^date$|^reef$|^year$|^month$|^day$|^transect$|distance|^binnumber$|^quadratsize$|guild|diet|^species$|^family$|^trophic",k,re.I):
            z=sorted({r[k] for r in rows});labels[k]=dict(n=len(z),labels=z[:100])
    missing={k:sum(str(r[k]).strip().lower() in ("","na","nan","nd","null","none") for r in rows) for k in fields}
    support={}
    if "Reef" in fields and "Date" in fields:
        support["reef_dates"]=dict(Counter(r["Reef"]+"|"+r["Date"] for r in rows))
    if all(k in fields for k in ("Reef","Date","Transect","DistanceTransect")):
        z=Counter((r["Reef"],r["Date"],r["Transect"],r["DistanceTransect"]) for r in rows)
        support["transect_distance_keys"]=len(z);support["duplicate_distance_keys"]=sum(v>1 for v in z.values())
    return dict(status="PROVIDER_BYTES_HASHED",url=url,sha256=hashlib.sha256(b).hexdigest(),md5=hashlib.md5(b).hexdigest(),bytes=len(b),rows=len(rows),header=fields,labels=labels,missing=missing,support=support)
def main():
    o=dict(status="SOURCE_ONLY",files={})
    for k,(i,u) in SPEC.items():
        try:o["files"][k]=fetch(i,u)
        except Exception as e:o["files"][k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v84_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V84_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
