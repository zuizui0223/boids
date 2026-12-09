"""Exact author-code chronology excerpt, no new outcomes."""
import hashlib,json
from independent_v38_source import get
from guppy_social_prospective_source_20261209 import CODE,CSHA
from pathlib import Path
def main():
    b=get(CODE,1024**2);assert hashlib.sha256(b).hexdigest()==CSHA
    l=b.decode("utf-8-sig").splitlines()
    x=dict(status="SOURCE_ONLY",lines=[dict(line=i+1,text=l[i]) for i in list(range(195,225))+list(range(255,300))+list(range(1310,1400))])
    p=Path("predator_guppy_chronology_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(x,indent=2))
    print("GUPPY_CHRONOLOGY "+json.dumps(x,separators=(",",":")),flush=True)
if __name__=="__main__":main()
