"""Official global source acquisition, no outcome scoring."""
import json
from pathlib import Path
from macro_source_v4 import article
def main():
    x=article(22580416)
    assert x["id"]==22580416
    o=dict(status="SOURCE_GATE_ONLY",article=x)
    Path("global_disturbance_source_v5.json").write_text(json.dumps(o,indent=2,default=str))
    print("GLOBAL_DISTURBANCE_SOURCE "+json.dumps(o,separators=(",",":"),default=str),flush=True)
if __name__=="__main__":main()
