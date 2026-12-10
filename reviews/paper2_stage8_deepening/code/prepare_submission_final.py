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
NAMES=("NOM [1]","PC [28]","AF [15]",r"SIBC ($\varepsilon=0.001$)",r"SIBC ($\varepsilon=0.01$)")


def table(header,rows):
    def line(cells):
        return "| "+" | ".join(map(str,cells))+" |"
    return "\n".join(line(row) for row in [header,["---"]*len(header),*rows])


def risk_summary(stats):
    rows=[]
    for m in METHODS[1:]:
        attacked=[stats[g,m] for g in GROUPS[1:]]
        n=sum(int(r["n"]) for r in attacked)
        row={k:Decimal(100)*sum(int(r[k]) for r in attacked)/n for k in ("active","single","cumulative")}
        healthy=stats["normal",m]
        row["false"]=Decimal(100)*int(healthy["active"])/int(healthy["n"])
        row["peak"]=max(float(r["peak"]) for r in attacked)
        rows.append(row)
    return rows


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
            if (g=="normal" and m=="S001") or (g!="normal" and m=="S01"):
                cell=f"**{cell}**"
            cells.append(cell)
        rows.append([label,*cells])
    mse=table(["偏置幅值 / cm",*NAMES],rows)
    rows=[]
    for m,name,r in zip(METHODS[1:],NAMES[1:],risk_summary(stats)):
        cells=["×" if m=="PC" else "✓",percent(r["false"],1 if r["false"]==100 else 2),
               *[percent(r[key],1) for key in ("active","single","cumulative")],f'{r["peak"]:.4f}']
        if m in METHODS[-2:]:
            cells=[f"**{v}**" if v in ("✓","0.00%","0.0%","0.0000") else v for v in cells]
        rows.append([name,*cells])
    counts=table(["方法","免离线整定","无攻击误补偿率","攻击启用率","攻击单步恶化率","攻击累计恶化率",r"$B_{\max}$ / cm²"],rows)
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
