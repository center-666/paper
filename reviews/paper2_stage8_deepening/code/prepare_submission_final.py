"""Build publication tables from the verified zero-offset runs and check the figure inputs."""
from decimal import Decimal, ROUND_HALF_UP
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
NAMES=("NOM [1]","PC [16]","AF [15]",r"SIBC ($\varepsilon=0.001$)",r"SIBC ($\varepsilon=0.01$)")


def table(header,rows):
    def line(cells):
        return "| "+" | ".join(map(str,cells))+" |"
    return "\n".join(line(row) for row in [header,["---"]*len(header),*rows])


def read_audit(name):
    with (ROOT/"submission_evidence/stage9_audit"/name).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def percent(value,places):
    return f"{value.quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP):.{places}f}%"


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
        cells=[]
        for m,r in zip(METHODS,values):
            reduction=100*(1-float(r["mse"])/float(values[0]["mse"]))
            assert abs(reduction-float(r["reduction"]))<1e-11
            change=f"{reduction:.2f}%".replace("-","−")
            if g=="normal" and m=="S01":
                assert 0<abs(reduction)<.001
                change="0.00%*"
            cell=f'{100*float(r["mse"]):.2f} ({change})'
            cells.append(cell)
        rows.append([label,*cells])
    mse=table(["偏置幅值 / cm",*NAMES],rows)
    rows=[]
    safety=read_audit("safety_by_horizon.csv")
    for m,name in zip(METHODS[1:],NAMES[1:]):
        healthy=next(r for r in safety if (r["method"],r["group"],r["horizon"])==(m,"normal","full"))
        def total(horizon,key):
            return sum(int(r[key]) for r in safety if r["method"]==m and r["group"]!="normal" and r["horizon"]==horizon)
        n=int(healthy["n"]); k=int(healthy["active"])
        enabled=total("window","active")
        peak=max(float(r["Bmax"]) for r in safety if r["method"]==m and r["group"]!="normal" and r["horizon"]=="full")
        rows.append([name,"否" if m=="PC" else "是",f"{k}/{n} ({100*k/n:.{1 if k==n else 2}f}%)",
                     percent(Decimal(100)*enabled/2000,1),
                     *[f'{total("window",key)} / {total("full",key)}' for key in ("single","cumulative")],f"{peak:.4f}"])
    counts=table(["补偿方法","无需无攻击样本标定门限","无攻击非零修正（全程仿真608步）","补偿启动比例（攻击后统计时段）",
                  "单步条件 MSE 增大次数","累计条件 MSE 增大次数",r"最大单步条件 MSE 增大量 $B_{\max}$ / cm²"],rows)
    for g in GROUPS[1:3]:
        curves=np.genfromtxt(FIG/(g+".csv"),delimiter=",",names=True)
        for col,m in zip(("NOM","PC","AF","SIBC"),("NOM","PC","AF","S01")):
            assert abs(curves[col][50:562].mean()-float(stats[g,m]["mse"]))<1e-13
    example=json.loads((DATA/"verification.json").read_text())["example"]
    timings={r["packet"]:r for r in read_audit("timing_summary.csv") if float(r["epsilon"])==.01}
    values=dict(mse=mse,counts=counts,first=str(example["first"]),regular=f'{float(timings["0"]["mean_ms"]):.4f}',query=f'{float(timings["1"]["mean_ms"]):.3f}')
    for key,g in zip(("pos","neg"),GROUPS[1:3]):
        values[key]=f'{float(stats[g,"S01"]["reduction"]):.2f}'
    source=TEMPLATE.read_text(encoding="utf8")
    for key,v in values.items():
        source=source.replace("{{"+key+"}}",v)
    assert "{{" not in source
    (ROOT/"manuscript_submission_final.md").write_text(source,encoding="utf8")


if __name__=="__main__":
    main()
