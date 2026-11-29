# 研究与稿件演进记录

以下由仓库现有提交和文件入口整理。日期取 Git 提交元数据。当前文件链接打开的是当前分支版本；若要核对某个历史结论，用 git show 提交:路径读取当时内容。

| 提交日期 | 提交 | 阶段或主题 | 当前材料入口 |
|---|---|---|---|
| 2026-11-24 | f0b23fd9 | 理论统一与 ERCR 基线 | [README.md](../reviews/paper2_ercr_final_20261124/README.md) |
| 2026-11-25 | 52cc2fdd | V2 独立确认与同轨配对 | [acceptance.md](../reviews/paper2_stage7_confirmation/reports/acceptance.md) |
| 2026-11-25 | 240cb7ec | 双容液位主确认批次 | [acceptance.md](../reviews/paper2_stage8_deepening/reports/acceptance.md) |
| 2026-11-25 | 3ff76568 | 实验收口及初稿 | [manuscript_draft.md](../reviews/paper2_stage8_deepening/manuscript_draft.md) |
| 2026-11-26 | d1044136 | 阶段 A 只读快照 | [audit_snapshot.md](../reviews/paper2_stage8_deepening/audit_a/audit_snapshot.md) |
| 2026-11-27 | 8e443762 | 阶段 B 稳定失配、消融与增量核验 | [robustness_report.md](../reviews/paper2_stage8_deepening/robustness_exploration/robustness_report.md) |
| 2026-11-26 | 42643c13 | 区间端点与标量步长方案 | [submission_evidence](../reviews/paper2_stage8_deepening/submission_evidence) |
| 2026-11-26 | 5086a0aa | 覆盖证明与浮点区间重放 | [README.md](../reviews/paper2_stage8_deepening/submission_evidence/fast/README.md) |
| 2026-11-26 | 60e96ac2 | 中文学报稿与配对分离证据 | [submission_evidence](../reviews/paper2_stage8_deepening/submission_evidence) |
| 2026-11-29 | 4ad2667c | v9 排版与图表整理 | [manuscript_submission_v9.pdf](../reviews/paper2_stage8_deepening/manuscript_submission_v9.pdf) |
| 2026-11-29 | 9d58978c | v10 稿件和图形修改 | [manuscript_submission_v10.pdf](../reviews/paper2_stage8_deepening/manuscript_submission_v10.pdf) |
| 2026-11-29 | 80978900 | v11 导师审阅稿 | [manuscript_submission_v11.pdf](../reviews/paper2_stage8_deepening/manuscript_submission_v11.pdf) |

## 当前维护主线

当前阅读稿是 v11。理论、算法和证据分散在统一理论、Stage 6 污染响应、Stage 7 固定幅值及独立确认、Stage 8 双侧双容液位、失配探索、稿件数据重放等目录。正式改稿前先检查目标结论使用的模型合同、证据批次及实现版本。

文献可访问性和创新差异的结论应采用有页码、公式和定理位置的全文审查。迁移时 TASE 2025 已在 Zotero 本机全文库中出现。旧登记表的“未取得全文”对应其当时状态，后续核读应追加新的记录。

## 追加研究开发条目

在 development_log.md 追加日期、研究问题、基线、输入、方法改变、实际运行命令、结果及局限。将新稿版本和产生它的构建脚本、图表、证据报告一并登记。汇总变化时保留同轨配对、全部轨迹分母、失败记录和不同模型间的区别。
