import csv,io,json,hashlib
from collections import Counter,defaultdict
from pathlib import Path
from afcc_seasonal_v7 import load
h,s=load("AFCC_seasonal_presence.csv");m,t=load("AFCC_measurement_spreadsheet.csv")
def inspect(norm):
    a=defaultdict(list);b=defaultdict(list)
    for i,r in enumerate(s):a[(norm(r[1]),norm(r[2]))].append((i,norm(r[0])))
    for i,r in enumerate(t):b[(norm(r[1]),norm(r[2]))].append((i,norm(r[0])))
    return {"unique_season":len(a),"unique_measurement":len(b),"only_season":[list(x) for x in sorted(set(a)-set(b))],"only_measurement":[list(x) for x in sorted(set(b)-set(a))],"duplicate_season":[list(x) for x,v in a.items() if len(v)>1],"duplicate_measurement":[list(x) for x,v in b.items() if len(v)>1],"location_mismatch":[{"key":list(x),"season":a[x],"measurement":b[x]} for x in sorted(set(a)&set(b)) if [i[1] for i in a[x]]!=[i[1] for i in b[x]]]}
x={"raw":inspect(lambda x:x),"trim":inspect(lambda x:x.strip()),"casefold_trim":inspect(lambda x:x.strip().casefold()),"season_label_counts":dict(Counter(r[1] for r in s)),"measurement_label_counts":dict(Counter(r[1] for r in t))}
Path("afcc_join_diagnostic.json").write_text(json.dumps(x,indent=2,ensure_ascii=False))
print("AFCC_JOIN_DIAGNOSTIC "+json.dumps(x,ensure_ascii=False,separators=(",",":")))
