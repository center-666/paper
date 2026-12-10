"""Rebuild the advisor copy from the registered runs and the journal layout."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","scipy==1.18.1","matplotlib==3.11.2","pypandoc-binary==1.17","python-docx==1.2.0","pymupdf==1.28.2"]
# ///
import csv
from collections import defaultdict
from pathlib import Path
import re
import sys
import subprocess
from pypandoc import get_pandoc_path
from statistics import median

import numpy as np
from scipy.stats import t



HERE = Path(__file__).resolve().parent
FORMAL = HERE.parent / "sibc_frozen_formal_20261210"
FROZEN = FORMAL / "concise_revision"
sys.path.insert(0, str(FORMAL))
from typeset import build
from figures import system, results
sys.path.insert(0, str(FROZEN))
from replay import replay

CASES = ("normal","large_positive","large_negative","medium_positive","medium_negative")
LABELS = ("0","+0.35","−0.35","+0.25","−0.25")
METHODS = ("NOM","PC-window","Augmented","SIBC")

def read_csv(name):
    with (FROZEN/name).open(encoding="utf8-sig") as f:
        return list(csv.DictReader(f))

def statistics():
    groups=defaultdict(list)
    for row in read_csv("trajectory_results.csv"):
        if row["method"] in METHODS:
            groups[row["group"],row["method"]].append(row)
    reference={(r["group"],r["method"]):r for r in read_csv("summary.csv")}
    summary={}
    for case in CASES:
        nominal=np.array([float(r["window_mse"]) for r in groups[case,"NOM"]])
        for method in METHODS:
            key=case,method
            records=groups[key]
            n=3000 if case=="normal" else 500
            assert [int(r["index"]) for r in records]==list(range(n))
            mse=np.array([float(r["window_mse"]) for r in records])
            diff=nominal-mse
            width=t.ppf(.975,n-1)*diff.std(ddof=1)/np.sqrt(n)
            stats=dict(n=n,mse=mse.mean(),percent=100*diff.mean()/nominal.mean(),
                       improvement=diff.mean(),ci_low=diff.mean()-width,ci_high=diff.mean()+width,
                       active=sum(int(r["active_steps_512"])>0 for r in records),
                       single=sum(int(r["negative_steps"])>0 for r in records),
                       cumulative=sum(float(r["conditional_sum"]) < -1e-10 for r in records),
                       full=sum(int(r["active_608"]) for r in records))
            waits=[float(r["wait"]) for r in records if r["wait"]]
            if waits:
                stats["wait"]=median(waits)
            for metric,value in stats.items():
                np.testing.assert_allclose(value,float(reference[key][metric]),atol=1e-12,rtol=0,
                                           err_msg=f"{case} {method} {metric}")
            summary[key]=stats
    return summary

def table(header, rows):
    def line(cells):
        return "| "+" | ".join(map(str,cells))+" |"
    return "\n".join([line(header),line(["---"]*len(header)),*(line(row) for row in rows)])

def main():
    summary=statistics()
    system()
    first=results(FROZEN,replay,summary)
    strong=summary["large_positive","SIBC"]
    active=sum(summary[c,"SIBC"]["active"] for c in CASES[1:])
    assert active==1191 and not any(summary[c,"SIBC"]["single"] or summary[c,"SIBC"]["cumulative"] for c in CASES)
    rows=[]
    for case,label in zip(CASES,LABELS):
        nom=summary[case,"NOM"]
        row=[label,nom["n"],format(nom["mse"],".5f")]
        for method in METHODS[1:]:
            s=summary[case,method]
            digits=3 if (case,method)==("normal","PC-window") else 2
            row.append(f"{s['mse']:.5f}（{s['percent']:.{digits}f}%）".replace("-","−"))
        rows.append(row)
    counts=[]
    for metric,label in (("active","至少一次非零补偿"),("single","至少一次单步条件 MSE 增大"),("cumulative","累计条件 MSE 增大")):
        for i,(method,short) in enumerate(zip(METHODS[1:],("PC","AF","SIBC"))):
            counts.append([label if i==0 else "",short,*[summary[c,method][metric] for c in CASES]])
    original=(FROZEN/"revision.md").read_text(encoding="utf8")
    appendix=original.split("### 附录　参考预测分布",1)[1].split("## 参考文献",1)[0].strip()
    refs=re.findall(r"(?m)^\[\d+\] (.+)$",original)
    assert len(refs)==7
    values=dict(first=first,active=active,positive=f"{strong['percent']:.2f}",
        negative=format(summary["large_negative","SIBC"]["percent"],".2f"),appendix=appendix,
        references="\n\n".join(f"[{i}] {refs[j]}" for i,j in enumerate((0,1,2,3,4,6,5),1)),
        table_mse=table(["偏置 / cm","轨迹数","NOM","PC","AF","SIBC"],rows),
        table_counts=table(["窗口内指标","方法","正常（3000）",*[s+"（500）" for s in LABELS[1:]]],counts))
    text=(HERE/"body.md").read_text(encoding="utf8")
    text=re.sub(r"\{\{(\w+)\}\}",lambda m:str(values[m[1]]),text)
    tags=re.findall(r"\\tag\{@(\w+)\}",text)
    text=re.sub(r"@([a-z]+)",lambda m:str(tags.index(m[1])+1),text)
    source=HERE/"advisor.md"
    source.write_text(text,encoding="utf8")
    build(source,HERE)
    subprocess.run([get_pandoc_path(),"verification.md","--pdf-engine=xelatex",
                    "--template",str(FORMAL/"journal_template.tex"),
                    "--pdf-engine-opt=--disable-installer","-o","verification.pdf"],
                   cwd=HERE,check=True)
    import pymupdf
    with pymupdf.open(HERE/"verification.pdf") as note:
        assert len(note)==1
    print(f"First action {first}, active {active}, equations {len(tags)}")

if __name__=="__main__":
    main()
