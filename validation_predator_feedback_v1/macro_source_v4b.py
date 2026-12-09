"""Macro source v4b: documented original Dataverse representation and publisher link lookup."""
import json,io,hashlib,csv,re,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
import xlrd
from macro_source_v4 import get,j,verified,collection
MB=1024**2
BASE="https://dataverse.harvard.edu/api/access/datafile/"
def salmon():
    # Exact original bytes and official provider hashes frozen in v4 roster.
    files=[(5857000,"USA_FRI_Catch_1956-1991.xls",2645504,"5d021914894aa654b30fab653b77c70f",False),(5856999,"USA_FRI_Specimen1956-1978.csv",9160607,"b20c7194739a8d0a237c3159da64f0b0",True),(5856998,"USA_FRI_Specimen1980-1991.csv",692675,"1bdd3785f19f8910251d6ad07e142e70",True),(5856976,"Predator Data Preparation.R",7034,"726aa02f63044669f2a10cdfdd50e0df",False)]
    out=[]
    for fid,name,n,md,orig in files:
        try:
            raw=get(BASE+str(fid)+("?format=original" if orig else ""),10*MB,60);sha=verified(raw,n,"md5",md)
            o=dict(id=fid,name=name,bytes=n,sha256=sha,md5=md,status="VERIFIED",original=orig)
            if name.endswith(".xls"):
                wb=xlrd.open_workbook(file_contents=raw,on_demand=True)
                o["sheets"]=[dict(name=s.name,rows=s.nrows,cols=s.ncols,headers=s.row_values(0) if s.nrows else []) for s in wb.sheets()]
            elif name.endswith(".csv"):
                reader=csv.reader(io.StringIO(raw.decode("utf-8-sig",errors="replace")));h=next(reader);counts=Counter();q=0
                for row in reader:
                    q+=1;counts[len(row)]+=1
                o.update(headers=h,rows=q,column_counts=dict(counts))
            else:o["author_code"]=raw.decode("utf-8-sig",errors="replace").splitlines()
        except Exception as e:o=dict(id=fid,name=name,status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:200])
        out.append(o)
        print("SALMON_ORIGINAL "+json.dumps(o,separators=(",",":"),default=str),flush=True)
    return out
def davis():
    links=[]
    for url in ("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13670079/fullTextXML","https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1098/rstb.2025.0198&format=json"):
        try:
            raw=get(url,5*MB,40);s=raw.decode("utf-8",errors="replace");ids=sorted(set(re.findall(r"10\.6084/m9\.figshare\.c\.(\d+)",s)))
            links.append(dict(url=url,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),collection_ids=ids))
            if "fullTextXML" in url and len(ids)==1:
                return dict(lookup=links,data=collection(int(ids[0])))
        except Exception as e:links.append(dict(url=url,reason=type(e).__name__+": "+str(e)[:200]))
    return dict(status="NO_EXACT_COLLECTION_RESOLVED",lookup=links)
def main():
    o=dict(status="STRUCTURE_ONLY",salmon=salmon(),davis=davis())
    Path("macro_source_v4b.json").write_text(json.dumps(o,indent=2,default=str))
    print("MACRO_V4B_RESULT "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
