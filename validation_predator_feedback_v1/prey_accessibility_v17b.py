"""Exact original table layout inspection, no biological scores."""
import io,json,hashlib,csv
from pathlib import Path
from collections import defaultdict,Counter
import openpyxl
from source_v1b import get
from prey_accessibility_v17 import number,schema
def malaysia():
    raw=get("https://api.figshare.com/v2/file/download/47274208",1024**2,50)
    assert len(raw)==23428 and hashlib.sha256(raw).hexdigest()=="6b3983b0811f8e5469deba2e435609bb534d037bac2038db6ab57c7c712faca4"
    w=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    o={}
    for n in ("H1","H2","H3"):
        a=list(w[n].values);g=defaultdict(list)
        rows=[r for r in a[1:] if any(x is not None for x in r)]
        for r in rows:g[str(r[0])].append(r[1:])
        o[n]=dict(header=a[0],rows=len(rows),IDs=len(g),times=dict(Counter(str(r[1]) for r in rows)),per_ID_counts=dict(Counter(len(v) for v in g.values())),invalid_ID=[k for k in g if number(k) is None],non_numeric_or_negative_area=[list(r) for r in rows if number(r[2]) is None or number(r[2])<0],zero_area=sum(number(r[2])==0 for r in rows),first_rows=rows[:8],last_rows=rows[-3:],unique_times_per_ID={k:sorted(str(x[0]) for x in v) for k,v in g.items()})
    return o
def ascension():
    # exact publicly advertised source filename from PMC article supplementary roster.
    u="https://pmc.ncbi.nlm.nih.gov/articles/instance/8285945/bin/pnas.2101325118.sd01.xlsx"
    try:
        raw=get(u,2*1024**2,45)
        if not raw.startswith(b"PK"):return dict(status="NON_XLSX_STOP",url=u,bytes=len(raw))
        return dict(status="VERIFIED_WORKBOOK",url=u,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),**schema(raw,"pnas.2101325118.sd01.xlsx"))
    except Exception as e:return dict(status="SOURCE_STOP",url=u,reason=type(e).__name__+": "+str(e)[:200])
def main():
    o=dict(status="SOURCE_ONLY",malaysia=malaysia(),ascension=ascension())
    Path("prey_accessibility_v17b.json").write_text(json.dumps(o,indent=2,default=str))
    print("V17B_LAYOUT_RESULT "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
