"""V70b exact join diagnostic only."""
import hashlib,json,math
from collections import Counter
from pathlib import Path
from independent_v38_source import get
from cattano_v39 import sheets
URL="https://media.springernature.com/original/springer-static/esm/art%3A10.1186%2Fs12862-023-02117-x/MediaObjects/12862_2023_2117_MOESM3_ESM.xlsx"
SHA="8872084feefd77350a0ee41fb1d03e98cc9aad159e692d8d8fdfe01ffee84331"
def main():
    b=get(URL,4*1024**2);assert len(b)==28389 and hashlib.sha256(b).hexdigest()==SHA
    sh=sheets(b);a=sh["Sheet 6"][1][1:];c=sh["Sheet 7"][1][1:]
    assert len(a)==55 and len(c)==18
    a={r["A"]:r for r in a};c={r["A"]:r for r in c};assert len(a)==55 and len(c)==18 and set(c)<set(a)
    counts=Counter();mismatches=[];audit=[]
    for k,r in sorted(c.items()):
        q=a[k];dif={}
        for x,y,field in (("B","B","year"),("C","C","season"),("E","D","value"),("G","E","workers")):
            av,bv=q[x],r[y]
            if (float(av)!=float(bv)) if field=="workers" else (av!=bv):
                counts[field]+=1;dif[field]=[av,bv]
        w,g,ng=[float(r[x]) for x in "EFG"];ratio=float(r["H"]);er=abs(ratio-g/w) if w>0 else None
        audit.append(dict(id=k,worker_count_matches=w==float(q["G"]),positive_grapplers=g>0,denominator_matches=g+ng==w,ratio_error=er))
        if dif:mismatches.append(dict(id=k,fields=dif))
    o=dict(status="SOURCE_JOIN_STOP" if mismatches else "JOIN_MATCH",pairs=55,escalated_pairs=18,shared_ids=18,field_mismatches=dict(counts),mismatches=mismatches,sheet7_internal=audit,primary_v70_scores_computed=False)
    p=Path("predator_v70b_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("V70B_RESULT "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
