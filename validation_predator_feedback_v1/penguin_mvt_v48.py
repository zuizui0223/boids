"""V48 new landmark analysis of original verified camera annotation states."""
import csv,hashlib,io,json,math,zipfile
from pathlib import Path,PurePosixPath
from collections import Counter,defaultdict
from statistics import mean
from independent_v38_source import get
from shoal_transfer_v45 import fit,summary
SHA="bed1af1d67a0bca565aaffb5989049197d08cc5dbbb7a2dac0b9c9e7e1debedb"
HDR=["Time","Water column behaviour","Prey present","Prey abundance","Foraging behavior","Cons/Hetero","Cons/Hetero abundance","Comments"]
D="Diving (D)";DE="Descending (DE)";AS="Ascending (AS)";H="Handling (H)"
MODELS={"B":["desc","prior_duration","cycle"],"BL":["desc","prior_duration","cycle","L"],"BH":["desc","prior_duration","cycle","H"],"BLH":["desc","prior_duration","cycle","L","H"]}
PAIRS=[("BL","BLH"),("B","BL"),("B","BH"),("BH","BLH"),("B","BLH")]
def process(rows,bird,path,out,audit):
    t=[];w=[];f=[]
    for r in rows:
        assert len(r)==8
        q=float(r[0]);v=round(q*100);assert math.isfinite(q) and abs(q*100-v)<1e-5
        t.append(v);w.append(r[1].strip());f.append(r[4].strip())
    n=len(t);audit["frames"]+=n
    cuts=[0]+[i for i in range(1,n) if not 0<t[i]-t[i-1]<=6]+[n]
    for lo,hi in zip(cuts,cuts[1:]):
        if hi<=lo:continue
        audit["segments"]+=1
        starts=[lo]+[i for i in range(lo+1,hi) if w[i]!=w[i-1]]+[hi]
        previous=None
        for k in range(len(starts)-1):
            a,b=starts[k:k+2]
            if w[a]!=D:continue
            audit["D_runs"]+=1
            if k<2 or w[starts[k-1]]!=DE or b>=hi or w[b]!=AS:
                audit["incomplete_D"]+=1;previous=None;continue
            de=starts[k-1];dur=(t[b]-t[a])/100
            full=sum(f[i]==H and (i>lo and f[i-1]!=H) for i in range(a,b))
            early=sum(f[i]==H and (i>lo and f[i-1]!=H) for i in range(a,b) if t[i]<t[a]+500)
            now=dict(de=t[de],dur=dur,count=full)
            audit["complete_D"]+=1
            if previous is None:audit["no_previous_complete_D"]+=1
            elif dur<=5:audit["short_current_D"]+=1
            else:
                cycle=(t[de]-previous["de"])/100
                assert cycle>0 and dur>5
                desc=(t[a]-t[de])/100;assert desc>0
                features=dict(desc=math.log1p(desc),prior_duration=math.log1p(previous["dur"]),cycle=math.log1p(cycle),L=math.log1p(early),H=math.log1p(100*previous["count"]/cycle))
                y=math.log1p(dur-5)
                out.append((bird,y,features,dict(path=path,D_start=t[a]/100,AS_start=t[b]/100,current_early_onsets=early,prior_onsets=previous["count"],cycle_seconds=cycle,remaining_seconds=dur-5)))
                audit["landmarks"]+=1
            previous=now
def evaluate(raw):
    counts=Counter(g for g,_,_,_ in raw);groups=sorted(g for g,n in counts.items() if n>=5)
    rows=[(g,y,x) for g,y,x,_ in raw if g in groups]
    variation={k:sum(len({x[k] for g0,_,x in rows if g0==g})>1 for g in groups) for k in ("L","H")}
    info=dict(candidate_episodes=len(raw),all_group_counts=dict(counts),admitted_rows=len(rows),groups=len(groups),groups_with_variation=variation,groups_with_both_varying=sum(all(len({x[k] for g0,_,x in rows if g0==g})>1 for k in ("L","H")) for g in groups),early_positive=sum(x["L"]>0 for _,_,x in rows),history_positive=sum(x["H"]>0 for _,_,x in rows))
    if len(groups)<10:return dict(info,status="SUPPORT_STOP")
    results={};errors=[]
    for lam in (.001,.01,.1):
        losses={m:{} for m in MODELS};coef={m:{} for m in MODELS}
        for g in groups:
            tr=[r for r in rows if r[0]!=g];te=[r for r in rows if r[0]==g]
            for m,cols in MODELS.items():
                pred,b,e=fit(tr,cols,lam);losses[m][g]=mean((pred(x)-y)**2 for _,y,x in te);coef[m][g]=dict(zip(cols,b));errors.append(e)
        contrasts={a+"-"+b:summary({g:losses[a][g]-losses[b][g] for g in groups}) for a,b in PAIRS}
        joint=coef["BLH"]
        results[str(lam)]=dict(mse={m:mean(v.values()) for m,v in losses.items()},contrasts=contrasts,coefficients=coef,direction=dict(L_positive=sum(v["L"]>0 for v in joint.values()),H_negative=sum(v["H"]<0 for v in joint.values()),both=sum(v["L"]>0 and v["H"]<0 for v in joint.values()),L_range=[min(v["L"] for v in joint.values()),max(v["L"] for v in joint.values())],H_range=[min(v["H"] for v in joint.values()),max(v["H"] for v in joint.values())]))
    gate=all(z["contrasts"]["BL-BLH"]["mean"]>0 for z in results.values()) and results["0.01"]["contrasts"]["BL-BLH"]["positive"]>=math.ceil(2*len(groups)/3)
    return dict(info,status="COMPLETE",interpretation_support=info["groups_with_both_varying"]>=5,primary_gate=gate,max_normal_eq_error=max(errors),results=results)
def main():
    # Synthetic complete episodes, 0.04 s frame spacing, with late handling deliberately excluded.
    fake=[];j=0
    for state,nsec in [("Surface (S)",2),(DE,2),(D,7),(AS,2),("Surface (S)",2),(DE,2),(D,8),(AS,2)]:
        for k in range(nsec*25):
            f=H if state==D and k in (25,150) else ""
            fake.append([str(j/25),state,"","",f,"","",""]);j+=1
    test=[];a=Counter();process(fake,"test","synthetic",test,a)
    assert len(test)==1 and test[0][3]["current_early_onsets"]==1 and test[0][3]["prior_onsets"]==2 and abs(test[0][3]["remaining_seconds"]-3)<1e-9
    b=get("https://zenodo.org/records/8245099/files/GI_2016.zip?download=1",35*1024**2)
    assert len(b)==27593467 and hashlib.sha256(b).hexdigest()==SHA
    raw=[];audit=Counter();folders=set()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        m=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(".csv") and "__MACOSX" not in PurePosixPath(i.filename).parts and not PurePosixPath(i.filename).name.startswith("._")]
        assert len(m)==422
        for i in m:
            g=PurePosixPath(i.filename).parent.name;folders.add(g);g="GI-LP23" if g=="GI-LP23b" else g
            a=z.read(i)
            try:s=a.decode("utf-8-sig")
            except UnicodeDecodeError:s=a.decode("cp1252")
            rd=csv.reader(io.StringIO(s,newline=""));assert next(rd)==HDR
            process([r for r in rd if r and any(v.strip() for v in r)],g,i.filename,raw,audit)
    assert len(folders)==24 and audit["frames"]==9547180
    assert audit["D_runs"]==audit["complete_D"]+audit["incomplete_D"]
    assert audit["complete_D"]==audit["landmarks"]+audit["no_previous_complete_D"]+audit["short_current_D"]
    o=dict(sha256=SHA,source_files=422,audit=dict(audit),analysis=evaluate(raw))
    p=Path("predator_v48_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(o,indent=2,allow_nan=False));(p/"landmarks.json").write_text(json.dumps(raw,indent=2,allow_nan=False))
    q=o["analysis"]
    compact={k:v for k,v in q.items() if k!="results"}
    compact["results"]={k:{u:w for u,w in v.items() if u!="coefficients"} for k,v in q.get("results",{}).items()}
    print("V48_RESULT "+json.dumps(dict(sha256=SHA,audit=dict(audit),analysis=compact),separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
