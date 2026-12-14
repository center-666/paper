# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pymupdf==1.28.2","numpy==2.5.5"]
# ///
"""Verify the manuscript, frozen experiment table identities, and PDF export."""
from pathlib import Path
from collections import defaultdict
from zipfile import ZipFile
from statistics import mean,median
import re,json,csv,gzip,hashlib,unicodedata
import numpy as np
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
import pymupdf

HERE=Path(__file__).resolve().parent
SRC=HERE.parent/"hlust_clean"
NAME="SIBC_华理学报终稿_送师兄版"
doc=Document(HERE/(NAME+".docx"))
base_doc=Document(SRC/"SIBC_华理学报清洁终稿.docx")
source=(HERE/"manuscript.md").read_text(encoding="utf8")
old_source=(SRC/"manuscript.md").read_text(encoding="utf8")
assert len(doc.tables)==4 and len(doc.inline_shapes)==3
for old_idx,new_idx in [(1,1),(2,3)]:
    before=[[c.text for c in row.cells] for row in base_doc.tables[old_idx].rows[1:]]
    after=[[c.text for c in row.cells] for row in doc.tables[new_idx].rows[1:]]
    assert before==after,(old_idx,new_idx)
with gzip.open(HERE/"data/per_trial.csv.gz","rt",encoding="utf8") as f:
    metrics=list(csv.DictReader(f))
groups=defaultdict(list)
for row in metrics: groups[int(row["Z"]),row["group"],row["method"]].append(row)
methods=["NOM","PC","PC_strict","AF","SIBC"]
labels={"NOM":"NOM","PC":"PC (99%)","PC_strict":"PC (99.95%)","AF":"AF","SIBC":"SIBC"}
normal_table=doc.tables[2]
expected_normal={}
for z in (2,4):
    for m in methods:
        rows=groups[z,"fixed0",m]
        assert len(rows)==10000
        expected_normal[z,m]=[
            str(sum(int(r["active"]) for r in rows)),
            f'{mean(float(r["mse"]) for r in rows):.7f}',f'{max(float(r["peak"]) for r in rows):.6f}']
        rows=[r for g in range(1,5) for r in groups[z,"fixed"+str(g),m]]
        assert len(rows)==8000
assert [[c.text for c in row.cells] for row in normal_table.rows[1:]]==[
    [labels[m],*expected_normal[2,m],*expected_normal[4,m]] for m in methods]
references=[p for p in doc.paragraphs if re.match(r"^\[\d+\]",p.text)]
assert len(references)==30
for number,p in enumerate(references,1):
    assert p.text.startswith(f"[{number}]\t") and p.text.count("\t")==1
    assert p.alignment==WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt=p.paragraph_format
    assert abs(fmt.left_indent.cm-.65)<.002 and abs(fmt.first_line_indent.cm+.65)<.002
    tabs=list(fmt.tab_stops)
    assert len(tabs)==1 and abs(tabs[0].position.cm-.65)<.002
for i in (2,3,4,7):
    assert references[i-1].text.startswith(f"[{i}]\t")
assert "11: 342-352" in references[2].text
assert "陈佳玲, 杨文." in references[6].text
refblock=source.split("## 参考文献",1)[1].split("## Compensation",1)[0]
oldrefs=old_source.split("## 参考文献",1)[1].split("## Compensation",1)[0]
assert re.findall(r"DOI: ([^\s]+)",refblock)==re.findall(r"DOI: ([^\s]+)",oldrefs)
labels_in_doc=[t for t in doc.element.xpath(".//m:oMathPara//m:t/text()") if re.fullmatch(r"\([AB]?\d+\)",t)]
expected_labels=[f"({i})" for i in range(1,16)]+["(A1)","(A2)","(A3)","(B1)","(B2)"]
assert labels_in_doc==expected_labels,labels_in_doc
assert "Cambria Math" in doc.settings.element.xml
assert doc.element.xpath(".//*[local-name()='svgBlip']")
with ZipFile(HERE/(NAME+".docx")) as z:
    assert len([n for n in z.namelist() if n.startswith("word/media/") and n.endswith(".svg")])==3
assert not re.search(r"轨迹|步|条(?!件)",source)
assert not any(t in source for t in ["可还约束",r"\rm ",r"\tag{A4}",r"\bar{\lambda}"])
assert r"\min\{\lambda_{\max},\max(0,s_t)\}" in source
assert r"\substack{|b|\le b_{\max}\\bq_j\le\zeta}" in source
assert r"\hat{\boldsymbol{x}}_t^\theta=\mathbb E_\theta[\boldsymbol x_t\mid\mathcal H_t]" in source
assert "累计负改善量" in source and "精确值" in source
assert "数值实现说明" in source and "0.00025" in source and "58 次" in source and r"10^{-9}" in source
assert all("cm" not in p for p in source.split("\n\n") if p.startswith(("**摘要**","**Abstract**")))
intro=source.split("## 0　引言",1)[1].split("## 1　",1)[0]
seen=[]
for citation in re.findall(r"\[([0-9,–-]+)\]",intro):
    for part in citation.split(","):
        ends=list(map(int,re.split("[–-]",part)))
        for n in range(ends[0],ends[-1]+1):
            if n not in seen: seen.append(n)
assert seen==list(range(1,30)),seen
with pymupdf.open(HERE/(NAME+".pdf")) as pdf:
    page_count=len(pdf)
    assert page_count in (8,9)
    assert len(list((HERE/"pages").glob("page_*.png")))==page_count
    assert not any(p.get_images() for p in pdf)
    per_page=[unicodedata.normalize("NFKC",p.get_text()).replace("\u200b","") for p in pdf]
    text="".join(per_page)
    assert text.count("ε")==source.count(r"\varepsilon"),(text.count("ε"),source.count(r"\varepsilon"))
    assert all(v in text for v in expected_labels)
    for raw in [r"\end",r"\begin",r"\frac",r"\varepsilon",r"\mathrm","1-8","0<c<1"]:
        assert raw not in text,raw
    assert "Z=2和4" in re.sub(r"\s+","",text)
    assert text.rfind("Compensation for Constant Bias")>text.index("[30]")
    assert all("TSIPΝ" not in p for p in per_page)
    for p in pdf:
        for block in p.get_text("dict")["blocks"]:
            if block["type"]!=0:continue
            for line in block["lines"]:
                if not line["spans"]: continue
                x0,y0,x1,y1=line["bbox"]
                assert x0>=0 and y0>=0 and x1<=p.rect.width+1 and y1<=p.rect.height+1,line
# Confirm 2000 s source copies unchanged.
for fname in ["per_trial.csv.gz","summary.json","RUN_ID.json","continuous_check_100.json","calibration.csv.gz"]:
    original=HERE.parent/"hlust_submission_20261213/data"/fname
    assert (HERE/"data"/fname).read_bytes()==original.read_bytes(),fname
audit=json.loads((HERE/"data/archive_audit.json").read_text())
assert all(x["below_theorem_bound"]==0 and x["negative_improvement"]==0 for x in audit["bound_checks"])
assert all(x["cumulative_negative_improvement"] is None for x in audit["false_start_costs"])
result=dict(pages=page_count,editable_math_objects=len(doc.element.xpath(".//m:oMath")),
    numbered_formulas=labels_in_doc,references=30,reference_alignment="justified",
    hanging_indent_cm=.65,reference_tab_cm=.65,data_tables=3,figures=3,
    epsilon_count=source.count(r"\varepsilon"),epsilon_counts_per_page=[p.count("ε") for p in per_page],
    frozen_data_unchanged=True,normal_table_verified=True,attack_tables_unchanged=True,
    theorem_lower_bound_checked_trials_per_setting=2000,
    exact_random_false_start_cumulative_loss="not archived; only derived upper bounds reported",
    sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/(NAME+".docx"),HERE/(NAME+".pdf"),HERE/"manuscript.md"]})
(HERE/"delivery_checks.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(result,ensure_ascii=False,indent=2))
