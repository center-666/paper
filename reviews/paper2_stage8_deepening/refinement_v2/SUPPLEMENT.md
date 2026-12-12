# 补充资料：历史比较与数据身份

以下材料来自经 SHA-256 核对的第（5）版及其 stage9 审计。历史样本与本版独立确认集分别报告。

## 归档平均 MSE 曲线（旧批次）

[第（5）版图3矢量图](../submission_evidence/packet_rt0_final/figures/means.pdf)。该图采用旧网格 PC，深线为15步居中滑动均值。正、负大偏置各500次的源数据分别见 [正偏置](../submission_evidence/packet_rt0_final/large_positive.csv) 和 [负偏置](../submission_evidence/packet_rt0_final/large_negative.csv)。

## 历史点补偿实现与门限比较

**表 S1　中等偏置情形下点补偿不同实现方式对比**
**Table S1　Point-compensation implementations under moderate biases**

| 点补偿实现 | 标定门限 | 无攻击误补偿 | +$0.25$ cm<br>MSE（降幅） | +$0.25$ cm<br>单步/累计 | −$0.25$ cm<br>MSE（降幅） | −$0.25$ cm<br>单步/累计 |
| --- | --- | --- | --- | --- | --- | --- |
| 网格 PC（主表） | 0.1% (9.9513) | 0/3000 | 4.02 (13.89%) | 29 / 8 | 4.06 (14.16%) | 32 / 2 |
| 连续 PC | 0.1% (10.0020) | 0/3000 | 4.02 (14.06%) | 33 / 8 | 4.06 (14.33%) | 32 / 3 |
| 网格 PC（1%） | 1.0% (7.1384) | 30/3000 | 3.95 (15.41%) | 58 / 10 | 4.01 (15.36%) | 48 / 5 |
| 连续 PC（1%） | 1.0% (7.1737) | 30/3000 | 3.94 (15.59%) | 62 / 9 | 4.00 (15.51%) | 48 / 7 |

注：MSE 单位为 $10^{-2}\,\mathrm{cm}^2$。“单步/累计增大”分别表示各500次仿真中至少一次单步条件 MSE 增大和统计时段累计条件 MSE 增大的仿真数。连续 PC 的门限由同批独立无攻击仿真重新标定，使经验误报目标与网格 PC 一致。

## 历史宽先验敏感性

历史正向大偏置、SIBC 风险档0.01的500次仿真按编号配对，使用第50–561步窗口。在方向网格和参考幅值相同的条件下，将检验域和初始区间由 ±0.35 cm 放宽至 ±0.50 cm，宽先验减原先验的平均 MSE 差为 +0.0003860 cm²。按每次仿真的差作双侧配对 t 区间，95% 区间为 [0.0002330, 0.0005391] cm²。正差表示宽先验平均误差稍高。此次复核按 group=large_positive、method=wide/S01 从归档逐次结果计算。这一比较无法用正式表1的 SIBC 对 NOM 降幅代替。[历史配对输入](../submission_evidence/stage9_audit/trajectories.csv.gz)

## 正式确认集依据

正式比较使用连续 PC-MC、AF-original、SIBC 两个风险档以及 NOM。完整统计、配对差区间、标定规模和通信敏感性分别见 [正式报告](../../../experiments/p2_final_baselines_20261212/REPORT.md)、[精度与条件风险](../../../experiments/p2_final_baselines_20261212/MAIN_PRECISION_RISK.csv)、[配对差](../../../experiments/p2_final_baselines_20261212/MAIN_PAIRED.csv)、[子集标定](../../../experiments/p2_final_baselines_20261212/CALIBRATION_SIZE_SUMMARY.csv) 和 [触发权重敏感性](../../../experiments/p2_final_baselines_20261212/SENSITIVITY_SUMMARY.csv)。

## 第二版复算

[实际窗口 MSE 增大的逐方法统计](WINDOW_RISK.csv) 对每次仿真计算窗口 MSE 减去同一编号的 NOM 值。严格大于零和大于 $10^{-10}$ cm² 的计数在本批一致。[已启用子集](ACTIVE_SUBSET.csv) 给出每种方法自己的窗口内启用数与其中的误差增大比例。方法影响启用时机和进入子集的样本，因此这些比例仅作描述。

[等待与攻击前调整](WAITING.csv) 的总体中位数为全部500次仿真的经验累计启用比例在窗口内首次达到50%的等待步数。条件中位数仅用窗口内已启用者，攻击前调整另按全程首次调整时刻小于50计数。正式图3的[逐时刻均值](FIG3_MSE.csv)来自原确认种子与编号的配对回放，覆盖正、负大偏置各500次。生成时逐条核对物理记录哈希和四种输出在两个时间窗的平均 MSE。
