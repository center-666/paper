"""Generate the revised ten-page project's manuscript and tables from paired results."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","scipy==1.18.1"]
# ///
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np
from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("manuscript_submission_final.template.md")
DATA = ROOT/"submission_evidence/sibc_review/data"
CASES = ("normal","large_positive","large_negative","medium_positive","medium_negative")
LABELS = ("0","+0.35","−0.35","+0.25","−0.25")
METHODS = ("NOM","PC-window","Augmented","SIBC")
SHORT = ("NOM","PC","AF","SIBC")

def records(name):
    with (DATA/name).open(encoding="utf8-sig") as f:
        return list(csv.DictReader(f))

def aggregate():
    groups=defaultdict(list)
    for row in records("trajectory_results.csv"):
        if row["method"] in METHODS:
            groups[row["group"],row["method"]].append(row)
    frozen={(r["group"],r["method"]):r for r in records("summary.csv")}
    totals={}
    for case in CASES:
        nominal=np.array([float(r["window_mse"]) for r in groups[case,"NOM"]])
        for method in METHODS:
            rows=groups[case,method]
            n=3000 if case=="normal" else 500
            assert [int(r["index"]) for r in rows]==list(range(n))
            mse=np.array([float(r["window_mse"]) for r in rows])
            diff=nominal-mse
            width=t.ppf(.975,n-1)*diff.std(ddof=1)/np.sqrt(n)
            stats=dict(n=n,mse=mse.mean(),percent=100*diff.mean()/nominal.mean(),
                       improvement=diff.mean(),ci_low=diff.mean()-width,ci_high=diff.mean()+width,
                       active=sum(int(r["active_steps_512"])>0 for r in rows),
                       full=sum(int(r["active_608"]) for r in rows),
                       single=sum(int(r["negative_steps"])>0 for r in rows),
                       cumulative=sum(float(r["conditional_sum"]) < -1e-10 for r in rows))
            waits=[float(r["wait"]) for r in rows if r["wait"]]
            if waits:
                stats["wait"]=median(waits)
            for k,v in stats.items():
                np.testing.assert_allclose(v,float(frozen[case,method][k]),atol=1e-12,rtol=0,
                                           err_msg=f"{case} {method} {k}")
            totals[case,method]=stats
    for case in CASES[1:3]:
        rows=np.genfromtxt(DATA/(case+".csv"),delimiter=",",names=True)
        np.testing.assert_array_equal(rows["t"],np.arange(608))
        for method,column in zip(METHODS,SHORT):
            np.testing.assert_allclose(rows[column][50:562].mean(),totals[case,method]["mse"],
                                       rtol=0,atol=1e-9)
    assert [totals[c,"SIBC"]["active"] for c in CASES[1:]]==[391,383,218,199]
    return totals

def table(header,rows):
    def line(cells):
        return "| "+" | ".join(map(str,cells))+" |"
    return "\n".join([line(header),line(["---"]*len(header)),*(line(row) for row in rows)])

def main():
    totals=aggregate()
    rows=[]
    for case,label in zip(CASES,LABELS):
        row=[label,totals[case,"NOM"]["n"]]
        row.extend(format(totals[case,m]["mse"],".5f") for m in METHODS)
        for m in METHODS[1:]:
            digits=3 if case=="normal" and m=="PC-window" else 2
            row.append(f"{totals[case,m]['percent']:.{digits}f}".replace("-","−"))
        rows.append(row)
    mse=table(["偏置 / cm","轨迹数","窗口平均 MSE / cm²","","","","相对 NOM 降幅 / %","",""],
              [["","","NOM","PC","AF","SIBC","PC","AF","SIBC"],*rows])
    rows=[]
    for k,label in (("active","至少一次非零修正"),("single","至少一次单步条件 MSE 增大"),
                    ("cumulative","累计条件 MSE 增大")):
        for i,(method,short) in enumerate(zip(METHODS[1:],SHORT[1:])):
            rows.append([label if i==0 else "",short,*[totals[c,method][k] for c in CASES]])
    counts=table(["窗口内指标","方法","正常（3000）",*[s+"（500）" for s in LABELS[1:]]],rows)
    source=TEMPLATE.read_text(encoding="utf8").replace("{{mse}}",mse).replace("{{counts}}",counts)
    (ROOT/"manuscript_submission_final.md").write_text(source,encoding="utf8")

if __name__=="__main__":
    main()
