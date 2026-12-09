"""Source-only sociality chronology audit."""
import csv,hashlib,io,json,re,math
from collections import Counter,defaultdict
from pathlib import Path
from independent_v38_source import get
from guppy_conversion_source_20261208 import load
URL="https://osf.io/download/8xsz4/"
SHA="068ebf99fde092540e6eff260f63e521497f716899a6d48428e6de7df316c848"
CODE="https://osf.io/download/qjp3c/"
CSHA="82f574abfac821e96b33f08a076e04ca25f3654eeee86ea33221beea894304c6"
H=["Social_id","Individual.ID","Batch.ID","Pool","Network","Treatment","Sex","Size.mm","Individual_social_time","agg_performed","disp_performed","har_performed","agg_received","disp_received","har_received"]
def social():
    b=get(URL,1024**2);assert len(b)==68532 and hashlib.sha256(b).hexdigest()==SHA
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd);assert rd.fieldnames==H and len(r)==840 and all(None not in x and all(v is not None for v in x.values()) for x in r)
    return r
def main():
    a=social();b=load();code=get(CODE,1024**2);assert len(code)==94740 and hashlib.sha256(code).hexdigest()==CSHA
    lines=code.decode("utf-8-sig").splitlines()
    keep=set()
    for i,l in enumerate(lines):
        if re.search(r"Data_2019_SNindiv|Session_soc\s*=|Session_soc\[|Individual_social_time|Network\s*==|Social_id|Network\s*%in%",l):
            if i<1510:
                keep.update(range(max(0,i-1),min(len(lines),i+2)))
    sem=[dict(line=i+1,text=lines[i][:400]) for i in sorted(keep)][:180]
    si=defaultdict(set);ti=defaultdict(set)
    for r in a:si[r["Individual.ID"]].add((r["Batch.ID"],r["Pool"],r["Sex"],float(r["Size.mm"])))
    for r in b:ti[r["Individual.ID"]].add((r["Batch.ID"],r["Pool"],r["Sex"],float(r["Size.mm"])))
    vals=[]
    for r in a:
        try: v=float(r["Individual_social_time"]);vals.append(math.isfinite(v) and v>=0 and v<=1)
        except ValueError:vals.append(False)
    o=dict(status="SOURCE_ONLY",social_rows=len(a),individuals=len(si),matching_individual_ids=len(set(si)&set(ti)),key_disagreements=sum(si[k]!=ti[k] for k in set(si)&set(ti)),social_unique_key=len({(r["Individual.ID"],r["Treatment"],r["Network"]) for r in a}),network_treatment_counts=dict(Counter(r["Network"]+"|"+r["Treatment"] for r in a)),labels={k:sorted({r[k] for r in a}) for k in ("Network","Treatment","Sex")},invalid_fraction_values=vals.count(False),per_individual_row_counts=dict(Counter(Counter(r["Individual.ID"] for r in a).values())),code_semantics=sem,no_fit=True)
    p=Path("predator_guppy_social_prospective_source_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("SOCIAL_PROSPECTIVE_SOURCE "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
