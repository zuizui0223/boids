"""V67 source event schemas and observation identifier audit only."""
import csv,hashlib,io,json,math,re,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from independent_v38_source import get
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def main():
    b=get("https://ndownloader.figshare.com/files/52200668",2*1024**2);assert len(b)==1199308 and hashlib.sha256(b).hexdigest()=="2c1ef8c65f2e426c2d64bc3ec966e9ea92814fb59a3e931915456a66ba836de3"
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd);assert rd.fieldnames==["Observation.id","Subject","Behavior","Behavior.type","Time"] and len(rows)==25452
    ids=sorted({r["Observation.id"] for r in rows});sub=sorted({r["Subject"] for r in rows});beh=sorted({r["Behavior"] for r in rows});typ=sorted({r["Behavior.type"] for r in rows})
    bad=0
    for r in rows:
        try:v=float(r["Time"]);assert math.isfinite(v) and v>=0
        except Exception:bad+=1
    x=get("https://ndownloader.figshare.com/files/55772687",1024**2);assert len(x)==9337 and hashlib.sha256(x).hexdigest()=="2b2043bd625cc6fe4fe188e3eb227cae21602a3b0a2d6170820518fc4c2cedd4"
    with zipfile.ZipFile(io.BytesIO(x)) as z:
        ss=[]
        if "xl/sharedStrings.xml" in z.namelist():ss=["".join(t.text or "" for t in s.findall(".//m:t",NS)) for s in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si",NS)]
        root=ET.fromstring(z.read("xl/worksheets/sheet1.xml"));strings=[]
        for c in root.findall(".//m:sheetData/m:row/m:c",NS):
            v=c.find("m:v",NS)
            if c.get("t")=="s" and v is not None:strings.append([c.get("r"),ss[int(v.text)]])
            elif c.get("t")=="inlineStr":strings.append([c.get("r"),"".join(t.text or "" for t in c.findall(".//m:t",NS))])
    o=dict(status="SOURCE_ONLY",rows=len(rows),n_observations=len(ids),observation_ids=ids,subjects=sub,behaviors=beh,behavior_types=typ,invalid_time_rows=bad,rank_sheet_strings=strings)
    p=Path("predator_v67_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V67_RECEIPT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
