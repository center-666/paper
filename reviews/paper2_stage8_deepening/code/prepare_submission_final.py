"""Create manuscript_submission_final from v12 without touching the frozen v12."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "manuscript_submission_v12.md"
OUT = ROOT / "manuscript_submission_final.md"


def main():
    s = SRC.read_text(encoding="utf8")
    ref0 = s.index("## 参考文献")
    ref1 = s.index("## Interval-Based Compensation")
    refs = s[ref0:ref1]
    s = s.replace("submission_evidence/v12_figures/", "submission_evidence/final_figures/")

    lines = s.splitlines()
    i = next(i for i, line in enumerate(lines) if "two_tank_dynamics.png" in line)
    figure = lines[i:i + 5]
    del lines[i:i + 5]
    section = next(i for i, line in enumerate(lines) if line.startswith("### 4.1"))
    matrix = next(i for i, line in enumerate(lines[section:], section) if r"\boldsymbol{B}&=" in line)
    close = next(i for i in range(matrix + 1, len(lines)) if lines[i].strip() == "$$")
    lines[close + 1:close + 1] = [""] + figure + [""]
    s = "\n".join(lines)

    s = s.replace(r"\boldsymbol{w}_t\sim\mathcal N(0,\boldsymbol{Q})", r"\boldsymbol{w}_t\sim\mathcal N(\boldsymbol{0},\boldsymbol{Q})")
    s = s.replace(r"\boldsymbol{H}_{k,-1}=0", r"\boldsymbol{H}_{k,-1}=\boldsymbol{0}")
    s = re.sub(r"\$a_t=0\$", r"$\boldsymbol{a}_t=\boldsymbol{0}$", s)
    s = s.replace("|r_t|<0.011629", "|r_t|<0.012")
    s = s.replace("$\\boldsymbol{I}_n$ 为 $n$ 阶单位矩阵，", "$\\boldsymbol{I}_n$ 为 $n$ 阶单位矩阵（不致混淆时简记为 $\\boldsymbol{I}$），")
    s = s.replace("定义 $\\|\\boldsymbol{x}\\|_{\\boldsymbol{W}}^2=\\boldsymbol{x}^{\\mathsf T}\\boldsymbol{W}\\boldsymbol{x}$、$\\|\\boldsymbol{x}\\|_1$ 及指示函数", "分别记 $\\|\\boldsymbol{x}\\|_{\\boldsymbol{W}}^2=\\boldsymbol{x}^{\\mathsf T}\\boldsymbol{W}\\boldsymbol{x}$（$\\boldsymbol{W}=\\boldsymbol{W}^{\\mathsf T}\\succ0$ 为状态误差加权矩阵）和 $\\|\\boldsymbol{x}\\|_1$ 为加权欧氏范数平方与 $\\ell_1$ 范数，并记")
    s = s.replace("并记 $\\mathbf{1}_{\\{\\cdot\\}}$。", "$\\mathrm{E}[\\cdot]$ 为数学期望、$\\operatorname{tr}(\\cdot)$ 为矩阵迹，以及指示函数 $\\mathbf{1}_{\\{\\cdot\\}}$。")
    s = s.replace("各噪声序列相互独立、时间独立，并独立于初态及触发随机数。", "均为相互独立的零均值高斯白噪声序列，且与初态及触发随机数相互独立。")
    s = s.replace("用 $\\bar z_t$ 表示当前时刻更新所用的量测", "用 $\\bar z_t$ 表示当前时刻更新所用的等效量测")

    s = s.replace("并在事件触发检验前告知接收端", "并在事件触发检验前为收发两端同步获知")
    s = s.replace("在输出端输出 $\\boldsymbol{m}_t^R", "在输出端给出补偿估计 $\\boldsymbol{m}_t^R")
    s = s.replace("该结构用于显示、诊断或监督估计", "该结构用于状态监测、故障诊断或监督估计")
    s = s.replace("条件积分为1", "条件归一化（静默概率与发送条件密度积分之和为1）")
    s = s.replace("起点0条件模型", "起点为 $k=0$ 的条件模型")
    s = s.replace("共同覆盖事件", "同时覆盖事件").replace("正向方向约束", "有效方向约束")
    s = s.replace("对每个已启动起点 $k", "对每个候选起点 $k\\leqslant\\tau")
    s = s.replace("未归一化的逆向传播方向（伴随向量）", "伴随传播方向").replace("逆向传播方向", "伴随传播方向")
    s = s.replace("双容过程与算例2的状态矩阵行列式均非零", "常规离散化系统状态矩阵 $\\boldsymbol{A}$（含第4节两个算例）的行列式均非零")
    s = s.replace("**例1**　取 $\\boldsymbol{A}=", "**例1**　考虑标量系统（$n=1$），取 $\\boldsymbol{A}=")
    s = s.replace("复核实际输出的改善下界", "按定理2的二次下界计算对应条件MSE改善下界")
    s = s.replace("有效补偿步数统计改善下界达到阈值的时刻数。", "补偿幅值上限为 $a_{\\max}=1$ cm，有效补偿阈值为 $\\eta=6.25\\times10^{-4}$ cm$^2$。PC方法中的 $\\mathrm{sat}_{a_{\\max}}(\\cdot)$ 为方向保形的 $\\ell_1$ 范数限幅算子。有效补偿步数统计改善下界达到阈值的时刻数。", 1)

    drift = "从双容正向大偏置工况中选取前12次独立蒙特卡洛仿真，考察偏置在评估窗内线性衰减至初值50%的情形。图4(a)显示，偏置衰减加剧时静态FI的有效补偿步数相应减少，最大衰减下偶有单步改善低于标称下界，但累计条件改善仍非负。令 $\\kappa_b$ 为单步偏置漂移幅值上界（50%衰减工况下取 $\\kappa_b=0.175/511\\approx3.42\\times10^{-4}$ cm/步），在下游投影下界中扣除漂移余量 $\\kappa_b\\sum_{s=\\tau+1}^t(s-\\tau)|h_s|$ 后，漂移松弛法（FI-d）在评估窗口内全部1202次非零补偿下界核验中，将越界次数由28次（2.3%）降至0次，见图4(b)，平均有效补偿步数由18.1步变为16.5步。该余量仅补偿集合更新后的下游漂移，尚未计入更新前的历史漂移及其对上游覆盖的影响，完整覆盖证明将作为后续研究重点。"
    s, n = re.subn(r"(?m)^按冻结注册顺序.*?完整覆盖证明将作为后续研究重点。$", lambda _m: drift, s)
    assert n == 1, f"drift paragraph match count: {n}"

    s = s.replace("标称下界越界", "低于标称下界的越界现象")
    s = s.replace("传输调度与马尔可夫篡改系统发展了", "传输调度与马尔可夫篡改攻击，系统发展了")
    s = s.replace("当时刻条件均方误差下降", "当前时刻条件均方误差严格下降")
    s = s.replace("双容液位过程与弱不稳定二维系统的蒙特卡洛仿真中，大偏置下", "在双容液位过程与弱不稳定二维系统的蒙特卡洛仿真中，大偏置下")
    s = s.replace("变幅偏置的同时覆盖证明", "时变偏置的同时覆盖证明")
    s = s.replace("\u4f20\u8f93\u8c03\u5ea6\u4e0e\u9a6c\u5c14\u53ef\u592b\u7be1\u6539\u7cfb\u7edf\u53d1\u5c55\u4e86", "\u4f20\u8f93\u8c03\u5ea6\u4e0e\u9a6c\u5c14\u53ef\u592b\u7be1\u6539\u653b\u51fb\uff0c\u7cfb\u7edf\u53d1\u5c55\u4e86")
    s = s.replace("\\nu_t = z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-", "\\nu_t = z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-")
    s = s.replace("$\\nu_t=z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-.$", "$\\nu_t=z_t-\\boldsymbol{C}\\boldsymbol{m}_t^-\\text{ 为名义新息}.$")
    s = s.replace("当前时刻更新所用的量测", "当前时刻更新所用的等效量测")
    s = s.replace("当时刻", "当前时刻")
    s = s.replace("各噪声序列相互独立、时间独立，并独立于初态及触发随机数。", "均为相互独立的零均值高斯白噪声序列，且与初态及触发随机数相互独立。")
    s = s.replace("已启动起点", "候选起点")
    s = s.replace("双容过程与算例2的状态矩阵行列式均非零", "常规离散化系统状态矩阵 $\\boldsymbol{A}$（含第4节两个算例）的行列式均非零")
    s = s.replace("低于标称下界的越界现象", "低于标称下界的越界现象")
    s = s.replace("\u5728\u4e24\u6cd5\u54041202\u6b21\u975e\u96f6\u8865\u507f\u4e0b\u754c\u6838\u9a8c\u4e2d", "\u5728\u8bc4\u4f30\u7a97\u53e3\u5185\u5168\u90e81202\u6b21\u975e\u96f6\u8865\u507f\u4e0b\u754c\u6838\u9a8c\u4e2d")

    s = s.replace(r"$\boldsymbol{\mu}_t^{\theta,+}$ 为条件状态均值",
                  r"$\boldsymbol{\mu}_t^{\theta,-}$ 为先验条件状态均值，$\boldsymbol{\mu}_t^{\theta,+}$ 为后验条件状态均值")
    s = s.replace(r"$\nu_t$ 仅在发送时定义。",
                  r"$\nu_t=z_t-\boldsymbol{C}\boldsymbol{m}_t^-$ 称为名义新息，仅在发送时定义。")
    # Keep the final algorithm step concise and readable while preserving its output rule.
    lines = s.splitlines()
    for i, line in enumerate(lines):
        if line.lstrip().startswith("5.") and r"\boldsymbol{m}_t^R" in line:
            lines[i] = r"5. ??FI?HS??????????????????????? $\boldsymbol{m}_t^R=\boldsymbol{m}_t^M-\boldsymbol{a}_t$?????????????????????????"
            break
    s = "\n".join(lines)
    assert s[s.index("## 参考文献"):s.index("## Interval-Based Compensation")] == refs
    assert len(re.findall(r"^\[\d+\]", refs, re.M)) == 27
    OUT.write_text(s.rstrip() + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
