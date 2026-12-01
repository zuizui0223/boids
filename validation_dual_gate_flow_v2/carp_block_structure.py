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

# Pre-model structural diagnostics. Six native column blocks are NOT assigned fish IDs.
# An original same-name pair is NOT counted as independent trials. No treatment
# assignment is inferred from filename prefixes, and no local flow field is imputed.
import statistics as st
import itertools
def ordered_runs(pts):
    rr=[]
    for q in pts:
        if not rr or q[0]<=rr[-1][-1][0]: rr.append([q])
        else: rr[-1].append(q)
    return rr
def parse(ws):
    rows=list(ws.values)
    found=[]
    for ri,r in enumerate(rows[:5]):
        norm=[str(x).strip().lower() if isinstance(x,str) else "" for x in r]
        cols=[ci for ci in range(len(r)-2) if norm[ci:ci+3]==["t","x","y"]]
        if cols: found.append((ri,cols))
    assert len(found)==1 and len(found[0][1])==6
    ri,cols=found[0]
    return [[tuple(map(float,r[c:c+3])) for r in rows[ri+1:] if all(num(v) for v in r[c:c+3])] for c in cols]
def area_overlap(a,b):
    ax0,ax1,ay0,ay1=a; bx0,bx1,by0,by1=b
    w=max(0,min(ax1,bx1)-max(ax0,bx0))
    h=max(0,min(ay1,by1)-max(ay0,by0))
    den=min((ax1-ax0)*(ay1-ay0),(bx1-bx0)*(by1-by0))
    return w*h/den if den>0 else None
def med(x): return st.median(x) if x else None
def box(p): return [min(q[1] for q in p),max(q[1] for q in p),min(q[2] for q in p),max(q[2] for q in p)]
def duration_overlap(a,b): 
    return max(0,min(max(q[0] for q in a),max(q[0] for q in b))-max(min(q[0] for q in a),min(q[0] for q in b)))
def rtime(t): return round(t,7)
def audit(tracks):
    assert all(tracks)
    runs=[ordered_runs(p) for p in tracks]
    tt=[set(rtime(q[0]) for q in p) for p in tracks]
    cs=Counter(t for a in tt for t in a)
    pair=list(itertools.combinations(range(6),2))
    starts=[p[0][0] for p in tracks]
    ends=[p[-1][0] for p in tracks]
    boxes=[box(p) for p in tracks]
    # Clock overlap does not identify distinct simultaneous fish; merely upper bound.
    n_atleast={str(n):sum(v>=n for v in cs.values()) for n in range(2,7)}
    true_triplet_support=[]
    # Same block monotone current/past/future observations on exact native .2 grid.
    # No interpolation, reset stitching, or coordinate/identity joins.
    for p in tracks:
        d=Counter(rtime(q[0]) for q in p)
        times={t for t,n in d.items() if n==1}
        true_triplet_support.append(sum(rtime(t-.2) in times and rtime(t+.2) in times for t in times))
    return {"n":[len(p) for p in tracks],"runs":[len(a) for a in runs],
      "run_length":[[len(p) for p in a] for a in runs],
      "start_t":starts,"end_t":ends,"start_monotone":all(b>=a for a,b in zip(starts,starts[1:])),
      "adjacent_nonoverlap":sum(ends[i]<starts[i+1] for i in range(5)),
      "boxes":boxes,"pair_rect_overlap": [area_overlap(boxes[i],boxes[j]) for i,j in pair],
      "pair_interval_overlap":[duration_overlap(tracks[i],tracks[j]) for i,j in pair],
      "n_atleast_blocks_same_time":n_atleast,"native_02_self_triplets":true_triplet_support,
      "time_reused_within_block":[len(p)-len(t) for p,t in zip(tracks,tt)]}
out={"status":"STRUCTURAL_AUDIT_ONLY_NO_BIOLOGICAL_ID_OR_FLOW_FIT","supplement_sha256":PIN,"sheets":[]}
native={}
with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert set(z.namelist())==set(PINS)
    for n in sorted(PINS):
        bb=z.read(n); assert digest(bb)==PINS[n]
        wb=load_workbook(io.BytesIO(bb),read_only=True,data_only=True)
        for ws in wb:
            p=parse(ws); a=audit(p)
            a.update({"file":n,"name":ws.title.strip(),"family":"11" if n.startswith("3_11-") else "native02"})
            out["sheets"].append(a)
            native.setdefault(a["name"],[]).append((n,p))
def summarize(rows):
    def vals(k): return [x for a in rows for x in a[k] if x is not None]
    return {"sheets":len(rows),"blocks":6*len(rows),"records":sum(vals("n")),
      "blocks_with_resets":sum(x>1 for x in vals("runs")),
      "blocks_with_reused_time":sum(x>0 for x in vals("time_reused_within_block")),
      "ordered_start_sheets":sum(a["start_monotone"] for a in rows),
      "adjacent_disjoint_time_pairs":sum(a["adjacent_nonoverlap"] for a in rows),
      "pair_rect_overlap_median":med(vals("pair_rect_overlap")),
      "zero_rect_overlap_pairs":sum(x==0 for x in vals("pair_rect_overlap")),
      "pair_interval_overlap_median":med(vals("pair_interval_overlap")),
      "same_clock_n_blocks_total":{str(n):sum(a["n_atleast_blocks_same_time"][str(n)] for a in rows) for n in range(2,7)},
      "same_clock_n_blocks_median_sheet":{str(n):med([a["n_atleast_blocks_same_time"][str(n)] for a in rows]) for n in range(2,7)},
      "sheets_with_any_5_block_time":sum(a["n_atleast_blocks_same_time"]["5"]>0 for a in rows),
      "native_02_self_triplets":sum(vals("native_02_self_triplets")),
      "median_block_duration":med([max(a["end_t"][i]-a["start_t"][i],0) for a in rows for i in range(6)])}
out["summary"]={k:summarize([a for a in out["sheets"] if a["family"]==k]) for k in ("native02","11")}
# A matched source-name version cross-check: compare only numeric coordinate sets
# (not time), without declaring corresponding identity or independent recording.
matches=[]
for name,pp in sorted(native.items()):
    if len(pp)!=2:continue
    (f1,p1),(f2,p2)=pp
    def coord(p): return set((round(q[1],8),round(q[2],8)) for q in p)
    overlaps=[[len(coord(a)&coord(b)) for b in p2] for a in p1]
    matches.append({"name":name,"max_coordinate_overlap":max(map(max,overlaps)),"same_block_coordinate_matches":sum(overlaps[i][i] for i in range(6)),"off_block_coordinate_matches":sum(overlaps[i][j] for i in range(6) for j in range(6) if i!=j)})
out["same_name_coordinate_comparison"]=matches
out["match_summary"]={"pairs":len(matches),"any_coordinate_overlap":sum(a["max_coordinate_overlap"]>0 for a in matches),"same_block_overlap_total":sum(a["same_block_coordinate_matches"] for a in matches),"off_block_overlap_total":sum(a["off_block_coordinate_matches"] for a in matches)}
# Export no positions, coordinate ranges or times; only structural aggregates.
for row in out["sheets"]:
    for k in ("boxes","start_t","end_t"): row.pop(k,None)
Path("carp_block_structure_receipt.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
print(json.dumps({"summary":out["summary"],"matches":out["match_summary"],"status":out["status"]},indent=2))
