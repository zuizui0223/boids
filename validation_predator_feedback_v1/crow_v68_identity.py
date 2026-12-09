"""V68 frozen identity continuity of acquisitions across repeated location changes."""
import csv,hashlib,io,json,math,re,datetime
from collections import Counter,defaultdict
from statistics import mean
from pathlib import Path
from independent_v38_source import get
SHA="2c1ef8c65f2e426c2d64bc3ec966e9ea92814fb59a3e931915456a66ba836de3"
BIRDS=["AN","HN","MN","PN","ZN","bn","kn","sn","wn","yn"]
def share(x):
    s=sum(x);assert s>0
    return [v/s for v in x]
def norm(p):return math.sqrt(sum((v-.1)**2 for v in p))
def align(p,q):
    a,b=norm(p),norm(q)
    if min(a,b)<=1e-12:return None
    z=sum((u-.1)*(v-.1) for u,v in zip(p,q))/(a*b)
    assert -1-1e-12<=z<=1+1e-12
    return max(-1.,min(1.,z))
def tv(p,q):return .5*sum(abs(a-b) for a,b in zip(p,q))
def overlap(p,q):return sum(a*b for a,b in zip(p,q))
def gini(p):return sum(abs(a-b) for a in p for b in p)/18
def top3(p):
    cut=sorted(p,reverse=True)[2];gt=sum(x>cut for x in p);eq=sum(x==cut for x in p);frac=(3-gt)/eq
    w=[1. if x>cut else frac if x==cut else 0. for x in p]
    assert abs(sum(w)-3)<1e-10
    return w
def measures(p,q):
    w=top3(p);pre=sum(a*b for a,b in zip(w,p));post=sum(a*b for a,b in zip(w,q))
    return dict(alignment=align(p,q),TV=tv(p,q),overlap=overlap(p,q),top3_pre=pre,top3_post=post,top3_change=post-pre)
def summarize(v):
    a=list(v.values());loo=[mean(a[:i]+a[i+1:]) for i in range(len(a))] if len(a)>1 else []
    return dict(n=len(a),mean=mean(a) if a else None,positive=sum(x>1e-12 for x in a),negative=sum(x< -1e-12 for x in a),ties=sum(abs(x)<=1e-12 for x in a),omission_range=[min(loo),max(loo)] if loo else None,by_transition=v)
def load():
    b=get("https://ndownloader.figshare.com/files/52200668",2*1024**2)
    assert len(b)==1199308 and hashlib.sha256(b).hexdigest()==SHA
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd)
    assert rd.fieldnames==["Observation.id","Subject","Behavior","Behavior.type","Time"] and len(rows)==25452
    by=defaultdict(list);keys={};seen=set();dups=0
    for r in rows:
        oid=r["Observation.id"];m=re.fullmatch(r"(\d\d)-(\d\d)-(\d\d)-(\d{4}-\d\d-\d\d)",oid);assert m
        block,session,trial=map(int,m.groups()[:3]);date=datetime.date.fromisoformat(m.group(4))
        assert 1<=block<=6 and 1<=session<=10 and 1<=trial<=4 and date.year==2023
        k=(block,session,trial)
        assert k not in keys or keys[k]==oid;keys[k]=oid
        by[k].append(r)
        if r["Behavior"]=="get_food":
            t=float(r["Time"]);assert math.isfinite(t) and t>=0 and r["Subject"] in BIRDS and r["Behavior.type"]=="POINT"
            z=(oid,r["Subject"],r["Behavior"],r["Behavior.type"],t)
            if z in seen:dups+=1
            seen.add(z)
    assert len(by)==222
    audit=dict(rows=len(rows),trials=len(by),duplicate_acquisition_rows=dups,invalid_trials=[],opening_type_counts=dict(Counter(r["Behavior.type"] for r in rows if re.fullmatch(r"[ABC]_peck_open_newly",r["Behavior"]))))
    if dups:return None,audit
    sessions=defaultdict(list);trial_data={}
    for k,rr in sorted(by.items()):
        ff=[r for r in rr if r["Behavior"]=="get_food"];c=Counter(r["Subject"] for r in ff)
        if len(ff)!=16:
            audit["invalid_trials"].append(dict(key=k,food_events=len(ff)));continue
        pp=[float(r["Time"]) for r in rr if re.fullmatch(r"[ABC]_peck_open_newly",r["Behavior"]) and r["Behavior.type"]=="POINT"]
        dt=max(float(r["Time"]) for r in ff)-min(pp) if pp else None
        if dt is not None and (not math.isfinite(dt) or dt<0):dt=None
        q=dict(counts=[c[g] for g in BIRDS],food_events=len(ff),duration=dt)
        sessions[k[:2]].append(q);trial_data["-".join(map(str,k))]=q
    out={}
    for k,rr in sorted(sessions.items()):
        counts=[sum(r["counts"][i] for r in rr) for i in range(10)];p=share(counts);dur=[r["duration"] for r in rr if r["duration"] is not None]
        out[k]=dict(n_trials=len(rr),counts=counts,shares=p,gini=gini(p),l2=norm(p),duration=mean(dur) if len(dur)==len(rr) else None,n_duration=len(dur))
    audit.update(complete_trials=len(trial_data),food_events=sum(r["food_events"] for r in trial_data.values()),sessions=len(out),full_sessions=sum(x["n_trials"]==4 for x in out.values()),durations=sum(r["duration"] is not None for r in trial_data.values()))
    return (out,trial_data),audit
def main():
    a=[.3,.2,.1,.1,.1,.05,.05,.05,.025,.025];assert abs(sum(a)-1)<1e-12 and abs(align(a,a)-1)<1e-12 and tv(a,a)==0
    assert abs(gini([1]+[0]*9)-1)<1e-12 and abs(sum(top3([.1]*10))-3)<1e-12
    payload,audit=load()
    out=dict(status="SUPPORT_STOP",sha256=SHA,audit=audit,synthetic="PASS",birds=BIRDS)
    if payload is not None:
        sessions,trials=payload;trans={};excluded=[]
        for b in range(1,6):
            keys=[(b,9),(b,10),(b+1,1),(b+1,2)]
            if any(k not in sessions or sessions[k]["n_trials"]!=4 for k in keys):
                excluded.append(dict(transition=b,reason="four full sessions required"));continue
            z=[sessions[k] for k in keys]
            a,c,d=[measures(z[i]["shares"],z[i+1]["shares"]) for i in range(3)]
            if any(v["alignment"] is None for v in (a,c,d)):
                excluded.append(dict(transition=b,reason="uniform share vector"));continue
            x=dict(stable_pre=a,change=c,stable_post=d,alignment_loss=(a["alignment"]+d["alignment"])/2-c["alignment"],TV_excess=c["TV"]-(a["TV"]+d["TV"])/2,overlap_loss=(a["overlap"]+d["overlap"])/2-c["overlap"],top3_extra_loss=(a["top3_change"]+d["top3_change"])/2-c["top3_change"],gini_reset=z[2]["gini"]-z[1]["gini"],gini_recovery=z[3]["gini"]-z[2]["gini"],l2_reset=z[2]["l2"]-z[1]["l2"])
            if all(v["duration"] is not None for v in z):x.update(duration_reset=z[2]["duration"]-z[1]["duration"],duration_recovery=z[3]["duration"]-z[2]["duration"])
            trans[str(b)]=x
        metrics=("alignment_loss","TV_excess","overlap_loss","top3_extra_loss","gini_reset","gini_recovery","l2_reset","duration_reset","duration_recovery")
        sums={k:summarize({b:v[k] for b,v in trans.items() if k in v}) for k in metrics}
        q=sums["alignment_loss"];gate=bool(q["n"]==5 and q["positive"]>=4 and q["omission_range"][0]>0)
        out.update(status="COMPLETE_DESCRIPTIVE",gate=gate,transitions=trans,excluded_transitions=excluded,summaries=sums,sessions={"-".join(map(str,k)):v for k,v in sessions.items()},trials=trials)
    p=Path("predator_v68_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    compact={k:v for k,v in out.items() if k not in ("trials","sessions")}
    if "sessions" in out:compact["transition_sessions"]={k:v for k,v in out["sessions"].items() if int(k.split("-")[1]) in (1,2,9,10)}
    print("V68_RESULT "+json.dumps(compact,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
