"""V62 source-only MATLAB schema and Mendeley public inventory."""
import hashlib,io,json,math,urllib.parse,urllib.error
from pathlib import Path
from collections import Counter
from independent_v38_source import get
import numpy as np
from scipy.io import loadmat
REPO="schneidmanlab/zebrafishForaging";COMMIT="776a08eba27c30abd6a3a5648901ceb707db6b6a"
FILES={"fish1.mat":(4339706,"51ca8b9e6a79d0a8b28ca9efd5ece13aacf79f89"),"fish3.mat":(10353649,"ee001c99401312339f00af2ed2b30f5d705229fa"),"fish6.mat":(20667327,"139992dbb1850a8408f3ce07777eb22a41f42822")}
def blob(b):return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def fetch(name,size,h):
    u=f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{name}";b=get(u,24*1024**2);assert len(b)==size and blob(b)==h
    return b,u
def mat(name,size,h):
    b,u=fetch(name,size,h);d=loadmat(io.BytesIO(b),squeeze_me=True,struct_as_record=False);a=np.atleast_1d(d["data"]).reshape(-1)
    rows=[]
    for i,x in enumerate(a):
        fields=x._fieldnames;q={"index":i,"fields":fields}
        for k in ("x","y","Speed","flake_xy","flake_app_diss_time","consumption_times","border_x","border_y","flakes_xy_for_sim"):
            if k not in fields:continue
            z=np.asarray(getattr(x,k));v={"shape":list(z.shape),"dtype":str(z.dtype),"finite":int(np.isfinite(z).sum()),"size":int(z.size)}
            if k in ("flake_app_diss_time","consumption_times"):
                ok=z[np.isfinite(z)]
                v.update(integer_count=int((ok==np.floor(ok)).sum()),nonnegative_count=int((ok>=0).sum()),inside_one_based_frame_range=int(((ok>=1)&(ok<=np.asarray(x.x).shape[-1])).sum()))
            q[k]=v
        rows.append(q)
    return dict(status="HASH_VERIFIED",name=name,url=u,bytes=len(b),blob_sha=h,sha256=hashlib.sha256(b).hexdigest(),mat_keys=[k for k in d if not k.startswith("__")],experiments=len(rows),schema=rows)
def mendeley():
    u="https://data.mendeley.com/public-api/datasets/kxr26tcwgf/versions/1"
    # Metadata only: public dataset endpoint. No guessed download path.
    b=get(u,2*1024**2);d=json.loads(b)
    return dict(status="METADATA_VERIFIED",url=u,sha256=hashlib.sha256(b).hexdigest(),metadata=d)
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True,fish={})
    for n,(s,h) in FILES.items():
        try:o["fish"][n]=mat(n,s,h)
        except Exception as e:o["fish"][n]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    try:o["cirillo"]=mendeley()
    except Exception as e:o["cirillo"]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:300])
    p=Path("predator_v62_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    q={**o,"fish":{n:{**v,"schema":v.get("schema",[])[:2],"field_patterns":dict(Counter(str(x["fields"]) for x in v.get("schema",[])))} for n,v in o["fish"].items()}}
    print("V62_RECEIPT "+json.dumps(q,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
