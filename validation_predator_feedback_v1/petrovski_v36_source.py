"""V36 source-only, bounded streaming ZIP CSV audit."""
import csv,hashlib,io,json,math,os,re,statistics,urllib.request,zipfile
from pathlib import PurePosixPath,Path
from collections import Counter,defaultdict
URL="https://zenodo.org/records/8245099/files/GI_2016.zip?download=1"
MD5="b43c46c2ff334130de58e9c1ae2b0542"
CAP=35*1024**2; UCAP=768*1024**2
def main():
    with urllib.request.urlopen(URL,timeout=75) as r:
        h=r.headers.get("Content-Length")
        assert not h or int(h)<=CAP
        b=r.read(CAP+1)
    assert len(b)<=CAP and hashlib.md5(b).hexdigest()==MD5
    out=dict(status="SOURCE_SCHEMA_ONLY",no_fit=True,md5=MD5,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        infos=z.infolist()
        assert len(infos)<=3000 and sum(i.file_size for i in infos)<=UCAP
        assert all(not PurePosixPath(i.filename).is_absolute() and ".." not in PurePosixPath(i.filename).parts for i in infos)
        assert len({i.filename for i in infos})==len(infos)
        members=[i for i in infos if not i.is_dir() and i.filename.lower().endswith(".csv") and "__MACOSX" not in PurePosixPath(i.filename).parts and not PurePosixPath(i.filename).name.startswith("._")]
        assert members
        out.update(archive_members=len(infos),uncompressed_bytes=sum(i.file_size for i in infos),non_csv_names=[i.filename for i in infos if not i.is_dir() and i not in members][:60],csv_count=len(members))
        sigs=Counter();total_rows=0;meta=[];labels=defaultdict(Counter);all_bird_dirs=Counter()
        for i in members:
            raw=z.read(i)
            enc="utf-8-sig"
            try:s=raw.decode(enc)
            except UnicodeDecodeError:enc="cp1252";s=raw.decode(enc)
            rd=csv.reader(io.StringIO(s,newline="")); head=next(rd,[])
            if not head:meta.append(dict(path=i.filename,status="EMPTY"));continue
            sig=tuple(head);sigs[sig]+=1
            counts=Counter();missing=Counter();n=0;malformed=0;prev=None;diff=Counter();invalid_time=0
            timecols=[j for j,k in enumerate(head) if re.search(r"(^time|^seconds|^timestamp|^frame)",k.strip(),re.I)]
            ti=timecols[0] if len(timecols)==1 else None
            for row in rd:
                if not row or not any(v.strip() for v in row):continue
                n+=1
                if len(row)!=len(head):malformed+=1;continue
                for j,v in enumerate(row):
                    v=v.strip()
                    if not v:missing[j]+=1;continue
                    counts[j]+=1
                    if re.search(r"behav|prey|conspecific|heterospecific|abundance",head[j],re.I) and not re.search(r"comment|time|duration",head[j],re.I):
                        if len(labels[head[j]])<150 or v in labels[head[j]]:labels[head[j]][v]+=1
                if ti is not None:
                    try:
                        t=float(row[ti]);assert math.isfinite(t)
                        if prev is not None:diff[round(t-prev,6)]+=1
                        prev=t
                    except (ValueError,AssertionError):invalid_time+=1;prev=None
            total_rows+=n;all_bird_dirs[str(PurePosixPath(i.filename).parent)]+=1
            meta.append(dict(path=i.filename,encoding=enc,header=head,rows=n,malformed=malformed,nonempty=[counts[j] for j in range(len(head))],time_column=head[ti] if ti is not None else None,invalid_time=invalid_time,time_diffs=diff.most_common(6),nonpositive_diffs=sum(v for k,v in diff.items() if k<=0),sha256=hashlib.sha256(raw).hexdigest()))
        out.update(total_rows=total_rows,header_signatures=[dict(header=k,n=v) for k,v in sigs.items()],member_dirs=dict(all_bird_dirs),field_values={k:dict(v) for k,v in labels.items()},files=meta)
    p=Path("petrovski_v36_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    brief={k:v for k,v in out.items() if k!="files"}
    brief.update(file_examples=meta[:5],file_row_counts=dict(Counter(x.get("rows",0) for x in meta)),malformed_total=sum(x.get("malformed",0) for x in meta),time_columns=dict(Counter(str(x.get("time_column")) for x in meta)),time_diffs=dict(Counter({})),invalid_time_total=sum(x.get("invalid_time",0) for x in meta),nonpositive_diffs_total=sum(x.get("nonpositive_diffs",0) for x in meta))
    print("V36_RECEIPT "+json.dumps(brief,ensure_ascii=False,separators=(",",":")),flush=True)
if __name__=="__main__":main()
