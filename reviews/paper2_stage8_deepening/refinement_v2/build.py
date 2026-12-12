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
    curves=read(OUT/"FIG3_MSE.csv")
    fig,axes=plt.subplots(1,2,figsize=(6.5,2.65),sharex=True,sharey=True,layout="constrained")
    for ax,g,bias in zip(axes,G[1:3],B[1:3]):
        data=[r for r in curves if r["group"]==g and 50<=int(r["t"])<=561]
        ts=np.array([int(r["t"]) for r in data])
        np.testing.assert_array_equal(ts,np.arange(50,562))
        for method,ls,col in [(M[0],"--","#707070"),(M[2],":","#b44818"),(M[3],"-.","#36836b"),(M[5],"-","#155b9d")]:
            v=np.array([float(r[method]) for r in data])
            target=[float(r["w_mse"]) for r in per if r["group"]==g and r["method"]==method]
            assert len(target)==500 and abs(v.mean()-np.mean(target))<1e-12
            smooth=np.convolve(v,np.ones(15),"same")/np.convolve(np.ones(len(v)),np.ones(15),"same")
            ax.plot(ts,v*100,color=col,lw=.5,alpha=.23)
            ax.plot(ts,smooth*100,color=col,ls=ls,lw=1.45,label=method.split("-")[0])
            record("图3","逐步均值及窗口交叉核验",method,g,500,"50–561",OUT/"FIG3_MSE.csv",f"{g}:t, {method}; PER_TRIAL.w_mse","cm²",f"{v.mean():.10f}")
        ax.set_title(bias+" cm");ax.set_xlabel("采样时刻");ax.set_xlim(50,561);ax.grid(axis="y",alpha=.2)
    axes[0].set_ylabel("平均 MSE / ($10^{-2}$ cm²)")
    axes[1].legend(frameon=False,ncol=2,fontsize=7)
    figures.save(fig,"means")
    waiting=[]
    fig,axes=plt.subplots(2,2,figsize=(6.6,4.2),sharex=True,sharey=True,layout="constrained")
    for ax,g,label in zip(axes.flat,G[1:],B[1:]):
        for m,ls,color in [(M[1],"--","#aa5522"),(M[2],"-","#aa5522"),(M[4],"--","#00529b"),(M[5],"-","#00529b")]:
            data=[r for r in per if r["method"]==m and r["group"]==g]
            assert len(data)==len({r["index"] for r in data})==500
            first=np.array([int(r["w_first"]) if r["w_first"] else 608 for r in data])
            times=np.arange(50,562)
            prop=np.searchsorted(np.sort(first),times,side="right")/len(data)
            cuts[g,m]=int(times[prop>=.5][0])-50 if np.any(prop>=.5) else "未达到"
            activated=first[first<608]
            before=sum(bool(r["f_first"]) and int(r["f_first"])<50 for r in data)
            conditional=np.median(activated-50) if activated.size else "未达到"
            waiting.append([g,m,len(data),before,len(activated),len(data)-len(activated),cuts[g,m],conditional])
            record("图4/补充","攻击前调整数",m,g,500,"0–49",C/"PER_TRIAL.csv","f_first<50","次",before)
            record("4.4/补充","已启用者中位等待",m,g,len(activated),"50–561",C/"PER_TRIAL.csv","median(w_first−50 | w_first非空)","步",conditional)
            ax.step(times-50,prop,where="post",ls=ls,color=color,lw=1.2,label=NAMES[M.index(m)])
            record("图4/4.4","全样本首次启用中位等待",m,g,500,"50–561",C/"PER_TRIAL.csv","w_first;未启用视为+∞;累计比例首次≥0.5的t−50","步",cuts[g,m])
        ax.axhline(.5,color=".65",lw=.6); ax.axvline(0,color=".65",lw=.6)
        ax.set_title(label+" cm");ax.set_xlim(0,511);ax.set_ylim(-.02,1.03)
    for ax in axes[:,0]:ax.set_ylabel("累计启用比例")
    for ax in axes[1]:ax.set_xlabel("相对攻击起点的步数")
    axes[0,0].legend(frameon=False,fontsize=7)
    figures.save(fig,"wait")
    with (OUT/"WAITING.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f);writer.writerow(["group","method","N","pre_active","W_active","W_inactive","median_all","median_active"]);writer.writerows(waiting)
    return cuts

def main():
    primary=F/"MAIN_PRECISION_RISK.csv"
    stats={(r["group"],r["method"],r["horizon"]):r for r in read(primary)}
    loss=read(F/"LOSS_PER_TRIAL.csv")
    per=read(C/"PER_TRIAL.csv")
    costs=read(F/"MAIN_COST.csv")
    from readability_checks import check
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
    from statistics_v2 import calculate
    winrows,fullrows,extra=calculate(OUT,F,C,M,NAMES,G,stats,loss,per,read,record)
    costrows=[]
    for r in costs:
        m=r["method"]
        n=next(x["n"] for x in read(C/"TIMING.csv") if x["method"]==m and x["kind"]=="608_steps")
        fields=["threshold_calibration_n","dev_selection_n","608_steps_mean_ms","all_steps_mean_ms","all_steps_p95_ms","all_steps_max_ms"]
        vals=[r[f] if j<2 else f"{float(r[f]):.3f}" for j,f in enumerate(fields)]
        costrows.append([NAMES[M.index(m)],*vals])
        for j,(f,v) in enumerate(zip(fields,vals)):
            denominator=(r[f] if j<2 else int(n)*608 if f.startswith("all_steps") else n)
            record("表3",f,m,"单线程回放",denominator,"0–607",F/"MAIN_COST.csv",m+":"+f,"次" if j<2 else "ms",v)
    source=(OUT/"manuscript.template.md").read_text(encoding="utf8")
    gain=record("中英文摘要","相对NOM实际MSE降幅","SIBC-0.01",G[1],500,"50–561",primary,"large_positive/SIBC-0.01/w:reduction_percent","%",f"{float(stats[G[1],M[-1],'w']['reduction_percent']):.2f}")
    lock=json.loads((C/"LOCK.json").read_text())
    cal=next(r for r in read(F/"CALIBRATION_SIZE_SUMMARY.csv") if (r["n"],r["risk"],r["group"],r["horizon"])==("100","0.001","normal","f"))
    small=record("4.4","重复子集正常调整率均值",M[1],"normal",3000,"0–607",F/"CALIBRATION_SIZE_SUMMARY.csv","n=100;risk=.001;normal/f:activation_rate_mean","%",f"{100*float(cal['activation_rate_mean']):.2f}")
    values=dict(gain=gain,smallcal=small,pcwait=med[G[1],M[2]],sibcwait=med[G[1],M[5]])
    for i,risk in enumerate(["0.001","0.01"]):
        values["cut"+str(i)]=record("4.1","经验门限","PC-MC-"+risk,"独立正常标定",10000,"0–607",C/"LOCK.json","cuts."+risk,"log-GLR",f"{lock['cuts'][risk]:.4f}")
    values.update(extra)
    neg=stats[G[2],M[-1],"w"]
    values["gain_neg"]=record("中英文摘要","相对NOM降幅",M[-1],G[2],500,"50–561",primary,"large_negative/SIBC-0.01/w:reduction_percent","%",f"{float(neg['reduction_percent']):.2f}")
    wr=stats[G[1],M[-1],"w"]
    for key,field in [("sactive","activated_n"),("condwait","median_wait_from_50_if_active")]:
        values[key]=record("4.4",field,M[-1],G[1],500 if key=="sactive" else int(wr["activated_n"]),"50–561",primary,"large_positive/SIBC-0.01/w:"+field,"次" if key=="sactive" else "步",int(float(wr[field])))
    values["precision_table"]=exhibit(1,"窗口实际 MSE 与攻击样本的误差增大情况","Window MSE and increases in error under bias",["偏置或指标",*NAMES],precision+winrows,"上五行为偏置幅值（cm）对应的 MSE（单位为 $10^{-2}$ cm²）及相对 NOM 降幅。下五行合并全部2000次攻击仿真，均取第50至561步。前两行计条件 MSE 增大，后三行比较实际窗口 MSE 与 NOM。增量单位为 cm²，平均增量仅计实际增大的仿真，最大增量按全组计算。")
    values["risk_table"]=exhibit(2,"正常输出调整与攻击期条件损失（全程）","Normal adjustments and conditional losses over steps 0–607",["指标",*NAMES[1:]],fullrows,"前四行取3000次正常仿真，后四行取2000次攻击仿真，均使用第0至607步。实际 MSE 差为方法减 NOM。单步与净累计增大按每次仿真计数；最后一行为每次仿真对单步负改善取绝对值求和后的组均值。损失单位均为 cm²。")
    values["cost_table"]=exhibit(3,"标定需求与单线程在线计算耗时","Calibration sizes and single-thread online costs",["方法","标定数","选参数","全程均值","单步均值","95%分位","单步最大"],costrows,"耗时单位为 ms。全程指608步，单步统计含标称更新、检验和补偿。每种方法各50次单线程回放。标定记录的原始生成耗时未记录。")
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
    record("4.1","控制输入/切换间隔","主配置","全部",5000,"0–607",STAGE/"manuscript_submission_final.md","4.1 泵输入；对应注册 simulate.py:control","归一化泵指令/步","(0.15,0.05)/(0.08,0.05),60")
    record("表3","计时样本量","各独立入口","独立计时",50,"0–607",C/"TIMING.csv","kind=608_steps:n","次",50)
    record("表3","原始标定记录生成耗时","PC-MC-0.01","独立标定",10000,"0–607",F/"MAIN_COST.csv","original_generation_s","s","未记录")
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
    numeric_sources=[
        ("方向幅值网格","GRID",STAGE/"submission_evidence/fast/method.py","GRID / Receiver.propose","cm","±0.07,±0.14,±0.21,±0.28,±0.35"),
        ("对数似然余量","GUARD",STAGE/"submission_evidence/fast/method.py","GUARD","log比","1e-9"),
        ("投影搜索步距","DX",STAGE/"submission_evidence/fixed_direction_final/path_a/run_path_a.py","decision:DX*abs(d).sum()","cm","0.00025"),
        ("方向归一化舍入","d",STAGE/"submission_evidence/fixed_direction_final/path_a/run_path_a.py","decision:round, norm","位与无穷范数下限","6,1e-14"),
        ("切线迭代上限","native",STAGE/"submission_evidence/fixed_direction_final/path_a/projection.cpp","Curve::excluded","次","58"),
        ("核验入口求根容差","certify",STAGE/"submission_evidence/fast/method.py","segment_upper:brentq xtol","cm","1e-14")]
    for metric,method,path,key,unit,shown in numeric_sources:
        record("附录A.2",metric,method,"固定配置","—","每次检验",path,key,unit,shown)
    for key in ("calibration_sizes","calibration_repeats","Z"):
        cfg=json.loads((F/"CONFIGS.json").read_text())
        record("4.4",key,"PC标定/敏感性","独立子实验","见配置","配置",F/"CONFIGS.json",key,"设置",cfg[key])
    from inspect import signature
    from scipy.optimize import brentq
    maxiter=signature(brentq).parameters["maxiter"].default
    assert maxiter==100
    record("附录A.2","求核验驻点的最大迭代次数（非正式切线搜索）","核验入口","固定配置","—","每段",STAGE/"submission_evidence/fast/method.py","segment_upper:brentq; scipy 1.18.1 maxiter default","次",maxiter)
    with (OUT/"NUMBERS_SOURCE.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream);writer.writerow(["论文位置","指标","方法版本","风险档","偏置设置","样本数","统计时段","源文件","行或键","单位","显示值"]);writer.writerows(ledger)
    assert "{{" not in source
    (OUT/"manuscript_refinement_v2.md").write_text(source.replace("](refinement_v2/figures/","](figures/"),encoding="utf8")
    with TemporaryDirectory() as tmp:
        result=Path(tmp)/"review.pdf"
        typeset.build_pdf(source,result)
        (OUT/"manuscript_refinement_v2.pdf").write_bytes(result.read_bytes())
        layouts=((1.5,15.3),(3.0,1.45,2.55,2.55,2.25,2.55,2.55),(4.1,2.5,2.5,2.5,2.5,2.5),(2.9,1.7,1.7,2.5,2.5,2.5,2.5))
        typeset.build_docx(source,OUT/"manuscript_refinement_v2.docx",table_layouts=layouts)

if __name__=="__main__":
    main()
