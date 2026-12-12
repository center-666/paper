"""Descriptive comparisons on the registered physical IDs. No estimator execution."""
import csv
import numpy as np
from scipy.stats import beta

def calculate(out, final, previous, methods, names, groups, stats, loss, per, read, record):
    source=final/"LOSS_PER_TRIAL.csv"
    ids={(r["group"],int(r["index"]),r["method"]):r for r in per}
    window_labels=["窗口单步增大数","窗口累计增大数","实际增大数(%)","增大者平均增量","最大窗口增量"]
    window_rows=[[name] for name in window_labels]
    full_labels=["正常：调整数","实际 MSE 差","平均额外条件 MSE","最大单步额外损失","攻击：单步增大数","累计增大数","最大单步损失","平均累计负改善量"]
    full_rows=[[name] for name in full_labels]
    active_stats=[]
    detail=[]
    values={}
    for method,label in zip(methods,names):
        data=[r for r in loss if r["method"]==method and r["group"]!="normal" and r["horizon"]=="w"]
        delta=np.array([float(r["mse"])-float(r["nominal_mse"]) for r in data])
        active=np.array([bool(ids[r["group"],int(r["index"]),method]["w_first"]) for r in data])
        harmed=delta>0
        assert len(delta)==2000 and np.array_equal(harmed,delta>1e-10)
        k=int(harmed.sum())
        wn=[sum(int(r["single"]) for r in data),sum(int(r["cumulative"]) for r in data),
            f"{k} ({100*k/len(data):.2f}%)",f"{delta[harmed].mean():.6f}" if k else "—",f"{delta.max():.6f}"]
        metrics=["sum(single)","sum(cumulative)","count(mse>nominal_mse),percent","mean(mse−nominal_mse | positive)","max(mse−nominal_mse)"]
        for i,(row,v) in enumerate(zip(window_rows,wn)):
            row.append(str(v))
            record("表1/W",metrics[i],method,"四攻击组",k if i==3 else len(data),"50–561",source,"horizon=w;group!=normal;"+metrics[i],"cm²" if i>=3 else "次或比例",v)
        detail.append([method,len(data),k,k/len(data),format(delta[harmed].mean(),".10f") if k else "",format(delta.max(),".10f"),wn[0],wn[1]])
        if method=="SIBC-0.01":
            values["sibc_harm"]=k
        if method=="NOM":continue
        assert not (harmed & ~active).any()
        active_stats.append([label,int(active.sum()),k,f"{100*k/active.sum():.2f}%"])
        record("补充/窗口内已启用子集","实际增大比例",method,"四攻击组",int(active.sum()),"50–561",source,"按group,index,method连接PER_TRIAL.w_first，仅启用者","%",active_stats[-1][-1])
        a=[r for r in loss if r["method"]==method and r["group"]!="normal" and r["horizon"]=="f"]
        h=stats["normal",method,"f"]
        nnom=float(stats["normal","NOM","f"]["mse"])
        vals=[h["activated_n"],f"{float(h['mse'])-nnom:+.3g}",f"{float(h['mean_norm2']):.3g}",f"{float(h['max_loss']):.6g}",
              sum(int(r["single"]) for r in a),sum(int(r["cumulative"]) for r in a),
              f"{max(float(r['max_single_loss']) for r in a):.6f}",f"{np.mean([float(r['negative_mass']) for r in a]):.6f}"]
        fields=["activated_n","mse−NOM.mse","mean_norm2","max_loss","sum(single)","sum(cumulative)","max(max_single_loss)","mean(negative_mass)"]
        for i,(row,v) in enumerate(zip(full_rows,vals)):
            row.append(str(v))
            record("表2/F",fields[i],method,"normal" if i<4 else "四攻击组",3000 if i<4 else len(a),"0–607",final/"MAIN_PRECISION_RISK.csv" if i<4 else source,
                   "horizon=f;"+fields[i],"次" if i in (0,4,5) else "cm²",v)
    with (out/"ACTIVE_SUBSET.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f);w.writerow(["方法","窗口内已启用数","实际增大数","实际增大比例"]);w.writerows(active_stats)
    with (out/"WINDOW_RISK.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f);w.writerow(["method","W_N","actual_increased","actual_fraction","mean_increment_among_increased_cm2","max_increment_cm2","conditional_single","conditional_cumulative"]);w.writerows(detail)
    for n in (500,2000):
        values["ci"+str(n)]=record("4.3","零事件双侧95%精确上限","SIBC两档","固定设置" if n==500 else "四组",n,"0–607",source,
                                  f"single,cumulative; Beta.ppf(.975,1,{n})","%",f"{100*beta.ppf(.975,1,n):.3f}")
    sens=read(final/"SENSITIVITY_SUMMARY.csv")
    rates=[]
    for z in (1,2,4):
        subset=[r for r in sens if r["group"]!="normal" and r["method"]=="NOM" and r["Z"]==str(z) and r["horizon"]=="w"]
        rates.append(record("4.4","量测上行率","NOM","四组",400,"0–607",final/"SENSITIVITY_SUMMARY.csv",f"Z={z},NOM,w;mean(communication_percent)","%",f"{np.mean([float(r['communication_percent']) for r in subset]):.2f}"))
    values["rates"]="%、".join(rates)
    for z,key in [(1,"slow"),(4,"fast")]:
        row=next(r for r in sens if (r["group"],r["method"],r["Z"],r["horizon"])==("large_positive","SIBC-0.001",str(z),"w"))
        values[key]=record("4.4","通信敏感性启用者中位等待","SIBC-0.001","large_positive",row["activated_n"],"50–561",final/"SENSITIVITY_SUMMARY.csv",f"Z={z};large_positive;SIBC-0.001;w:median_wait_if_active","步",int(float(row["median_wait_if_active"])))
    msec={r["method"]:float(r["pooled_attack_window_mse"]) for r in read(final/"COMMUNICATION_CHART.csv") if r["Z"]=="4"}
    for key,m in [("z_s","SIBC-0.01"),("z_af","AF"),("z_pc0","PC-0.001"),("z_pc1","PC-0.01")]:
        values[key]=record("4.4","较 NOM 的 MSE 降幅",m,"四组",400,"50–561",final/"COMMUNICATION_CHART.csv",f"Z=4;{m}/NOM;pooled_attack_window_mse","%",f"{100*(1-msec[m]/msec['NOM']):.2f}")
    return window_rows,full_rows,values
