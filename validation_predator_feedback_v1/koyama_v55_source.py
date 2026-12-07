"""V55 source structure only, no outcome statistics."""
import csv,hashlib,io,json,math,re,zipfile,xml.etree.ElementTree as ET
from collections import Counter,defaultdict
from pathlib import Path
from independent_v38_source import get
NS={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
def text(el):return "".join(x.text or "" for x in el.findall(".//w:t",NS))
def main():
    b=get("https://ndownloader.figshare.com/files/44121050",2*1024**2);assert len(b)==101954 and hashlib.sha256(b).hexdigest()=="99c8ab4351b803a2c85a2d58244f9e0b09aaa5843a35adb72b5bb06338c6abfc"
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd);assert len(r)==2016
    y=Counter(x["year"] for x in r);rings=defaultdict(set)
    for x in r:rings[x["year"]].add(x["ring"])
    k=[(x["ring"],x["year"],x["trip number"]) for x in r]
    valid=0
    for x in r:
        try:
            a,b=[float(x[c]) for c in ("maximum distance from the colony (km)","trip duration (h)")]
            if all(math.isfinite(z) and z>0 for z in (a,b)):valid+=1
        except ValueError:pass
    trip=dict(rows=len(r),year_counts=dict(y),rings_by_year={a:len(v) for a,v in rings.items()},unique_ring_year_trip=len(set(k)),valid_positive_outcomes=valid,sex=dict(Counter(x["sex"] for x in r)),attachment=dict(Counter(x["logger attachement method"] for x in r)))
    b=get("https://ndownloader.figshare.com/files/48090556",4*1024**2);assert len(b)==2724504 and hashlib.sha256(b).hexdigest()=="eb706be41f57e4303620a21463561e2b7ab3acbd6b2f0ff89ddbd690d4b65beb"
    with zipfile.ZipFile(io.BytesIO(b)) as z:root=ET.fromstring(z.read("word/document.xml"))
    body=root.find("w:body",NS);tables=body.findall("w:tbl",NS);assert len(tables)==9
    t=tables[2];rows=t.findall("w:tr",NS)
    def cells(row):
        a=[]
        for c in row.findall("w:tc",NS):
            span=c.find("w:tcPr/w:gridSpan",NS);vm=c.find("w:tcPr/w:vMerge",NS)
            a.append(dict(value=text(c),span=int(span.get("{"+NS["w"]+"}val","1")) if span is not None else 1,vmerge=vm.get("{"+NS["w"]+"}val","continue") if vm is not None else None))
        return a
    heads=[cells(r) for r in rows[:2]];data=[cells(r) for r in rows[2:]]
    children=list(body);idx=children.index(t);near=[text(el) for el in children[max(0,idx-4):idx+3] if el.tag.endswith("}p")]
    def isnum(v):
        try:return math.isfinite(float(v.replace(",","").strip()))
        except ValueError:return False
    summary=dict(n_rows=len(rows),headers=heads,widths=dict(Counter(len(a) for a in data)),year_labels=[a[0]["value"] for a in data],columns=[dict(index=i,nonempty=sum(len(a)>i and bool(a[i]["value"].strip()) for a in data),non_numeric=sorted({a[i]["value"] for a in data if len(a)>i and a[i]["value"].strip() and not isnum(a[i]["value"])})) for i in range(1,max(map(len,data)))],nearby_paragraphs=near)
    o=dict(status="SOURCE_ONLY",trip=trip,fish_table=summary)
    p=Path("predator_v55_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V55_RECEIPT "+json.dumps(o,ensure_ascii=False,separators=(",",":")),flush=True)
if __name__=="__main__":main()
