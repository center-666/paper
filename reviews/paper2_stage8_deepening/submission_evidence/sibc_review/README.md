# 双容液位审稿版复建

在仓库根目录运行 `uv run --offline reviews/paper2_stage8_deepening/code/build_submission_final.py`。首次安装锁定版本可去掉 `--offline`。排版依赖 Windows 中文字体、XeLaTeX 与 Poppler。此命令从正文模板、逐轨指标和绘图数据生成最终 Markdown、PDF、Word、四幅 PDF/SVG 矢量图、600 dpi PNG 及一页核验记录。

- [正文模板](../../code/manuscript_submission_final.template.md)、[统计与制表](../../code/prepare_submission_final.py)、[绘图](../../code/build_final_figures.py)、[原工程排版入口](../../code/build_submission_final.py)。
- [图 1](figures/system.pdf)、[图 2](figures/errors.pdf)、[图 3](figures/means.pdf)、[图 4](figures/comparison.pdf)、[修改核验记录](verification.pdf)。
- [逐轨指标](data/trajectory_results.csv)与[冻结统计](data/summary.csv)源于 `81c98e6b` 的 `sibc_frozen_formal_20261210/concise_revision`，保留原组名和方法名。PC 取 PC-window，AF 取 Augmented。数据表的降幅按未舍入值计算。
- [首条轨迹](data/first.csv)、[检验日志](data/first_queries.json)、[正大偏置](data/large_positive.csv)、[负大偏置](data/large_negative.csv)由全组压缩归档及同版本回放生成。独立提取命令为 `uv run --offline reviews/paper2_stage8_deepening/code/extract_sibc_review.py <冻结版本的concise_revision目录>`。该版本自带原始输入分卷，无本机 SIBC 回放缓存时将按注册种子重新回放。处理器[计时记录](data/timing.json)为独立冻结测量。

## 新增配对分析

[复算脚本](../../code/sibc_supplement.py)读取注册记录及逐时刻回放。[主实验逐次峰值与启用后误差](data/supplement_risk.csv)覆盖 5000 次仿真，[更新周期对照](data/supplement_period.csv)使用同一组 200 个索引，各运行三种周期。建表程序从这两份 CSV 生成第 4.3 节新增结果。PC 和 AF 的单步风险使用给定真参数的条件均值重建。启用后误差先求每次仿真子窗口的时间均值，再对已启用仿真等权平均。

在冻结版本的完整工作树（包括 `results/main`、`results/action_audit`、`concise_revision/replays`）可独立复算。以下命令在本分支根目录运行，`<source>` 为冻结版 `concise_revision` 目录。

```text
uv run --offline reviews/paper2_stage8_deepening/code/extract_matched_windows.py <source>
uv run --offline reviews/paper2_stage8_deepening/code/sibc_supplement.py <source> risk
uv run --offline reviews/paper2_stage8_deepening/code/sibc_supplement.py <source> period
uv run --offline reviews/paper2_stage8_deepening/code/build_submission_final.py
```

[启用后同窗口均值](data/matched_windows.csv)取自归档曲线及已有回放。图 4 使用已归档的逐次条件风险峰值和更新周期配对数据生成。
