"""New public archerfish source-only inventory."""
import json
from pathlib import Path
from guppy_social_return_source_20261208 import project
def main():
    o=project("7zb2c");o["no_fit"]=True
    p=Path("predator_archerfish_source_results");p.mkdir(exist_ok=False)
    (p/"source.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    print("ARCHERFISH_SOURCE "+json.dumps(o,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
