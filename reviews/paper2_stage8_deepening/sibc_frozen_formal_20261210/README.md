# 固定方向 SIBC 正式试验与稿件

当前任务从 `16240c66` 独立冻结。主算法、模型和标定登记于 `2c9079e7`，证明及 Friedland 原文核查见 `1236c09c`，辅助试验登记于 `cc4520c3`。历史投稿文件另行保存。本目录中的单次确认按预先登记的种子和轨迹编号续跑。

| 事项 | 可复核入口 |
|---|---|
| 默认算法和实验口径 | [正式协议](FORMAL_EXPERIMENT_PROTOCOL.md)、[源文件哈希](registration.json)、[在线入口](formal_method.py) |
| 理论及可信事件消融 | [证明核查](FORMAL_PROOF_AUDIT.md)、[消融设计](EVENT_ABLATION.md)、[数值夹具](conditional_checks.json) |
| 竞争论文与版式 | [Friedland、JFI、TASE对照](LITERATURE_AUDIT.md)、[期刊官网下载件核对](JOURNAL_FORMAT.md) |
| 二分开发比较 | [逐轨数据](results/development_bisection/paired_trials.csv)、[配对摘要](results/development_bisection/summary.json)、[以NOM作分母的复核](results/development_bisection/score_and_denominator_audit.json) |
| 正式统计与独立复核 | [主表构建](summarize_formal.py)、[逐拍诊断](audit_actions.py)、[辅助汇总](summarize_supplement.py) |
| 计时与工作集 | [完整在线入口计时](online_timing.py)、[独立进程内存测量](memory_profile.py) |
| 稿件 | [理论源文](manuscript_theory.md)、[正式结果装配](assemble_manuscript.py)、[绘图](make_figures.py)、[DOCX与PDF构建](render_manuscript.py) |

## 复算入口

在本目录下执行。完整试验依次校验冻结源文件、按唯一轨迹号恢复、逐拍离线复核、完成独立计时及辅助试验，最后用正式表格生成稿件。首次使用新环境时应先安装协议指定的依赖，使离线运行入口能够解析固定版本。

```powershell
.\run_registered_stages.ps1 -Workers 14
```

单独查看块数，无需重新启动试验。正式主要结果表在七个组全部齐备后才生成。

取得全部数据分卷后可运行 `python restore_data.py` 校验成员指纹并恢复缺失文件。已有同名文件内容不同时，恢复程序会保留原文件并报告冲突。在仅复核归档数据的机器上，可直接运行主统计与辅助统计脚本。辅助原始试验登记的是文件字节哈希，辅助统计脚本分别检查相同文本在 LF 和 CRLF 下的合法指纹。

```powershell
uv run --offline --python 3.15 --with numpy==2.5.5 --with scipy==1.18.1 --with python-flint==0.9.0 python -B summarize_formal.py --inventory
```

## 统计和维护说明

- `results/main` 每块20条。NPZ 的 `records` 保存逐轨标识、全部方法窗口指标、查询日志和执行原因，`curves` 保存608拍各方法平方误差。曲线采用binary32归档，统计主值使用评分器生成的binary64窗口结果。
- `results/action_audit` 在同种子上独立重算普通对照。对曾有通过证书的轨迹，按冻结完整在线入口重放SIBC并比对查询日志、发布动作产生的风险和窗口MSE。无证书的轨迹由固定入口的零动作分支判定。整轨健康误动分母为608拍，逐拍条件退化分母为512拍。
- `results/sensitivity_development` 和 `results/sensitivity_confirmation` 分开保存。消融与后者基准工况按种子、组和轨迹号配对。辅助扫描不进入主确认样本的5400条计数。
- `results/timing_main` 与 `results/timing_bisection` 的计时来自完整外层单步调用。并行仿真中记录的诊断时间不能用于论证实时性。绑核和单线程限制能控制本程序的执行位置，操作系统仍可能在该处理器上调度其他任务。
- `results/typesetting_check` 是独立理论排样校样。最终投稿源稿及其图表、DOCX、PDF、逐页渲染在 `manuscript` 中生成。正式摘要依赖完整主试验、辅助试验、动作审计和计时结果。
- Zotero及出版社许可全文仅归档于本机。公开分支提供DOI、文件指纹、原文页码和公式级核查记录。

## 双栏审读稿

[PDF](manuscript_review/revision.pdf) 和 [可编辑 Word](manuscript_review/revision.docx) 汇入正常与正负大偏置三个已复核工况。正文及证明使用欧氏平方误差。稿件采用上一版双栏布局，三幅图通栏。[尺寸与核查记录](REVISION_LAYOUT_AUDIT.md)

```powershell
uv run --offline --python 3.15 --with pypandoc-binary==1.17 --with python-docx==1.2.0 python -B build_review_copy.py
uv run --offline --python 3.15 --with pymupdf==1.28.2 python -B audit_figure_bounds.py manuscript_review revision
```
