# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pypandoc-binary==1.17","pymupdf==1.28.2","pillow","numpy==2.5.5"]
# ///
from pathlib import Path
import re
import json
import sys
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from lxml import etree

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent / "hlust_review_20261213"
sys.path.insert(0, str(REVIEW))
import assemble

NAME = "SIBC_华理学报定稿"
DATA = HERE / "data"

def update_source():
    s = (REVIEW / "manuscript.md").read_text(encoding="utf8")
    rows = {(r["phase"],r["Z"],r["method"]):r for r in json.loads((DATA/"summary.json").read_text())}
    def paragraph(prefix, value):
        nonlocal s
        pattern = rf"(?m)^{re.escape(prefix)}[^\n]*\n\n"
        s, n = re.subn(pattern, lambda m: value + "\n\n" if value else "", s, count=1)
        assert n, prefix

    abstract = r"随机事件触发远程状态估计中，上行量测间歇到达。恒定偏置的起点与幅值尚未辨明时，按单一参数估计修正可能增大估计误差。本文设计攻击幅值区间补偿器（SIBC）。接收端递推单位偏置响应，根据可信触发标志与接收量测的联合似然检验补偿方向并收紧攻击幅值区间，检验门限在线确定。各采样时刻按估计偏差在给定方向上的最小投影计算限幅步长。在模型准确、触发标志可信且连续幅值检验有效的条件下，对任一固定真实攻击参数，以至少 $1-\varepsilon$ 的概率保证有限时域各时刻的条件均方误差不高于标称估计，非零补偿的改善量至少为补偿量二范数的平方。双容液位仿真中，$\varepsilon=0.01$ 时，两档触发参数下固定起点试验的窗口平均均方误差较标称估计分别降低 15.3% 和 26.5%，评价窗口内均未观察到单步条件均方误差增大。随机起点试验表明，区间步长可减轻小幅值攻击下的过量补偿。"
    paragraph("**摘要**","**摘要**　"+abstract)
    paragraph("**Abstract**",r"**Abstract**　Uplink measurements arrive intermittently in stochastic event-triggered remote state estimation. When the onset and amplitude of a constant bias remain uncertain, correction based on a single parameter estimate can increase estimation error. An attack-amplitude interval compensator (SIBC) is developed. The receiver propagates the unit bias response and uses the joint likelihood of trusted triggering indicators and received measurements to test compensation directions and tighten attack amplitude intervals, with an online test threshold. At each sample, the minimum projection of the estimation bias along the given direction determines the bounded step size. Under an accurate model, trusted triggering indicators, and valid tests over the continuous amplitude range, for any fixed true attack parameter the conditional mean-square error (MSE) is no greater than that of the nominal estimate at every step of a finite horizon with probability at least $1-\varepsilon$. On the same event, each nonzero correction reduces the conditional MSE by at least the squared Euclidean norm of the correction. At $\varepsilon=0.01$, in two-tank simulations with a fixed attack onset, the window-averaged MSE decreases by 15.3% and 26.5% relative to the nominal estimate under the two trigger settings, with no observed single-step increase in conditional MSE within the evaluation window. Random-onset simulations show that the interval step size mitigates overcompensation under small-amplitude attacks.")
    paragraph("针对上述问题", "本文设计攻击幅值区间补偿器（SIBC）。可信触发标志与接收量测的联合似然用于检验补偿方向和更新各候选起点的幅值区间，检验门限由模型、观测信息与风险参数在线确定。各候选偏差沿给定方向的最小投影决定可补偿性和限幅步长，参数保留概率界可进一步转化为有限时域条件均方误差保证[28]。补偿量作用于远端估计输出。")
    paragraph("例如，接收端", "传感器接收的下行预测值与远端发送值一致。该预测值仍可能受先前受攻击量测影响。")
    paragraph("图 1 中",r"标称滤波器（NOM）按无攻击模型估计。观测信息集 $\mathcal{H}_t$ 包含截至时刻 $t$ 的先验量测预测值、可信触发标志及已接收量测。标称滤波器和输出补偿器共用 $\mathcal{H}_t$（图 1）。")
    paragraph("图 1 下方",r"输出补偿器根据 $\mathcal{H}_t$ 计算补偿量 $\mathbf{a}_t$，远端估计输出为")
    paragraph("记补偿前后的",r"补偿前后的条件均方误差之差记为 $\Delta_t$。本文在预设概率 $1-\varepsilon$ 下要求有限时域内各步 $\Delta_t\geq0$，且非零补偿满足 $\Delta_t>0$。")
    s,n = re.subn(r"\$\$\n\\Delta_\{t\}[^\n]*\\tag\{4\}\n\$\$\n\n当 [^\n]*\n\n","",s,count=1)
    assert n
    for prefix in ("以液位估计为例", "即给定记录时", "这里只取", "例如，设 $b_", "**续上例", "因此，$\\zeta$", "由式（14），接收端"):
        paragraph(prefix,"")
    paragraph("对向量状态",r"记条件均值为 $\hat{\mathbf{x}}_t^\theta=\mathbb{E}_\theta[\mathbf{x}_t\mid\mathcal{H}_t]$，标称估计的条件偏差为")
    paragraph("取单位向量",r"取 $\|\mathbf{d}\|_2=1$，令 $\mathbf{a}_t=\lambda\mathbf{d}$，其中 $\lambda\geq0$。展开条件均方误差差得")
    s=s.replace(r"\begin{aligned}\Delta_t&=2",r"\begin{aligned}\Delta_t&=J_t(\hat{\mathbf{x}}_t)-J_t(\hat{\mathbf{x}}_t^{\mathrm c})\\&=2")
    paragraph("可见，垂直",r"沿给定方向存在严格改善的正步长，当且仅当 $\mathbf{d}^{\mathsf T}\boldsymbol{\delta}_t>0$。此时严格改善的范围为 $0<\lambda<2\mathbf{d}^{\mathsf T}\boldsymbol{\delta}_t$，再由式（3）限制补偿幅值。")
    paragraph("即使已知", "当步偏置通过量测更新的滤波增益进入估计，历史偏差随预测与条件更新传播。两项作用均与恒定攻击幅值线性相关。")
    paragraph("先将产生", "首个受攻击量测相同的起点可合并。若第 10 至 12 步未触发、第 13 步发送，则第 10 步和第 12 步开始的同幅值攻击对应同一首个受攻击量测，估计偏差和历史观测序列的似然相同。")
    s=s.replace("第 3 节给出方向和区间的确定方法。","")
    paragraph("式（7）中", "幅值区间和补偿方向由量测到达时的联合似然检验确定。")
    paragraph("收到量测 $z_",r"若收到的量测 $z_t$ 已叠加偏置 $b$，则原始量测为 $z_t-b$。发送概率取决于该量测与先验量测预测值的差，因此触发标志也约束候选幅值。")
    paragraph("算法包含两类","")
    paragraph("**算法 1", "**算法 1　攻击幅值区间补偿器（SIBC）**")
    paragraph("这里比较",r"定理的比较以同一 $\mathcal{H}_t$ 为条件。单条轨迹的实际平方误差仍受后验残差影响。")
    # Renumber both display labels and prose references in one pass.
    s=re.sub(r"\\tag\{(\d+)\}",lambda m:rf"\tag{{{int(m[1])-(int(m[1])>=5)}}}",s)
    def renumber(m):
        n=int(m[1])
        assert n!=4, m[0]
        return f"（{n-(n>=5)}）"
    s=re.sub(r"（(\d+)）",renumber,s)

    start=s.index("## 4　")
    end=s.index("## 5　")
    setup=s[start:s.index("评价窗口为",start)]
    setup=setup.replace("各方法共用观测记录和输出限幅。","各方法共用观测信息集和输出限幅。")
    setup=setup.replace("99% 经验分位数标定门限。","99% 经验分位数标定门限，两档分别为 7.8489 和 8.4186。")
    section = r"""固定起点试验从第 50 步施加偏置，$\pm0.25$、$\pm0.35$ cm 每档幅值各仿真 2 000 次，各触发参数另设 10 000 条无攻击轨迹。每条轨迹含 1 000 个采样步。评价窗口为攻击开始后的 512 个采样点，即 $t=50,\ldots,561$。两液位平方误差之和在窗口与轨迹上取平均，得到平均 MSE。相对降幅以 NOM 为基准，窗口内未补偿者的等待时间记为 512 步。

### 4.2　典型轨迹中的动态补偿

图 2 取 $Z=2\text{ cm}^{-2}$、$b=+0.35\text{ cm}$ 下首次补偿等待时间等于组内中位数的一条轨迹。接收端在第 231 步确认补偿方向，此前保持标称输出。随后的 16 步未触发，单位偏置响应依滤波递推衰减，最小投影步长随之回落。第 248 步量测到达后，步长随偏差和幅值区间更新而变化。图 2（d）中，离线条件改善量包络式（13）的在线下界。

![](figures/fig2_mechanism.png)

**图 2　典型轨迹的估计误差、补偿步长及条件改善量**

**Fig. 2　Estimation errors, compensation step and conditional improvement**

注　灰带表示补偿前等待期，图 2（c）底部短线表示量测到达。

### 4.3　估计精度与条件误差

“条件增大”统计窗口内至少一步的条件 MSE 高于 NOM 的轨迹数，“实际增大”统计窗口 MSE 高于同轨迹 NOM 的轨迹数，比较余量均为 $10^{-10}\text{ cm}^2$。

**表 1　固定攻击起点下的估计性能**

**Table 1　Estimation performance for a fixed attack onset**

| $Z$ | 方法 | MSE / cm² | 降幅 / % | 等待 / 步 | 条件增大 / 次 | 实际增大 / 次 |
| --- | --- | --- | --- | --- | --- | --- |
FIXED

注　$Z$ 单位为 $\text{cm}^{-2}$。等待为中位步数，AF 连续修正。

![](figures/fig3_mean_mse.png)

**图 3　固定起点下评价窗口内的平均 MSE**

**Fig. 3　Mean MSE within the evaluation window for a fixed attack onset**

注　细线为逐时刻均值，主线为 15 步居中滑动均值。

SIBC 在两档触发参数下均降低了平均 MSE，固定起点试验的评价窗口内未观察到单步条件 MSE 增大。等待方向确认使初期误差下降慢于 PC。$Z=4\text{ cm}^{-2}$ 时，SIBC 的窗口平均 MSE 低于 AF。实际平方误差改善量还包含 $2\mathbf{a}_t^{\mathsf T}(\hat{\mathbf{x}}_t^\theta-\mathbf{x}_t)$，该项的条件均值为零，单条轨迹上可正可负。

无攻击时，两档 SIBC 分别有 7 条和 11 条轨迹出现非零补偿。将 PC 标定分位数提高到 99.95% 后，无攻击误补偿次数与 SIBC 接近，攻击窗口内仍分别有 589 条和 806 条轨迹出现单步条件 MSE 增大。

在线计算在 Intel Core Ultra 9 285H 处理器上完成，接收端采用 MSVC 编译的 C++17 单线程双精度实现。100 条固定起点轨迹中，两档平均单步耗时分别为 0.017、0.178 ms，量测到达步均值为 0.305、1.747 ms，均低于 1 s 采样周期。候选序号数随发送次数线性增加。

### 4.4　幅值区间对过量补偿的影响

随机起点在第 0 至 224 步间等概率抽取。偏置幅值在 $0.10$–$0.20$、$0.20$–$0.30$、$0.30$–$0.35\text{ cm}$ 三组内均匀抽取，各组正负幅值各 1 000 条。对照方法沿用 SIBC 的补偿时刻、方向和限幅，以最近一次通过检验时的点估计偏差在该方向上的非负投影计算步长。

**表 2　相同补偿时刻与方向下两种步长的比较**

**Table 2　Step sizes compared at matched compensation times and directions**

| $Z$ | 步长 | 降幅 / % | 条件增大 / 次 | 实际增大 / 次 |
| --- | --- | --- | --- | --- |
RANDOM

注　每档 6 000 条随机攻击轨迹，评价窗口为攻击后的 512 步。

区间步长下平均 MSE 降幅有所减小，发生条件误差增大的轨迹明显减少。仅在点估计步长下增大的轨迹均来自最小幅值组。小幅值下偏置辨识信息较弱，估计偏差容易被高估。区间步长由最小投影确定，可减轻过量补偿。两档分别有 2 条和 3 条轨迹在攻击前误启动，随后出现持续条件误差增大。

在同批无攻击试验的相同误启动轨迹上，两档区间步长的最大单步条件损失为 $(0.83,10.20)\times10^{-3}\text{ cm}^2$，点估计步长对应为 $(96.51,91.37)\times10^{-3}\text{ cm}^2$。

"""
    fixed=[]
    random=[]
    for z in (2,4):
        for method in ("NOM","PC","AF","SIBC"):
            r=rows["fixed_attack",z,method]
            wait = "—" if method in ("NOM","AF") else str(int(r["wait"]))
            reduction, cond, actual = ("—",)*3 if method=="NOM" else (f'{r["reduction"]:.1f}',str(r["single"]),str(r["actual"]))
            fixed.append(f'| {z} | {method} | {r["mse"]:.5f} | {reduction} | {wait} | {cond} | {actual} |')
        for method,label in (("point_step","点估计"),("SIBC","区间")):
            r=rows["random",z,method]
            random.append(f'| {z} | {label} | {r["reduction"]:.2f} | {r["single"]} | {r["actual"]} |')
    s=s[:start]+setup+section.replace("FIXED","\n".join(fixed)).replace("RANDOM","\n".join(random))+s[end:]
    paragraph("针对随机事件触发远程估计中的",r"攻击幅值区间补偿器（SIBC）利用触发标志与接收量测约束候选攻击参数，按估计偏差的最小投影实施限幅补偿。在模型、观测可信性及连续检验条件成立时，对任一固定真实参数，以至少 $1-\varepsilon$ 的概率保证有限时域内各步条件 MSE 不高于标称估计。")
    paragraph("双容液位仿真表明","双容液位仿真中，区间步长减少了参数辨识不足时的过量补偿，但方向确认需要积累量测。误启动后的补偿持续时间仍缺少约束。本文方法适用于标量量测与开环输出补偿。")
    for old,new in [("观测记录","历史观测序列"),("可信的触发记录","可信触发标志"),("未触发记录","未触发信息"),("可信事件记录","可信触发信息"),("触发记录","触发信息"),("给定记录","给定观测信息集"),("一段记录","历史观测序列"),("同一记录","同一历史观测序列"),("与记录相符","与历史观测序列相符"),("门限随记录更新","门限随观测信息更新"),("现有记录","现有观测信息"),("附录 A　记录的似然","附录 A　观测似然"),("记录密度","观测联合概率密度"),("先前记录","先前观测信息"),("此前记录","此前观测信息"),("一条记录","一条观测序列"),("相同记录","相同观测序列"),("最不利情形","最坏情形"),("待验下界","投影下界"),("补偿模块","输出补偿器")]:
        s=s.replace(old,new)
    s=s.replace(r"\parallel",r"\Vert")
    s=s.replace("An attack-amplitude interval compensator", "An attack amplitude interval compensator")
    s=s.replace("本文方法适用于标量量测与开环输出补偿。", "本文方法适用于标量量测与开环输出补偿。误选方向的停用与闭环补偿尚需进一步研究。")
    assert [int(n) for n in re.findall(r"\\tag\{(\d+)\}",s)]==list(range(1,14))
    assert not any(x in s for x in ["15.28%", "26.47%", "202612131701","独立复核","续上例","0.0016"])
    (HERE/"manuscript.md").write_text(s,encoding="utf8",newline="\n")

if __name__=="__main__":
    if "--refresh" in sys.argv or not (HERE/"manuscript.md").exists():
        update_source()
    assemble.HERE=HERE
    assemble.NAME=NAME
    source=(HERE/"manuscript.md").read_text(encoding="utf8")
    source=source.replace("**数值实现设置。**　正下界搜索步距为", "**数值设置。**　搜索步距为")
    source=source.replace("随机起点在第 0 至 224 步间等概率抽取。", "随机攻击仿真轨迹长 1 000 步，攻击起点在第 0 至 224 步间等概率抽取。")
    source=source.replace("以最近一次通过检验时的点估计偏差在该方向上的非负投影计算步长", "递推最近一次通过检验时的点估计偏差，以其在该方向上的非负投影计算步长")
    source=source.replace("观测开始前以概率 $\\pi_{j}w_{r}$ 选定", "观测开始前独立于初态、噪声及触发随机数，以概率 $\\pi_{j}w_{r}$ 选定")
    (HERE/"manuscript.md").write_text(source,encoding="utf8",newline="\n")
    doc=assemble.build_docx(source)
    editable=assemble.Document(doc)
    for table in editable.tables:
        if len(table.columns)>1:
            for cell in table.rows[-1].cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_with_next=True
    for name in ('Normal','Body Text','First Paragraph','Compact'):
        if name in editable.styles:
            editable.styles[name].paragraph_format.line_spacing=assemble.Pt(13.8)
    for paragraph in editable.paragraphs:
        if re.match(r'^\[\d+\]',paragraph.text):
            for run in paragraph.runs:run.font.size=assemble.Pt(9)
    settings=editable.settings.element
    math=settings.find(assemble.qn('m:mathPr'))
    if math is None:
        math=assemble.OxmlElement('m:mathPr')
        settings.append(math)
    face=math.find(assemble.qn('m:mathFont'))
    if face is None:
        face=assemble.OxmlElement('m:mathFont')
        math.append(face)
    face.set(assemble.qn('m:val'),'Cambria Math')
    editable.save(doc)
    assemble.render(assemble.export_pdf(doc))
    # Word uses the SVG vector image and retains the 600 dpi PNG fallback.
    editable=assemble.Document(doc)
    svg_namespace="http://schemas.microsoft.com/office/drawing/2016/SVG/main"
    for shape,name in zip(editable.inline_shapes,('fig1_system','fig2_mechanism','fig3_mean_mse')):
        part=Part(PackURI(f'/word/media/{name}.svg'),'image/svg+xml',
            (HERE/'figures'/f'{name}.svg').read_bytes(),editable.part.package)
        relationship=editable.part.relate_to(part,RELATIONSHIP_TYPE.IMAGE)
        blip=shape._inline.xpath('.//a:blip')[0]
        extensions=assemble.OxmlElement('a:extLst')
        extension=assemble.OxmlElement('a:ext')
        extension.set('uri','{96DAC541-7B7A-43D3-8B79-37D633B846F1}')
        vector=etree.Element(f'{{{svg_namespace}}}svgBlip',nsmap={'asvg':svg_namespace})
        vector.set(assemble.qn('r:embed'),relationship)
        extension.append(vector)
        extensions.append(extension)
        blip.append(extensions)
    editable.save(doc)
