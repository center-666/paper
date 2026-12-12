# 参考证据、历史约束与步长开发交付

本目录保存固定方向 SIBC 性能瓶颈阶段的独立开发实验、理论核查和算法决策。正式投稿稿件、历史正式实验和主算法源码没有被覆盖。

## 复现命令

在 `D:\wenxian\paper2-tenpage-sibc-review` 执行：

```powershell
uv run --offline --python 3.15 --with numpy --with scipy python experiments/p2_reference_history_step_20261212/verify_reference_models.py
uv run --offline --python 3.15 --with numpy --with scipy python experiments/p2_reference_history_step_20261212/run_reference_comparison.py
uv run --offline --python 3.15 --with numpy --with scipy python experiments/p2_reference_history_step_20261212/run_step_tradeoff_independent.py
uv run --offline --python 3.15 --with numpy --with scipy python experiments/p2_reference_history_step_20261212/finalize_and_verify.py
uv run --offline --python 3.15 python experiments/p2_sibc_bottleneck_20261212/verify_outputs.py
```

`run_reference_comparison.py` 生成 840 个风险档配对运行，每次使用 420 条物理轨迹并分别运行两个风险水平。`run_step_tradeoff_independent.py` 生成独立步长取舍数据。两者均是开发实验，不会覆盖正式数据。

## 交付文件

- `REFERENCE_CONFIG.json`：冻结模型、种子、样本数和候选配置。
- `REFERENCE_MODEL_REVIEW.md`：R0、R1、R2 的理论与数值比较。
- `REFERENCE_COMPARISON.csv`：每轨迹、每风险档、每参考过程的原始汇总。
- `REFERENCE_QUERIES.csv`：四个检验时刻的最大 log-GLR、参考对数 e 值及其逐查询差值。
- `REFERENCE_STEP_HEADROOM.csv`：每个实际非零动作对应的原步长、安全上限及限幅检查。
- `REFERENCE_SUMMARY.csv`、`REFERENCE_PAIRED.csv`、`REFERENCE_ATTACK_PAIRED.csv`：分组和配对统计。
- `REFERENCE_VERIFICATION.json`：未合并路径、条件核归一化和 R0 复现核查。
- `REFERENCE_TIMING.json`、`REFERENCE_RUN_MANIFEST.json`：计时及源码配置身份。
- `HISTORY_CONSTRAINT_REVIEW.md`：历史约束外包的结果和限制。
- `STEP_TRADEOFF_REVIEW.md`：ρ 步长取舍、旧选择结果和独立开发数据。
- `STEP_TRADEOFF_INDEPENDENT.csv`、`STEP_TRADEOFF_INDEPENDENT_MANIFEST.json`：独立步长开发记录。
- `DEVELOPMENT_RESULTS.csv`：本轮摘要表。
- `DATA_MANIFEST.json`：新实验源代码、配置、历史输入和输出的 SHA-256 清单。
- `FINAL_METHOD_DECISION.md`：最终算法建议。
- `INDEPENDENT_CONFIRMATION.csv`：未启动新候选独立确认的明确记录。
- `THEORY_REVIEW.md`、`CLAIMS_EVIDENCE.md`：理论核查和论文主张边界。
- `repair_development_log.py`：清除开发日志中重复乱码的 SIBC 记录并写入本轮准确摘要。

## 主要限制

R1/R2 的当前参考比较不是对正式主算法的替换，也不是正式确认集。R1/R2 采用完整发送/静默核，避免了原探索脚本中的真实值泄漏。连续安全检验仍为 binary64 工程实现，历史外包扫描没有形式化浮点包含证明。扩大步长的攻击期收益不能抵消尚未确定的正常损失容限，因此最终保留 ρ=1。
