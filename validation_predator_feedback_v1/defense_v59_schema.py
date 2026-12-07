"""V59 dog variable and key audit, no response contrasts."""
import hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from independent_v38_source import get
from cattano_v39 import sheets
URL="https://phaidra.vetmeduni.ac.at/api/object/o%3A3909/download"
SHA="7430b69719f1a26cd6c5867382670b82cef59549af911d78bf1488472a9598bd"
def main():
    b=get(URL,2*1024**2);assert len(b)==751949 and hashlib.sha256(b).hexdigest()==SHA
    sh=sheets(b);docs=sh["Description of variables"][1];scan=sh["Per scan values - Model 5,6"][1];ind=sh["Individual values - Model 1,2,3"][1]
    keys=[(x["A"],x["B"]) for x in scan];ik=[(x["Y"],x["Z"],x["A"]) for x in ind]
    dates=defaultdict(list)
    for x in scan:dates[x["A"]].append(x["B"])
    out=dict(status="SOURCE_ONLY",sha256=SHA,documentation=docs,scan_rows=len(scan),scan_unique=len(set(keys)),individual_rows=len(ind),individual_unique=len(set(ik)),scan_labels={d:sorted(v,key=lambda x:float(x)) for d,v in dates.items()},individual_activity_labels=sorted({x["B"] for x in ind}),feeding_main_labels=sorted({x["AM"] for x in ind}),scan_non_numeric_tokens={sh["Per scan values - Model 5,6"][0][c]:sorted({x[c] for x in scan if not finite(x[c])}) for c in "CDEFGHIJKLMNOP"},individual_scan_keys_match=all((x["Y"],x["Z"]) in set(keys) for x in ind))
    p=Path("predator_v59_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print("V59_RECEIPT "+json.dumps(out,separators=(",",":"),ensure_ascii=False),flush=True)
def finite(s):
    try:return math.isfinite(float(s))
    except ValueError:return False
if __name__=="__main__":main()
