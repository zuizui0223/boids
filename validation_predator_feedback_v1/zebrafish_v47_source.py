"""V47: structure only, all archived trial member metadata."""
import hashlib,io,json,zipfile,math,re
from pathlib import Path,PurePosixPath
from collections import Counter
from independent_v38_source import get
SHA="03a754d8e6d9084bd8944540189c65a20d63644063e127bf586feb5c4eacdfe0"
def main():
    b=get("https://zenodo.org/records/1470446/files/data.zip?download=1",75*1024**2)
    assert len(b)==66405345 and hashlib.sha256(b).hexdigest()==SHA
    out=dict(status="SOURCE_SCHEMA_ONLY",no_fit=True,sha256=SHA,files=[])
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert sum(i.file_size for i in z.infolist())<1024**3
        for i in z.infolist():
            p=PurePosixPath(i.filename)
            if i.is_dir() or "__MACOSX" in p.parts or p.name.startswith("._"):continue
            q=dict(path=i.filename,bytes=i.file_size,group_size=None)
            m=re.fullmatch(r"(2|3|5|7|10)AB",p.parent.name)
            if not m:
                # Metadata only, no binary data extraction.
                q["status"]="NONTRIAL";out["files"].append(q);continue
            n=int(m.group(1));q["group_size"]=n
            widths=Counter();rows=0;bad=0;nonfinite=0;sample=None;first_non_numeric=None;numeric_by_col=Counter();zero_by_col=Counter();unit_by_col=Counter();minima={};maxima={}
            try:
                with z.open(i) as f:
                    for raw in f:
                        line=raw.decode("utf-8-sig").strip()
                        if not line:continue
                        fields=re.split(r"[\s,;]+",line)
                        rows+=1;widths[len(fields)]+=1
                        try:v=[float(x) for x in fields]
                        except ValueError:
                            bad+=1
                            if first_non_numeric is None:first_non_numeric=line[:200]
                            continue
                        if not all(math.isfinite(x) for x in v):nonfinite+=1;continue
                        if sample is None:sample=v[:min(10,len(v))]
                        for j,x in enumerate(v):
                            numeric_by_col[j]+=1;zero_by_col[j]+=int(x==0);unit_by_col[j]+=int(0<=x<=1)
                            minima[j]=min(minima.get(j,x),x);maxima[j]=max(maxima.get(j,x),x)
                q.update(status="PARSED",rows=rows,widths=dict(widths),nonnumeric_rows=bad,nonfinite_rows=nonfinite,first_nonnumeric=first_non_numeric,first_numeric_sample_for_format=sample,unit_fraction_by_column={str(j):unit_by_col[j]/v for j,v in numeric_by_col.items()},zero_count_by_column=dict(zero_by_col),min_by_column=minima,max_by_column=maxima)
            except Exception as e:q.update(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:200])
            out["files"].append(q)
    # Preserve detailed schema artifact, log only first per size + support.
    p=Path("predator_v47_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    files=out["files"];grouped={}
    for n in (2,3,5,7,10):
        v=[x for x in files if x["group_size"]==n];good=[x for x in v if x["status"]=="PARSED"]
        grouped[str(n)]=dict(files=len(v),parsed=len(good),rows=sum(x["rows"] for x in good),width_patterns=dict(Counter(str(x["widths"]) for x in good)),nonnumeric_rows=sum(x["nonnumeric_rows"] for x in good),nonfinite_rows=sum(x["nonfinite_rows"] for x in good),examples=good[:1],paths=[x["path"] for x in v])
    print("V47_RECEIPT "+json.dumps(dict(status=out["status"],sha256=SHA,grouped=grouped,nontrial=[x for x in files if x["group_size"] is None]),separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
