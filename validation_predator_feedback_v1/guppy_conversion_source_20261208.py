"""Audit 2019 source labels and trial consistency, no biological effect scores."""
import csv,io,json,hashlib,re
from collections import Counter,defaultdict
from pathlib import Path
from independent_v38_source import get
URL="https://osf.io/download/6tmbq/"
SHA="9bc469ddac7f3a083b71bece6de8dad140d99a579aa74dff40693e0778f15c63"
CODE="https://osf.io/download/qjp3c/"
CSHA="82f574abfac821e96b33f08a076e04ca25f3654eeee86ea33221beea894304c6"
HEADER=["Observation.ID","PROBLEM","Pool","Batch.ID","Groupsize","Date","Day","Treatment","Session","Trial_nr","Zone","Total.fish","Any.bite","Total.fish.bite","Individual.ID","Sex","Size.mm","Presence","Arrival.Rank","Bite"]
def load():
    b=get(URL,5*1024**2);assert len(b)==3457196 and hashlib.sha256(b).hexdigest()==SHA
    r=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(r)
    assert r.fieldnames==HEADER and len(rows)==33481 and all(None not in x and all(v is not None for v in x.values()) for x in rows)
    return rows
def main():
    rows=load();c=get(CODE,1024**2);assert hashlib.sha256(c).hexdigest()==CSHA
    lines=c.decode("utf-8-sig").splitlines()
    code=[]
    for i,v in enumerate(lines):
        if re.search(r"PROBLEM|Data_2019_Trials|Arrival\.Rank|Total\.fish\.bite|Any\.bite|Presence\s*==|Bite\s*==|Treatment\s*==",v):
            code.append(dict(line=i+1,text=v[:500]))
    groups=defaultdict(list)
    for r in rows:groups[r["Observation.ID"]].append(r)
    keys=["PROBLEM","Pool","Batch.ID","Groupsize","Date","Day","Treatment","Session","Trial_nr","Zone"]
    o=dict(status="SOURCE_ONLY",no_fit=True,sha256=SHA,code_sha256=CSHA,rows=len(rows),trials=len(groups),individuals=len({x["Individual.ID"] for x in rows}),batches=len({x["Batch.ID"] for x in rows}),pools=len({x["Pool"] for x in rows}),labels={k:sorted({x[k] for x in rows}) for k in ("Treatment","PROBLEM","Presence","Bite","Groupsize","Session","Sex","Day")},trial_metadata_conflicts={k:sum(len({x[k] for x in a})!=1 for a in groups.values()) for k in keys},duplicate_trial_individual=len(rows)-len({(x["Observation.ID"],x["Individual.ID"]) for x in rows}),membership_count_distribution=dict(Counter(str(len(a)) for a in groups.values())),group_size_disagreements=sum(len(a)!=int(float(a[0]["Groupsize"])) for a in groups.values()),trial_counts_by_treatment_problem=dict(Counter("|".join((a[0]["Treatment"],a[0]["PROBLEM"])) for a in groups.values())),code_semantics=code[:180])
    p=Path("predator_guppy_conversion_source_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("GUPPY_CONVERSION_SOURCE "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
