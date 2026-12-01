"""Native trajectory schema audit; no response models and no coordinates exported."""
import io, json, re, math, hashlib, zipfile, urllib.request, urllib.error, time
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook
URL="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13175714/supplementaryFiles"
PIN="4480566a4a24ebbb39a1731b084fe206e88a1e6e396b1d046e3f1679b09e7e8f"
PINS={
"3_11-1705Fish trajectory.xlsx":"631b6bd72fdfc1bde403668ce5f0dc63b9fb142c288d41a1390187e0fb668721",
"3_1505Fish trajectory.xlsx":"61b752600c285dec565ca6c63fd612b3f624469498aa9fab2e005727885d1354",
"3_1605Fish trajectory.xlsx":"4a97ea1315e6fe9e0b4ffad472c39bed73c07e98e4516239c9127d9308709440",
"3_1705Fish trajectory.xlsx":"b213652976bf8de962d5bcf8d35ed51cc8d4a897f9ca476dcd2813d404b2c5ff",
"3_11-1505Fish trajectory.xlsx":"c1809d1fb0b60c39186663e371e48c98b28bec5b26893d01226d4a2f3f8227fb",
"3_11-1605Fish trajectory.xlsx":"7b4b501b3d12027cd56926d6c9fa4c778937d5bebab0372a5add257065b15a0a"}
def digest(b): return hashlib.sha256(b).hexdigest()
def num(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def label(x):
    if isinstance(x,str): return x.strip()[:80]
    if num(x): return "<numeric>"
    return None
def audit_sheet(ws):
    rows=list(ws.values)
    header=[list(map(label,r)) for r in rows[:4]]
    # Identify only explicitly headed time/x/y column triplets, never guess by positions alone.
    axes=[]
    for ri,r in enumerate(rows[:5]):
        normalized=[str(x).strip().lower() if isinstance(x,str) else "" for x in r]
        hits=[ci for ci in range(len(r)-2) if normalized[ci:ci+3]==["t","x","y"]]
        if hits: axes.append((ri,hits))
    out={"sheet":ws.title,"rows":ws.max_row,"cols":ws.max_column,"header_types_and_labels":header,"axes_candidates":[[r+1,[c+1 for c in cs]] for r,cs in axes]}
    if len(axes)!=1:
        out["status"]="NO_UNAMBIGUOUS_T_X_Y_HEADER";return out,None
    ri,cols=axes[0]; tracks=[]
    for ci in cols:
        pts=[tuple(float(v) for v in r[ci:ci+3]) for r in rows[ri+1:] if all(num(v) for v in r[ci:ci+3])]
        times=[p[0] for p in pts]; unique=set(round(t,8) for t in times)
        dt=[b-a for a,b in zip(times,times[1:]) if b>a]
        dt.sort()
        tracks.append((pts,unique,{"col":ci+1,"label_above":label(rows[ri-1][ci]) if ri else None,"n":len(pts),"distinct_time":len(unique),"nonincreasing":sum(b<=a for a,b in zip(times,times[1:])),"median_dt":dt[len(dt)//2] if dt else None,"dt_top":Counter(round(d,5) for d in dt).most_common(3)}))
    out["tracks"]=[t[2] for t in tracks]
    out["all_tracks_exact_common_time"]=len(set.intersection(*(t[1] for t in tracks))) if tracks else 0
    out["pair_common_time_range"]=[min(vals),max(vals)] if (vals:=[len(a[1]&b[1]) for i,a in enumerate(tracks) for b in tracks[i+1:]]) else None
    out["status"]="STRUCTURAL_ONLY_IDS_AND_TREATMENT_UNVERIFIED"
    return out,tracks
# Retry transient transport only, with the exact successful v2 request headers.
# Never retry auth / rate-limit denial and never relax the published-byte pins.
last=None
for attempt in range(2):
    try:
        req=urllib.request.Request(URL,headers={"User-Agent":"Boids research source audit/1.0 (public archive; no authentication)","Accept":"*/*"})
        with urllib.request.urlopen(req,timeout=35) as f: raw=f.read(8*1024**2+1)
        if len(raw)>8*1024**2: raise ValueError("source exceeds cap")
        with zipfile.ZipFile(io.BytesIO(raw)) as z: b=z.read("ECE3-16-e73659-s001.zip")
        break
    except urllib.error.HTTPError as e:
        if e.code not in {500,502,503,504}: raise
        last=e
    except (TimeoutError,urllib.error.URLError) as e:
        last=e
    print("Transient transport failure",attempt+1,type(last).__name__,str(last),flush=True)
    if attempt==0: time.sleep(2)
else: raise RuntimeError("SOURCE_TRANSPORT_FAILED") from last
assert digest(b)==PIN,"supplement digest mismatch"
out={"status":"STRUCTURAL_ONLY_NO_MODEL","supplement_sha256":PIN,"sheets":[]}
seen={}
with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert set(z.namelist())==set(PINS),"member roster mismatch"
    for n in PINS:
        bb=z.read(n);assert digest(bb)==PINS[n],"workbook digest mismatch"
        w=load_workbook(io.BytesIO(bb),read_only=True,data_only=True)
        for ws in w:
            a,t=audit_sheet(ws);a["file"]=n;out["sheets"].append(a)
            seen.setdefault(ws.title.strip(),[]).append((n,t))
pairs=[]
for name,m in sorted(seen.items()):
    if len(m)!=2 or any(t is None for _,t in m):continue
    f1,t1=m[0];f2,t2=m[1]
    # Compare exact numeric triplet overlap irrespective of labels; descriptive
    # source linkage only. Do not infer independent trial or same fish from match.
    overlaps=[[len(set(a[0])&set(b[0])) for b in t2] for a in t1]
    pairs.append({"sheet":name,"files":[f1,f2],"shape":[len(t1),len(t2)],"max_exact_triplet_overlap":max(max(row) for row in overlaps),"n_track_pairs_positive":sum(v>0 for row in overlaps for v in row)})
out["name_counts"]=dict(Counter(len(m) for m in seen.values()))
out["same_name_exact_data_overlap"]=pairs
out["summary"]={"sheet_n":len(out["sheets"]),"distinct_trimmed_sheet_names":len(seen),"status_counts":dict(Counter(x["status"] for x in out["sheets"])),"track_count_by_sheet":dict(Counter(len(x.get("tracks",[])) for x in out["sheets"])),"total_explicit_complete_triplets":sum(t["n"] for x in out["sheets"] for t in x.get("tracks",[])),"all_track_common_time_counts":[x["all_tracks_exact_common_time"] for x in out["sheets"] if "all_tracks_exact_common_time" in x],"cadence_counts":dict(Counter(str(round(t["median_dt"],6)) if t["median_dt"] is not None else "missing" for x in out["sheets"] for t in x.get("tracks",[])))}
Path("carp_schema_receipt.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps({"summary":out["summary"],"name_counts":out["name_counts"],"same_name_exact_data_overlap":pairs,"examples":[next(x for x in out["sheets"] if x["file"]==f) for f in PINS]},ensure_ascii=False,indent=2))
