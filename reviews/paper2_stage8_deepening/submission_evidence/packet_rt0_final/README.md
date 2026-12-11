# 零偏移收包更新 SIBC 投稿稿

[正文 Markdown](../../manuscript_submission_final.md) · [可编辑 Word](../../manuscript_submission_final.docx) · [投稿 PDF](../../manuscript_submission_final.pdf) · [一页核验说明](verification.pdf)

第 2 节从混合观测似然得到各候选发生时刻的幅值区间，第 3 节在这些区间映射成的线段并集上推导固定方向的最坏情况改善最大化解。第 4 节采用 5000 次零偏移正式仿真及 10000 次独立无攻击 PC 整定记录。数据和原始观测见 [零偏移回放](../fixed_direction_final/path_a_rt0/README.md)。

## 构建与复算

从仓库根目录运行。构建器读入已发布的逐次统计与曲线数据，生成可编辑表格、4 幅矢量 PDF/SVG 及 600 dpi PNG，再编译论文两种格式。环境沿用原双栏工程，使用 MiKTeX/XeLaTeX、colortbl、宋体、黑体、微软雅黑和 Times New Roman。

```powershell
uv run --offline reviews/paper2_stage8_deepening/code/build_submission_final.py
```

从原始记录重新生成曲线时，先按零偏移回放说明准备冻结模型 FROZEN、编译目录 CACHE 及含 NumPy/SciPy 的 Python 环境，在本目录运行：

```text
python curves.py FROZEN CACHE
```

本入口逐条对照压缩包中的实际发送时刻、先验量测预测值与上传量测。图 2 和图 3 的数据分别见 [正大偏置首例](first.csv)、[正大偏置逐时刻均值](large_positive.csv) 和 [负大偏置逐时刻均值](large_negative.csv)。图 3 含每组全部 500 次仿真，重放时逐条对照 4 种方法的窗口 MSE。制表及构建入口再核对组均值、启用数、条件 MSE 增大次数及各组最大增量。

[图 1 结构](figures/system.pdf) · [图 2 单次动态](figures/errors.pdf) · [图 3 跨仿真平均误差](figures/means.pdf) · [图 4 首次补偿累计启用比例](figures/risk.pdf) · [表 1](tables/table1.pdf) · [表 2](tables/table2.pdf) · [正文模板](../../code/manuscript_submission_final.template.md) · [制表](../../code/prepare_submission_final.py) · [绘图](../../code/build_final_figures.py)

## 排版核对

投稿 PDF 和 Microsoft Word 实排均为 9 页。五段引言与三阶段 17 行伪代码对应当前稿件，第 4 节采用四面板单次动态、两面板滑动均值及累计启用比例图。图 3 的平滑仅用于展示，表 1 从原始逐次 MSE 汇总；表 2 先汇总 2000 次偏置仿真的计数，再除以该组总数。独立表格由投稿 PDF 同页裁出，含双语表题和表注，同时提供 600 dpi PNG。

两种格式均逐页检查。PDF 中结构图、算法框、单次动态、总体均值及累计启用比例图依次位于第 2、4、5、6、7 页，Word 图 2、图 3 位于第 5、6 页。两表的表注均与表体同页，第 9 页完整呈现英文摘要。构建时核对 8 个公式编号、29 篇参考文献、概率和条件改善符号。
