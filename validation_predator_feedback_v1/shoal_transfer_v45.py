"""V45 frozen group-blocked prediction reanalysis, standard-library ridge."""
import csv,hashlib,io,json,math,urllib.parse
from collections import defaultdict,Counter
from statistics import mean
from pathlib import Path
from independent_v38_source import get
from cattano_v39 import sheets
def acquire(record,name,sha=None,md5=None):
    b=get(f"https://zenodo.org/records/{record}/files/"+urllib.parse.quote(name)+"?download=1",2*1024**2)
    if sha:assert hashlib.sha256(b).hexdigest()==sha
    if md5:assert hashlib.md5(b).hexdigest()==md5
    return b
def num(x):
    v=float(x);assert math.isfinite(v);return v
def positive(x):
    v=num(x);assert v>0;return v
def log(x):return math.log(positive(x))
def ward():
    b=acquire(4965332,"Groupdata.xlsx",sha="c1d65a2ee0beb940bf2faa7631a0b42db4bd2d6271decc8584522362b737b81c")
    h,rows=sheets(b)["Groupdata"];assert [h[k] for k in "ABCDEFGHI"]==["Group","Groupsize","Aspect ratio","Polar","Polar.transformed","Body length","Speed","CoVSpeed","MeanNNdistance"] and len(rows)==53
    out=[];bad=[]
    for i,r in enumerate(rows):
        try:
            y=num(r["D"]);assert 0<=y<=1
            bl=positive(r["F"]);q=positive(r["B"]);assert q.is_integer()
            cov=num(r["H"]);assert cov>=0
            out.append((r["A"],y,{"S":log(r["G"])-math.log(bl),"L":log(r["I"])-math.log(bl),"N":math.log(q),"C":cov}))
        except Exception as e:bad.append({"row":i+2,"reason":type(e).__name__+": "+str(e)})
    assert len({x[0] for x in out})==len(out)
    return out,bad,{"source_rows":53,"models":{"I":[],"S":["S"],"L":["L"],"SL":["S","L"],"Q":["S","N","C"],"QL":["S","N","C","L"]},"comparisons":[["S","SL"],["I","L"],["I","S"],["Q","QL"]]}
def lab():
    b=acquire(5490572,"MacGregorIoannou_Data.csv",sha="f642200bfcd0741e80969981b0a7358462f63ac816bd93dba1b95983855ea3f3")
    rb=acquire(5490572,"Readme.csv",md5="b218297083017b93e6ddf197a8b26588")
    try:readme=rb.decode("utf-8-sig")
    except UnicodeDecodeError:readme=rb.decode("cp1252")
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""));rows=list(rd)
    assert rd.fieldnames==["File_Name","Group","Trial","Presentation","medGroup_NND","medConvex_Hull_Area","medSpeed_Centroid","medPolarisation","meanMax_cor","meanProp_first_rank_changes","Prop_transitions","Day"] and len(rows)==416
    out=[];bad=[]
    for i,r in enumerate(rows):
        try:
            assert r["Group"].strip()
            y=num(r["medPolarisation"]);assert 0<=y<=1
            out.append((r["Group"],y,{"S":log(r["medSpeed_Centroid"]),"L":log(r["medGroup_NND"]),"H":.5*log(r["medConvex_Hull_Area"]),"Day":num(r["Day"])}))
        except Exception as e:bad.append({"row":i+2,"reason":type(e).__name__+": "+str(e)})
    return out,bad,{"source_rows":416,"readme":readme,"models":{"I":[],"S":["S"],"L":["L"],"H":["H"],"SL":["S","L"],"SH":["S","H"],"SLH":["S","L","H"],"D":["S","Day"],"DL":["S","Day","L"]},"comparisons":[["S","SL"],["I","L"],["I","H"],["L","H"],["I","S"],["S","SH"],["SL","SLH"],["SH","SLH"],["D","DL"]]}
def solve(a,b):
    n=len(b);m=[list(r)+[v] for r,v in zip(a,b)]
    for j in range(n):
        k=max(range(j,n),key=lambda i:abs(m[i][j]));assert abs(m[k][j])>1e-13;m[j],m[k]=m[k],m[j]
        v=m[j][j];m[j]=[x/v for x in m[j]]
        for i in range(n):
            if i!=j:
                v=m[i][j];m[i]=[x-v*y for x,y in zip(m[i],m[j])]
    return [r[-1] for r in m]
def fit(rows,cols,lam):
    counts=Counter(g for g,_,_ in rows);w=[1/(len(counts)*counts[g]) for g,_,_ in rows]
    assert abs(sum(w)-1)<1e-9
    mu=[sum(a*x[c] for a,(_,_,x) in zip(w,rows)) for c in cols]
    sd=[math.sqrt(sum(a*(x[c]-v)**2 for a,(_,_,x) in zip(w,rows))) for c,v in zip(cols,mu)];sd=[v if v>1e-12 else 1 for v in sd]
    def z(x):return [1]+[(x[c]-m)/s for c,m,s in zip(cols,mu,sd)]
    X=[z(x) for _,_,x in rows];k=len(cols)+1
    a=[[sum(t*x[i]*x[j] for t,x in zip(w,X))+(lam if i==j and i else 0) for j in range(k)] for i in range(k)]
    b=[sum(t*x[i]*y for t,x,(_,y,_) in zip(w,X,rows)) for i in range(k)]
    beta=solve(a,b);err=max(abs(sum(x*v for x,v in zip(r,beta))-u) for r,u in zip(a,b));assert err<1e-9
    return lambda x:sum(a*b for a,b in zip(beta,z(x))),beta[1:],err
def summary(x):
    v=list(x.values());loo=[mean(v[:i]+v[i+1:]) for i in range(len(v))]
    return dict(mean=mean(v),positive=sum(y>1e-12 for y in v),negative=sum(y< -1e-12 for y in v),zero=sum(abs(y)<=1e-12 for y in v),omission_range=[min(loo),max(loo)],by_group=x)
def evaluate(rows,bad,meta,min_groups):
    groups=sorted({g for g,_,_ in rows});n=Counter(g for g,_,_ in rows)
    out=dict(meta=meta,n_rows=len(rows),groups=len(groups),group_rows=dict(n),excluded=bad)
    if len(groups)<min_groups:return dict(out,status="SUPPORT_STOP")
    all_results={};errs=[];pred_count=0
    for lam in (.001,.01,.1):
        losses={m:{} for m in meta["models"]};coefs={m:{} for m in meta["models"]}
        for g in groups:
            tr=[r for r in rows if r[0]!=g];te=[r for r in rows if r[0]==g]
            for m,cols in meta["models"].items():
                f,b,e=fit(tr,cols,lam);v=[(f(x)-y)**2 for _,y,x in te];losses[m][g]=mean(v);coefs[m][g]=dict(zip(cols,b));errs.append(e);pred_count+=len(v)
        comp={a+"-"+b:summary({g:losses[a][g]-losses[b][g] for g in groups}) for a,b in meta["comparisons"]}
        for a,b in meta["comparisons"]:assert abs(comp[a+"-"+b]["mean"]-(mean(losses[a].values())-mean(losses[b].values())))<1e-10
        all_results[str(lam)]=dict(model_mse={m:mean(v.values()) for m,v in losses.items()},losses=losses,coefficients=coefs,contrasts=comp)
    q=all_results["0.01"]["contrasts"]["S-SL"]
    gate=all(v["contrasts"]["S-SL"]["mean"]>0 for v in all_results.values()) and q["positive"]>=math.ceil(2*len(groups)/3)
    return dict(out,status="COMPLETE",primary_gate=gate,normal_eq_error=max(errs),prediction_count=pred_count,results=all_results)
def main():
    f,b,e=fit([("a",1.,{"x":0.}),("b",3.,{"x":1.}),("c",5.,{"x":2.})],["x"],.001);assert abs(f({"x":1.})-3)<1e-12 and b[0]>0
    a=evaluate(*ward(),48);b=evaluate(*lab(),10);out=dict(status="COMPLETE_DESCRIPTIVE",synthetic_check="PASS",ward=a,lab=b)
    p=Path("predator_v45_results");p.mkdir(exist_ok=False);(p/"summary.json").write_text(json.dumps(out,indent=2,allow_nan=False))
    def compact(x):
        q={k:v for k,v in x.items() if k!="results"}
        q["results"]={k:{"model_mse":v["model_mse"],"contrasts":{a:{u:w for u,w in b.items() if u!="by_group"} for a,b in v["contrasts"].items()},"primary_by_group":v["contrasts"]["S-SL"]["by_group"]} for k,v in x.get("results",{}).items()}
        return q
    print("V45_RESULT "+json.dumps(dict(status=out["status"],synthetic_check=out["synthetic_check"],ward=compact(a),lab=compact(b)),separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
