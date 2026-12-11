"""Render the stage 9 audit from the resulting CSV tables."""
from audit import HERE,read
G={"normal":"0","large_positive":"+0.35","large_negative":"−0.35","medium_positive":"+0.25","medium_negative":"−0.25"}
M={"PC":"网格 PC","AF":"AF","S001":"SIBC .001","S01":"SIBC .01","grid1":"网格 PC 1%","cont01":"连续 PC 0.1%","cont1":"连续 PC 1%","cont_fixed":"连续 PC 原数值门限","wide":"宽先验 SIBC .01"}
core=("PC","AF","S001","S01")
def table(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |","|"+"---|"*len(headers)]+["| "+" | ".join(map(str,r))+" |" for r in rows])
def load(name):return read(HERE/(name+".csv"))
def main():
    health=load("healthy_full_cp");safety=load("safety_by_horizon");mse=load("paired_window_mse")
    waiting=load("waiting_packets");timing=load("timing_summary")
    txt=[(HERE/"audit_notes.md").read_text(encoding="utf8").strip(),"## 2　两种时域的条件风险",
    "正常工况取完整608步。非零修正按相对 NOM 的实际输出位移计，AF 的该项也计常规估计差异。区间为双侧等尾 Clopper–Pearson 95% 精确区间。",
    table(["方法","曾非零 / 3000","比例 %","95% 区间 %"],[[M[r["method"]],r["active"],f"{float(r['rate_pct']):.4f}",f"[{float(r['lower95_pct']):.5f}, {float(r['upper95_pct']):.5f}]"] for r in health if r["method"] in core]),
    "下表每种偏置各500条。窗口为50–561，全程为0–607。单步列统计至少一次条件 MSE 增大的轨迹，累计列统计该时域总条件改善为负的轨迹；两项判定容差均为 $10^{-10}$。$B_{\\max}$ 为所有轨迹、所有对应时刻的原始条件改善负部最大值，单位 cm²。累计退化数可以随时域延长而减少。",
    table(["偏置/cm","方法","窗口启用","单步","累计","窗口 Bmax","全程启用","单步","累计","全程 Bmax"],[
      [G[r["group"]],M[r["method"]],r["active"],r["single"],r["cumulative"],f"{float(r['Bmax']):.6g}",f["active"],f["single"],f["cumulative"],f"{float(f['Bmax']):.6g}"]
      for r in safety if r["horizon"]=="window" and r["group"]!="normal" and r["method"] in core
      for f in safety if f["horizon"]=="full" and (f["group"],f["method"])==(r["group"],r["method"])]),
    "两档 SIBC 的四个偏置组在全程均为0/500单步退化和0/500累计退化。正常组 .001 档唯一一次修正始于编号1888的第600步，故窗口误动为0，全程为1。上述零计数是样本观测。",
    "## 3　配对精度、首次等待与图4",
    "每条轨迹先取窗口内两状态平方误差之和的时间平均。差值方向为 NOM 减补偿方法，正值代表实际窗口 MSE 降低。双侧95%配对 t 区间以独立轨迹为单位。百分比由未舍入组均值之差除以 NOM 组均值计算。CSV保存全精度。",
    table(["偏置/cm","方法","轨迹数","平均 MSE/cm²","配对差/cm²","95%区间/cm²","降幅 %"],[
        [G[r["group"]],M[r["method"]],r["n"],f"{float(r['mean_MSE']):.7g}",f"{float(r['NOM_minus_method']):.6g}",
        f"[{float(r['ci_low']):.6g}, {float(r['ci_high']):.6g}]",f"{float(r['reduction_pct']):.6f}"] for r in mse if r["method"] in core]),
    "下表截至561。首次等待为首次非零输出时刻减50，起点当拍修正记0；包数统计从攻击起点到首次补偿之前，含起点、排除首次动作当拍。只在启用者中取分位数，线性插值。CSV另列从0开始计包，以及随访到607时的全部分位数。四组两档均未出现攻击前误补偿。",
    table(["偏置/cm","ε","启用/未启用","等待 Q1 / 中位 / Q3","此前上传包 Q1 / 中位 / Q3"],[
        [G[r["group"]],r["method"],r["activated"]+" / "+r["nonactivated"],
         " / ".join(r["wait_"+q] for q in ("q1","median","q3")),
         " / ".join(r["packets_since_onset_"+q] for q in ("q1","median","q3"))] for r in waiting if r["horizon"]=="window" and r["method"] in ("S001","S01")]),
    "[图4曲线数据](fig4_cumulative.csv) 共4464行，含8条曲线，每条558个时刻；每组分母固定为500。ever_fraction 为从0起曾经启用的累计比例，since_onset_fraction 为从50起曾经启用的比例。本批两列一致。窗口结束后继续随访，至607，.01档正负强组均为495/500，正负中组分别为479/500和478/500。",
    "## 4　点补偿的连续幅值对照",
    "同一批10000条独立校准记录，全轨峰值的第9990及9900顺序统计量分别对应0.1%和1%目标。网格阈值为9.951265673179828、7.138377639806631，连续阈值为10.001958264441672、7.173730794483724；各自严格超过的轨迹分别为10条、100条。连续得分直接套用原9.9513精确门限时超过者为11条。正式正常记录上，两种PC在0.1%目标下均为0/3000，在1%目标下均为30/3000。",
    "对所有收包前缀、所有起点组搜索全先验。复用冻结的 Curve::excluded 分段切线上界剔除不能改善当前最优点的段，复用 LevelCurve::at 的对数似然与导数。因原程序只返回上界，本轮增加取得可行极大点的适配器：分段比较边界及导数零点，导数二分最多58次，区间宽度阈值1e−13 cm，以实际候选点函数值计GLR。通过门限时取所选幅值乘对应单位响应，其他时刻、传播、限幅均与网格PC相同。五组首例全部148次收包另用Python逐段Brent驻点独立求值，最大对数GLR差8.53e−14。",
    table(["中偏置/cm","方法","MSE/cm²","降幅 %","窗口单步/累计退化（各/500）"],[
        [G[r["group"]],M[r["method"]],f"{float(r['mean_MSE']):.8f}",f"{float(r['reduction_pct']):.4f}",f["single"]+" / "+f["cumulative"]]
        for r in mse if r["group"].startswith("medium") and r["method"] in ("PC","grid1","cont01","cont1","cont_fixed")
        for f in safety if (f["group"],f["method"],f["horizon"])==(r["group"],r["method"],"window")]),
    "匹配0.1%目标，连续化令正、负中档分别多降0.1714、0.1633个百分点。成对比较中，正中档原29条单步退化有28条仍退化，消失1条、新增5条；负中档原32条中31条仍退化，消失1条、新增1条。正中档累计退化8条全部重合，负中档原2条均保留且新增1条。粗网格对平均精度有小幅影响；换为连续极大点后多数退化仍在，数据不能把剩余退化细分成起点误选、幅值误估和门限选择的独立因果比例。逐轨不一致事件和精度差区间见[配对公平性表](pc_discordances.csv)。经验PC门限与SIBC模型内的同时覆盖界有不同的概率对象。",
    "## 5　冻结原入口的单线程耗时",
    "Intel Core Ultra 9 285H，Windows，Python 3.15.2、NumPy 2.5.5、SciPy 1.18.1、MSVC C++17 优化编译。三个线程环境变量在导入NumPy前显式置1。单进程顺序回放，每档取正、负强组各前10条，每组先用编号25独立预热。计时从读取当前帧至输出估计，含标称递推、似然/响应更新、符合门控时的原生连续幅值搜索及限幅；排除生成数据、评分、写盘和时钟采样后的存储。收包均值包括早退的收包时刻。未声明操作系统独占或最坏实时上界。",
    table(["ε","步型","样本步数","均值/ms","P95/ms","最大/ms"],[[r["epsilon"],"收包" if r["packet"]=="1" else "静默",r["n"],*[f"{float(r[k]):.5f}" for k in ("mean_ms","p95_ms","max_ms")]] for r in timing]),
    "## 6　宽先验快测",
    "仅放宽连续检验的幅值定义域及首次历史区间至 ±0.50 cm，保持提出方向的网格和参考预测幅值固定，以隔离先验宽度效应。+0.35 cm 同一500条、ε=0.01，窗口平均MSE由0.04890857到0.04929458 cm²，降幅由18.4123%到17.7684%，启用由492/500（98.4%）到484/500（96.8%），已启用者中位等待由200到210步。宽先验的窗口和全程均为0/500单步、0/500累计条件退化，最大单步增量为0。此处只测一个方向和一个风险档。",
    "## 复算与交付",
    "从本目录执行下列命令。FORMAL 为提交 81c98e6b 下的 sibc_frozen_formal_20261210 模型目录（含同级配置及 fast/ 模块），CACHE 为独立的编译缓存目录。Python依赖及编译器见第5节。数据完整性以冻结观测 ZIP 指纹、逐条收包时间/中心/载荷完全相同、每条NOM窗口MSE及四主方法共20000组旧指标对齐为准。当前工作树的 run_path_a.py 有使用者已有的 evaluate 可选返回轨迹改动，调用的 decision 和 load_search 与提交版相同。",
    "~~~text\npython build.py CACHE\npython audit.py cal FORMAL CACHE --workers 12\npython audit.py eval FORMAL CACHE --workers 12\npython audit.py time FORMAL CACHE\npython crosscheck.py FORMAL CACHE\npython summarize.py\npython report.py\n~~~",
    "[逐轨记录](trajectories.csv.gz) · [校准轨峰值](calibration_peaks.csv) · [精确区间](healthy_full_cp.csv) · [两时域安全性](safety_by_horizon.csv) · [配对MSE](paired_window_mse.csv) · [等待与包数](waiting_packets.csv) · [图4数据](fig4_cumulative.csv) · [逐步计时](timing_steps.csv)。CSV方法标识：S001/S01为原SIBC两档；PC/grid1为网格0.1%/1%；cont01/cont1为各自重新校准的连续0.1%/1%；cont_fixed保持原数值门限；wide为宽先验敏感性。"]
    (HERE/"stage9_audit_and_stats.md").write_text("\n\n".join(txt)+"\n",encoding="utf8")
if __name__=="__main__":main()
