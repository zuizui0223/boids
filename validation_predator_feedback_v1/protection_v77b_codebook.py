"""V77b source codebook resolution only; no response scoring."""
import json,re
from pathlib import Path
from protection_v77 import raw,RMD,SHAR
def main():
    t=raw(RMD,SHAR);a=t.splitlines();start=next(i for i,x in enumerate(a) if x.strip()=="## 4. Predation experiment 1");end=next(i for i,x in enumerate(a[start+1:],start+1) if x.strip()=="## 5. Predation experiment 2")
    lines=[]
    for i,x in enumerate(a[start:end],start+1):
        if re.search(r"Habitat:|Treatment:|\bNS\b|\bST\b|\bANM\b|\bFM\b",x,re.I):lines.append(dict(line=i,text=x))
    o=dict(status="CODEBOOK_ONLY",source_sha256=SHAR,lines=lines)
    p=Path("predator_v77b_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False));print("V77B_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
