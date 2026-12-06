"""Macro structural admission and published global record vocabulary."""
import csv,json,hashlib,io
from pathlib import Path
from collections import Counter
from source_v1b import get
import openpyxl
def source():
    raw=get("https://api.figshare.com/v2/file/download/42747025",2*1024**2)
    assert len(raw)==1135601 and hashlib.sha256(raw).hexdigest()=="c76ac6a97040fdd54ab26b75518c5d6135dec3a7dc3a11a83f36213d13069932"
    # preserve author CSV exactly; only encoding decoding and whitespace trim.
    for enc in ("utf-8-sig","cp1252"):
        try:s=raw.decode(enc);break
        except UnicodeDecodeError:continue
    rr=list(csv.DictReader(io.StringIO(s)));assert len(rr)==2103
    assert all(None not in row for row in rr)
    return rr
def main():
    rr=source();cols=["habitat","realm","class_ds","order_ds","diet_ds","diet_rs","disturbance"]
    a=dict(rows=len(rr),columns=list(rr[0]),categories={k:dict(Counter(str(r[k]).strip() for r in rr)) for k in cols},unique={k:len({str(r[k]).strip() for r in rr if str(r[k]).strip() not in ("","NA","None")}) for k in ("PDF","source","doi","citation","disturbing_sp","responding_sp","country-US state-province","coordinates")},example_source_ids=[{k:rr[i][k] for k in ("PDF","Year","source","doi","citation")} for i in range(3)])
    print("GLOBAL_SCHEMA "+json.dumps(a,separators=(",",":"),ensure_ascii=False),flush=True)
    # original Hauraki table is 5.872MB; explicit 6MiB cap, within prior 15MB total.
    try:
        raw=get("https://api.figshare.com/v2/file/download/67960253",6*1024**2,60)
        assert len(raw)==5872041 and hashlib.md5(raw).hexdigest()=="7465a15dfdfe238a2faac733bb007bbb"
        wb=openpyxl.load_workbook(io.BytesIO(raw),data_only=True,read_only=True)
        nz=dict(status="VERIFIED",id=67960253,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),sheets=[dict(name=w.title,max_row=w.max_row,max_column=w.max_column,header=list(next(w.iter_rows(values_only=True)))[:100]) for w in wb])
    except Exception as e:nz=dict(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250])
    print("NZ_SCHEMA "+json.dumps(nz,default=str,separators=(",",":")),flush=True)
    Path("macro_schema_v6.json").write_text(json.dumps(dict(global_source=a,new_zealand=nz),indent=2,ensure_ascii=False,default=str))
if __name__=="__main__":main()
