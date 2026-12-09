import csv,io,json,hashlib,math
from pathlib import Path
from collections import Counter
from source_v1b import get
def main():
    raw=get("https://api.figshare.com/v2/file/download/68623528",1024**2,50)
    assert len(raw)==28520 and hashlib.md5(raw).hexdigest()=="54e7426ed8245e7d622e4dda9a73417e"
    try:s=raw.decode("utf-8-sig");enc="utf-8-sig"
    except UnicodeDecodeError:s=raw.decode("cp1252");enc="cp1252"
    d=csv.Sniffer().sniff(s[:10000],delimiters=",;\t")
    a=list(csv.DictReader(io.StringIO(s),dialect=d));assert a and all(None not in r for r in a)
    h=list(a[0]);categories={}
    for k in h:
        q=Counter(r[k] for r in a);categories[k]=dict(unique=len(q),missing=sum(q[x] for x in ("","NA","NaN","nan","None")),frequent=q.most_common(12))
    o=dict(status="SOURCE_STRUCTURE_ONLY",file=68623528,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),md5=hashlib.md5(raw).hexdigest(),encoding=enc,delimiter=d.delimiter,rows=len(a),headers=h,fields=categories,first_rows=a[:4])
    Path("radar_source_v15b.json").write_text(json.dumps(o,indent=2))
    print("RADAR_SOURCE_V15B_RESULT "+json.dumps(o,separators=(",",":")),flush=True)
if __name__=="__main__":main()
