# 双容液位审稿版复建

在仓库根目录运行 `uv run --offline reviews/paper2_stage8_deepening/code/build_submission_final.py`。首次安装锁定版本可去掉 `--offline`。排版依赖 Windows 中文字体、XeLaTeX 与 Poppler。此命令从正文模板、逐轨指标和绘图数据生成最终 Markdown、PDF、Word、三幅矢量图及一页核验记录。

- [正文模板](../../code/manuscript_submission_final.template.md)、[统计与制表](../../code/prepare_submission_final.py)、[绘图](../../code/build_final_figures.py)、[原工程排版入口](../../code/build_submission_final.py)。
- [图 1](figures/system.pdf)、[图 2](figures/errors.pdf)、[图 3](figures/means.pdf)、[修改核验记录](verification.pdf)。
- [逐轨指标](data/trajectory_results.csv)与[冻结统计](data/summary.csv)源于 `81c98e6b` 的 `sibc_frozen_formal_20261210/concise_revision`，保留原组名和方法名。PC 取 PC-window，AF 取 Augmented。数据表的降幅按未舍入值计算。
- [首条轨迹](data/first.csv)、[检验日志](data/first_queries.json)、[正大偏置](data/large_positive.csv)、[负大偏置](data/large_negative.csv)由全组压缩归档及同版本回放生成。独立提取命令为 `uv run --offline reviews/paper2_stage8_deepening/code/extract_sibc_review.py <冻结版本的concise_revision目录>`。该版本自带原始输入分卷，无本机 SIBC 回放缓存时将按注册种子重新回放。处理器[计时记录](data/timing.json)为独立冻结测量。
