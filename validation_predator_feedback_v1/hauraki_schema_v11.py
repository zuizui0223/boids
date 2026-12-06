"""Pinned Hauraki source audit: event/scan keys, species vocabulary, measurement and support."""
import io,json,hashlib,math,datetime
from collections import Counter,defaultdict
from pathlib import Path
import openpyxl
from source_v1b import get
SHA="d0b1654327527abae84edfbf80251056d6c08e7403dfa4fc1323ea17efd8d567"
def workbook():
    raw=get("https://api.figshare.com/v2/file/download/67960253",6*1024**2,90)
    assert len(raw)==5872041 and hashlib.sha256(raw).hexdigest()==SHA and hashlib.md5(raw).hexdigest()=="7465a15dfdfe238a2faac733bb007bbb"
    return openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
def s(x):return str(x).strip() if x is not None else ""
def table(wb,name):
    it=wb[name].values;h=list(next(it));rows=[list(r) for r in it if any(x is not None for x in r)]
    return h,rows
def num(x):
    try:
        z=float(x);return z if math.isfinite(z) else None
    except (TypeError,ValueError):return None
def main():
    wb=workbook();h,rows=table(wb,"ClusterDATA");assert len(rows)==179 and len({s(r[0]) for r in rows})==179
    codes={s(r[0]) for r in rows}
    hh,sp=table(wb,"All_Spp_Names")
    o=dict(status="SOURCE_STRUCTURE_ONLY",sha256=SHA,cluster=dict(headers=h,rows=len(rows),unique_codes=len(codes),numeric_support={s(k):dict(numeric=sum(num(r[i]) is not None for r in rows),nonnegative=sum(num(r[i]) is not None and num(r[i])>=0 for r in rows),missing=sum(not s(r[i]) for r in rows),other=Counter(s(r[i]) for r in rows if s(r[i]) and num(r[i]) is None).most_common(10)) for i,k in enumerate(h) if i>0}),species_names=dict(header=hh,rows=sp),sheets={})
    for n in ("MASTER (values only)","Master_Data (raw)","Behaviours","C3 - Total critters","R Data","Total indivs","raw lat long","RAW t0,t1...","other_notes","Association SOCPROG","Factors - by taxa","Factors - by diet"):
        h,r=table(wb,n);idx=h.index("Code") if "Code" in h else h.index("Name") if n=="Association SOCPROG" else None
        d=dict(header=h,rows=len(r),duplicate_headers={k:v for k,v in Counter(s(k) for k in h if s(k)).items() if v>1})
        if idx is not None:
            counts=Counter(s(x[idx]) for x in r if s(x[idx]))
            d.update(unique_code_count=len(counts),matched_cluster=len(codes&set(counts)),unmatched_cluster=sorted(codes-set(counts)),extra_codes=sorted(set(counts)-codes)[:30],scans_per_code=Counter(counts[k] for k in codes&set(counts)))
            selected=[x for x in r if s(x[idx]) in codes]
            d["matched_rows"]=len(selected)
            # Metadata and numeric availability only; not group outcome associations.
            cols=[k for k in ("Date","Month","boat","work_up_number","Season","Season(Warm_Cold)","Duration","time","t0 in minutes (m)","NEW_DD_Latitude","NEW_DD_Longitude","Boat_present","Boat_driving_through","Dolphins_present?","Gannets_Present") if k in h]
            d["metadata"]={k:dict(nonblank=sum(bool(s(x[h.index(k)])) for x in selected),unique=len({s(x[h.index(k)]) for x in selected}),examples=Counter(s(x[h.index(k)]) for x in selected).most_common(8)) for k in cols}
            d["per_event_metadata_conflicts"]={k:sum(len({s(x[h.index(k)]) for x in selected if s(x[idx])==e and s(x[h.index(k)])})>1 for e in codes) for k in cols if k in ("Date","Month","boat","Season","Season(Warm_Cold)")}
            d["sample_metadata_rows"]=[{k:s(x[h.index(k)]) for k in cols+["Code"] if k in h} for x in selected[:3]]
            d["nonblank_numeric"]={s(k):dict(numeric=sum(num(x[i]) is not None for x in selected),nonblank=sum(bool(s(x[i])) for x in selected)) for i,k in enumerate(h) if s(k).endswith(("_total","_foraging","_feeding")) and h.count(k)==1}
        else:d["sample_rows"]=r[:4]
        o["sheets"][n]=d
    Path("hauraki_schema_v11.json").write_text(json.dumps(o,indent=2,default=str))
    print("HAURAKI_SCHEMA_RESULT "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
