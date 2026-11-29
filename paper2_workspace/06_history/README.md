# 历史方向与用户要求

## 历史工作树差异

已扫描第二篇论文相关的工作树，保存 278 份与当前主工作树不同且内容唯一的文件，并登记 3221 条来源映射。相同文件按 SHA-256 对应到当前工作树或已归档内容。

- [工作树、分支、提交及文件来源表](../../paper2_workspace/local_only/historical_worktree_index.json)
- [历史差异文件](../../paper2_workspace/local_only/historical_worktrees)
- [42 份用户需求及审阅附件索引](../../paper2_workspace/local_only/attachment_index.json)
- [原始附件目录](../../paper2_workspace/local_only/user_requests)
- [顶层排版检查材料](../../paper2_workspace/local_only/render_cache)

历史差异目录是文件级归档，运行某一历史版本时优先在 Git 中按对应分支或提交创建独立工作树。实验存在跨阶段依赖，应使用当时完整版本。目录中的差异文件可用于核对本地未提交内容。

## 全部第二篇 review 目录

- [paper2_consolidated_technical_note_20261123](../../reviews/paper2_consolidated_technical_note_20261123)
- [paper2_ercr_final_20261124](../../reviews/paper2_ercr_final_20261124)
- [paper2_stage10_acceptance_20261123](../../reviews/paper2_stage10_acceptance_20261123)
- [paper2_stage10_channel_ratio_20261123](../../reviews/paper2_stage10_channel_ratio_20261123)
- [paper2_stage10_n03r_20261123](../../reviews/paper2_stage10_n03r_20261123)
- [paper2_stage10_numerical_contract_20261123](../../reviews/paper2_stage10_numerical_contract_20261123)
- [paper2_stage10_r4a_20261124](../../reviews/paper2_stage10_r4a_20261124)
- [paper2_stage10_r4a_final_20261124](../../reviews/paper2_stage10_r4a_final_20261124)
- [paper2_stage11_fusion_feasibility_20261124](../../reviews/paper2_stage11_fusion_feasibility_20261124)
- [paper2_stage11_post_attack_recovery_20261124](../../reviews/paper2_stage11_post_attack_recovery_20261124)
- [paper2_stage11_variable_history_feasibility_20261124](../../reviews/paper2_stage11_variable_history_feasibility_20261124)
- [paper2_stage12_trsr_oracle_20261124](../../reviews/paper2_stage12_trsr_oracle_20261124)
- [paper2_stage2_detection_20261121](../../reviews/paper2_stage2_detection_20261121)
- [paper2_stage3_joint_detection_20261121](../../reviews/paper2_stage3_joint_detection_20261121)
- [paper2_stage4_certified_correction_20261122](../../reviews/paper2_stage4_certified_correction_20261122)
- [paper2_stage5_certification_acceleration_20261122](../../reviews/paper2_stage5_certification_acceleration_20261122)
- [paper2_stage6_vector_correction_20261122](../../reviews/paper2_stage6_vector_correction_20261122)
- [paper2_stage7_confirmation](../../reviews/paper2_stage7_confirmation)
- [paper2_stage7_fixed_amplitude_20261122](../../reviews/paper2_stage7_fixed_amplitude_20261122)
- [paper2_stage7_output_audit_20261123](../../reviews/paper2_stage7_output_audit_20261123)
- [paper2_stage8_deepening](../../reviews/paper2_stage8_deepening)
- [paper2_stage8_restricted_certification_20261123](../../reviews/paper2_stage8_restricted_certification_20261123)
- [paper2_stage9_cumulative_evidence_20261123](../../reviews/paper2_stage9_cumulative_evidence_20261123)
- [paper2_trsr_design_20261124](../../reviews/paper2_trsr_design_20261124)

TRSR、Oracle、ERCR、有限精度观测和变幅可行性等历史方向按照原始命名和阶段状态归档。paper2_ack_budget_deadline 属于较早选题分支，也可通过 papers 中的同名目录追溯。

## C 盘来源的退役归档

完整旧工作树、临时构建和占用文档恢复副本在 [c_cleanup](../local_only/c_cleanup)。执行与验证见 [开发记录](../development_log.md)。共享资料的 C 路径通过链接读取 D 盘数据。
