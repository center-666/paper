# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","scipy==1.18.1","matplotlib==3.11.2","pypandoc-binary==1.17","python-docx==1.2.0","pymupdf==1.28.2"]
# ///
"""Prepare the review manuscript from archived results only. Run with uv run --offline."""
from pathlib import Path
import csv
import gzip
import json
import sys
from tempfile import TemporaryDirectory
import numpy as np
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
REPO = STAGE.parents[1]
sys.path.insert(0, str(STAGE/"code"))
import build_submission_final as typeset
import build_final_figures as figures
from prepare_submission_final import table

F = REPO/"experiments/p2_final_baselines_20261212"
C = REPO/"experiments/p2_fair_comparison_20261211"
G = ["normal","large_positive","large_negative","medium_positive","medium_negative"]
B = ["0","+0.35","−0.35","+0.25","−0.25"]
M = ["NOM","PC-MC-0.001","PC-MC-0.01","AF-original","SIBC-0.001","SIBC-0.01"]
NAMES = ["NOM","PC 0.1%","PC 1%","AF","SIBC 0.1%","SIBC 1%"]
ledger = []

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def record(place,metric,method,group,n,horizon,path,key,unit,shown):
    risk = method.split("-")[-1] if method.startswith(("PC-MC-","SIBC-")) else "—"
    ledger.append([place,metric,method,risk,group,n,horizon,path.relative_to(REPO).as_posix(),key,unit,shown])
    return shown

def exhibit(no,title,english,header,rows,note):
    return f"**表{no}　{title}**\n**Table {no}　{english}**\n\n"+table(header,rows)+"\n\n注："+note

def plot_outputs(per,loss):
    figures.OUT=OUT/"figures"
    plt.rcParams.update({"font.family":["Times New Roman","SimHei"],"mathtext.fontset":"stix",
                         "font.size":9,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
    figures.system(r"\boldsymbol{a}_t","仅修正输出，不参与反馈")
    figures.first_run(r"\boldsymbol{a}_t")
    cuts={}
    fig,axes=plt.subplots(1,2,figsize=(6.6,2.8),sharex=True,sharey=True,layout="constrained")
    for ax,risk in zip(axes,["0.001","0.01"]):
        for method,color,ls in [("PC-MC-"+risk,"#aa5522","--"),("AF-original","#333333","-."),("SIBC-"+risk,"#00529b","-")]:
            data=[r for r in loss if r["horizon"]=="f" and r["group"]!="normal" and r["method"]==method]
            assert len({(r["group"],r["index"]) for r in data})==len(data)==2000
            v=np.sort([float(r["cumulative_delta"]) for r in data])
            ax.ecdf(v,label=method.split("-")[0],color=color,ls=ls)
            record("图3","全程累计条件改善经验分布",method,"四攻击组合",2000,"0–607",F/"LOSS_PER_TRIAL.csv","horizon=f;group!=normal;cumulative_delta","cm²",f"全部2000点；范围 {v[0]:.8g} 至 {v[-1]:.8g}")
        ax.set_xscale("symlog",linthresh=.1)
        ax.axvline(0,lw=.6,color="0.65")
        ax.set_title("风险水平 "+("0.1%" if risk=="0.001" else "1%"))
        ax.set_xlabel("累计条件 MSE 改善量 / cm²")
        ax.grid(axis="y",alpha=.2)
    axes[0].set_ylabel("累计比例");axes[0].legend(frameon=False)
    figures.save(fig,"gain")
    fig,axes=plt.subplots(2,2,figsize=(6.6,4.2),sharex=True,sharey=True,layout="constrained")
    for ax,g,label in zip(axes.flat,G[1:],B[1:]):
        for m,ls,color in [(M[1],"--","#aa5522"),(M[2],"-","#aa5522"),(M[4],"--","#00529b"),(M[5],"-","#00529b")]:
            data=[r for r in per if r["method"]==m and r["group"]==g]
            assert len(data)==len({r["index"] for r in data})==500
            first=np.array([int(r["f_first"]) if r["f_first"] else 608 for r in data])
            times=np.arange(608)
            prop=np.searchsorted(np.sort(first),times,side="right")/len(data)
            cuts[g,m]=int(times[prop>=.5][0])-50 if np.any(prop>=.5) else "未达到"
            ax.step(times-50,prop,where="post",ls=ls,color=color,lw=1.2,label=NAMES[M.index(m)])
            record("图4/4.4","全样本首次启用中位等待",m,g,500,"0–607",C/"PER_TRIAL.csv","f_first;未启用视为+∞;累计比例首次≥0.5的t−50","步",cuts[g,m])
        ax.axhline(.5,color=".65",lw=.6); ax.axvline(0,color=".65",lw=.6)
        ax.set_title(label+" cm");ax.set_xlim(-50,557);ax.set_ylim(-.02,1.03)
    for ax in axes[:,0]:ax.set_ylabel("累计启用比例")
    for ax in axes[1]:ax.set_xlabel("相对攻击起点的步数")
    axes[0,0].legend(frameon=False,fontsize=7)
    figures.save(fig,"wait")
    return cuts

def main():
    primary=F/"MAIN_PRECISION_RISK.csv"
    stats={(r["group"],r["method"],r["horizon"]):r for r in read(primary)}
    loss=read(F/"LOSS_PER_TRIAL.csv")
    per=read(C/"PER_TRIAL.csv")
    costs=read(F/"MAIN_COST.csv")
    from check_data import check
    check(STAGE,F,C,read,stats,loss,per)
    med=plot_outputs(per,loss)
    precision=[]
    for g,b in zip(G,B):
        row=[b]
        for m in M:
            r=stats[g,m,"w"]
            reduction=float(r["reduction_percent"])
            display=f"{reduction:.2f}" if abs(reduction)>=.005 or reduction==0 else f"{reduction:.2g}"
            value=f"{100*float(r['mse']):.3f}" if m=="NOM" else f"{100*float(r['mse']):.3f} ({display}%)"
            row.append(record("表1","实际MSE及相对NOM降幅",m,g,r["N"],"50–561",primary,f"{g}/{m}/w:mse,reduction_percent","0.01 cm² (%)",value))
        precision.append(row)
    riskrows=[]
    for m,label in zip(M[1:],NAMES[1:]):
        h=stats["normal",m,"f"]
        a=[r for r in loss if r["group"]!="normal" and r["method"]==m and r["horizon"]=="f"]
        assert len(a)==len({(r["group"],r["index"]) for r in a})==2000
        vals=[h["activated_n"],f"{float(h['mean_norm2']):.3g}",f"{float(h['max_loss']):.3g}",str(sum(int(r['single']) for r in a)),str(sum(int(r['cumulative']) for r in a)),f"{max(float(r['max_single_loss']) for r in a):.4f}"]
        riskrows.append([label,*vals])
        for j,(field,v) in enumerate(zip(["activated_n","mean_norm2","max_loss","sum(single)","sum(cumulative)","max(max_single_loss)"],vals)):
            record("表2/摘要",field,m,"normal" if j<3 else "四攻击组合",3000 if j<3 else 2000,"0–607",primary if j<3 else F/"LOSS_PER_TRIAL.csv","horizon=f;"+field,"仿真数" if j in (0,3,4) else "cm²",v)
    costrows=[]
    for r in costs:
        m=r["method"]
        n=next(x["n"] for x in read(C/"TIMING.csv") if x["method"]==m and x["kind"]=="608_steps")
        fields=["threshold_calibration_n","dev_selection_n","608_steps_mean_ms","packet_mean_ms","all_steps_max_ms"]
        vals=[r[f] if j<2 else f"{float(r[f]):.3f}" for j,f in enumerate(fields)]
        costrows.append([NAMES[M.index(m)],*vals])
        for j,(f,v) in enumerate(zip(fields,vals)):
            record("表3",f,m,"单线程回放",n,"0–607",F/"MAIN_COST.csv",m+":"+f,"次" if j<2 else "ms",v)
    source=(OUT/"manuscript.template.md").read_text(encoding="utf8")
    gain=record("中英文摘要","相对NOM实际MSE降幅","SIBC-0.01",G[1],500,"50–561",primary,"large_positive/SIBC-0.01/w:reduction_percent","%",f"{float(stats[G[1],M[-1],'w']['reduction_percent']):.2f}")
    false=stats["normal",M[-1],"f"]["activated_n"]+"/3000"
    lock=json.loads((C/"LOCK.json").read_text())
    cal=next(r for r in read(F/"CALIBRATION_SIZE_SUMMARY.csv") if (r["n"],r["risk"],r["group"],r["horizon"])==("100","0.001","normal","f"))
    small=record("4.4","重复子集正常调整率均值",M[1],"normal",3000,"0–607",F/"CALIBRATION_SIZE_SUMMARY.csv","n=100;risk=.001;normal/f:activation_rate_mean","%",f"{100*float(cal['activation_rate_mean']):.2f}")
    values=dict(gain=gain,false=false.split('/')[0],false_en=false.split('/')[0]+" of 3,000",smallcal=small,pcwait=med[G[1],M[2]],sibcwait=med[G[1],M[5]])
    for i,risk in enumerate(["0.001","0.01"]):
        values["cut"+str(i)]=record("4.1","经验门限","PC-MC-"+risk,"独立正常标定",10000,"0–607",C/"LOCK.json","cuts."+risk,"log-GLR",f"{lock['cuts'][risk]:.4f}")
    for key,method in [("netpc",M[2]),("netaf","AF-original")]:
        group=[float(r["net_loss"]) for r in loss if r["group"]!="normal" and r["horizon"]=="f" and r["method"]==method]
        values[key]=record("4.3","平均累计净损失",method,"四攻击组合",len(group),"0–607",F/"LOSS_PER_TRIAL.csv","mean(net_loss);group!=normal;horizon=f","cm²",f"{np.mean(group):.3f}")
    values["precision_table"]=exhibit(1,"攻击后统计时段的平均估计误差","Window MSE and reduction relative to NOM",["偏置/cm",*NAMES],precision,"MSE 以 $10^{-2}$ cm² 计，括号内为相对 NOM 的降幅。每组含全部仿真，正常组采用相同窗口。")
    values["risk_table"]=exhibit(2,"正常输出调整与攻击期条件损失（全程）","Output adjustments and conditional losses over the full horizon",["方法","正常调整数","正常平均额外 MSE","正常最大损失","攻击单步增大数","攻击累计增大数","攻击最大损失"],riskrows,"前三项按全部3000次正常仿真统计，后三项按全部2000次有偏置仿真统计。平均为每步每次仿真的均值，最大为单步最大值，损失单位为 cm²。")
    values["cost_table"]=exhibit(3,"标定需求及在线计算耗时","Calibration requirements and online computation time",["方法","门限标定数","选参仿真数","全程均值/ms","到达步均值/ms","单步最大/ms"],costrows,"计时为50次单线程回放。PC 原始标定记录生成耗时未记录。AF 的开发仿真用于偏置方差选取；SIBC 门限直接由风险参数计算。")
    for key,v in values.items(): source=source.replace("{{"+key+"}}",str(v))
    for key in ["steps","window","onset","prior","cap","risk","bias","confirm_n","initial_bias_variance","qb","Z"]:
        path=C/"CONFIGS.json"; cfg=json.loads(path.read_text())
        record("4.1","配置 "+key,"主配置","全部",5000,"主协议",path,key,"见正文",cfg[key])
    record("图2","原定编号0首次实际补偿",M[-1],"历史 large_positive",1,"0–607",figures.DATA/"first.csv","first(|a1|+|a2|>0)","t",241)
    plantfile=STAGE/"config/plants.json"
    plant=json.loads(plantfile.read_text())["plants"]["industrial_two_tank"]
    for key in ("A","B","C","Q","R","P0","Z","sample_period"):
        record("4.1","双容模型 "+key,"主配置","全部",5000,"系统参数",plantfile,"plants.industrial_two_tank."+key,"模型单位",plant[key])
    record("4.1","偏置增量方差","AF-original","独立开发",900,"模型选择",C/"AF_SELECTION.csv","q_b;最小score","cm²",lock["tuned"])
    record("4.1","风险计数容差","主配置","全部",5000,"0–607",F/"CONFIGS.json","tolerance","cm²","1e-10")
    sensfile=F/"SENSITIVITY_SUMMARY.csv"
    for Z in ("1","4"):
        sr=next(r for r in read(sensfile) if (r["group"],r["method"],r["horizon"],r["Z"])==("large_positive","SIBC-0.001","w",Z))
        values["sw"+Z]=record("4.4","已启用者中位等待","SIBC-0.001","独立敏感性 正大偏置",sr["N"],"50–561",sensfile,"large_positive/SIBC-0.001/w/Z="+Z+":median_wait_if_active","步",str(int(float(sr["median_wait_if_active"]))))
        source=source.replace("{{sw"+Z+"}}",values["sw"+Z])
    record("4.1","控制输入/切换间隔","主配置","全部",5000,"0–607",STAGE/"manuscript_submission_final.md","4.1 泵输入；对应注册 simulate.py:control","归一化泵指令/步","(0.15,0.05)/(0.08,0.05),60")
    record("表3","计时样本量","各独立入口","独立计时",50,"0–607",C/"TIMING.csv","kind=608_steps:n","次",50)
    record("表3","原始标定记录生成耗时","PC-MC-0.01","独立标定",10000,"0–607",F/"MAIN_COST.csv","original_generation_s","s","未记录")
    record("摘要/4.2","正常全程曾非零调整",M[-1],"normal",3000,"0–607",primary,"normal/SIBC-0.01/f:activated_n,N","次",false)
    record("附录A.1","归一化参考幅值","原参考预测器","全部","—","主协议",STAGE/"manuscript_submission_final.md","附录A.1","相对 b_max","±0.2,±0.4,±1")
    archive=STAGE/"submission_evidence/stage9_audit/trajectories.csv.gz"
    with gzip.open(archive,"rt",encoding="utf8",newline="") as stream:
        pairs={(int(r["index"]),r["method"]):float(r["mse"]) for r in csv.DictReader(stream)
               if r["group"]=="large_positive" and r["method"] in ("S01","wide")}
    differences=np.array([pairs[i,"wide"]-pairs[i,"S01"] for i in range(500)])
    from scipy.stats import t
    half=t.ppf(.975,len(differences)-1)*differences.std(ddof=1)/np.sqrt(len(differences))
    mu=differences.mean()
    record("补充资料","宽先验减原先验的MSE配对均值及95%区间","历史 SIBC-0.01","large_positive",500,"50–561",archive,"index配对，wide−S01，双侧t区间","cm²",f"{mu:.7f} [{mu-half:.7f}, {mu+half:.7f}]")
    for n,r in enumerate(read(C/"HISTORICAL_REPLAY.csv"),2):
        if r["group"]=="large_positive" and r["index"]=="0" and r["method"] in ("S01","NOM"):
            record("图2身份复核","固定首例窗口实际MSE",r["method"],"历史 large_positive",1,"50–561",C/"HISTORICAL_REPLAY.csv",f"行{n}:replayed","cm²",r["replayed"])
    with (OUT/"NUMBERS_SOURCE.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream);writer.writerow(["论文位置","指标","方法版本","风险档","偏置设置","样本数","统计时段","源文件","行或键","单位","显示值"]);writer.writerows(ledger)
    assert "{{" not in source
    (OUT/"manuscript_submission_readability_v1.md").write_text(source.replace("](readability_v1/figures/","](figures/"),encoding="utf8")
    with TemporaryDirectory() as tmp:
        result=Path(tmp)/"review.pdf"
        typeset.build_pdf(source,result)
        (OUT/"manuscript_submission_readability_v1.pdf").write_bytes(result.read_bytes())

if __name__=="__main__":
    main()
