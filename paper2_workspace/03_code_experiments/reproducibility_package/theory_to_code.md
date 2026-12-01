# 理论、算法与源码对照

| 稿件位置 | 数学对象或结论 | 主要源码与记录 |
|---|---|---|
| 第 1 节 | 单节点随机事件触发模型、已知输入、触发后连续载荷恒定偏置、输出端非侵入校正 | `reviews/paper2_stage8_deepening/config/plants.json`、`code/experiment.py`、`design.md` |
| 第 2.1 节 | 发送/静默条件核、条件均值与偏置响应线性递推 | `reviews/paper2_stage8_deepening/code/experiment.py`、`reviews/paper2_stage6_vector_correction_20261122/exact_linear.py`、`vector_record.py` |
| 第 2.2 节 | 起点—幅值候选、预测参考似然比、时间一致相容集合与方向证书 | `reviews/paper2_stage8_deepening/code/signed_certify.py`、`reviews/paper2_stage6_vector_correction_20261122/vector_record.py`、`reviews/paper2_stage4_certified_correction_20261122/certificate.py` |
| 第 3.1 节 | 旧半空间传播与固定幅值区间传播 | `reviews/paper2_stage7_fixed_amplitude_20261122/fixed_amplitude.py`、`reviews/paper2_stage8_deepening/code/propagation.py` |
| 第 3.2 节 | 严格性能分离条件、发送强化和静默衰减 | `reviews/paper2_stage8_deepening/code/propagation.py`、`reviews/paper2_stage8_deepening/code/check_signed.py`、`reviews/paper2_stage8_deepening/results/wp1_checks.json` |
| 第 3.3 节 | 输出动作限幅、单步风险下界与 binary64 发布审计 | `reviews/paper2_stage8_deepening/code/experiment.py`、`code/signed_certify.py`、`code/check.py`、`code/check_signed.py` |

算法归属与稿件记号：稿件中 FI 指 fixed-amplitude interval propagation，对应 Stage 8 的 M3；HS 指 half-space propagation，对应 M2。M0 是 Monitor，M1 是健康开发集门限校准的点补偿。Oracle 只用于离线恢复机会量比较，不是在线算法。

理论原稿和审计材料仍按其研究阶段保存在原目录。本表是导航索引，不把不同阶段的证明草稿合并成一份“新证明”，也不把失配探索结果解释为主定理的扩展。
