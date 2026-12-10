# 零偏移收包更新 SIBC 投稿稿

[正文 Markdown](../../manuscript_submission_final.md) · [可编辑 Word](../../manuscript_submission_final.docx) · [投稿 PDF](../../manuscript_submission_final.pdf) · [一页核验说明](verification.pdf)

第 2 节从混合观测似然得到各候选发生时刻的幅值区间，第 3 节在这些区间映射成的线段并集上推导固定方向的最坏情况改善最大化解。第 4 节采用 5000 次零偏移正式仿真及 10000 次独立无攻击 PC 整定记录。数据和原始观测见 [零偏移回放](../fixed_direction_final/path_a_rt0/README.md)。

## 构建与复算

从仓库根目录运行。构建器读入已发布的逐次统计与曲线数据，生成可编辑表格、3 幅矢量 PDF/SVG 及 600 dpi PNG，再编译论文两种格式。环境沿用原双栏工程，使用 MiKTeX/XeLaTeX、宋体、黑体和 Times New Roman。

```powershell
uv run --offline reviews/paper2_stage8_deepening/code/build_submission_final.py
```

从原始记录重新生成曲线时，先按零偏移回放说明准备冻结模型 FROZEN、编译目录 CACHE 及含 NumPy/SciPy 的 Python 环境，在本目录运行：

```text
python curves.py FROZEN CACHE
```

本入口逐条对照压缩包中的实际发送时刻、先验量测预测值与上传量测。图 2 和图 3 的数据分别见 [正大偏置首例](first.csv)、[正大偏置逐时刻均值](large_positive.csv) 和 [负大偏置逐时刻均值](large_negative.csv)。图 3 含每组全部 500 次仿真，重放时逐条对照 4 种方法的窗口 MSE。制表及构建入口再核对组均值、启用数、条件 MSE 增大次数及各组最大增量。

[图 1 结构](figures/system.pdf) · [图 2 单次动态](figures/errors.pdf) · [图 3 跨仿真平均误差](figures/means.pdf) · [正文模板](../../code/manuscript_submission_final.template.md) · [制表](../../code/prepare_submission_final.py) · [绘图](../../code/build_final_figures.py)

## 排版核对

XeLaTeX PDF 共 8 页。第 4 节从第 4 页下半部至第 6 页，图 2 与图 3 分页，表 1 和表 2 的双语表题、表体和表注同页。Microsoft Word 实排 9 页，英文题目、摘要和关键词在第 9 页独立排布。已在两种输出中逐页检查三幅图、四步算法、公式、参考文献和英文摘要。
