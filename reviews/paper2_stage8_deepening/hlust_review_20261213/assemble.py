# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pypandoc-binary==1.17","pymupdf==1.28.2","pillow","numpy==2.5.5"]
# ///
"""Assemble the supplied manuscript without changing its original summary tables."""
from pathlib import Path
import re,json,subprocess,tempfile,copy,hashlib
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pypandoc import get_pandoc_path
import pymupdf
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
NAME="SIBC_华理学报投稿审阅稿"
TITLE="随机事件触发远程状态估计中的恒定偏置攻击补偿"
ENGLISH="Compensation for Constant Bias Attacks in Stochastic Event-Triggered Remote State Estimation"

ABSTRACT=r"""针对随机事件触发远程状态估计中攻击起始时刻与幅值均未知的恒定偏置攻击，提出一种基于攻击幅值区间的状态估计补偿方法（SIBC）。首先，推导攻击作用下状态估计偏差的递推关系，利用可信触发记录与接收量测的联合似然在线确定检验门限，检验补偿方向并更新各候选起始时刻对应的攻击幅值区间，无需依赖无攻击样本离线标定。其次，在每个采样时刻依据状态估计偏差沿给定方向的最小投影建立可补偿的充要条件，求得输出限幅约束下的最优补偿步长。理论分析表明，在模型准确、触发记录可信且连续幅值检验有效的条件下，对任一固定真实攻击参数，以至少 $1-\varepsilon$ 的概率保证有限时域内各时刻的条件均方误差均不高于标称估计，且非零补偿使其至少降低补偿量二范数的平方。双容液位数值仿真表明，取 $\varepsilon=0.01$ 时，固定起点下两档触发参数的平均均方误差较标称估计分别降低 15.17% 和 26.23%，且未出现单步条件均方误差增大。在相同补偿时刻与方向下的随机起点对照中，区间步长抑制了小幅值攻击引发的过量补偿。"""
EN_ABSTRACT=r"""To address constant bias attacks with unknown onset time and amplitude in stochastic event-triggered remote state estimation, a safe interval bias compensation (SIBC) method based on attack amplitude intervals is proposed. First, the recursion of the attack-induced state estimation bias is derived. The joint likelihood of trusted triggering records and received measurements determines an online test threshold, tests compensation directions, and updates the attack amplitude interval for each candidate onset, without offline calibration using attack-free samples. Second, at each sampling instant, the minimum projection of the state estimation bias along a given direction yields a necessary and sufficient condition for compensability and the optimal step size under an output magnitude bound. Theoretical analysis shows that, under an accurate model, trusted triggering records, and valid continuous-amplitude tests, for any fixed true attack parameter, the conditional mean-square error (MSE) is simultaneously no greater than that of the nominal estimate over a finite horizon with probability at least $1-\varepsilon$. On the same event, each nonzero correction reduces the conditional MSE by at least the squared Euclidean norm of the correction. Two-tank simulations show that, at $\varepsilon=0.01$, the window-averaged MSE under two trigger settings with a fixed attack onset decreases by 15.17% and 26.23%, respectively, relative to the nominal estimate, with no observed single-step increase in conditional MSE. Random-onset comparisons at matched compensation times and directions show that interval-based step sizes suppress overcompensation under small-amplitude attacks."""
KEYWORDS="随机事件触发；远程状态估计；虚假数据注入攻击；区间补偿；条件均方误差"
EN_KEYWORDS="stochastic event triggering; remote state estimation; false data injection attack; interval compensation; conditional mean-square error"

def prepare_source():
    s=(HERE/"source_snapshot.md").read_text(encoding="utf8")
    s=re.sub(r"(?m)^(#{1,3}) \*\*(.*?)\*\*$",r"\1 \2",s)
    s=s.replace(r"\[","[").replace(r"\]","]").replace("--","–")
    old=(HERE.parent/"refinement_v2/manuscript_refinement_v2.md").read_text(encoding="utf8")
    intro=old.split("## 0　引言",1)[1].split("## 1　",1)[0].strip()
    intro=intro.replace("；","，")
    first=s.index("## 1　")
    s=s[first:s.index("## "+ENGLISH)]
    s=re.sub(r"!\[\]\([^\n]+image1.png\)[^\n]*", "![](figures/fig1_system.png)",s)
    s=re.sub(r"!\[\]\([^\n]+image2.png\)[^\n]*", "![](figures/fig2_mechanism.png)",s)
    s=s.replace("因此，真实序号对应的区间始终非空。","因此，真实序号对应的区间始终非空，不会触发交集全空而暂停补偿的分支。")
    proof="未补偿时式（14）两端均为零，故式（14）成立。"
    s=s.replace(proof,proof+r"当 $b=0$ 时，在上述事件上全程无非零补偿，故无攻击时全时域内发生非零补偿的概率不超过 $\varepsilon$。")
    s=s.replace(r"\pi_{j} = 4/(j+3)(j+4)",r"\pi_{j} = 4/(j+3)(j+4)")
    # The author-supplied probability proof and all likelihood equations are retained.
    anchor="权重只用于构造比较值，无需假定真实攻击服从这一分布。"
    s=s.replace(anchor,anchor+r"权重 $\pi_j$ 按 $O(j^{-2})$ 衰减，晚发攻击的对数权重代价仅随发送序号对数增长，兼顾早发与晚发情形。")

    rep=json.loads((HERE/"rerun1000/representative.json").read_text())
    first,next_step=rep["first"],rep["next_sent"]
    section4=r"""## 4　双容液位仿真

### 4.1　仿真模型与参数设置

以两个容器相对于工作点的液位偏差为状态，传感器仅测量第一容器液位。采样周期为 $1\text{ s}$，采用离散模型

$$
\mathbf{A}=\begin{bmatrix}0.94&0.08\\0.03&0.91\end{bmatrix},\quad
\mathbf{B}=\begin{bmatrix}0.06&0.01\\0.02&0.05\end{bmatrix}.
$$

取 $\mathbf{C}=[1,0]$、$\mathbf{m}_0=\mathbf{0}$、$\mathbf{P}_0=0.25\mathbf{I}$、$\mathbf{Q}=0.0025\mathbf{I}$、$R=0.02$，方差单位为 $\text{cm}^2$。归一化泵输入从 $[0.15,0.05]^{\mathsf T}$ 开始，每 60 步与 $[0.08,0.05]^{\mathsf T}$ 交替切换。取 $Z=2,4\text{ cm}^{-2}$，偏置先验为 $|b|\le0.35\text{ cm}$，输出限幅为 $1\text{ cm}$，风险参数 $\varepsilon=0.01$。

参考似然比在先验区间上取 41 个等距节点，权重正比于 $b_r^2$，两端权重减半后归一化。式（11）选取候选方向时使用 $\pm0.07l\text{ cm}$（$l=1,\ldots,5$）共 10 个非零幅值，连续幅值检验的数值设置见附录 B。

比较标称滤波（NOM）、点补偿（PC）和增广偏置滤波（AF）。PC 在量测到达时最大化候选参数的似然，超过门限后按估计偏差补偿。每档以 20 000 条独立无攻击轨迹的全程最大统计量的 99% 经验分位数标定门限。AF 将偏置建模为随机游走，初始方差与增量方差均为 $10^{-4}\text{ cm}^2$。AF 在发送时结合触发概率匹配后验前两阶矩，未触发时按共享预测值作等效量测更新。各方法共用观测记录和输出限幅。

评价窗口为攻击开始后的 512 步。两个液位平方误差之和先在窗口内平均，再对仿真轨迹平均，得到平均 MSE。相对降幅以 NOM 为基准，首次补偿等待以采样步数计，窗口内未补偿者记为 512 步。表 1、表 2 分别报告 608 步固定起点试验与 800 步随机起点试验。另以相同模型和参数进行 1 000 步独立复核，用于图 2、图 3 及在线耗时分析，随机种子为 202612131701，固定起点攻击每档 8 000 条。复核 PC 按 1 000 步全程最大统计量重新标定门限。

### 4.2　典型轨迹的动态补偿机理

固定起点试验中，攻击起点 $k=50$，每条轨迹长 608 步。每档下，$\pm0.25$、$\pm0.35\text{ cm}$ 各仿真 2 000 次，另作 10 000 次无攻击试验。两档评价窗口的平均发送率约为 5.1% 和 9.3%，相邻两次量测到达之间常需经历多个采样周期。

图 2 给出 $Z=2\text{ cm}^{-2}$、$b=+0.35\text{ cm}$ 下独立复核试验的中位等待代表轨迹。攻击发生后，初期量测尚不足以确认共同有效的补偿方向，接收端保持标称输出。第 FIRST 步量测到达后，方向通过检验并得到非空幅值区间，补偿器开始修正液位估计。

在随后未触发的采样时刻，上传量测没有引入新的偏置，但已有估计偏差仍随滤波过程演化。方向与区间保持不变时，单位偏置响应按 $\mathbf{G}_{j,t}=\mathbf{F}_t\mathbf{G}_{j,t-1}$ 递推，最小投影及补偿步长随之平滑回落。第 NEXT 步量测再次到达后，区间得到新的约束，步长随当前估计偏差回升。局部放大图说明，恒定攻击幅值对应的补偿量仍需动态调整。

图 2（d）中，离线条件改善量始终位于在线下界 $\|\mathbf{a}_t\|_2^2$ 之上，非零补偿时二者均为正，与定理 1 式（14）一致。图 2（a）、（b）中的单次估计误差还受噪声影响，其瞬时变化与条件均方误差具有不同的统计含义。

![](figures/fig2_mechanism.png)

**图 2　典型轨迹的动态补偿与条件改善下界（1 000 步独立复核）**

**Fig. 2　Dynamic compensation and conditional improvement bound in an independent verification**

注　灰带为首次补偿前等待期，图 2（c）底部短线表示量测到达。

### 4.3　估计精度与条件误差风险分析

为核对条件性能，仿真中用真实攻击参数按式（5）、（6）计算 $\Delta_t$。一条轨迹在评价窗口内至少一步满足 $\Delta_t<-10^{-10}\text{ cm}^2$ 时，计入“条件增大”。“实际增大”统计按真实状态计算的窗口 MSE 高于同轨迹 NOM 值的次数，比较余量相同。

**表 1　固定攻击起点下的估计性能**

**Table 1　Estimation performance for a fixed attack onset**

| $Z$ | 方法 | MSE / cm² | 降幅 / % | 等待 / 步 | 条件增大 / 次 | 实际增大 / 次 |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | NOM | 0.05308 | — | — | — | — |
| 2 | PC | 0.04008 | 24.50 | 95 | 1 011 | 540 |
| 2 | AF | 0.04195 | 20.97 | — | 7 374 | 627 |
| 2 | SIBC | 0.04503 | 15.17 | 200 | 0 | 171 |
| 4 | NOM | 0.05128 | — | — | — | — |
| 4 | PC | 0.03332 | 35.02 | 56 | 1 111 | 153 |
| 4 | AF | 0.03911 | 23.74 | — | 7 587 | 651 |
| 4 | SIBC | 0.03783 | 26.23 | 126 | 0 | 26 |

注　$Z$ 单位为 $\text{cm}^{-2}$，等待为中位步数，AF 连续修正，末两列统计轨迹数。每档 8 000 条攻击轨迹，评价窗口长 512 步。

结合表 1 与图 3 可见，SIBC 无需利用无攻击样本离线标定门限，两档平均 MSE 较 NOM 分别降低 15.17% 和 26.23%。在表 1 的评价窗口内，全部固定起点攻击试验均未出现 SIBC 单步条件 MSE 增大，实际窗口误差增大的轨迹也少于 PC 与 AF。$Z=4\text{ cm}^{-2}$ 时，SIBC 的平均误差低于 AF，后期逐渐接近 PC。按真实状态计算的单步平方误差改善量还含有交叉项 $2\mathbf{a}_t^{\mathsf T}(\hat{\mathbf{x}}_t^\theta-\mathbf{x}_t)$。该项条件均值为零，单条轨迹上可正可负，因而少数轨迹的实际窗口误差仍可能略增。

![](figures/fig3_mean_mse.png)

**图 3　固定起点下平均 MSE 的演化（1 000 步独立复核，每档 8 000 条轨迹）**

**Fig. 3　Mean MSE after a fixed attack onset in independent verification**

注　细线为逐时刻均值，主线为 15 步居中滑动均值，竖虚线标出 512 步评价窗口终点。复核数据的两档 SIBC 窗口降幅为 15.28% 和 26.47%。

SIBC 需要积累更多量测以确认方向，首次补偿等待较长，平均精度因此低于 PC。但提高检测门限仍难以消除参数辨识不充分引起的过量补偿。固定起点试验的每档 10 000 次无攻击试验中，SIBC 均仅有 5 次误补偿。将 PC 的标定分位数提高至 99.95%，使无攻击误补偿次数接近 SIBC 后，攻击期仍出现数百次单步条件 MSE 增大。方向确认与步长约束分别承担不同作用。

在配置 16 核处理器的计算机上采用单线程实现，对 100 条固定起点轨迹计时，完整在线计算包括标称滤波、单位响应与似然递推、连续检验、区间更新及限幅。两档平均每步耗时分别为 0.017、0.178 ms，量测到达步均值分别为 0.305、1.747 ms，均远低于 $1\text{ s}$ 采样周期。候选序号随发送次数线性增加，较长观测时段仍需考虑候选维护开销。

### 4.4　幅值区间对过量补偿的抑制作用

另开展随机攻击起点与幅值试验。每条轨迹长 800 步，起点在第 0 至 224 步间等概率抽取。将 $|b|$ 分为 $0.10$–$0.20$、$0.20$–$0.30$、$0.30$–$0.35\text{ cm}$ 三组，组内均匀抽取。各组正负幅值各 1 000 条，每档共 6 000 条。

为单独考察步长的作用，保持 SIBC 补偿时刻、方向及限幅相同，仅将式（8）替换为点估计步长。保存最近一次通过检验时的 $(\hat j,\hat b)$，递推对应偏差，并取其沿当前方向的非负投影后限幅。该对照的补偿许可由 SIBC 确定，与独立运行的 PC 有不同的启动条件。

**表 2　相同补偿时刻与方向下两种步长的比较**

**Table 2　Step sizes compared at matched compensation times and directions**

| $Z$ | 步长 | 降幅 / % | 条件增大 / 次 | 实际增大 / 次 |
| --- | --- | --- | --- | --- |
| 2 | 点估计 | 13.48 | 45 | 671 |
| 2 | 区间 | 9.90 | 1 | 299 |
| 4 | 点估计 | 22.21 | 40 | 425 |
| 4 | 区间 | 18.26 | 2 | 169 |

注　每档 6 000 条随机攻击轨迹，评价攻击开始后的 512 步。末两列定义同表 1。

表 2 中，区间步长以约 3.6–4.0 个百分点的平均 MSE 降幅为代价，将出现单步条件误差增大的轨迹数减少至少 95%，实际窗口误差增大的轨迹数也减少一半以上。仅在点估计步长下出现条件误差增大的轨迹全部来自小幅值组。小幅值攻击的信噪比较低，与观测相符的幅值范围较宽，点估计可能高估当前偏差。最小投影步长则由各候选偏差共有的分量确定，能够随较宽的区间自动收缩，减轻过量修正。

1 000 步独立复核的每档 10 000 次无攻击试验还表明，在相同误启动轨迹上，区间步长能够减小全程最大单步条件损失。两档峰值分别为 $(0.83,10.20)\times10^{-3}\text{ cm}^2$，点估计步长对应为 $(96.51,91.37)\times10^{-3}\text{ cm}^2$。该组无攻击试验与表 2 的随机攻击样本分别统计。

在每档 6 000 条的 1 000 步独立复核中，两档分别有 2 条、3 条轨迹在攻击前误启动，随后在攻击窗口内持续出现条件误差增大。定理 1 给出全时域误补偿概率上界，尚未限制此类事件的持续时长。

"""
    section4=section4.replace("FIRST",str(first)).replace("NEXT",str(next_step))
    start=s.index("## 4　");end=s.index("## 5　")
    s=s[:start]+section4+s[end:]
    conclusion=r"""## 5　结论

针对随机事件触发远程估计中的恒定偏置攻击，本文提出基于攻击幅值区间的输出补偿方法。攻击参数的唯一辨识并非实施有效补偿的必要条件。只要各候选偏差沿给定方向的最小投影为正，即可在输出限幅内选取使最坏条件改善量最大的步长。在模型与连续检验条件成立时，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率，有限时域内各步条件 MSE 均不高于标称估计，非零补偿的改善量不小于补偿量二范数的平方。

双容液位仿真表明，区间步长能够减轻辨识不充分时的过量补偿，同时需要一定的首次补偿等待期。少量攻击前误启动可能引起持续误补偿，其持续时间仍需进一步约束。本文方法面向标量量测与开环输出补偿，后续可研究如何利用新到达量测及时检测并停用误选方向，以及向多维量测与闭环控制场景拓展。

"""
    start=s.index("## 5　");end=s.index("## 附录 A")
    s=s[:start]+conclusion+s[end:]
    numeric=r"""**数值实现设置。**　正下界搜索步距为 $0.00025\|\mathbf d_{\mathrm{new}}\|_1\text{ cm}$，搜索上界由本步超过门限的候选网格参数的最小投影给出。每段最多二分 58 次，对数似然比较余量为 $10^{-9}$。检验失败或数值未决时不接受新下界。双精度比较余量用于工程计算，不构成对全部浮点舍入误差的形式化证明。

"""
    s=s.replace("## 参考文献",numeric+"## 参考文献")
    # Convert the numbered source equations into real display equations.
    def display(m):
        eq=m[1].strip()
        n=int(m[2])
        if n==3:
            eq=r"\begin{gathered}\hat{\mathbf{x}}_t^c=\hat{\mathbf{x}}_t-\mathbf{a}_t,\\ \|\mathbf{a}_t\|_1\le a_{\max}.\end{gathered}"
        if n==5:
            eq=r"\begin{aligned}\Delta_t&=2\mathbf{a}_t^{\mathsf T}\boldsymbol{\delta}_t-\|\mathbf{a}_t\|_2^2\\&=\lambda(2\mathbf{d}^{\mathsf T}\boldsymbol{\delta}_t-\lambda).\end{aligned}"
        if n==12:
            eq=r"\max_{\substack{|b|\le b_{\max}\\bq_j\le\zeta}}\ell_{j,t}(b)<h_t,\quad j=1,\ldots,n_t."
        return "\n$$\n"+eq+rf"\tag{{{n}}}"+"\n$$\n"
    s=re.sub(r"(?m)^\$(?!\$)([\s\S]*?)\$ \((\d+)\)\s*$",display,s)
    s=s.replace(r"\parallel ",r"\Vert ")
    s=s.replace(r"^{c}",r"^{\mathrm c}").replace(r"_{new}",r"_{\mathrm{new}}")
    s=s.replace(r"\mathbf{\delta}",r"\boldsymbol{\delta}").replace(r"\mathbf{\xi}",r"\boldsymbol{\xi}")
    s=s.replace(r"\,{cm}",r"\,\mathrm{cm}")
    s=s.replace("；","，")
    prefix=f"# {TITLE}\n\n**摘要**　{ABSTRACT}\n\n**关键词**　{KEYWORDS}\n\n**中图分类号**　TP273　　　　　**文献标志码**　A\n\n## 0　引言\n\n{intro}\n\n"
    text=prefix+s+f"\n## {ENGLISH}\n\n**Abstract**　{EN_ABSTRACT}\n\n**Key words**　{EN_KEYWORDS}\n"
    (HERE/"manuscript.md").write_text(text,encoding="utf8")
    return text

def word_source(s):
    def repl(m):
        eq=m[1]
        tag=re.search(r"\\tag\{(\d+)\}",eq)
        if tag:
            label=r"\quad\text{("+tag[1]+")}"
            eq=eq[:tag.start()]
            end=re.search(r"\\end\{(?:matrix|aligned|gathered)\}\s*$",eq)
            eq=eq[:end.start()]+label+eq[end.start():] if end else eq+label
        return "\n\n$$"+eq+"$$\n\n"
    return re.sub(r"\$\$(.*?)\$\$",repl,s,flags=re.S)

def font(obj,size,east="宋体"):
    obj.font.name="Times New Roman";obj.font.size=Pt(size);obj.font.color.rgb=RGBColor(0,0,0)
    pr=obj.element.get_or_add_rPr()
    f=pr.rFonts
    if f is None:f=OxmlElement("w:rFonts");pr.insert(0,f)
    for k in list(f.attrib):
        if k.lower().endswith("theme"):del f.attrib[k]
    f.set(qn("w:eastAsia"),east)

def section_marker(base,columns):
    p=OxmlElement("w:p");pr=OxmlElement("w:pPr");p.append(pr)
    space=OxmlElement("w:spacing")
    for k,v in [("before","0"),("after","0"),("line","20"),("lineRule","exact")]:space.set(qn("w:"+k),v)
    pr.append(space)
    sec=copy.deepcopy(base)
    typ=sec.find(qn("w:type"))
    if typ is None:typ=OxmlElement("w:type");sec.insert(0,typ)
    typ.set(qn("w:val"),"continuous")
    cols=sec.find(qn("w:cols"))
    if cols is None:cols=OxmlElement("w:cols");sec.append(cols)
    cols.set(qn("w:num"),str(columns));cols.set(qn("w:space"),"397")
    pr.append(sec);return p

def build_docx(text):
    path=HERE/(NAME+".docx")
    with tempfile.TemporaryDirectory() as tmp:
        raw=Path(tmp)/"source.docx"
        subprocess.run([get_pandoc_path(),"-f","markdown-implicit_figures-smart","-t","docx","--wrap=none","-o",str(raw)],
            input=word_source(text),encoding="utf8",cwd=HERE,check=True)
        doc=Document(raw)
    paragraphs=list(doc.paragraphs)
    english_start=next(i for i,p in enumerate(paragraphs) if p.text==ENGLISH)
    anchor=next(p._p for p in paragraphs if p.text.startswith('中图分类号'))
    for paragraph in paragraphs[english_start:english_start+3]:
        element=paragraph._p
        element.getparent().remove(element)
        anchor.addnext(element)
        anchor=element
    sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.65)
    sec.left_margin=sec.right_margin=Cm(1.8)
    sec.header_distance=Cm(.8);sec.footer_distance=Cm(.8)
    base=sec._sectPr
    for name in ["Normal","Body Text","First Paragraph","Compact"]:
        if name not in doc.styles:continue
        st=doc.styles[name];font(st,10)
        f=st.paragraph_format;f.first_line_indent=Pt(20);f.space_before=Pt(0);f.space_after=Pt(2)
        f.line_spacing=Pt(13.4);f.line_spacing_rule=WD_LINE_SPACING.AT_LEAST
        f.widow_control=True
    for level,size in [(1,15),(2,12),(3,10.5)]:
        st=doc.styles[f"Heading {level}"];font(st,size,"黑体")
        st.font.bold=True;f=st.paragraph_format;f.first_line_indent=Pt(0)
        f.space_before=Pt(7);f.space_after=Pt(3);f.keep_with_next=True
    body=doc.element.body
    for p in doc.paragraphs:
        t=p.text;f=p.paragraph_format
        if p._p.xpath(".//m:oMathPara"):
            f.first_line_indent=Pt(0);f.space_before=Pt(3);f.space_after=Pt(3)
            f.line_spacing=1.0;f.keep_together=True
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if t.startswith(("摘要","关键词","中图分类号","Abstract","Key words")):
            f.first_line_indent=Pt(0)
            for run in p.runs:font(run,9)
        if t.startswith(("图 ","Fig. ","表 ","Table ","注　")):
            f.first_line_indent=Pt(0);f.line_spacing=1.0;f.space_after=Pt(2);f.space_before=Pt(1)
            f.keep_together=True
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER if not t.startswith("注　") else WD_ALIGN_PARAGRAPH.JUSTIFY
            for run in p.runs:font(run,9)
            f.keep_with_next=not t.startswith(("Fig.","注　"))
        if p._p.xpath(".//w:drawing"):
            f.first_line_indent=Pt(0);f.keep_with_next=True;f.line_spacing=1.
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if re.match(r"^\[\d+\]",t):
            f.first_line_indent=Pt(-12);f.left_indent=Pt(12);f.space_after=Pt(3);f.line_spacing=1.0
            f.keep_together=True
            for run in p.runs:font(run,8.5)
        if t==TITLE:
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:font(run,17,"黑体")
        if t==ENGLISH:
            p.style="Normal";p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            f.first_line_indent=Pt(0);f.keep_with_next=True
            for run in p.runs:font(run,11);run.bold=True

    # Collapse the existing three-step algorithm into a full-width editable frame.
    paras=list(doc.paragraphs)
    start=next(i for i,p in enumerate(paras) if p.text.startswith("算法 1"))
    end=next(i for i in range(start,len(paras)) if paras[i].text.startswith("注　"))
    nodes=[p._p for p in paras[start:end+1]]
    algorithm=doc.add_table(rows=len(nodes),cols=1)
    for row,node in zip(algorithm.rows,nodes):
        cell=row.cells[0]
        cell._tc.remove(cell.paragraphs[0]._p)
        cell._tc.append(copy.deepcopy(node))
    nodes[0].addprevious(algorithm._tbl)
    for node in nodes:body.remove(node)

    for k,table in enumerate(doc.tables):
        widths=[17.4] if len(table.columns)==1 else [1.0,1.8,2.6,2.1,2.2,3.8,3.9] if len(table.columns)==7 else [1.4,3.2,3.3,4.75,4.75]
        table.autofit=False
        for col,w in zip(table.columns,widths):col.width=Cm(w)
        borders=table._tbl.tblPr.find(qn("w:tblBorders"))
        if borders is None:borders=OxmlElement("w:tblBorders");table._tbl.tblPr.append(borders)
        for edge in ["top","bottom","left","right","insideH","insideV"]:
            e=OxmlElement("w:"+edge);e.set(qn("w:val"),"single" if edge in ("top","bottom") else "nil")
            e.set(qn("w:sz"),"8");e.set(qn("w:color"),"000000");borders.append(e)
        for i,row in enumerate(table.rows):
            pr=row._tr.get_or_add_trPr();pr.append(OxmlElement("w:cantSplit"))
            if i==0:pr.append(OxmlElement("w:tblHeader"))
            for j,cell in enumerate(row.cells):
                cell.width=Cm(widths[j])
                tc=cell._tc.get_or_add_tcPr()
                margin=OxmlElement("w:tcMar")
                for edge,value in [("left","40"),("right","40"),("top","35"),("bottom","35")]:
                    e=OxmlElement("w:"+edge);e.set(qn("w:w"),value);e.set(qn("w:type"),"dxa");margin.append(e)
                tc.append(margin)
                for shading in list(tc.findall(qn("w:shd"))):tc.remove(shading)
                if i==0:
                    bs=OxmlElement("w:tcBorders");bottom=OxmlElement("w:bottom")
                    bottom.set(qn("w:val"),"single");bottom.set(qn("w:sz"),"5");bs.append(bottom);tc.append(bs)
                for p in cell.paragraphs:
                    p.paragraph_format.first_line_indent=Pt(0)
                    p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(1)
                    p.paragraph_format.line_spacing=1.0
                    p.paragraph_format.keep_with_next=i<len(table.rows)-1
                    p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY if len(table.columns)==1 else WD_ALIGN_PARAGRAPH.CENTER
                    for run in p.runs:font(run,9 if len(table.columns)==1 else 8.5)
    # Full-width blocks surrounded by continuous column sections.
    children=list(body)
    wide=[]
    for i,node in enumerate(children):
        if node.tag==qn("w:tbl"):
            if len(node.xpath("./w:tr[1]/w:tc"))==1:
                begin=i
                while begin>0 and not "".join(children[begin].xpath(".//w:t/text()")).startswith("3.3"):
                    begin-=1
                end=i+1
            else:
                begin=i-2;end=i+2
            wide.append((begin,end))
        elif node.find(".//"+qn("w:drawing")) is not None:
            wide.append((i,min(i+3,len(children)-1)))
    # Figure captions occupy two paragraphs, with a following optional note.
    for index,(start,end) in enumerate(wide):
        if end<len(children) and "".join(n.text or "" for n in children[end].iter(qn("w:t"))).startswith("注　"):
            wide[index]=(start,end+1)
    for start,end in sorted(wide,reverse=True):
        children[start].addprevious(section_marker(base,2))
        children[end-1].addnext(section_marker(base,1))
    for p in doc.paragraphs:
        if p.text.startswith("Key words"):p._p.addnext(section_marker(base,1))
    cols=base.find(qn("w:cols"))
    if cols is None:cols=OxmlElement("w:cols");base.append(cols)
    body.insert(len(body)-1,section_marker(base,2))
    cols.set(qn("w:num"),"1")
    typ=base.find(qn("w:type"))
    if typ is None:typ=OxmlElement("w:type");base.insert(0,typ)
    typ.set(qn("w:val"),"continuous")
    for shape in doc.inline_shapes:
        ratio=shape.height/shape.width;shape.width=Cm(17.1);shape.height=int(shape.width*ratio)
    for p in doc.paragraphs:
        if p.text.startswith("Abstract"):
            p.paragraph_format.line_spacing=Pt(11.5)
            p.paragraph_format.keep_together=True
            p.paragraph_format.keep_with_next=True
        if p.text.startswith("Key words"):p.paragraph_format.keep_together=True
    footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"PAGE");footer._p.append(fld)
    doc.core_properties.title=TITLE;doc.core_properties.author="";doc.core_properties.last_modified_by=""
    doc.save(path)
    return path

def export_pdf(path):
    vb='''Set w=CreateObject("Word.Application")
w.Visible=False
w.DisplayAlerts=0
Set d=w.Documents.Open(WScript.Arguments(0),False,True)
d.Repaginate
d.ExportAsFixedFormat WScript.Arguments(1),17
d.Close False
w.Quit
'''
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"export.vbs";f.write_text(vb,encoding="ascii")
        subprocess.run(["cscript","//nologo",str(f),str(path),str(path.with_suffix(".pdf"))],check=True)
    pdf=path.with_suffix(".pdf")
    vector_figures=[HERE/'figures'/f for f in ['fig1_system.pdf','fig2_mechanism.pdf','fig3_mean_mse.pdf']]
    with pymupdf.open(pdf) as document:
        index=0
        for page in document:
            rects=[]
            for img in page.get_images(full=True):
                rects.extend(page.get_image_rects(img[0]))
            for rect in sorted(rects,key=lambda r:r.y0):
                page.add_redact_annot(rect,fill=(1,1,1))
                page.apply_redactions(images=1,graphics=0,text=0)
                with pymupdf.open(vector_figures[index]) as figure:
                    page.show_pdf_page(rect,figure,0)
                index+=1
        assert index==3,index
        temporary=pdf.with_name('vector_export.pdf')
        document.save(temporary,garbage=4,deflate=True)
    temporary.replace(pdf)
    return pdf

def render(path):
    dest=HERE/"pages";dest.mkdir(exist_ok=True)
    with pymupdf.open(path) as pdf:
        for stale in dest.glob('page_*.png'):
            if int(stale.stem.split('_')[1])>len(pdf):stale.unlink()
        sheet=Image.new("RGB",(960,460*((len(pdf)+2)//3)),"#eee")
        texts=[]
        for i,p in enumerate(pdf):
            pix=p.get_pixmap(matrix=pymupdf.Matrix(1.7,1.7),alpha=False)
            pix.save(dest/f"page_{i+1:02d}.png")
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples);im.thumbnail((308,436))
            xx=320*(i%3);yy=460*(i//3);sheet.paste(im,(xx,yy))
            ImageDraw.Draw(sheet).text((xx+4,yy+438),str(i+1),fill="black")
            texts.append(p.get_text())
        sheet.save(dest/"overview.png")
        (HERE/"pdf_text.txt").write_text("\n".join(texts),encoding="utf8")
        print("pages",len(pdf))

if __name__=="__main__":
    import sys
    source=HERE/'manuscript.md'
    text=prepare_source() if '--refresh-content' in sys.argv or not source.exists() else source.read_text(encoding='utf8')
    d=build_docx(text);p=export_pdf(d);render(p)
