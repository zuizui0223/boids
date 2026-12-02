import hashlib,json,subprocess,re
from pathlib import Path
from external_source_v6 import get
from afcc_seasonal_v7 import ROOT
import fitz
def main():
    raw=get(ROOT+"AFCC_deployment_information.pdf",2*1024**2)
    assert len(raw)==526865 and raw.startswith(b"%PDF-")
    path=Path("afcc_deployment_information.pdf");path.write_bytes(raw)
    sha=hashlib.sha256(raw).hexdigest();doc=fitz.open(stream=raw,filetype="pdf")
    info={"status":"SOURCE_ONLY","bytes":len(raw),"sha256":sha,"pages":len(doc),"page_info":[]}
    for i,page in enumerate(doc):
        p=page.get_text("text");words=page.get_text("words")
        t={"page":i+1,"text_chars":len(p),"words":len(words),"width":page.rect.width,"height":page.rect.height}
        info["page_info"].append(t)
        # The official source table is printed with physical column spacing.
        page.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save("afcc_deployment_page_"+str(i+1)+".png")
    txt=subprocess.check_output(["pdftotext","-layout",str(path),"-"]).decode("utf-8")
    Path("afcc_deployment_layout.txt").write_text(txt)
    print("AFCC_DEPLOYMENT_META "+json.dumps(info,separators=(",",":")),flush=True)
    for i,s in enumerate(txt.split("\f")):
        if s.strip():print("DEPLOYMENT_PAGE_BEGIN",i+1,"\n"+s+"\nDEPLOYMENT_PAGE_END",flush=True)
    Path("afcc_deployment_meta.json").write_text(json.dumps(info,indent=2))
if __name__=="__main__":main()
