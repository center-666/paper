"""Generate audit tables from complete paired records and timing replays."""
import argparse,csv,gzip,io
from collections import defaultdict
from pathlib import Path
from statistics import median
import numpy as np
from scipy.stats import t
from run import HERE,RT,CASES,EPS,save_csv

def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))

def collect(folder):
    return [r for p in sorted(folder.glob("*.csv")) for r in read(p)]

def main(folder,timing):
    trials=collect(folder)
    original=read(RT/"runs.csv")
    nset={(g,i) for g,_,_,n in CASES for i in range(n)}
    assert len(trials)==60000 and {(r["group"],int(r["index"]),r["method"],float(r["epsilon"])) for r in trials}=={
        (*ident,m,e) for ident in nset for m in ("A","B","original") for e in EPS}
    archive={(r["group"],int(r["index"]),r["method"]):r for r in original}
    allrows=[dict(r,epsilon="",outer_miss="",packet_count=r["sent"],packet_ns="",step_ns="") for r in original if r["method"] in ("NOM","PC","AF")]
    fields=list(trials[0])
    max_diff=0
    for r in trials:
        if r["method"]=="original" and float(r["epsilon"]) in (.001,.01):
            ref=archive[r["group"],int(r["index"]),"S001" if float(r["epsilon"])==.001 else "S01"]
            for k in ("active","full","single","cumulative","wait"):
                assert r[k]==ref[k],(k,r,ref)
            assert abs(float(r["peak"])-float(ref["peak"]))<1e-11
            max_diff=max(max_diff,abs(float(r["mse"])-float(ref["mse"])))
    for r in allrows:r.pop("sent")
    allrows+=trials
    with gzip.open(HERE/"paired.csv.gz","wt",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fields,lineterminator="\n");w.writeheader();w.writerows(allrows)
    tab=defaultdict(list);times=defaultdict(list)
    for r in allrows:tab[r["group"],r["method"],r["epsilon"]].append(r)
    for r in collect(timing)+read(HERE/"baseline_timing.csv"):times[r["method"],r["epsilon"]].append(r)
    timing_rows=[]
    for k,v in times.items():
        assert len(v)==20
        timing_rows.append(dict(method=k[0],epsilon=k[1],n=len(v),packets=sum(int(r["packet_count"]) for r in v),
            update_ms=sum(float(r["packet_ns"]) for r in v)/sum(int(r["packet_count"]) for r in v)*1e-6,
            all_step_ms=sum(float(r["step_ns"]) for r in v)/(608*len(v))*1e-6))
    save_csv(HERE/"timing.csv",timing_rows)
    def stats(v):
        waits=[int(r["wait"]) for r in v if r["wait"]!=""]
        return dict(n=len(v),mse=np.mean([float(r["mse"]) for r in v]),
            enabled=sum(int(r["active"]) for r in v),full=sum(int(r["full"]) for r in v),
            single=sum(int(r["single"]) for r in v),cumulative=sum(int(r["cumulative"]) for r in v),
            Bmax=max(float(r["peak"]) for r in v),wait=median(waits) if waits else "",
            outer_miss=sum(int(r["outer_miss"]) for r in v) if v[0]["outer_miss"]!="" else "")
    long=[];overall=[];contrasts=[];glist=[g for g,_,_,_ in CASES]
    for k in times:
        m,e=k
        wide=dict(method=m,epsilon=e)
        for g in glist:
            s=stats(tab[g,m,e]);nom=stats(tab[g,"NOM",""])["mse"]
            percent=100*(1-s["mse"]/nom)
            long.append(dict(group=g,method=m,epsilon=e,**s,reduction_pct=percent))
            wide[g+"_mse"]=s["mse"];wide[g+"_reduction_pct"]=percent
        clean=stats(tab["normal",m,e]);att=stats([r for g in glist[1:] for r in tab[g,m,e]])
        wide.update(false_608_n=clean["full"],false_608_pct=clean["full"]/30,attack_enabled_n=att["enabled"],
            attack_enabled_pct=att["enabled"]/20,attack_single_n=att["single"],attack_single_pct=att["single"]/20,
            attack_cumulative_n=att["cumulative"],attack_cumulative_pct=att["cumulative"]/20,
            attack_Bmax=att["Bmax"],attack_wait=att["wait"],
            update_ms=next(v["update_ms"] for v in timing_rows if (v["method"],v["epsilon"])==k))
        overall.append(wide)
    for e in map(str,EPS):
        for g in glist:
            for old,new in (("original","A"),("A","B"),("original","B")):
                vals=lambda m:np.array([float(r["mse"]) for r in sorted(tab[g,m,e],key=lambda r:int(r["index"]))])
                diff=vals(old)-vals(new);ci=t.ppf(.975,len(diff)-1)*diff.std(ddof=1)/np.sqrt(len(diff))
                contrasts.append(dict(group=g,epsilon=e,comparison=new+" vs "+old,n=len(diff),
                   mean_mse_improvement=diff.mean(),low=diff.mean()-ci,high=diff.mean()+ci))
    save_csv(HERE/"comparison.csv",overall);save_csv(HERE/"by_group.csv",long);save_csv(HERE/"paired_intervals.csv",contrasts)
    head="|方法|ε|正常|+0.35|−0.35|+0.25|−0.25|误补偿/3000|启用/2000|单步/累计退化轨迹|最大退化 cm²|等待|收包 ms|"
    md=["# 同记录性能对照","", "精度列为窗口 MSE（cm²），括号为相对 NOM 的降幅（%）。后六列分别采用完整正常轨迹和偏置评价窗口，等待仅统计窗口内启用者。","",head,"|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in sorted(overall,key=lambda r:(float(r["epsilon"] or 0),("NOM","PC","AF","original","A","B").index(r["method"]))):
        cells=[r["method"],r["epsilon"] or "—"]+[f"{r[g+'_mse']:.5f} ({r[g+'_reduction_pct']:.3f})" for g in glist]
        cells.extend([r["false_608_n"],r["attack_enabled_n"],f"{r['attack_single_n']}/{r['attack_cumulative_n']}",f"{r['attack_Bmax']:.6g}",r["attack_wait"] or ("0" if r["attack_wait"]==0 else "—"),f"{r['update_ms']:.3f}"])
        md.append("|"+"|".join(map(str,cells))+"|")
    md+=["",f"原 SIBC 两个历史档位共 10000 个轨迹配置，窗口 MSE 最大绝对复算差 {max_diff:.3g} cm²，首次等待、全记录及窗口启用、单步和累计退化的逐轨计数全部相同。"]
    (HERE/"comparison.md").write_text("\n".join(md)+"\n",encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("timing",type=Path)
    args=p.parse_args();main(args.folder,args.timing)
