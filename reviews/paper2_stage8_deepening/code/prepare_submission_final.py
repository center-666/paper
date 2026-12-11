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
    # Table 1: frozen online and numerical settings from stage9_audit and source.
    implementation=table(["项目","参数取值"],[
        ["方向候选幅值 / cm",r"$\{\pm0.07,\pm0.14,\pm0.21,\pm0.28,\pm0.35\}$，同分时按网格顺序取首个极大值"],
        ["候选方向归一化",r"按 $\ell_\infty$ 范数归一化并保留 6 位小数；范数小于 $10^{-14}$ 时不提出方向"],
        ["连续检验门限",r"$h_t>10^{-9}$ 且存在网格候选超过 $h_t+10^{-9}$ 时检验；排除门限为 $h_t-10^{-9}$"],
        ["分段上界计算","按发送概率为零的临界幅值分段，每段最多 58 次切线二分；未收敛、非有限值或不可继续细分时保留候选"],
        ["投影下界二分",r"步距 $u=0.00025\lVert\tilde{\boldsymbol d}\rVert_1$，以可行网格候选给出初始上界，整数二分至相邻格点"],
        ["失败分支与风险判别",r"未取得新正下界时沿用旧方向和区间；区间交集全空时仅本步取零补偿；条件风险判别容差为 $10^{-10}\,\mathrm{cm}^2$"]])
    # Table 2: exact paired means and confidence half-widths from the stage9 audit.
    mse_audit={(r["group"],r["method"]):r for r in read_audit("paired_window_mse.csv")}
    mse_rows=[]
    for group,label in zip(GROUPS,LABELS):
        values=[stats[group,m] for m in METHODS]
        cells=[]
        for method,r in zip(METHODS,values):
            reduction=100*(1-float(r["mse"])/float(values[0]["mse"]))
            change=f"{reduction:.2f}%".replace("-","−")
            if group=="normal" and method=="S01" and 0<abs(reduction)<.001:
                change="0.00%*"
            value=Decimal(str(100*float(r["mse"]))).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
            if method=="NOM":
                cells.append(f"{value:.2f} ({change})")
            else:
                ci_row=mse_audit[group,method]
                delta=Decimal(str(100*float(ci_row["NOM_minus_method"])))
                half=Decimal(str(50*(float(ci_row["ci_high"])-float(ci_row["ci_low"]))))
                ci=f"Δ={delta:+.2f}±{half:.2f}".replace("-0.00","0.00")
                cells.append(f"{value:.2f} ({change})<br>{ci}")
        mse_rows.append([label,*cells])
    mse=table(["偏置幅值 / cm",*NAMES],mse_rows)
    # Table 3: attack-free full-history and biased-window/full-history counts.
    safety=read_audit("safety_by_horizon.csv")
    risk_rows=[]
    for method,name in zip(METHODS[1:],NAMES[1:]):
        healthy=next(r for r in safety if (r["method"],r["group"],r["horizon"])==(method,"normal","full"))
        def total(horizon,key):
            return sum(int(r[key]) for r in safety if r["method"]==method and r["group"]!="normal" and r["horizon"]==horizon)
        n=int(healthy["n"]);k=int(healthy["active"]);enabled=total("window","active")
        healthy_rate=f"{100*k/n:.1f}" if k==n else f"{100*k/n:.2f}"
        peak=max(float(r["Bmax"]) for r in safety if r["method"]==method and r["group"]!="normal" and r["horizon"]=="full")
        risk_rows.append([name,"否" if method=="PC" else "是",f"{k} ({healthy_rate}%)",
            percent(Decimal(100)*enabled/2000,1),
            f"{total('window','single')} ({total('full','single')})",
            f"{total('window','cumulative')} ({total('full','cumulative')})",f"{peak:.4f}"])
    counts=table(["补偿方法","免无攻击仿真标定","无攻击非零修正<br>（全程 3000 次）","启动率（统计时段）",
        "单步条件 MSE 增大<br>（统计时段，全程）","累计条件 MSE 增大<br>（统计时段，全程）",r"$B_{\max}$ / cm$^2$"],risk_rows)
    # Table 4: point-compensation variants at the medium bias magnitude.
    audit_rows=read_audit("paired_window_mse.csv")
    risk_audit=read_audit("safety_by_horizon.csv")
    variants=(("PC","网格 PC（主表）","9.9513"),
              ("cont01","连续 PC","10.0020"),
              ("grid1","网格 PC（1%）","7.1384"),
              ("cont1","连续 PC（1%）","7.1737"))
    # grid1 at 0.1% uses the original PC rows. 1% rows use the GLR replay.
    table4=[]
    for method,label,threshold in variants:
        groupvals=[]
        for group in ("medium_positive","medium_negative"):
            mname="PC" if label=="网格 PC（主表）" else method
            if label=="网格 PC（1%）":
                mname="grid1"
            stat=next(r for r in audit_rows if r["group"]==group and r["method"]==mname)
            safety_row=next(r for r in risk_audit if r["group"]==group and r["method"]==mname and r["horizon"]=="window")
            mean_mse=Decimal(str(float(stat["mean_MSE"])*100)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
            reduction=float(stat["reduction_pct"])
            groupvals.append((f"{mean_mse:.2f} ({reduction:.2f}%)",f"{safety_row['single']}，{safety_row['cumulative']}"))
        # The 0.1% grid-PC calibration uses its frozen empirical threshold.  Both 1% rows use independently calibrated peaks.
        target="0.1%" if "1%" not in label else "1.0%"
        false="0/3000" if target=="0.1%" else "30/3000"
        table4.append([label,f"{target} ({threshold})",false,*groupvals[0],*groupvals[1]])
    pc_table=table(["点补偿实现方式","标定目标<br>门限","无攻击<br>误补偿","+$0.25$ cm<br>MSE（降幅）","+$0.25$ cm<br>单步、累计增大",
        "−$0.25$ cm<br>MSE（降幅）","−$0.25$ cm<br>单步、累计增大"],table4)
    for g in GROUPS[1:3]:
        curves=np.genfromtxt(FIG/(g+".csv"),delimiter=",",names=True)
        for col,m in zip(("NOM","PC","AF","SIBC"),("NOM","PC","AF","S01")):
            assert abs(curves[col][50:562].mean()-float(stats[g,m]["mse"]))<1e-13
    example=json.loads((DATA/"verification.json").read_text())["example"]
    timings={r["packet"]:r for r in read_audit("timing_summary.csv") if float(r["epsilon"])==.01}
    values=dict(implementation=implementation,mse=mse,counts=counts,pc=pc_table,first=str(example["first"]),regular=f'{float(timings["0"]["mean_ms"]):.4f}',query=f'{float(timings["1"]["mean_ms"]):.3f}')
    for key,g in zip(("pos","neg"),GROUPS[1:3]):
        values[key]=f'{float(stats[g,"S01"]["reduction"]):.2f}'
    import gzip
    from scipy.stats import t
    with gzip.open(ROOT/"submission_evidence/stage9_audit/trajectories.csv.gz","rt",encoding="utf8") as f:
        paired=[row for row in csv.DictReader(f) if row["group"]=="large_positive" and row["method"] in ("wide","S01")]
    by_id={(int(row["index"]),row["method"]):float(row["mse"]) for row in paired}
    diff=np.array([by_id[i,"wide"]-by_id[i,"S01"] for i in range(500)])
    mean_diff=float(diff.mean())
    half=float(t.ppf(.975,499)*diff.std(ddof=1)/np.sqrt(500))
    values["wide_pair"]=f"$({mean_diff*1e4:.3f}\\pm{half*1e4:.3f})\\times10^{{-4}}$"
    source=TEMPLATE.read_text(encoding="utf8")
    for key,v in values.items():
        source=source.replace("{{"+key+"}}",v)
    assert "{{" not in source
    (ROOT/"manuscript_submission_final.md").write_text(source,encoding="utf8")


if __name__=="__main__":
    main()
