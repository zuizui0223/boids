"""Raw delimiter/header layout diagnostic. No outcome scoring."""
import hashlib,json,csv,io
from pathlib import Path
from collections import Counter
from source_v1b import get
def main():
    b=get("https://api.figshare.com/v2/file/download/68623528",1024**2,50);assert len(b)==28520 and hashlib.sha256(b).hexdigest()=="b6efee264f0bbdf5cd9a3ffc0576a295340c822dc49ad9991d29f32363f0a908"
    s=b.decode("utf-8-sig");lines=s.splitlines()
    out=dict(status="STRUCTURE_ONLY",bytes=len(b),lines=len(lines),first_lines=[repr(l)[:1200] for l in lines[:20]],last_lines=[repr(l)[:800] for l in lines[-4:]],widths={d:dict(Counter(len(r) for r in csv.reader(io.StringIO(s),delimiter=d))) for d in (",",";","\t")})
    Path("radar_layout_v15c.json").write_text(json.dumps(out,indent=2))
    print("RADAR_LAYOUT_RESULT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
