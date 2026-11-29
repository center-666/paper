# 理论与模型协议

论文主线围绕可信事件历史、参数外包、向量污染集合和条件风险校正展开。模型合同为单节点、标量量测、干净触发后的连续载荷恒定偏置。稿件当前版本和冻结原型的表述核对应参照各自开发记录。

| 内容 | 原始入口 |
|---|---|
| 统一理论假设及污染递推 | [p1_theory_unification.md](../../reviews/paper2_ercr_final_20261124/p1_theory_unification.md) |
| 逐项证明审计 | [p1_proof_audit.json](../../reviews/paper2_ercr_final_20261124/p1_proof_audit.json) |
| 连续模型与候选响应 | [vector_record.py](../../reviews/paper2_stage6_vector_correction_20261122/vector_record.py) |
| Stage 6 原模型 | [model.json](../../reviews/paper2_stage6_vector_correction_20261122/model.json) |
| 固定幅值传播 | [fixed_amplitude.py](../../reviews/paper2_stage7_fixed_amplitude_20261122/fixed_amplitude.py) |
| 累计证据参考核 | [cumulative_envelope.py](../../reviews/paper2_stage9_cumulative_evidence_20261123/cumulative_envelope.py) |
| 双容对象配置 | [plants.json](../../reviews/paper2_stage8_deepening/config/plants.json) |
| 双侧传播原型 | [propagation.py](../../reviews/paper2_stage8_deepening/code/propagation.py) |
| 双侧方向认证器 | [signed_certify.py](../../reviews/paper2_stage8_deepening/code/signed_certify.py) |

## 阅读顺序

先读统一理论及证明审计，再结合 Stage 6 污染响应与 Stage 7 固定幅值实现，最后核对 Stage 8 双侧对象与稿件版本。有限码字观测、变幅攻击及停止攻击的历史研究分别保存在 Stage 10–12，使用时核实其适用合同和验收状态。
