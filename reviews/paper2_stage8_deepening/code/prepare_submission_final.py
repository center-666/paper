"""Build publication tables from the verified zero-offset runs and check the figure inputs."""
import csv
import json
from pathlib import Path
from statistics import mean
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"submission_evidence/fixed_direction_final/path_a_rt0/results"
FIG=ROOT/"submission_evidence/packet_rt0_final"
TEMPLATE=Path(__file__).with_name("manuscript_submission_final.template.md")
GROUPS=("normal","large_positive","large_negative","medium_positive","medium_negative")
LABELS=("0","+0.35","−0.35","+0.25","−0.25")
METHODS=("NOM","PC","AF","S001","S01")
NAMES=("NOM","PC","AF","S1","S2")


def table(header,rows):
    def line(cells):
        return "| "+" | ".join(map(str,cells))+" |"
    return "\n".join(line(row) for row in [header,["---"]*len(header),*rows])


def main():
    with (DATA/"summary.csv").open() as f:
        stats={(r["group"],r["method"]):r for r in csv.DictReader(f)}
    with (DATA/"runs.csv").open() as f:
        runs=list(csv.DictReader(f))
    rows=[]
    for g,label in zip(GROUPS,LABELS):
        values=[stats[g,m] for m in METHODS]
        for m,r in zip(METHODS,values):
            batch=[v for v in runs if (v["group"],v["method"])==(g,m)]
            assert len(batch)==int(r["n"])
            assert abs(mean(float(v["mse"]) for v in batch)-float(r["mse"]))<1e-14
            for key in ("active","single","cumulative","full"):
                assert sum(int(v[key]) for v in batch)==int(r[key])
            assert max(float(v["peak"]) for v in batch)==float(r["peak"])
        reductions=[format(float(r["reduction"]),".5f" if g=="normal" and m=="S01" else ".2f").replace("-","−") for m,r in zip(METHODS[1:],values[1:])]
        rows.append([label,values[0]["n"],*[f'{float(r["mse"]):.5f}' for r in values],*reductions])
    mse=table(["偏置 / cm","仿真次数","窗口平均 MSE / cm²","","","","","相对 NOM 降幅 / %","","",""],[["","",*NAMES,*NAMES[1:]],*rows])
    rows=[]
    for key,label in (("active","输出修正仿真次数"),("single","至少一次单步条件 MSE 增大"),("cumulative","累计条件 MSE 增大"),("peak","最大单步条件 MSE 增量")):
        for i,(m,name) in enumerate(zip(METHODS[1:],NAMES[1:])):
            values=[stats[g,m][key] for g in GROUPS]
            if key=="peak":
                values=[f"{float(v):.5f}" for v in values]
            rows.append([label if i==0 else "",name,*values])
    counts=table(["统计指标","方法","无攻击 (3000)",*[l+" cm (500)" for l in LABELS[1:]]],rows)
    for method,single,cumulative,peak in (("PC",174,33,.34792),("AF",1837,92,1.10004)):
        biased=[stats[g,method] for g in GROUPS[1:]]
        assert sum(int(r["single"]) for r in biased)==single
        assert sum(int(r["cumulative"]) for r in biased)==cumulative
        assert round(max(float(r["peak"]) for r in biased),5)==peak
    for g in GROUPS[1:3]:
        curves=np.genfromtxt(FIG/(g+".csv"),delimiter=",",names=True)
        for col,m in zip(("NOM","PC","AF","SIBC"),("NOM","PC","AF","S01")):
            assert abs(curves[col][50:562].mean()-float(stats[g,m]["mse"]))<1e-13
    example=json.loads((DATA/"verification.json").read_text())["example"]
    timings=json.loads((DATA/"timing.json").read_text())
    values=dict(mse=mse,counts=counts,first=str(example["first"]),regular=f'{timings[0]["mean_ms"]:.3f}',query=f'{timings[1]["mean_ms"]:.3f}')
    for key,g in zip(("pos","neg"),GROUPS[1:3]):
        values[key]=f'{float(stats[g,"S01"]["reduction"]):.2f}'
    source=TEMPLATE.read_text(encoding="utf8")
    for key,v in values.items():
        source=source.replace("{{"+key+"}}",v)
    assert "{{" not in source
    (ROOT/"manuscript_submission_final.md").write_text(source,encoding="utf8")


if __name__=="__main__":
    main()
