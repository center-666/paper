# 代码与实验数据

## 实验入口

| 数据集 | 配置与登记 | 运行或复算入口 | 结果 |
|---|---|---|---|
| 双容主确认 92 条 | [registration.json](../../reviews/paper2_stage8_deepening/registration.json) | [run.py](../../reviews/paper2_stage8_deepening/code/run.py) | [acceptance.md](../../reviews/paper2_stage8_deepening/reports/acceptance.md) |
| 双容过渡补充 24 条、116 条同轨回放 | [registration.json](../../reviews/paper2_stage8_deepening/supplement/registration.json) | [extend.py](../../reviews/paper2_stage8_deepening/supplement/code/extend.py) | [acceptance.md](../../reviews/paper2_stage8_deepening/supplement/reports/acceptance.md) |
| V2 独立确认 130 条 | [registration.json](../../reviews/paper2_stage7_confirmation/registration.json) | [run.py](../../reviews/paper2_stage7_confirmation/code/run.py) | [acceptance.md](../../reviews/paper2_stage7_confirmation/reports/acceptance.md) |
| Stage B 失配与消融 | [README.md](../../reviews/paper2_stage8_deepening/robustness_exploration/README.md) | [reproduce.py](../../reviews/paper2_stage8_deepening/robustness_exploration/reproduce.py) | [robustness_report.md](../../reviews/paper2_stage8_deepening/robustness_exploration/robustness_report.md) |

双容主确认、过渡补充、V2 为各自冻结批次。Stage B 复用了部分冻结种子，配对比较应保持各自工况与分母。全新实验应先登记、再执行，结果目录使用独立版本。

## 核心执行文件

- [双容生成器、在线 Methods.step 和离线评分 evaluate](../../reviews/paper2_stage8_deepening/code/experiment.py)
- [发布动作与 binary64 审计](../../reviews/paper2_stage7_confirmation/code/engine.py)
- [精确矩阵计算](../../reviews/paper2_stage6_vector_correction_20261122/exact_linear.py)
- [区间运算](../../reviews/paper2_stage4_certified_correction_20261122/interval_arithmetic.py)
- [稿件使用的快速实现核查](../../reviews/paper2_stage8_deepening/submission_evidence/fast/README.md)

## 路径维护

执行路径以仓库根目录为基准。各阶段脚本根据 __file__ 定位其他 review 模块，阶段目录名称与相对层级是依赖接口。分类页提供维护视图，原始实验依赖按其已有结构放置。新增实验在新的 review 子目录中登记和输出。

## v12 论文复现包

[复现包说明与命令](reproducibility_package/README.md) 提供按稿件表图反查数据与源码的矩阵、理论—代码对应表、逐文件 SHA-256 清单、临时副本统计重建脚本及可交付 ZIP 包。快速核验不运行新随机实验；`--rebuild` 从冻结轨迹重建表格和报告，并与现有归档结果比较。已完成核验记录见 [verification_report.md](reproducibility_package/verification_report.md)。
