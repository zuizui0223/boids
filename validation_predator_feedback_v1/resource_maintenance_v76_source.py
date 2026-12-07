"""V76 source-only paired protection and resource-maintenance admission."""
import csv,hashlib,io,json,re,urllib.parse,urllib.error
from collections import Counter
from pathlib import Path
from independent_v38_source import get
MB=1024**2
SPEC={
"Brooker_et_al_RMarkdown_Domestication.Rmd":"46e551ed9c2eb490626a3ee8be72268e",
"CBC2018_PredationExperiment1_data.csv":"6b598f4e59b7f2ebdb8039d21e12ab31",
"CBC2018_PredationExperiment2_data.csv":"c9a2d8300a30cbbd7b86eead68ed233e",
"CBC2018_Observations_data.csv":"50fdf540e2b20066bdb61b1d789b6530",
"CBC2018_Ochrophyta_data.csv":"96d25e5070962452846e192fda84d319",
"CBC2018_FishBodyCondition_data.csv":"dadcf2606b65e2811dacf16742cdee58",
"CBC2018_ExcretionExperiment_data.csv":"3aba9541d299a7c164e15ca7f9a5c5fd",
"CBC2018_SiteFidelity_AM_data.csv":"fd7de54a0ccc848eed6ff75087ca4b65"}
def read(n,h):
    u="https://zenodo.org/records/4210945/files/"+urllib.parse.quote(n)+"?download=1"
    b=get(u,2*MB);assert hashlib.md5(b).hexdigest()==h
    q=dict(status="HASH_VERIFIED",url=u,bytes=len(b),md5=h,sha256=hashlib.sha256(b).hexdigest())
    t=b.decode("utf-8-sig",errors="replace")
    if n.endswith(".Rmd"):
        # Narrative and original code only, no generated output.
        q["documentation_lines"]=[x for x in t.splitlines() if re.search(r"predation experiment|timed observation|body condition|excretion|farm algae|CBC2018_|read.csv|glmm|glm\(|lm\(|random|pair|trial|replicate|time spent|strike|chase|focal|sample|individual",x,re.I)][:180]
    else:
        rows=list(csv.reader(io.StringIO(t,newline="")));header=rows[0]
        q["schema"]=dict(header=header,rows=len(rows)-1,widths=dict(Counter(len(r) for r in rows)),nonempty=[sum(len(r)>i and r[i].strip() not in ("","NA","NaN") for r in rows[1:]) for i in range(len(header))],distinct=[len({r[i] for r in rows[1:] if len(r)>i}) for i in range(len(header))],labels={k:sorted({r[i] for r in rows[1:] if len(r)>i})[:80] for i,k in enumerate(header) if re.search("treat|location|inside|outside|present|swarm|type|site|species|sex|group|day|tank",k,re.I)})
    return q
def main():
    o=dict(status="SOURCE_ONLY",no_fit=True,files={})
    for n,h in SPEC.items():
        try:o["files"][n]=read(n,h)
        except Exception as e:o["files"][n]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
    p=Path("predator_v76_results");p.mkdir(exist_ok=False);(p/"source.json").write_text(json.dumps(o,indent=2,ensure_ascii=False))
    print("V76_RECEIPT "+json.dumps(o,separators=(",",":"),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
