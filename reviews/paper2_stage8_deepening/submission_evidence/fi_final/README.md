# FI 投稿稿的数据与复建

正文底稿为 2679bc26，冻结双容液位实验登记于 81c98e6b。在仓库根目录运行以下命令，即可从本目录的 FI 结果和相邻归档的基线结果重建三幅矢量 PDF/SVG、600 dpi PNG、两张数据表、可编辑公式的 Word、PDF 及一页核验记录。排版环境使用项目锁定的 Python 依赖、Windows 字体、XeLaTeX 和 Poppler。

```powershell
uv run --offline reviews/paper2_stage8_deepening/code/build_submission_final.py
```

## 接收端回放

在带完整冻结记录的工作区，可独立复算 FI。将下例的目录指向已有的 concise_revision。数据依赖为该目录的 replays、上一级的 results/main 和原工程的 config、submission_evidence/fast。每个分块的来源哈希、所有触发指示、标称误差和周期更新接受的约束均在回放时核对。归档保存的是已实现的误差、触发指示和生成序列标识；接收端据此恢复上传观测和偏移量。没有再次积分物理系统，也没有重算独立的 NOM、PC 或 AF 实验。

```powershell
$stage = 'reviews/paper2_stage8_deepening'
$records = "D:/wenxian/paper2/$stage/sibc_frozen_formal_20261210/concise_revision"
uv run --offline "$stage/code/fi_replay.py" $records
uv run --offline "$stage/code/fi_replay.py" $records --timing
uv run --offline "$stage/code/build_submission_final.py"
```

- [5000 次窗口结果](runs.csv)包含每次 FI 的窗口 MSE、输出修正步数、首次补偿等待时间和条件风险计数。评价窗口为两端均含的 50–561。full 标记完整 608 步内是否改变输出。
- [图 2 数据](first.csv)含两维有符号误差、实际修正分量、离线条件风险改善与在线保证下界。[正大偏置](large_positive.csv)和[负大偏置](large_negative.csv)为各 500 次 FI 的逐时刻均值。
- [冻结逐次结果](../sibc_review/data/trajectory_results.csv)提供 NOM、PC、AF 及原固定方向对照。时间均值先在每次仿真内计算，再按样本等权平均。两种方法的非零修正步数均以组内全部仿真作分母。
- [FI 单线程计时](timing.csv)记录正、负大偏置各十次完整接收端回放的耗时（ns）。每组另取一条记录预热；不含从归档恢复输入、绘图及离线风险评价的时间。
- [一页核验记录](verification.pdf)说明复算与转录的边界。固定方向对照采用原稿的高档失败回退规则，FI 在同一步采用已通过的最高档。
