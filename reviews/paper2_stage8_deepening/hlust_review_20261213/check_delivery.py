# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pymupdf==1.28.2","numpy==2.5.5"]
# ///
"""Check editable equations, retained tables, citation identity and independent curve statistics."""
from pathlib import Path
from zipfile import ZipFile
import re,csv,json,hashlib,unicodedata,gzip
from docx import Document
import pymupdf
import numpy as np
from run_experiments import HERE,DATA

NAME="SIBC_华理学报投稿审阅稿"
word=Document(HERE/(NAME+".docx"))
math_count=len(word.element.xpath(".//m:oMath"))
labels=[s for s in word.element.xpath(".//m:oMathPara//m:t/text()") if re.fullmatch(r"\(\d+\)",s)]
assert math_count>250
assert labels==[f"({n})" for n in range(1,15)]
assert len(word.inline_shapes)==3 and len(word.tables)==3
expected=[
["2","NOM","0.05308","—","—","—","—"],["2","PC","0.04008","24.50","95","1 011","540"],
["2","AF","0.04195","20.97","—","7 374","627"],["2","SIBC","0.04503","15.17","200","0","171"],
["4","NOM","0.05128","—","—","—","—"],["4","PC","0.03332","35.02","56","1 111","153"],
["4","AF","0.03911","23.74","—","7 587","651"],["4","SIBC","0.03783","26.23","126","0","26"]]
assert [[c.text for c in r.cells] for r in word.tables[1].rows[1:]]==expected
assert [[c.text for c in r.cells] for r in word.tables[2].rows[1:]]==[
["2","点估计","13.48","45","671"],["2","区间","9.90","1","299"],
["4","点估计","22.21","40","425"],["4","区间","18.26","2","169"]]
with pymupdf.open(HERE/(NAME+".pdf")) as pdf:
    assert len(pdf)==9
    assert sum(len(p.get_images()) for p in pdf)==0
    text=unicodedata.normalize("NFKC","\n".join(p.get_text() for p in pdf))
    assert "ε" in text and "1-8" not in text
    assert all(t not in text for t in ["见补充材料","Python","C++","Windows","NumPy","P95","工况","Attacksin"])
    assert "15.17%" in text and "26.23%" in text
    page_count=len(pdf)
assert len(list((HERE/"pages").glob("page_*.png")))==page_count
source=(HERE/"manuscript.md").read_text(encoding="utf8")
intro=source.split("## 0　引言")[1].split("## 1　")[0]
assert len(intro.strip().split("\n\n"))==6
seen=[]
for start,end in re.findall(r"\[(\d+)(?:[–-](\d+))?\]",intro):
    for n in range(int(start),int(end or start)+1):
        if n not in seen:seen.append(n)
assert seen==list(range(1,29))
assert r"\rho" not in source
refs=source.split("## 参考文献")[1].split("## Compensation")[0]
ids=re.findall(r"(?m)^\[(\d+)\]",refs)
assert ids==[str(n) for n in range(1,30)]
old_source=(HERE/"source_snapshot.md")
if old_source.exists():
    old=old_source.read_text(encoding="utf8")
    doi_pattern=r"DOI: ([^\s]+)"
    assert re.findall(doi_pattern,refs)==re.findall(doi_pattern,old.split("参考文献")[1])
plain=DATA/'per_trial.csv'
stream=plain.open(encoding='utf8') if plain.exists() else gzip.open(DATA/'per_trial.csv.gz','rt',encoding='utf8')
with stream:rows=list(csv.DictReader(stream))
summary=[]
for z in [2,4]:
    curve=np.genfromtxt(DATA/f"mean_Z{z}.csv",delimiter=",",names=True)
    for method in ["NOM","PC","AF","SIBC"]:
        selected=[r for r in rows if r["Z"]==str(z) and r["method"]==method and r["group"] in ["fixed1","fixed2","fixed3","fixed4"]]
        assert len(selected)==8000
        assert abs(curve[method][50:562].mean()-np.mean([float(r["mse"]) for r in selected]))<1e-13
    for phase in ["fixed_attack","random"]:
        selected=[r for r in rows if r["Z"]==str(z) and r["method"]=="SIBC" and
            (r["group"].startswith("random") if phase=="random" else r["group"] in ["fixed1","fixed2","fixed3","fixed4"])]
        assert len(selected)==(6000 if phase=="random" else 8000)
        if phase=="fixed_attack":assert sum(int(r["full_single"]) for r in selected)==0
        else:assert all(int(r["preactive"]) for r in selected if int(r["full_single"]))
        summary.append(dict(Z=z,phase=phase,n=len(selected),full_bad=sum(int(r["full_single"]) for r in selected),
            max_harm_steps=max(int(r["full_harm_steps"]) for r in selected)))
if plain.exists():
    with plain.open("rb") as src,gzip.open(DATA/"per_trial.csv.gz","wb",compresslevel=9) as target:
        while data:=src.read(1024*1024):target.write(data)
cal=[]
for z in [2,4]:
    for part in sorted(DATA.glob(f"cal_Z{z}_*.npz")):
        start=int(part.stem.split("_")[-1])
        values=np.load(part)["scores"]
        cal.extend((z,start+i,float(v)) for i,v in enumerate(values))
if cal:
    assert len(cal)==40000
    with gzip.open(DATA/"calibration.csv.gz","wt",encoding="utf8",newline="") as f:
        writer=csv.writer(f);writer.writerow(["Z","index","maximum_statistic"]);writer.writerows(cal)
else:
    with gzip.open(DATA/'calibration.csv.gz','rt',encoding='utf8') as f:
        assert len(list(csv.DictReader(f)))==40000
manifest={"page_count":page_count,"editable_math_objects":math_count,"equation_numbers":list(range(1,15)),
    "abstract_han_characters":len(re.findall(r"[\u4e00-\u9fff]",source.split("**摘要**")[1].split("**关键词**")[0])),
    "intro_han_characters":len(re.findall(r"[\u4e00-\u9fff]",intro)),
    "references":len(ids),"independent_verification":summary,
    "input_docx_sha256":"0450f78779ee8bf910274b83ce5c94d07b73bf890b2f7e03abe99e2abf153664",
    "sha256":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [HERE/(NAME+".docx"),HERE/(NAME+".pdf"),HERE/"manuscript.md"]}}
original=Path("D:/wenxian/SIBC_HLUST_review_20261213/SIBC_最小投影步长审阅稿.docx")
if original.exists():manifest["input_docx_sha256"]=hashlib.sha256(original.read_bytes()).hexdigest()
(HERE/"delivery_checks.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(manifest,ensure_ascii=False,indent=2))
