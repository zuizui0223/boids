"""V77c: repair documented NS/ST parsing only. Never execute P2 again."""
import json
from pathlib import Path
import protection_v77 as v
def main():
    rec=json.loads(Path(__file__).with_name("protection_v77b_codebook_receipt.json").read_text())
    assert rec["source_sha256"]==v.SHAR
    assert any("(NS) outside longfin damselfish farm, (ST) within longfin damselfish farm" in x["text"] for x in rec["lines"])
    assert any("(ANM) bag with seawater only, (FM) bag with imitation mysids, (M) bag with live mysids" in x["text"] for x in rec["lines"])
    old=v.hab
    v.hab=lambda s: {"NS":"outside","ST":"inside"}[s] if s in ("NS","ST") else old(s)
    r=v.p1()
    o=dict(status=r["status"],codebook_verified=True,p2_rerun=False,p1=r)
    p=Path("predator_v77c_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False))
    print("V77C_RESULT "+json.dumps(o,separators=(",",":"),ensure_ascii=False,allow_nan=False),flush=True)
if __name__=="__main__":main()
