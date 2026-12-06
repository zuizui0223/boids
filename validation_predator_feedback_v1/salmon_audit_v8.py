"""Pinned North Pacific salmon input audit; no fitted ecological outcomes."""
import csv,io,json,hashlib,math
from collections import Counter,defaultdict
from pathlib import Path
import xlrd
from source_v1b import get
BASE="https://dataverse.harvard.edu/api/access/datafile/"
FILES=[(5857000,2645504,"5d021914894aa654b30fab653b77c70f","ec14ae6afb9d4003146035a7856b06318f66231a5f1273d8d8b05fcae41d16b2",False),(5856999,9160607,"b20c7194739a8d0a237c3159da64f0b0","bb729f1c835436800d01d06d8ace385022ba86bcf30bd4cc7d840e17091d905d",True),(5856998,692675,"1bdd3785f19f8910251d6ad07e142e70","5b65a289d01c6356951e3cd89e64fc5665236c2f6c0c0e3287716f38cd7f96fa",True)]
CORRECTIONS={201:"1957FRIA018",213:"1957FRIA030",436:"1957FRIR052",465:"1957FRIR081",2355:"1965FRIC030",2125:"1964FRIC064",2512:"1965FRIX066"}
COUNTS=["Sockeye_total","Chum_total","Pink_total","Coho_total","Chinook_total","Steelhead_total","Juv_Sockeye","Juv_Chum","Juv_pink","Juv_coho","Juv_chinook","Juv_steelhead"]
def num(x):
    try:
        z=float(x);return z if math.isfinite(z) else None
    except (TypeError,ValueError):return None
def s(x):return str(x).strip() if x is not None else ""
def canonical(x):
    v=num(x);return v if v is not None else s(x)
def raw_sources():
    raw=[]
    for fid,n,md,sha,orig in FILES:
        b=get(BASE+str(fid)+("?format=original" if orig else ""),10*1024**2,90)
        assert len(b)==n and hashlib.md5(b).hexdigest()==md and hashlib.sha256(b).hexdigest()==sha
        raw.append(b)
    w=xlrd.open_workbook(file_contents=raw[0]);ws=w.sheet_by_name("FRICatchEffort1956_1991");h=ws.row_values(0)
    catch=[{k:v for k,v in zip(h,ws.row_values(i)) if k} for i in range(1,ws.nrows)]
    metadata=[w.sheet_by_name("Metadata").row_values(i) for i in range(w.sheet_by_name("Metadata").nrows)]
    fish=[]
    for data,n in zip(raw[1:],[64783,4639]):
        rr=list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))));assert len(rr)==n and all(None not in x for x in rr)
        fish+=rr
    assert len(catch)==4765 and len(fish)==69422
    return catch,fish,metadata
def corrected(catch):
    ct=Counter(s(x["ID_code"]) for x in catch);rep=[]
    for i,new in CORRECTIONS.items():
        old=s(catch[i-1]["ID_code"]);rep.append(dict(row=i,old=old,new=new,old_count=ct[old],new_count=ct[new]))
        assert ct[old]>=2 and ct[new]==0,(i,old,new)
        catch[i-1]["ID_code"]=new
    return rep
def main():
    catch,fish,metadata=raw_sources();before=Counter(s(x["ID_code"]) for x in catch);rep=corrected(catch)
    ct=Counter(s(x["ID_code"]) for x in catch);dup={k:v for k,v in ct.items() if v!=1};m={s(x["ID_code"]):x for x in catch if ct[s(x["ID_code"])]==1 and s(x["ID_code"])}
    rawcnt=Counter(s(x["ID_code"]) for x in fish)
    fields=["Year","Month","Day","Gear","Area","Hemisphere","Lat_deg","Lat_min","Long_deg","Long_min"]
    mismatch=Counter();statuses=Counter();species=Counter();inj=Counter();supported=Counter();yearct=Counter();areas=Counter();setids=set();baseids=set();sec=[];codes=defaultdict(Counter);missfields=Counter();ratios=Counter()
    for x in fish:
        k=s(x["ID_code"]);y=m.get(k)
        if y is None:statuses["UNMATCHED_OR_AMBIGUOUS"]+=1;continue
        statuses["JOINED"]+=1
        for f in fields:
            if canonical(x[f])!=canonical(y[f]):mismatch[f]+=1
        if s(x["Gear"])!="Purse_seine" or s(y["Gear"])!="Purse_seine" or s(y["Haul_Effectivness"])!="1_Excellent":continue
        statuses["PURSE_EXCELLENT"]+=1;baseids.add(k);species[s(x["Species"])]+=1;inj[s(x["Injury"])]+=1
        for f in ("Sex","Ocean_age","Maturity","Exam_location"):codes[f][s(x[f])]+=1
        for f in ("Set_time","Hemisphere","Area","Effort","Tow_time_minutes","Mammals"):codes[f][s(y[f])]+=1
        z=num(y["Secchi_meters"])
        if z is not None and z>0:
            statuses["SECCHI_POSITIVE"]+=1;setids.add(k);sec.append(z);supported[s(x["Species"])]+=1;yearct[s(y["Year"])]+=1;areas[s(y["Area"])]+=1
            if s(x["Injury"]) in ("","0","1","Unknown_predator_wound"):statuses["SECCHI_AUTHOR_OUTCOME"]+=1
            if s(x["Injury"]) in ("0","1","Unknown_predator_wound"):statuses["SECCHI_EXPLICIT_OUTCOME"]+=1
            for f in COUNTS+["Lat_deg","Lat_min","Long_deg","Long_min","Sea_surface_temp_C","Set_time"]:
                if num(y[f]) is None:missfields[f]+=1
            vals=[num(y[f]) for f in COUNTS]
            if all(v is not None and v>=0 and v==int(v) for v in vals):
                if rawcnt[k]>sum(vals):ratios["SUBSAMPLED_GT_TOTAL"]+=1
                else:ratios["SUBSAMPLED_LE_TOTAL"]+=1
            else:ratios["INCOMPLETE_CATCH_COUNTS"]+=1
    out=dict(status="SOURCE_ONLY",metadata=metadata,raw_rows=dict(catch=len(catch),fish=len(fish)),duplicate_ids_before={k:v for k,v in before.items() if v!=1},documented_corrections=rep,duplicate_ids_after=dup,unmatched_fish_ids=sorted(set(rawcnt)-set(m)),join_mismatch_rows=dict(mismatch),status_counts=dict(statuses),eligible_species=dict(species),injury_codes=dict(inj),secchi_species=dict(supported),secchi_year_counts=dict(yearct),secchi_area_counts=dict(areas),eligible_sets=len(baseids),secchi_sets=len(setids),secchi_range=[min(sec),max(sec)] if sec else None,category_counts={k:dict(v.most_common(30)) for k,v in codes.items()},secchi_missing_numeric=dict(missfields),secchi_catch_sample_ratio_rows=dict(ratios))
    Path("salmon_audit_v8.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("SALMON_AUDIT_RESULT "+json.dumps(out,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
