import json,io,hashlib,collections
from pathlib import Path
import openpyxl
from source_v1b import get
def acquire(fid,n,md5,sha):
    raw=get("https://api.figshare.com/v2/file/download/"+str(fid),5*1024**2)
    assert len(raw)==n and hashlib.md5(raw).hexdigest()==md5 and hashlib.sha256(raw).hexdigest()==sha
    return raw
def main():
    raw=acquire(63783900,185236,"92564cda18673ae76b0bc096c451c276","c19f6e0cc53e85ba3ef88d9c9f8e555bfd323c544ee01a8de288b6387046f08a")
    wb=openpyxl.load_workbook(io.BytesIO(raw),data_only=True,read_only=True)
    rd=[str(x[0]) for x in wb["readme"].iter_rows(values_only=True) if x[0] is not None]
    ee=list(wb["events"].values);h=ee[0];rows=[dict(zip(h,x)) for x in ee[1:] if any(v is not None for v in x)]
    keys=["recording_date","video_id","loc_ID","sample_ID","pred_sp","sequence_number","attack_in_sequence","is_last_atk","sequence_type","centrality_fact","centre_act","success","cap_inter"]
    counts={}
    for k in keys:
        z=collections.Counter(str(x[k]) for x in rows)
        counts[k]={"n_unique":len(z),"values":dict(z.most_common(20)) if k!="cap_inter" else dict(collections.Counter(type(x[k]).__name__ for x in rows))}
    seq=collections.defaultdict(list)
    for row in rows:seq[(str(row["recording_date"]),str(row["video_id"]),str(row["sequence_number"]))].append(row)
    qual={"n_seq_keys":len(seq),"n_repeated":sum(len(x)>1 for x in seq.values()),"duplicate_attack_index":sum(len({r["attack_in_sequence"] for r in x})!=len(x) for x in seq.values()),"species_mixed":sum(len({r["pred_sp"] for r in x})>1 for x in seq.values()),"sites_mixed":sum(len({r["loc_ID"] for r in x})>1 for x in seq.values())}
    c=acquire(63783897,24930,"fb44cd429ec507e6e033d7570792fe04","a7b220f0420ea639ebdbae74fc5ee2bc77591489dbd8ee7bd18a37a81684c3eb").decode("utf-8",errors="replace").splitlines()
    o=dict(status="STRUCTURE_ONLY",rows=len(rows),readme=rd,counts=counts,sequence_quality=qual,author_code=[dict(line=i+1,text=x) for i,x in enumerate(c) if i<230],sha=hashlib.sha256(raw).hexdigest())
    Path("predator_schema_v2.json").write_text(json.dumps(o,indent=2,default=str))
    print("PREDATOR_SCHEMA_RESULT "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
