"""V74 paired behavior contrasts, and optional distance-table source inventory."""
import csv,hashlib,io,json,math,re
from collections import Counter,defaultdict
from statistics import mean
from pathlib import Path
from independent_v38_source import get
FILES={"behavior":("https://datadocs.bco-dmo.org/dataset/653031/file/JEE1nGBuBrkjY9/DamselAttackBehavior.csv","a7f5fb956e6cd2d8f8f0df7bba213c9a7278e0b27521bbf8ecb8017a5b2cc595",6797),"attack":("https://datadocs.bco-dmo.org/dataset/653159/file/1VVMox8SEk36O5/TreatAttackNumber.csv","959b21eb2190c56b29c3c4d9c3288c802c12e19489e6420c77ba079b1051952d",7453)}
BEH=("charge","nip","butt","continuous_attack")
TREAT=("surgeon","grunt","grouper","lionfish","control")
def norm(x):return re.sub(r"[^a-z0-9]","",x.lower())
def treat(x):
    n=norm(x)
    groups={"surgeon":{"surgeon","surgeonfish","oceansurgeonfish","acanthurusbahianus","abahianus"},"grunt":{"grunt","whitegrunt","haemulonplumierii","hplumierii"},"grouper":{"grouper","coney","coneygrouper","cephalopholisfulva","cfulva"},"lionfish":{"lionfish","redlionfish","invasivelionfish","pteroisvolitans","pvolitans","pacificredlionfish"},"control":{"control","empty","emptybottle","emptybottlecontrol","bottlecontrol"}}
    for k,v in groups.items():
        if n in v:return k
    raise ValueError("unknown treatment "+repr(x))
def read(name):
    u,h,s=FILES[name];b=get(u,1024**2);assert len(b)==s and hashlib.sha256(b).hexdigest()==h
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd);assert len(r)==200
    return r
def binary(x):
    n=float(x);assert n in (0,1);return int(n)
def index(rows,fields):
    out={}
    for r in rows:
        loc=r["location"];assert loc in ("Bahamas","Caymans")
        k=(loc,r["damsel_number"],treat(r["bottle_treatment"]));assert k not in out and r["damsel_number"].strip()
        d={a:binary(r[a]) for a in fields}
        d.update(lat=float(r["lat"]),lon=float(r["lon"]))
        if "habitat" in r:d["habitat"]=r["habitat"]
        out[k]=d
    groups=defaultdict(set)
    for loc,id,t in out:groups[loc,id].add(t)
    assert len(groups)==40 and Counter(loc for loc,id in groups)=={"Bahamas":20,"Caymans":20}
    assert all(v==set(TREAT) for v in groups.values())
    return out
def describe(v):
    a=list(v.values());loo=[mean(a[:i]+a[i+1:]) for i in range(len(a))] if len(a)>1 else []
    return dict(n=len(a),mean=mean(a) if a else None,positive=sum(x>0 for x in a),negative=sum(x<0 for x in a),zero=sum(x==0 for x in a),omission_range=[min(loo),max(loo)] if loo else None,by_fish=v)
def contrast(residents,B,a,b,field,conditional):
    out={}
    for loc in ("Bahamas","Caymans"):
        v={};joint=Counter()
        for l,i in residents:
            if l!=loc:continue
            p,q=B[l,i,a],B[l,i,b]
            if conditional and not(p["any_behavior"] and q["any_behavior"]):continue
            x,y=p[field],q[field];v[i]=x-y;joint[str(x)+str(y)]+=1
        out[loc]=dict(describe(v),paired_cells=dict(joint))
    avail=[q["mean"] for q in out.values() if q["mean"] is not None]
    out["equal_island_mean"]=mean(avail) if len(avail)==2 else None
    return out
def analyze():
    r=read("behavior");s=read("attack")
    labels={k:sorted({x["bottle_treatment"] for x in v}) for k,v in (("behavior",r),("attack",s))}
    try:B=index(r,BEH);A=index(s,("attack",))
    except Exception as e:return dict(status="SUPPORT_STOP",labels=labels,error=type(e).__name__+": "+str(e))
    assert set(A)==set(B)
    residents=sorted(set((l,i) for l,i,t in B));mismatch=[];geo=[]
    for k,v in B.items():
        v["any_behavior"]=int(any(v[x] for x in BEH))
        a=A[k]
        if abs(v["lat"]-a["lat"])>1e-8 or abs(v["lon"]-a["lon"])>1e-8:geo.append(list(k))
        if v["any_behavior"]!=a["attack"]:mismatch.append(dict(key=k,any_behavior=v["any_behavior"],attack=a["attack"]))
    marg={}
    for loc in ("Bahamas","Caymans"):
        marg[loc]={}
        for t in TREAT:
            q=[B[l,i,t] for l,i in residents if l==loc]
            marg[loc][t]=dict(n=len(q),**{f:sum(v[f] for v in q) for f in ("any_behavior",)+BEH})
    comparisons={}
    for t in ("grunt","grouper","lionfish","control"):
        for f in ("any_behavior",)+BEH:
            for cond in ((False,) if f=="any_behavior" else (False,True)):
                comparisons[t+"_"+f+("_conditional" if cond else "_all")]=contrast(residents,B,"surgeon",t,f,cond)
    primary=comparisons["grunt_continuous_attack_conditional"]
    gate=all(primary[l]["n"]>=8 and primary[l]["mean"]>0 and primary[l]["omission_range"][0]>0 for l in ("Bahamas","Caymans"))
    return dict(status="COMPLETE_DESCRIPTIVE",labels=labels,residents=len(residents),marginal=marg,geo_mismatch=geo,binary_mismatch=mismatch,companion_concordance=not(geo or mismatch),comparisons=comparisons,primary_gate=gate)
def legacy():
    u="https://www.bco-dmo.org/dataset/3992";page=get(u,2*1024**2).decode("utf-8",errors="replace")
    links=sorted(set(re.findall(r'https://datadocs\.bco-dmo\.org/dataset/3992/file/[A-Za-z0-9]+/[^"\s<>]+\.csv',page,re.I)))
    if len(links)!=1:return dict(status="SOURCE_STOP",links=links)
    b=get(links[0],2*1024**2);rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd)
    return dict(status="PROVIDER_BYTES_HASHED",url=links[0],sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),header=rd.fieldnames,rows=len(rows),label_columns={f:sorted({r[f] for r in rows if r[f] is not None})[:100] for f in rd.fieldnames if re.search("treatment|site|location|habitat",f,re.I)})
def main():
    o=dict(analysis=analyze())
    try:o["legacy_distance"]=legacy()
    except Exception as e:o["legacy_distance"]=dict(status="SOURCE_STOP",error=type(e).__name__+": "+str(e)[:250])
    p=Path("predator_v74_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False))
    q=o["analysis"];compact={k:v for k,v in q.items() if k!="comparisons"}
    if "comparisons" in q:compact["comparisons"]={k:{l:{a:b for a,b in x.items() if a!="by_fish"} if isinstance(x,dict) else x for l,x in z.items()} for k,z in q["comparisons"].items()}
    print("V74_RESULT "+json.dumps(dict(analysis=compact,legacy_distance=o["legacy_distance"]),separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
