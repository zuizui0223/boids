"""V30c: exact PWS observation CSV + new independent NZ study source admission.
No ecological fit; no row-level raw data output. Verify public source identity.
"""
import pws_v30b_admission as src
import csv,io,hashlib,json,re,zipfile
from pathlib import Path
from collections import Counter
from datetime import date,datetime
def bird():
    item=src.js(src.BASE+"item/66da077dd34eef5af66d5445?format=json")
    files=src.clean_files(item)
    exact=[f for f in files if f["name"]=="marineBirdMammal_survey_princeWilliamSound.csv"]
    assert len(exact)==1
    f=exact[0]; assert f["size"]==6736335 and f["checksum"]["value"]=="40c5394650817eaf1a2523859b416ec8"
    raw=src.get(f["downloadUri"],12*1024**2)
    assert len(raw)==f["size"] and hashlib.md5(raw).hexdigest()==f["checksum"]["value"]
    profile=src.inspect_csv(raw,f["name"])
    s=raw.decode(profile["encoding"])
    rr=csv.DictReader(io.StringIO(s))
    cols={x.strip().lower():x for x in rr.fieldnames}
    need=["date","time","data_type","trip_ident","trans_id"]
    out={"profile":profile,"provider_md5_verified":True,"sha256":hashlib.sha256(raw).hexdigest()}
    if not set(need)<=set(cols):
        out["date_gate"]="STOP: exact fields absent";return out
    dates=Counter(); dtypes=Counter();trips=set();transects=set();ambiguous=Counter(); bad=0
    for r in rr:
        if None in r or any(r[x] is None for x in rr.fieldnames):bad+=1;continue
        def val(k):return str(r[cols[k]] or "").strip()
        d=val("date"); parsed=None
        # ISO/year-first only, or unambiguous M/D vs D/M. Do not guess.
        for fmt in ("%Y-%m-%d","%Y/%m/%d","%Y%m%d"):
            try: parsed=datetime.strptime(d,fmt).date();break
            except ValueError:pass
        if parsed is None:
            candidates=set()
            for fmt in ("%m/%d/%Y","%d/%m/%Y"):
                try:candidates.add(datetime.strptime(d,fmt).date())
                except ValueError:pass
            if len(candidates)==1:parsed=next(iter(candidates))
        if parsed is None:ambiguous[d[:30]]+=1
        else:dates[parsed.isoformat()]+=1
        dtypes[val("data_type")]+=1
        if val("trip_ident"):trips.add(val("trip_ident"))
        if val("trip_ident") and val("trans_id"):transects.add((val("trip_ident"),val("trans_id")))
    months=Counter()
    for d,n in dates.items():months[d[:7]]+=n
    out.update(date_gate="YEAR-FIRST OR UNAMBIGUOUS ONLY",parsed_dates=len(dates),date_min=min(dates,default=None),date_max=max(dates,default=None),year_month_row_counts=dict(sorted(months.items())),unresolved_date_rows=sum(ambiguous.values()),unresolved_date_examples=ambiguous.most_common(5),data_type_counts=dict(dtypes),nonempty_trip_labels=len(trips),nonempty_trip_transect_pairs=len(transects),malformed_rows=bad)
    return out
def nz():
    url="https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0217013.s002&type=supplementary"
    b=src.get(url,40*1024**2)
    out={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"source_url":url,"profiles":[]}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        out["members"]=[{"name":x.filename,"bytes":x.file_size} for x in z.infolist() if not x.is_dir()]
        for x in z.infolist():
            if x.is_dir() or x.filename.startswith("__MACOSX/") or "/._" in x.filename or x.file_size>24*1024**2:continue
            if re.search(r"\.(csv|tsv|txt)$",x.filename,re.I):
                raw=z.read(x)
                out["profiles"].append({"member_sha256":hashlib.sha256(raw).hexdigest(),**src.attempt(lambda:src.inspect_csv(raw,x.filename))})
    return out
def main():
    out={"status":"SOURCE_ONLY","birds":src.attempt(bird),"nz":src.attempt(nz),"no_biological_fit":True,"requests":src.requests}
    Path("pws_nz_v30c_admission.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("V30C_RECEIPT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__": main()
