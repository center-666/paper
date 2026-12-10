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

def supplement_text():
    risk = records("supplement_risk.csv")
    periods = records("supplement_period.csv")
    assert len(risk) == 5000 and len(periods) == 600
    group = [r for r in risk if r["group"]=="large_positive"]
    peak = []
    for col in ("pc_peak","af_peak"):
        values = [float(r[col]) for r in group]
        peak.append((np.quantile(values,.95),max(values)))
    peak_text = (f"正大偏置组 500 次仿真中，PC 的第 95 百分位与最大值分别为 "
                 f"{peak[0][0]:.4f}、{peak[0][1]:.4f} cm²，AF 分别为 "
                 f"{peak[1][0]:.4f}、{peak[1][1]:.4f} cm²。")
    all_peaks = [[float(r[c]) for r in risk] for c in ("pc_peak","af_peak")]
    peak_text += (f"合并五组全部 5000 次仿真，两者的第 95 百分位分别为 "
                  f"{np.quantile(all_peaks[0],.95):.4f}、{np.quantile(all_peaks[1],.95):.4f} cm²，"
                  f"最大值分别为 {max(all_peaks[0]):.4f}、{max(all_peaks[1]):.4f} cm²。")
    post = []
    for case in CASES[1:3]:
        subset = [r for r in risk if r["group"]==case and r["post_nominal"]]
        ratio = sum(float(r["post_sibc"]) for r in subset)/sum(float(r["post_nominal"]) for r in subset)
        post.append((len(subset),100*(1-ratio)))
    post_text = (f"正、负大偏置组分别有 {post[0][0]}、{post[1][0]} 次启用，"
                 f"启用后子窗口的平均 MSE 降幅分别为 {post[0][1]:.2f}% 和 {post[1][1]:.2f}%。")
    percent, active, delay, increases = [], [], [], []
    for period in (128,64,32):
        subset = [r for r in periods if int(r["period"])==period]
        assert [int(r["index"]) for r in subset]==list(range(200))
        waits = [int(r["delay"]) for r in subset if r["delay"]]
        ratio = sum(float(r["sibc"]) for r in subset)/sum(float(r["nominal"]) for r in subset)
        percent.append(f"{100*(1-ratio):.2f}%")
        active.append(f"{100*len(waits)/len(subset):g}%")
        delay.append(str(int(median(waits))))
        increases.append(sum(int(r["increased"]) for r in subset))
    period_text = ("为考察更新间隔，从正大偏置组按生成顺序取前 200 次仿真，"
                   "在相同接收记录上配对比较。固定误排除概率上限为 0.001，"
                   "间隔依次取 128、64、32 步，从各间隔末步至 $t=511$ 分别更新 4、8、16 次。"
                   f"窗口平均 MSE 降幅依次为 {'、'.join(percent)}，启用率为 {'、'.join(active)}，"
                   f"已启用仿真的首次响应延迟中位数为 {'、'.join(delay)} 步。"
                   f"三种间隔下至少一次单步条件均方误差增大的仿真次数依次为 "
                   f"{'、'.join(map(str,increases))}。")
    matched = records("matched_windows.csv")
    assert [int(r["enabled"]) for r in matched] == [391,383,218,199]
    assert all(float(r["sibc_peak"])==0 for r in matched)
    mean_text = ["、".join(format(float(r[m]),".5f") for m in ("PC","AF","SIBC")) for r in matched[:2]]
    matched_text = (f"在同一批已启用仿真的相同子窗口，正大偏置组 PC、AF、SIBC 的平均 MSE "
                    f"分别为 {mean_text[0]} cm²，负大偏置组分别为 {mean_text[1]} cm²。")
    return dict(peak=peak_text,post=post_text,period=period_text,matched=matched_text)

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
    for k,label in (("active","启用补偿次数"),("single","至少一次单步条件 MSE 增大次数"),
                    ("cumulative","累计条件 MSE 增大次数")):
        for i,(method,short) in enumerate(zip(METHODS[1:],SHORT[1:])):
            rows.append([label if i==0 else "",short,*[totals[c,method][k] for c in CASES]])
    counts=table(["统计指标","方法","无攻击 (3000)",*[s+" cm (500)" for s in LABELS[1:]]],rows)
    source=TEMPLATE.read_text(encoding="utf8").replace("{{mse}}",mse).replace("{{counts}}",counts)
    for name, paragraph in supplement_text().items():
        source = source.replace("{{"+name+"}}",paragraph)
    (ROOT/"manuscript_submission_final.md").write_text(source,encoding="utf8")

if __name__=="__main__":
    main()
