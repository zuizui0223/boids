"""V37, frozen video annotation sequence comparison."""
import bisect,csv,hashlib,io,json,math,urllib.request,zipfile
from pathlib import Path,PurePosixPath
from collections import Counter,defaultdict
from statistics import mean
URL="https://zenodo.org/records/8245099/files/GI_2016.zip?download=1"
SHA="bed1af1d67a0bca565aaffb5989049197d08cc5dbbb7a2dac0b9c9e7e1debedb"
HEADER=["Time","Water column behaviour","Prey present","Prey abundance","Foraging behavior","Cons/Hetero","Cons/Hetero abundance","Comments"]
FISH={"Anchovy (A)","Sprat (SP)","Pilchard (PI)","Juvenile clupeoid (JC)"}
AB={"1 (Q1)":"single","School - low density (SL)":"school","School - med density (SM)":"school"}
STRIKE={"Strike right (R)","Strike left (L)","Strike forward (F)"}
H="Handling (H)"
def grouped(entries,minimum,merge):
    groups=defaultdict(lambda:{"school":[],"single":[]})
    for r in entries:
        bird="GI-LP23" if merge and r["bird"]=="GI-LP23b" else r["bird"]
        groups[(bird,r["prey"])][r["state"]].append(r["outcome"])
    all_support=[{"bird":bird,"prey":prey,"single":len(g["single"]),"school":len(g["school"])} for (bird,prey),g in sorted(groups.items())]
    strata=[]
    for (bird,prey),g in sorted(groups.items()):
        a,b=g["school"],g["single"]
        if min(len(a),len(b))<minimum:continue
        strata.append(dict(bird=bird,prey=prey,n_school=len(a),n_single=len(b),differences={k:mean(v[k] for v in a)-mean(v[k] for v in b) for k in a[0]},
                           school={k:mean(v[k] for v in a) for k in a[0]},single={k:mean(v[k] for v in b) for k in a[0]}))
    by=defaultdict(list)
    for r in strata:by[r["bird"]].append(r["differences"])
    per={bird:{k:mean(x[k] for x in v) for k in v[0]} for bird,v in by.items()}
    res={}
    if per:
        for k in next(iter(per.values())):
            y=[v[k] for v in per.values()];loo=[mean(y[:i]+y[i+1:]) for i in range(len(y))] if len(y)>1 else []
            res[k]=dict(mean=mean(y),positive=sum(v>0 for v in y),negative=sum(v<0 for v in y),zero=sum(v==0 for v in y),omission_range=[min(loo),max(loo)] if loo else None)
    return dict(n_birds=len(per),gate=len(per)>=5,n_strata=len(strata),strata=strata,by_bird=per,results=res,all_support=all_support)
def process(rows,bird,A,B,audit):
    if not rows:return
    # Rounded integer hundredths consistent with original timestamp precision; assert rather than silently round a different scale.
    t=[];w=[];p=[];a=[];f=[]
    for r in rows:
        assert len(r)==8
        x=float(r[0]);q=round(x*100);assert math.isfinite(x) and abs(x*100-q)<1e-5
        t.append(q);w.append(r[1].strip());p.append(r[2].strip());a.append(r[3].strip());f.append(r[4].strip())
    n=len(t);audit["frames"]+=n
    cuts=[0]+[i for i in range(1,n) if not 0<t[i]-t[i-1]<=6]+[n]
    audit["segments"]+=len(cuts)-1
    for lo,hi in zip(cuts,cuts[1:]):
        ss=[];hh=[]
        for i in range(lo+1,hi):
            if f[i] in STRIKE and f[i-1] not in STRIKE:ss.append(t[i])
            if f[i]==H and f[i-1]!=H:hh.append(t[i])
        audit["strike_onsets"]+=len(ss);audit["handling_onsets"]+=len(hh)
        last_end=-10**30;last_f=None;prev=None
        for i in range(lo,hi):
            cur=(p[i],AB[a[i]]) if p[i] in FISH and a[i] in AB else None
            entry=cur is not None and cur!=prev
            prev=cur
            if f[i]:last_f=t[i]
            if entry:
                audit["A_explicit_entries"]+=1
                if w[i]!="Diving (D)":audit["A_not_diving"]+=1
                elif t[i]-t[lo]<25:audit["A_history_censored"]+=1
                elif last_f is not None and t[i]-last_f<=25:audit["A_prior_behavior"]+=1
                elif t[hi-1]<t[i]+100:audit["A_future_censored"]+=1
                elif t[i]<last_end:audit["A_overlap"]+=1
                else:
                    j=bisect.bisect_right(ss,t[i]);hit=j<len(ss) and ss[j]<=t[i]+100
                    A.append(dict(bird=bird,prey=cur[0],state=cur[1],outcome={"strike_annotation":int(hit)}))
                    last_end=t[i]+100;audit["A_admitted"]+=1
            if i==lo or not(f[i] in STRIKE and f[i-1] not in STRIKE):continue
            audit["B_candidate"]+=1
            if cur is None:audit["B_no_explicit_fish_state"]+=1;continue
            if w[i]!="Diving (D)":audit["B_not_diving"]+=1;continue
            if t[hi-1]<t[i]+200:audit["B_future_censored"]+=1;continue
            j=bisect.bisect_right(ss,t[i]);k=bisect.bisect_right(hh,t[i])
            nxt_s=ss[j] if j<len(ss) and ss[j]<=t[i]+200 else math.inf
            nxt_h=hh[k] if k<len(hh) and hh[k]<=t[i]+200 else math.inf
            if nxt_s==nxt_h==math.inf:which="neither"
            elif nxt_h<nxt_s:which="handling_first"
            else:which="repeat_strike_first"
            B.append(dict(bird=bird,prey=cur[0],state=cur[1],outcome={k:int(which==k) for k in ("handling_first","repeat_strike_first","neither")}))
            audit["B_admitted"]+=1
def main():
    with urllib.request.urlopen(URL,timeout=75) as r:b=r.read(35*1024**2+1)
    assert len(b)==27593467 and hashlib.sha256(b).hexdigest()==SHA
    A=[];B=[];aud=Counter();birds=set()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        m=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(".csv") and "__MACOSX" not in PurePosixPath(i.filename).parts and not PurePosixPath(i.filename).name.startswith("._")]
        assert len(m)==422
        for i in m:
            bird=PurePosixPath(i.filename).parent.name;birds.add(bird)
            raw=z.read(i)
            try:s=raw.decode("utf-8-sig")
            except UnicodeDecodeError:s=raw.decode("cp1252")
            rd=csv.reader(io.StringIO(s,newline=""));assert next(rd)==HEADER
            rows=[r for r in rd if r and any(v.strip() for v in r)]
            process(rows,bird,A,B,aud)
    assert len(birds)==24 and aud["frames"]==9547180
    assert aud["A_explicit_entries"]==sum(aud[k] for k in ("A_not_diving","A_history_censored","A_prior_behavior","A_future_censored","A_overlap","A_admitted"))
    assert aud["B_candidate"]==sum(aud[k] for k in ("B_no_explicit_fish_state","B_not_diving","B_future_censored","B_admitted"))
    assert all(sum(r["outcome"].values())==1 for r in B)
    def panels(rows):return {"n":len(rows),"states":dict(Counter(r["state"] for r in rows)),"primary":grouped(rows,2,True),"one_per_arm":grouped(rows,1,True),"literal_folder":grouped(rows,2,False)}
    out=dict(status="COMPLETE",sha256=SHA,source_bird_folders=len(birds),audit=dict(aud),A=panels(A),B=panels(B))
    p=Path("petrovski_v37_results");p.mkdir(exist_ok=False)
    (p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    (p/"entries.json").write_text(json.dumps(dict(A=A,B=B),indent=2,allow_nan=False))
    print("V37_RESULT "+json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
