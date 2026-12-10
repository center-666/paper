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

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("manuscript_submission_final.template.md")
DATA = ROOT/"submission_evidence/sibc_review/data"
CASES = ("normal","large_positive","large_negative","medium_positive","medium_negative")
LABELS = ("0","+0.35","−0.35","+0.25","−0.25")
METHODS = ("NOM","PC-window","Augmented","FI")
SHORT = ("NOM","PC","AF","FI")

FI = DATA.parents[1] / 'fi_final'

def records(name, directory=DATA):
    with (directory/name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def aggregate():
    totals = {}
    archive = defaultdict(list)
    for row in records("trajectory_results.csv"):
        archive[row["group"], row["method"]].append(row)
    groups = defaultdict(list)
    for row in records("runs.csv", FI):
        assert row["method"] == "FI" and row["period"] == "128"
        groups[row["group"]].append(row)
    assert set(groups) == set(CASES)
    for case in CASES:
        n = 3000 if case == "normal" else 500
        rows = groups[case]
        assert [int(r["index"]) for r in rows] == list(range(n))
        nominal = np.array([float(r["nom"]) for r in rows])
        for method in ("NOM","PC-window","Augmented","SIBC"):
            old = archive[case, method]
            assert [int(r["index"]) for r in old] == list(range(n))
            mse = np.array([float(r["window_mse"]) for r in old])
            if method == "NOM":
                np.testing.assert_allclose(mse, nominal, rtol=0, atol=1e-14)
            steps = np.array([int(r["active_steps_512"]) for r in old])
            totals[case,method] = dict(n=n,mse=mse.mean(),percent=100*(1-mse.mean()/nominal.mean()),
                active=int(sum(steps>0)),steps=steps.mean(),
                single=sum(int(r["negative_steps"])>0 for r in old),
                cumulative=sum(float(r["conditional_sum"]) < -1e-10 for r in old))
        mse = np.array([float(r["mse"]) for r in rows])
        waits = [int(r["wait"]) for r in rows if r["wait"]]
        totals[case,"FI"] = dict(n=n,mse=mse.mean(),percent=100*(1-mse.mean()/nominal.mean()),
            active=len(waits),full=sum(int(r["full"]) for r in rows),
            steps=np.mean([int(r["steps"]) for r in rows]),wait=median(waits) if waits else None,
            single=sum(int(r["single"]) for r in rows),cumulative=sum(int(r["cumulative"]) for r in rows))
    for case in CASES[1:3]:
        baselines = np.genfromtxt(DATA/(case+".csv"),delimiter=",",names=True)
        fi = np.genfromtxt(FI/(case+".csv"),delimiter=",",names=True)
        for method,col in zip(METHODS, SHORT):
            data = fi if method == "FI" else baselines
            np.testing.assert_array_equal(data["t"],np.arange(608))
            np.testing.assert_allclose(data[col][50:562].mean(), totals[case,method]["mse"],rtol=0,atol=1e-14 if method=="FI" else 1e-9)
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
              [["","","NOM","PC","AF","FI","PC","AF","FI"],*rows])
    rows=[]
    for k,label in (("active","输出修正仿真次数"),("single","至少一次单步条件 MSE 增大次数"),
                    ("cumulative","累计条件 MSE 增大次数")):
        for i,(method,short) in enumerate(zip(METHODS[1:],SHORT[1:])):
            rows.append([label if i==0 else "",short,*[totals[c,method][k] for c in CASES]])
    counts=table(["统计指标","方法","无攻击 (3000)",*[s+" cm (500)" for s in LABELS[1:]]],rows)
    source=TEMPLATE.read_text(encoding="utf8").replace("{{mse}}",mse).replace("{{counts}}",counts)
    values = {}
    for case, tag in zip(CASES[1:3], ("p","n")):
        fi, fixed = totals[case,"FI"], totals[case,"SIBC"]
        values.update({("pos" if tag=="p" else "neg"):f"{fi['percent']:.2f}",
                       "o"+tag:f"{fixed['percent']:.2f}", "s"+tag:f"{fi['steps']:.1f}",
                       "os"+tag:f"{fixed['steps']:.1f}", "w"+tag:f"{fi['wait']:g}"})
    assert totals["normal","FI"]["full"] == 0
    assert all(totals[c,"FI"][k] == 0 for c in CASES for k in ("single","cumulative"))
    first = np.genfromtxt(FI/"first.csv",delimiter=",",names=True)
    values["first"] = str(np.flatnonzero(abs(first["a1"])+abs(first["a2"]))[0])
    timings = records("timing.csv",FI)
    for flag,n,digits in (("0",12080,3),("1",80,2)):
        sample = [float(r["ns"])/1e6 for r in timings if r["update"]==flag]
        assert len(sample)==n
        for key,v in (("tm",np.mean(sample)),("tp",np.percentile(sample,95)),("tx",max(sample))):
            values[key+flag] = f"{v:.{digits}f}"
    for key,v in values.items():
        source=source.replace("{{"+key+"}}",v)
    assert "{{" not in source
    (ROOT/"manuscript_submission_final.md").write_text(source,encoding="utf8")

if __name__=="__main__":
    main()
