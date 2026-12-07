"""V34 targeted extraction from a previously admitted source archive.
Not a rerun of the source inventory or authors' kriging.
"""
import hashlib, json, re, urllib.request, zipfile
from pathlib import Path
URL="https://zenodo.org/api/records/4671120/files/Lachlan00/Eudyptula-prey-field-v1.0.zip/content"
SHA="a49843323a0f89927014c4828ef6dda90b95a8567b7a32890304ed16656b42cc"
N=401427282
def main():
    dest=Path("v34_original.zip")
    h=hashlib.sha256();n=0
    with urllib.request.urlopen(URL,timeout=60) as r,dest.open("wb") as f:
        while True:
            b=r.read(1024*1024)
            if not b:break
            n+=len(b)
            if n>N:raise ValueError("archive length exceeded")
            h.update(b);f.write(b)
    assert n==N and h.hexdigest()==SHA,"source identity mismatch"
    target=Path("v34_inputs");target.mkdir(exist_ok=False)
    src=("scripts/paper_figures/simulation_paper/diveVert.R","scripts/kriging/krig_agg.R","scripts/paper_figures/simulation_paper/krigArea.R","scripts/analyses/cumulative_prey/1_prepare_data.R","scripts/paper_figures/simulation_paper/tables.R","data/transects/survey_times_simPaper.csv")
    out=[]
    with zipfile.ZipFile(dest) as z:
        names=z.namelist();root="Lachlan00-Eudyptula-prey-field-c92387b/"
        wanted=[root+s for s in src]+[s for s in names if re.fullmatch(re.escape(root)+r"kriging/output/agg/models/3Dkrig_aggdb_Sv_mean_201[5-9]_S[12]\.rds",s)]
        assert len(wanted)==15,("unexpected number",len(wanted))
        for s in wanted:
            b=z.read(s)
            f=target/Path(s).name;f.write_bytes(b)
            out.append({"member":s,"name":f.name,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)})
            if s.endswith((".R",".csv")):
                lines=b.decode("utf-8",errors="replace").splitlines()
                if s.endswith(".csv"):selected=list(enumerate(lines,1))
                else:selected=[(i,l) for i,l in enumerate(lines,1) if re.search(r"krig|Sv_|depth|10\^|transf|readRDS|saveRDS|coord|survey_times|model_settings",l,re.I)][:145]
                print("V34_CODE "+json.dumps({"file":Path(s).name,"lines":selected},ensure_ascii=False,separators=(",",":")),flush=True)
    dest.unlink()
    Path("v34_extraction.json").write_text(json.dumps({"source_sha256":SHA,"bytes":N,"members":out},indent=2))
    print("V34_EXTRACT "+json.dumps(out,separators=(",",":")),flush=True)
if __name__=="__main__":main()
