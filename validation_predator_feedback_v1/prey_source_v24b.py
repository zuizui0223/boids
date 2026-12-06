"""Read one client bundle explicitly advertised by the admitted public data page."""
import json,hashlib
from pathlib import Path
from prey_source_v24 import get,MB
URL="https://data.mendeley.com/datasets/bundle.js?c2c2cda645a5424c6f37"
def main():
    out=Path("prey_source_v24b_artifact");out.mkdir(exist_ok=True)
    try:
        b=get(URL,5*MB)
        (out/"mendeley_page_bundle.js").write_bytes(b)
        r=dict(status="PUBLIC_PAGE_CLIENT_METADATA_ONLY",url=URL,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),no_script_execution=True,no_ecological_scores=True)
    except Exception as e:r=dict(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:250])
    (out/"receipt.json").write_text(json.dumps(r,indent=2))
    print("PREY_SOURCE_V24B "+json.dumps(r),flush=True)
if __name__=="__main__":main()
