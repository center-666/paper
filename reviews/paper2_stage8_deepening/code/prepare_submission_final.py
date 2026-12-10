"""Generate the revised ten-page project's manuscript and tables from paired results."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","scipy==1.18.1"]
# ///
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("manuscript_submission_final.template.md")
DATA = ROOT/"submission_evidence/sibc_review/data"
CASES = ("normal","large_positive","large_negative","medium_positive","medium_negative")
LABELS = ("0","+0.35","−0.35","+0.25","−0.25")
METHODS = ("NOM","PC-window","Augmented","SIBC")
SHORT = ("NOM","PC","AF","SIBC")


def records(name, directory=DATA):
    with (directory/name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def aggregate():
    totals = {}
    archive = defaultdict(list)
    for row in records("trajectory_results.csv"):
        archive[row["group"], row["method"]].append(row)
    frozen = {(r["group"],r["method"]): r for r in records("summary.csv")}
    for case in CASES:
        n = 3000 if case == "normal" else 500
        nominal = np.array([float(r["window_mse"]) for r in archive[case, "NOM"]])
        for method in METHODS:
            rows = archive[case, method]
            assert [int(r["index"]) for r in rows] == list(range(n))
            mse = np.mean([float(r["window_mse"]) for r in rows])
            waits = [int(float(r["wait"])) for r in rows if r["wait"]]
            stats = dict(n=n, mse=mse, percent=100*(1-mse/nominal.mean()),
                         active=sum(int(r["active_steps_512"])>0 for r in rows),
                         full=sum(int(r["active_608"])>0 for r in rows),
                         single=sum(int(r["negative_steps"])>0 for r in rows),
                         cumulative=sum(float(r["conditional_sum"]) < -1e-10 for r in rows))
            if waits:
                stats["wait"] = median(waits)
            for key, value in stats.items():
                np.testing.assert_allclose(value, float(frozen[case,method][key]), rtol=0, atol=1e-12)
            totals[case,method] = stats
    for case in CASES[1:3]:
        curves = np.genfromtxt(DATA/(case+".csv"), delimiter=",", names=True)
        np.testing.assert_array_equal(curves["t"],np.arange(608))
        for method, col in zip(METHODS,SHORT):
            np.testing.assert_allclose(curves[col][50:562].mean(), totals[case,method]["mse"],
                                       rtol=0, atol=1e-14 if method=="SIBC" else 1e-9)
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
    mse=table(["偏置 / cm","仿真次数","窗口平均 MSE / cm²","","","","相对 NOM 降幅 / %","",""],
              [["","","NOM","PC","AF","SIBC","PC","AF","SIBC"],*rows])
    rows=[]
    for k,label in (("active","输出修正仿真次数"),("single","至少一次单步条件 MSE 增大次数"),
                    ("cumulative","累计条件 MSE 增大次数")):
        for i,(method,short) in enumerate(zip(METHODS[1:],SHORT[1:])):
            rows.append([label if i==0 else "",short,*[totals[c,method][k] for c in CASES]])
    counts=table(["统计指标","方法","无攻击 (3000)",*[s+" cm (500)" for s in LABELS[1:]]],rows)
    source=TEMPLATE.read_text(encoding="utf8").replace("{{mse}}",mse).replace("{{counts}}",counts)
    values = {}
    for case, tag in zip(CASES[1:3], ("p","n")):
        stats = totals[case, "SIBC"]
        values["pos" if tag=="p" else "neg"] = f"{stats['percent']:.2f}"
        values["w"+tag] = f"{stats['wait']:g}"
    assert values["wp"] == values["wn"]
    assert [totals[c,"SIBC"]["active"] for c in CASES] == [0,391,383,218,199]
    assert totals["normal","SIBC"]["full"] == 0
    assert all(totals[c,"SIBC"][k] == 0 for c in CASES for k in ("single","cumulative"))
    first = np.genfromtxt(DATA/"first.csv",delimiter=",",names=True)
    onset = np.flatnonzero(abs(first["a1"])+abs(first["a2"]))[0]
    assert onset == 256
    values["first"] = str(onset)
    timings = json.loads((DATA/"timing.json").read_text(encoding="utf8"))
    for flag,name,n,digits in (("0","regular",12080,3),("1","query",80,2)):
        sample = timings[name]
        assert sample["n"] == n
        for token,key in (("tm","mean_ms"),("tp","p95_ms"),("tx","max_ms")):
            values[token+flag] = f"{sample[key]:.{digits}f}"
    for key,v in values.items():
        source=source.replace("{{"+key+"}}",v)
    assert "{{" not in source
    (ROOT/"manuscript_submission_final.md").write_text(source,encoding="utf8")

if __name__=="__main__":
    main()
