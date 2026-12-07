"""V56 fixed annual transfer test using verified Koyama trip/port sources."""
import csv,hashlib,io,json,math,zipfile,xml.etree.ElementTree as ET
from collections import defaultdict,Counter
from pathlib import Path
from statistics import mean
from independent_v38_source import get
from shoal_transfer_v45 import fit,summary
NS={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
YEARS=list(range(2011,2022));LAM=(.001,.01,.1)
EXPECTED=["ring","year","sex","logger attachement method","trip number","maximum distance from the colony (km)","trip duration (h)"]
def load():
    b=get("https://ndownloader.figshare.com/files/44121050",2*1024**2)
    assert len(b)==101954 and hashlib.sha256(b).hexdigest()=="99c8ab4351b803a2c85a2d58244f9e0b09aaa5843a35adb72b5bb06338c6abfc"
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));r=list(rd)
    assert rd.fieldnames==EXPECTED and len(r)==2016
    keys=defaultdict(list);raw=defaultdict(list)
    for x in r:
        y=int(x["year"]);assert y in YEARS and x["ring"].strip() and x["trip number"].strip()
        a,b=(float(x[c]) for c in EXPECTED[-2:]);assert all(math.isfinite(v) and v>0 for v in (a,b))
        z=(math.log(b),math.log(a));keys[y,x["ring"],x["trip number"]].append(z);raw[y].append(z)
    assert len(keys)==2013
    av=lambda z:tuple(mean(x[i] for x in z) for i in (0,1))
    ring=defaultdict(list);ring_raw=defaultdict(list)
    for (y,g,k),v in keys.items():
        ring[y,g].append(av(v));ring_raw[y,g].extend(v)
    annual={y:av([av(v) for (j,g),v in ring.items() if j==y]) for y in YEARS}
    annraw={y:av([av(v) for (j,g),v in ring_raw.items() if j==y]) for y in YEARS}
    pooled={y:av(raw[y]) for y in YEARS}
    audit=dict(raw_rows=len(r),keys=len(keys),duplicate_key_multiplicities=dict(Counter(len(v) for v in keys.values() if len(v)>1)),duplicate_keys_discordant=sum(len(set(v))>1 for v in keys.values()),rows_by_year={y:len(raw[y]) for y in YEARS},rings_by_year={y:sum(j==y for j,g in ring) for y in YEARS})
    b=get("https://ndownloader.figshare.com/files/48090556",4*1024**2)
    assert len(b)==2724504 and hashlib.sha256(b).hexdigest()=="eb706be41f57e4303620a21463561e2b7ab3acbd6b2f0ff89ddbd690d4b65beb"
    with zipfile.ZipFile(io.BytesIO(b)) as z:root=ET.fromstring(z.read("word/document.xml"))
    t=root.find("w:body",NS).findall("w:tbl",NS)[2]
    def vals(r):return ["".join(x.text or "" for x in c.findall(".//w:t",NS)).strip() for c in r.findall("w:tc",NS)]
    rows=[vals(r) for r in t.findall("w:tr",NS)]
    assert rows[:2]==[["Year","common dolphinfish","Japanese anchovy"],["","Akita","Toyama","Fukui","Kyoto","Fukui","Kyoto","Toyama"]] and len(rows)==13
    f={}
    for r in rows[2:]:
        assert len(r)==8
        y=int(r[0]);assert y in YEARS and y not in f
        vv=[None if v=="NA" else float(v.replace(",","")) for v in r[1:]]
        assert all(v is None or math.isfinite(v) and v>=0 for v in vv)
        f[y]=dict(zip(("D_Akita","D_Toyama","D_Fukui","D_Kyoto","A_Fukui","A_Kyoto","A_Toyama"),vv))
    assert set(f)==set(YEARS)
    complete=[c for c in f[YEARS[0]] if all(f[y][c] is not None for y in YEARS)]
    assert set(complete)=={"D_Toyama","D_Fukui","D_Kyoto","A_Kyoto"},complete
    return annual,annraw,pooled,f,audit
def features(f,train,test,ports):
    cols=["A_Kyoto"]+ports
    mu={c:mean(math.log1p(f[y][c]) for y in train) for c in cols}
    sd={c:math.sqrt(mean((math.log1p(f[y][c])-mu[c])**2 for y in train)) for c in cols}
    assert all(s>0 for s in sd.values())
    out={}
    for y in train+test:
        z={c:(math.log1p(f[y][c])-mu[c])/sd[c] for c in cols}
        out[y]=dict(year=y-2016,A=z["A_Kyoto"],D=mean(z[c] for c in ports))
    return out
def run_panel(annual,f,outcome,ports,lam,chrono=False):
    models={"B":["year"],"A":["year","A"],"AD":["year","A","D"]};loss={m:{} for m in models};pred={m:{} for m in models};coeff={}
    test=YEARS[6:] if chrono else YEARS
    for y in test:
        tr=[i for i in YEARS if i<y] if chrono else [i for i in YEARS if i!=y]
        ff=features(f,tr,[y],ports)
        for m,cols in models.items():
            fn,b,e=fit([(str(i),annual[i][outcome],ff[i]) for i in tr],cols,lam)
            z=fn(ff[y]);pred[m][str(y)]=z;loss[m][str(y)]=(z-annual[y][outcome])**2
            if m=="AD":coeff[str(y)]=b[-1]
    contrasts={}
    for a,b in (("B","A"),("A","AD"),("B","AD")):
        z=summary({str(y):loss[a][str(y)]-loss[b][str(y)] for y in test})
        contrasts[a+"-"+b]=z
    return dict(mse={m:mean(v.values()) for m,v in loss.items()},contrasts=contrasts,AD_D_coefficient=coeff,predictions=pred)
def main():
    a,r,p,f,audit=load();ports=["D_Toyama","D_Fukui","D_Kyoto"];panels={}
    for i,o in enumerate(("duration","range")):
        panels[o]={str(l):run_panel(a,f,i,ports,l) for l in LAM}
    q=panels["duration"]["0.01"]["contrasts"]["A-AD"];gate=all(v["contrasts"]["A-AD"]["mean"]>0 for v in panels["duration"].values()) and q["positive"]>=8 and q["omission_range"][0]>0
    out=dict(status="COMPLETE_DESCRIPTIVE",audit=audit,annual={str(y):dict(log_duration=a[y][0],log_range=a[y][1],catch_mass=f[y]) for y in YEARS},primary_gate=gate,panels=panels,chronological={o:run_panel(a,f,i,ports,.01,True) for i,o in enumerate(("duration","range"))},sensitivity={k:{o:run_panel(v,f,i,ports,.01) for i,o in enumerate(("duration","range"))} for k,v in (("allrows_equal_ring",r),("pooled_rows",p))},single_ports={c:{o:run_panel(a,f,i,[c],.01) for i,o in enumerate(("duration","range"))} for c in ports})
    path=Path("predator_v56_results");path.mkdir(exist_ok=False);(path/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    def brief(z):
        return dict(mse=z["mse"],contrasts={k:{a:b for a,b in v.items() if a!="by_group"} for k,v in z["contrasts"].items()},D_coef_positive=sum(v>0 for v in z["AD_D_coefficient"].values()),D_coef_range=[min(z["AD_D_coefficient"].values()),max(z["AD_D_coefficient"].values())])
    short=dict(status=out["status"],audit=audit,primary_gate=gate,panels={k:{l:brief(v) for l,v in p.items()} for k,p in panels.items()},primary_by_year=q["by_group"],chronological={k:brief(v) for k,v in out["chronological"].items()},sensitivity={k:{o:brief(v) for o,v in p.items()} for k,p in out["sensitivity"].items()},single_ports={k:{o:brief(v) for o,v in p.items()} for k,p in out["single_ports"].items()})
    print("V56_RESULT "+json.dumps(short,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
