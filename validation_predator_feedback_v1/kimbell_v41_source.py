"""V41 original Kimbell source structure only."""
import csv,hashlib,io,json,urllib.parse,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from independent_v38_source import get,NS
FILES={"number of neighbours.csv":"5db765e992011c9363ae68fe55ae0fde","response latencies.csv":"13307a0aa9114de392c46c9a0fd3cf86","fish positions - clear.xlsx":"c5df3b77209991765bb2686df9b2563a","fish positions - turbid.xlsx":"3f48d6bdbc3c3cb451620f16ceba0f09"}
def check(name,md5):
    url="https://zenodo.org/records/5009708/files/"+urllib.parse.quote(name)+"?download=1"
    b=get(url);assert hashlib.md5(b).hexdigest()==md5
    q=dict(name=name,bytes=len(b),md5=md5,sha256=hashlib.sha256(b).hexdigest(),status="HASH_VERIFIED")
    if name.endswith(".csv"):
        rows=list(csv.reader(io.StringIO(b.decode("utf-8-sig"))));q.update(n_rows=len(rows),header=rows[0],widths=dict(Counter(len(r) for r in rows)),missing_cells=sum(v.strip() in ("","NA","NaN") for r in rows[1:] for v in r))
        # Only string identifiers, not numeric outcomes.
        q["first_column_nonnumeric_labels"]=sorted({r[0] for r in rows[1:] if r and any(c.isalpha() for c in r[0])})[:100]
        q["column_types"]=[dict(index=i,nonempty=sum(len(r)>i and bool(r[i].strip()) for r in rows[1:]),nonnumeric_labels=sorted({r[i] for r in rows[1:] if len(r)>i and r[i].strip() and any(c.isalpha() for c in r[i])})[:50]) for i in range(len(rows[0]))]
    else:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            assert sum(i.file_size for i in z.infolist())<20*1024**2
            rel={r.get("Id"):r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
            ss=[]
            if "xl/sharedStrings.xml" in z.namelist():ss=["".join(t.text or "" for t in si.findall(".//m:t",NS)) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si",NS)]
            q["sheets"]=[]
            for sh in ET.fromstring(z.read("xl/workbook.xml")).findall(".//m:sheet",NS):
                target=rel[sh.get("{"+NS["r"]+"}id")];path=target.lstrip("/") if target.startswith("/") else "xl/"+target
                root=ET.fromstring(z.read(path));rr=root.findall(".//m:sheetData/m:row",NS)
                strings=[]
                for row in rr[:3]:
                    for c in row.findall("m:c",NS):
                        v=c.find("m:v",NS)
                        if c.get("t")=="s" and v is not None:strings.append([c.get("r"),ss[int(v.text)]])
                        elif c.get("t")=="inlineStr":strings.append([c.get("r"),"".join(t.text or "" for t in c.findall(".//m:t",NS))])
                q["sheets"].append(dict(name=sh.get("name"),rows=len(rr),top_string_labels=strings,widths=dict(Counter(len(row.findall("m:c",NS)) for row in rr))))
    return q
def main():
    out=dict(status="SOURCE_ONLY",no_fit=True,files=[])
    for n,h in FILES.items():
        try:out["files"].append(check(n,h))
        except Exception as e:out["files"].append(dict(name=n,status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300]))
    p=Path("predator_v41_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2))
    print("V41_RECEIPT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
