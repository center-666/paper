# 固定方向 SIBC 导师审读稿

[审读 PDF](advisor.pdf) · [可编辑 Word](advisor.docx) · [完整正文](advisor.md) · [一页核验说明](verification.pdf)

从仓库根目录执行 `uv run --offline reviews/paper2_stage8_deepening/sibc_advisor_fixed_direction/build.py`。首次安装依赖可去掉 `--offline`。排版使用 Windows 中文字体、XeLaTeX 和 Poppler。

| 内容 | 文件或入口 |
|---|---|
| 十页底稿 | `2560c6c5` 的 `code/prepare_submission_final.py`、`code/build_submission_final.py` 与 `manuscript_submission_final.md`（相对上级目录） |
| 六页稿证据 | [冻结工程](../sibc_frozen_formal_20261210/concise_revision/README.md)，版本 `81c98e6b`。原入口为 `figures.py`、`build.py` |
| 新稿上游 | [正文模板](body.md)、[组表、编号与构建](build.py)、[十页老稿 LaTeX 模板](journal.tex)、[图表版式](print_layout.py)、[PDF 与 Word 生成器](typeset.py) |
| 三幅图 | [系统](figures/system.png)、[单轨迹](figures/errors.png)、[总体误差](figures/mse.png)，由 [绘图入口](figures.py)、[全组曲线汇总](curve_data.py) 生成 |
| 统计依据 | 冻结目录中的 `trajectory_results.csv`、`summary.csv`、`curves.csv`、`timing.json`、`inputs/*.zip` |
| 轨迹回放 | 冻结目录中的 `replay.py`、`double_sibc.py` 及其注册依赖。无本机回放缓存时，由同版本实现重建图 3 的 SIBC 误差 |
| 核验 | [数据口径与差异](verification.md)、[排版检查记录](render_checks.json) |

2026-12-10 开工定位记录：十页底稿的旧图 2 为 515 拍，旧表 2 含 95.20 步。六页稿的四次参数检验、PC 门限 8.5905、AF 和正大偏置组 391/500 均匹配。参考文献按首次引用排序，分布式集合估计列为第 6 篇，时间一致置信序列列为第 7 篇。
