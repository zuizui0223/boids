"""V69 source-only field contest workbook audit."""
import hashlib,io,json,math,re,zipfile
from pathlib import Path
from collections import Counter
from independent_v38_source import get
from cattano_v39 import sheets
BASE="https://media.springernature.com/original/springer-static/esm/art%3A10.1186%2Fs12862-023-02117-x/MediaObjects/"
FILES={"data":"12862_2023_2117_MOESM3_ESM.xlsx","code":"12862_2023_2117_MOESM2_ESM.txt"}
def run(k,name):
    b=get(BASE+name,4*1024**2);o=dict(status="PUBLISHER_BYTES_HASHED",url=BASE+name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),md5=hashlib.md5(b).hexdigest())
    if k=="code":
        t=b.decode("utf-8-sig",errors="replace");o["code_lines"]=t.splitlines()[:250];return o
    with zipfile.ZipFile(io.BytesIO(b)) as z:assert sum(i.file_size for i in z.infolist())<64*1024**2
    def typ(v):
        try:return "numeric" if math.isfinite(float(v)) else "nonfinite"
        except ValueError:return "text"
    out={}
    for key,(h,r) in sheets(b).items():
        cols=sorted(set(h)|{k for x in r for k in x},key=lambda k:(len(k),k))
        out[key]=dict(header=h,n_rows=len(r),nonempty={c:sum(c in a for a in r) for c in cols},text_labels={c:sorted({a[c] for a in r if c in a and typ(a[c])=="text"})[:30] for c in cols},distinct={c:len({a[c] for a in r if c in a}) for c in cols},widths=dict(Counter(len(a) for a in r)))
    o["sheets"]=out;return o
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True)
    for k,n in FILES.items():
        try:o[k]=run(k,n)
        except Exception as e:o[k]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v69_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V69_RECEIPT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
