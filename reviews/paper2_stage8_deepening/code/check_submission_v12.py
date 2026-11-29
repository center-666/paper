"""Audit v12 outputs and statistics against the frozen records, without rerunning simulations."""
from pathlib import Path
from fractions import Fraction
from xml.etree import ElementTree as ET
import collections
import csv
import hashlib
import json
import re
import subprocess
from tempfile import gettempdir
import zipfile

import numpy as np
import pymupdf
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[1]
OUT=ROOT/"submission_evidence"
CHECKS={}

def require(name,condition):
    CHECKS[name]=bool(condition)
    if not condition:
        raise AssertionError(name)

def csv_rows(path):
    with path.open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))

def main():
    source=(ROOT/"manuscript_submission_v12.md").read_text(encoding="utf8")
    prior=(ROOT/"manuscript_submission_v11.md").read_text(encoding="utf8")
    refs=source.split("## 参考文献",1)[1].split("## Interval-Based",1)[0].strip()
    prior_refs=prior.split("## 参考文献",1)[1].strip()
    require("reference_entries_unchanged",refs==prior_refs)
    require("reference_count_27",len(re.findall(r"^\[\d+\]",refs,re.M))==27)
    require("local_journal_count_3",refs.count("华东理工大学学报")==3)
    for suffix in ("md","docx","pdf"):
        path=ROOT/f"manuscript_submission_v11.{suffix}"
        tracked="reviews/paper2_stage8_deepening/"+path.name
        original=subprocess.check_output(["git","show","80978900:"+tracked],cwd=REPO)
        require("v11_protected_"+suffix,hashlib.sha256(original).digest()==hashlib.sha256(path.read_bytes()).digest())
    require("all_equation_tags",re.findall(r"\\tag\{(\d+)\}",source)==list(map(str,range(1,15))))
    require("matrix_symbols_bold",all(r"\boldsymbol{"+s+"}" in source for s in ("A","B","C","P","Q","W","K","F")))
    require("scalar_cumulative_A_preserved",r"A_{\tau,t}" in source and r"\boldsymbol{A}_{\tau,t}" not in source)
    require("scalar_amplitude_cap_preserved",r"\boldsymbol{a}_{\max}" not in source)
    require("slanted_inequalities",not re.search(r"\\(?:le|ge)(?![A-Za-z])",source))
    require("english_after_references",source.index("## 参考文献")<source.index("## Interval-Based"))
    require("two_paragraph_conclusion",len([p for p in source.split("## 5　结束语",1)[1].split("## 参考文献")[0].strip().split("\n\n") if p])==2)
    require("no_unverified_zero_offset",r"r_t=0" not in source)
    reg=json.loads((ROOT.parent/"paper2_stage7_confirmation/registration.json").read_text())
    require("weak_bias_is_0point1",reg["cases"]["weak_early"]==[.1,50] and reg["cases"]["weak_late"]==[.1,96])
    data=[json.loads(p.read_text()) for p in (ROOT.parent/"paper2_stage7_confirmation/results/confirmation").glob("*.json")]
    large=[r for r in data if r["group"] in ("strong_early","strong_late")]
    negative={m:sum(r["metrics"][m]["conditional"]<0 for r in large) for m in ("M2","M3")}
    require("large_bias_zero_negative_66",len(large)==66 and negative=={"M2":0,"M3":0})
    drift=csv_rows(ROOT/"robustness_exploration/drift_summary.csv")
    selected={r["method"]:r for r in drift if r["scenario"]=="decay_50" and r["method"] in ("M3","M3_rho")}
    require("drift_checks_1202",all(int(r["drift_window_checks"])==1202 for r in selected.values()))
    require("drift_exceedances_28_and_0",[int(selected[m]["drift_window_violations"]) for m in ("M3","M3_rho")]==[28,0])
    require("drift_rate_1_over_2920",all(Fraction(r["rho"])==Fraction(1,2920) for r in selected.values()))
    doc=pymupdf.open(ROOT/"manuscript_submission_v12.pdf")
    require("page_count_at_most_10",len(doc)<=10)
    pages={label:[i+1 for i,p in enumerate(doc) if p.search_for(label)] for label in
           ("Fig. 1","Fig. 2","Fig. 3","Fig. 4","Table 1","Table 2","参考文献","Abstract:")}
    require("english_on_last_page",pages["Abstract:"]==[len(doc)])
    require("figure4_caption_order",doc[pages["Fig. 4"][0]-1].search_for("图4")[0].y0 <
            doc[pages["Fig. 4"][0]-1].search_for("Fig. 4")[0].y0)
    tablepage=doc[pages["Table 1"][0]-1]
    require("table1_bilingual_caption_above_rows",tablepage.search_for("Table 1")[0].y1<min(rect.y0 for rect in tablepage.search_for("不适用")))
    require("table1_not_applicable_three",len(tablepage.search_for("不适用"))==3)
    validation=Path(gettempdir())/"paper2-v12-validation"
    log=(validation/"build.log").read_text(encoding="utf8")
    require("no_latex_overflow_or_missing_glyph",not re.search(r"Overfull|Missing character:",log))
    require("no_punctured_latex_environment",not re.search(r"\\(?:begin|end)\{[^}]*\\boldsymbol",source))
    figchecks={}
    for stem in ("architecture","two_tank_dynamics","separation_bounds","decay_2panel"):
        figchecks[stem]=json.loads((validation/f"{stem}_render_check.json").read_text())
        require(stem+"_text_inside_crop",figchecks[stem]["text_bounds_inside_export"])
    with zipfile.ZipFile(ROOT/"manuscript_submission_v12.docx") as archive:
        root=ET.fromstring(archive.read("word/document.xml"))
        texts=[n.text or "" for n in root.iter() if n.tag.endswith("}t")]
        require("word_no_raw_latex",not any("\\" in t or "&" in t for t in texts))
        require("word_four_figures",sum(n.tag.endswith("}inline") for n in root.iter())==4)
        require("word_two_tables",sum(n.tag.endswith("}tbl") for n in root.iter())==2)
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        for table in root.findall(".//w:tbl",ns):
            require("word_table_"+str(len(table))+"_nonempty",
                    all("".join(t.text or "" for t in cell.findall(".//w:t",ns)).strip()
                        for cell in table.findall(".//w:tc",ns)))
    whitespace=[]
    for i,page in enumerate(doc):
        clip=pymupdf.Rect(70.84,56.693,524.44,785.197)
        pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2),clip=clip,colorspace=pymupdf.csGRAY,alpha=False)
        values=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
        occupied=(values<235).sum(axis=1)>=3
        shifts=np.diff(np.r_[True,occupied,True].astype(np.int8))
        starts=np.flatnonzero(shifts==-1);ends=np.flatnonzero(shifts==1)
        bands=[(b-a)/2 for a,b in zip(starts,ends) if b-a>=24]
        blocks=[b for b in page.get_text("blocks") if b[1]>48]
        whitespace.append({"page":i+1,"blank_bands_pct":round(sum(bands)/clip.height*100,2),
                           "largest_blank_band_pct":round(max(bands,default=0)/clip.height*100,2),
                           "bottom_unused_pct":round(max(0,clip.y1-max(b[3] for b in blocks))/clip.height*100,2)})
    require("no_large_blank_bands_over_20_percent",all(row["blank_bands_pct"]<20 for row in whitespace))
    require("no_large_bottom_blank_over_20_percent",all(row["bottom_unused_pct"]<20 for row in whitespace))
    require("nine_page_final_layout",len(doc)==9)
    result={"checks":CHECKS,"pages":pages,"figure_render":figchecks,"large_bias_negative":negative,
            "kappa_b":str(Fraction(1,2920)),"drift_percent":round(28/1202*100,3),
            "whitespace":whitespace}
    (OUT/"v12_checks.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({"passed":sum(CHECKS.values()),"total":len(CHECKS),"pages":len(doc),"page_locations":pages,
                      "whitespace":whitespace},ensure_ascii=False))

if __name__=="__main__":
    main()
