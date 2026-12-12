# 本轮主张与证据对应

| 主张 | 证据 | 可用范围 |
|---|---|---|
| 固定起点与幅值的完整路径混合可以在完整发送/静默核下保持条件归一化和精确算术覆盖推导 | `THEORY_REVIEW.md`、`REFERENCE_VERIFICATION.json` | 数学模型和有限数值核查；冻结 binary64 连续检验没有有向舍入证明 |
| R1 在本配置下改善了参考证据积累效率 | `REFERENCE_COMPARISON.csv`、`REFERENCE_MODEL_REVIEW.md` | 未得到支持。R1 平均越界更晚，不能写成效率提升 |
| R2 的因果历史预测可降低等待 | `REFERENCE_COMPARISON.csv` | 未得到稳定支持。少数配对轨迹提前，但首证和首动没有提前 |
| 当前固定方向 SIBC 的主要等待来自正投影证书和区间外包 | `BOTTLENECK_REPORT.md`、`REFERENCE_MODEL_REVIEW.md` | 当前双容配置的开发证据，不推广到所有系统 |
| 完整历史似然交集可以安全替换当前区间递推 | `HISTORY_CONSTRAINT_REVIEW.md`、`HISTORY_INTERVAL_DIAGNOSTIC.csv` | 未得到支持。现有扫描是未决的 binary64 外包诊断，未接入在线动作 |
| ρ<1 可提高攻击期平均 MSE | `STEP_TRADEOFF_REVIEW.md`、`STEP_TRADEOFF_INDEPENDENT.csv` | 两个开发样本均显示收益，但不是安全风险或无条件 MSE 的普遍保证 |
| ρ<1 应进入最终主算法 | `RHO_SELECTION.json`、`INDEPENDENT_CONFIRMATION.csv` | 不支持。旧预登记最大正常损失门槛拒绝，且没有独立确认 |
| 原 ρ=1 固定方向 SIBC 保持为最终候选 | `FINAL_METHOD_DECISION.md`、已有正式实验记录 | 仅说明本轮未找到足够证据支持替换，不等同于全局最优 |

不要把有限样本中没有退化写成绝对安全。不要把参考过程比较写成对所有似然检验器的结论。不要删除或覆盖正式 PC、AF、SIBC 结果。
