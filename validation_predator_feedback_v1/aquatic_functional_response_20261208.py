"""Aquatic functional response endpoints, original-reference holdout, no prior models rerun."""
import csv,hashlib,io,json,math,subprocess,tempfile,urllib.parse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import mean
from pathlib import Path
from independent_v38_source import get
from shoal_transfer_v45 import fit,summary
ROOT="https://zenodo.org/records/5781790/files/"
FILES={"Portalier_et_al_2021_Predator_Prey_Interactions.csv":"e35d59ce9c3423e942f7325ce803989c","Portalier_et_al_2021_Species_Speeds.csv":"7d190a0a4d972d2d305e6813b0ecfa36","Readme.pdf":"e1b4ebe6eecd246fd8ae415de12b7cbd"}
H="habitat,predator.species,predator.mass.kg,prey.species,prey.mass.kg,predation.trait,trait.value,trait.unit,references,meta.analysis".split(",")
K=["references","habitat","predator.species","prey.species","predator.mass.kg","prey.mass.kg"]
def csvrows(b):
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd)
    assert rd.fieldnames and len(set(rd.fieldnames))==len(rd.fieldnames) and all(None not in x and all(v is not None for v in x.values()) for x in r)
    return rd.fieldnames,r
def download(name,md5):
    b=get(ROOT+urllib.parse.quote(name)+"?download=1",1024**2);assert hashlib.md5(b).hexdigest()==md5
    return b,dict(bytes=len(b),md5=md5,sha256=hashlib.sha256(b).hexdigest())
def n(v):
    x=float(v);assert math.isfinite(x);return x
def panel(rows,traits,units,prob=False):
    a=[];bad=Counter();raw=0
    for r in rows:
        if r["predation.trait"] not in traits:continue
        raw+=1
        if r["trait.unit"] not in units:bad["unit"]+=1;continue
        if r["habitat"] not in ("marine","freshwater") or not r["references"].strip() or not r["predator.species"].strip() or not r["prey.species"].strip():bad["labels"]+=1;continue
        try:
            p,q,y=map(n,(r["predator.mass.kg"],r["prey.mass.kg"],r["trait.value"]))
            assert p>0 and q>0 and (0<=y<=1 if prob else y>0)
        except (ValueError,AssertionError):bad["numeric"]+=1;continue
        a.append((r["references"],y if prob else math.log10(y),dict(marine=float(r["habitat"]=="marine"),pred=math.log10(p),prey=math.log10(q)),r))
    g=sorted({x[0] for x in a});vary=sum(len({x[2]["prey"] for x in a if x[0]==i})>1 for i in g)
    out=dict(raw_trait_rows=raw,admitted=len(a),exclusions=dict(bad),reference_count=len(g),varying_references=vary,reference_rows=dict(Counter(x[0] for x in a)),predator_labels=len({x[3]["predator.species"] for x in a}),prey_labels=len({x[3]["prey.species"] for x in a}),habitats=dict(Counter(x[3]["habitat"] for x in a)),mass_ranges={k:[min(10**x[2][k] for x in a),max(10**x[2][k] for x in a)] for k in ("pred","prey")} if a else {})
    assert raw==len(a)+sum(bad.values())
    if len(g)<8 or vary<5:return dict(out,status="SUPPORT_STOP")
    models={"I":[],"B":["marine","pred"],"BP":["marine","pred","prey"]}
    result={};errors=[]
    for lam in (.001,.01,.1):
        losses={k:{} for k in models};coef={}
        for held in g:
            tr=[x[:3] for x in a if x[0]!=held];te=[x[:3] for x in a if x[0]==held]
            for m,cols in models.items():
                f,b,e=fit(tr,cols,lam);errors.append(e)
                losses[m][held]=mean((f(x)-y)**2 for _,y,x in te)
                if m=="BP":coef[held]=b[-1]
        mse={m:mean(v.values()) for m,v in losses.items()}
        gains={p+"-"+q:summary({h:losses[p][h]-losses[q][h] for h in g}) for p,q in (("I","B"),("B","BP"),("I","BP"))}
        for k,v in gains.items():
            p,q=k.split("-");assert abs(v["mean"]-(mse[p]-mse[q]))<1e-10
        result[str(lam)]=dict(mse=mse,gains=gains,losses=losses,prey_coef=coef)
    z=result["0.01"]["gains"]["B-BP"]
    gate=all(v["gains"]["B-BP"]["mean"]>0 for v in result.values()) and z["positive"]>=math.ceil(2*len(g)/3) and z["omission_range"][0]>0
    return dict(out,status="COMPLETE",gate=gate,results=result,max_solver_residual=max(errors))
def overlap(rows):
    d=defaultdict(Counter)
    for r in rows:d[tuple(r[k] for k in K)][r["predation.trait"]]+=1
    traits=sorted({r["predation.trait"] for r in rows})
    return dict(keys=len(d),trait_keys={t:sum(t in v for v in d.values()) for t in traits},shared={p+"|"+q:dict(keys=sum(p in v and q in v for v in d.values()),both_unique=sum(v[p]==v[q]==1 for v in d.values()),references=len({k[0] for k,v in d.items() if p in v and q in v})) for i,p in enumerate(traits) for q in traits[i+1:]})
def hansen():
    q=dict(status="SOURCE_STOP")
    try:
        u="https://datadryad.org/api/v2/datasets/"+urllib.parse.quote("doi:10.5061/dryad.5x69p8dc9",safe="")
        a=json.loads(get(u));q["title"]=a.get("title");q["identifier"]=a.get("identifier")
        assert a.get("identifier")=="doi:10.5061/dryad.5x69p8dc9"
        v=a["_links"]["stash:version"]["href"];q["version"]=v
        assert v.startswith("/api/v2/versions/")
        files=json.loads(get("https://datadryad.org"+v+"/files"))["_embedded"]["stash:files"]
        q["inventory"]=[dict(path=f.get("path"),size=f.get("size"),digest=f.get("digest"),download=f.get("_links",{}).get("stash:download",{}).get("href")) for f in files]
        name="the_relationship_between_predator_behaviour_and_differences_in_prey.csv"
        f=[x for x in q["inventory"] if x["path"]==name];assert len(f)==1
        x=f[0];assert x["download"].startswith("/api/v2/files/") and x["size"]<=2*1024**2
        b=get("https://datadryad.org"+x["download"],2*1024**2);assert len(b)==x["size"]
        h,r=csvrows(b)
        q.update(status="SOURCE_SCHEMA",sha256=hashlib.sha256(b).hexdigest(),header=h,rows=len(r),missing={k:sum(z[k].strip().lower() in ("","na","nan") for z in r) for k in h})
    except Exception as e:q["error"]=type(e).__name__+": "+str(e)[:250]
    return q
def main():
    f,b,e=fit([("1",1.,{"x":0.}),("2",3.,{"x":1.}),("3",5.,{"x":2.})],["x"],.01);assert abs(f({"x":1.})-3)<1e-9 and b[0]>0
    out=dict(status="SOURCE_STOP",synthetic="PASS",files={})
    with ThreadPoolExecutor(max_workers=2) as pool:
        prior=json.loads(Path(__file__).with_name('aquatic_functional_response_20261208_initial_stop.json').read_text())
        assert prior['hansen']['status']=='SOURCE_STOP' and '401' in prior['hansen']['error']
        out['hansen']=prior['hansen']
        out['hansen']['preserved_without_retry']=True
        try:
            data={}
            for name,md in FILES.items():
                b,meta=download(name,md);data[name]=b;out["files"][name]=meta
            pdf=data["Readme.pdf"]
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/"readme.pdf";p.write_bytes(pdf)
                t=subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True)
            out["readme_definition_excerpt"]=t[:8500]
            h,rows=csvrows(data[next(iter(FILES))]);assert h==H and len(rows)==482
            out.update(source_rows=len(rows),trait_units={t:dict(Counter(x["trait.unit"] for x in rows if x["predation.trait"]==t)) for t in sorted({x["predation.trait"] for x in rows})},endpoint_overlap=overlap(rows))
            sh,sr=csvrows(data["Portalier_et_al_2021_Species_Speeds.csv"]);out["speeds_schema"]=dict(header=sh,rows=len(sr))
            out["status"]="SOURCE_VERIFIED"
            # Only admit documented exact labels/units; do not infer proportions from values.
            out["panels"]={"attack":panel(rows,{"attack.rate"},{"m3.s-1"}),"handling":panel(rows,{"handling.time"},{"s"})}
            out["capture_note"]="No fit unless dimensionless proportion explicitly documented."
            # Unit labels and codebook must explicitly document a dimensionless probability.
            if any("capture probability" in line.lower() and ("dimensionless" in line.lower() or "proportion" in line.lower()) for line in t.splitlines()):
                out["panels"]["capture"]=panel(rows,{"capture.probability","capture.prob"},{"dimensionless","proportion","1"},True)
            out["status"]="COMPLETE_DESCRIPTIVE"
        except Exception as e:out["error"]=type(e).__name__+": "+str(e)[:250]
        assert out["hansen"]["preserved_without_retry"]
    p=Path("predator_aquatic_components_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    compact={k:v for k,v in out.items() if k!="panels"}
    compact["panels"]={k:{**{a:b for a,b in v.items() if a!="results"},"results":{l:{a:b for a,b in z.items() if a!="losses"} for l,z in v.get("results",{}).items()}} for k,v in out.get("panels",{}).items()}
    print("AQUATIC_RESULT "+json.dumps(compact,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
