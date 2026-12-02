# 第二篇论文复现包

此目录是当前最终稿及其先前 v12 证据的统一复现入口。源码、注册配置和冻结轨迹仍以仓库中各 Stage 目录为准，本目录用清单把它们按用途归类，并提供完整性检查与隔离式统计重建。清单同时收录 6,000 条扩展仿真数据。另有预注册的固定样本 FI 在线计时扩展，计时代码与设计一并收录。计时结果尚未完成时，最终稿件不应引用这项计时扩展。

`paper2_final_reproducibility_bundle_20261202.zip` 是便于归档或转交的实体包，按原仓库相对路径收录清单中的稿件、理论与算法源码、注册配置、冻结轨迹、报告和图件。解压到空目录后，仓库根目录结构仍可供脚本使用。ZIP 条目均通过 CRC 检查，独立 SHA-256 记录在 `bundle_sha256.txt`。重新生成 ZIP 可运行 `build_bundle.py`。原 v12 包和 2026-12-01 本地快照继续保留，便于版本回溯。

## 快速开始

在仓库根目录执行只读文件和稿件链接检查：

```powershell
uv run --python 3.14.9 python -B paper2_workspace/03_code_experiments/reproducibility_package/verify_and_rebuild.py
```

默认执行只读完整性检查，包括稿件引用、图件、注册数据和逐轨迹文件哈希。它不会改写原实验目录。

从冻结轨迹重建各实验统计表、验收报告和汇总 CSV：

```powershell
$taskVenv = Join-Path $env:TEMP ("paper2-v12-repro-" + [guid]::NewGuid().ToString('N'))
conda run -n base python -m venv $taskVenv
& (Join-Path $taskVenv 'Scripts\python.exe') -m pip install -r paper2_workspace/03_code_experiments/reproducibility_package/requirements-reproduce.txt
& (Join-Path $taskVenv 'Scripts\python.exe') -B paper2_workspace/03_code_experiments/reproducibility_package/verify_and_rebuild.py --rebuild
```

完整复算要求使用登记中的 Anaconda Python 3.14.9 构建。普通 `uv` CPython 即使版本号相同，`sys.version` 仍不同，V2 运行器会拒绝该运行时。锁定依赖见 `requirements-reproduce.txt`。

重建在临时副本中进行，并与仓库现存汇总结果逐文件比较。图件的 PNG 按字节核对，矢量 PDF 在副本中重新生成并检查 PDF 文件头。PDF 元数据会随绘图环境变化，因此不以 PDF 字节哈希作为相同图形内容的判据。临时副本在结束后删除。该流程不重新生成随机轨迹。

## 按注册种子重新运行

重新生成全部仿真属于计算任务，与从已归档轨迹重建统计不同。先阅读对应注册表和任务 README，再执行：

```powershell
uv run --python 3.14.9 --with numpy==2.5.4 --with scipy==1.18.1 --with matplotlib==3.11.2 python -B reviews/paper2_stage8_deepening/code/run.py confirmation
uv run --python 3.14.9 --with numpy==2.5.4 --with scipy==1.18.1 --with matplotlib==3.11.2 python -B reviews/paper2_stage8_deepening/supplement/code/extend.py confirmation
uv run --python 3.14.9 --with numpy==2.5.4 --with scipy==1.18.1 --with matplotlib==3.11.2 python -B reviews/paper2_stage7_confirmation/code/run.py confirmation
uv run --python 3.14.9 --with numpy==2.5.5 --with scipy==1.18.1 --with matplotlib==3.11.2 --with gmpy2==2.3.2 python -B reviews/paper2_stage8_deepening/robustness_exploration/reproduce.py --from-seeds --workers 4
```

这些命令会向对应实验结果目录写入轨迹或检查点。确认集已有同身份结果时，程序按原注册身份复用记录。稳健性探索依赖 Git 历史恢复已登记的计算器，需在本仓库内运行。运行时间随硬件变化，漂移与模型摄动部分采用原注册中的分批预算。

## 文稿图表构建

文稿中的图 1–4 由下列入口从冻结记录构建，默认写回 Stage 8 的正式图件目录：

```powershell
& (Join-Path $taskVenv 'Scripts\python.exe') -B reviews/paper2_stage8_deepening/code/build_v12_figures.py
```

Markdown、DOCX 和 PDF 排版另由 `reviews/paper2_stage8_deepening/code/build_submission_v12.py` 构建。PDF 构建需要仓库所记录的 Pandoc/LaTeX 环境。正式产物构建会覆盖对应版本文件，先完成快速校验并确认版本输入。

## 目录职责

| 内容 | 权威位置 | 复现或核验入口 |
|---|---|---|
| 当前最终稿及图表 | `reviews/paper2_stage8_deepening/manuscript_submission_final.md`、`submission_evidence/final_figures/` | `code/prepare_submission_final.py`、`code/build_final_figures.py`、`code/build_submission_final.py` |
| 历史 v12 稿件与图表 | `reviews/paper2_stage8_deepening/manuscript_submission_v12.md`、`submission_evidence/v12_figures/` | `code/build_v12_figures.py`、`code/check_submission_v12.py` |
| 双容液位 92 条主确认集 | `reviews/paper2_stage8_deepening/results/confirmation/` | `code/run.py`、`code/rebuild.py` |
| 双容液位 24 条过渡补充集 | `reviews/paper2_stage8_deepening/supplement/results/transition/` | `supplement/code/extend.py`、补充目录 `code/rebuild.py` |
| V2 130 条独立算例 | `reviews/paper2_stage7_confirmation/results/confirmation/` | `code/run.py`、`code/rebuild.py` |
| 量化、漂移与模型摄动 | `reviews/paper2_stage8_deepening/robustness_exploration/` | `reproduce.py`、`rebuild_report_bundle.py` |
| 事件似然和区间传播理论 | `reviews/paper2_ercr_final_20261124/`、`reviews/paper2_stage6_vector_correction_20261122/`、`reviews/paper2_stage7_fixed_amplitude_20261122/` | 见 `theory_to_code.md` |

所有稿件主张与数据、源码、重建入口的对应关系见 `manuscript_experiment_map.csv`。`package_manifest.json` 记录相关输入和冻结数据的相对路径、字节数及 SHA-256。清单只认证文件身份，不代替统计复核。

## 结果解释边界

- Stage 8 和 Stage 7 的注册轨迹是已完成实验数据。统计重建只重算归档记录，不会增加独立样本。
- 偏置漂移下的 `M3-rho` 只放宽下游传播，没有覆盖变幅攻击的完整上游统计证明。
- 模型摄动、量化以及固定发送前缀诊断是失配探索。需按稳健性报告中的样本数、相容条件和失败记录解释，不能并入标称确认集。
- 连续载荷的理论模型与有限位宽通信不是同一观测模型。
- 统计覆盖与逐轨迹条件风险审计的零次失败仅描述当前样本，不能推出极小失效率。

## Current verification boundaries

The archive includes the 6000 evaluation records and the completed FI timing study on 200 two-tank and 100 weakly unstable trajectories. It also contains the binary64 two-tank timing and the script for comparing its outputs with all 3000 archived two-tank evaluations. The registered hash for the original large-sample runner differs from the current file. The verification report records the scope of the archived-data checks and the runner mismatch.
