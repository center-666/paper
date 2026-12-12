# 逐包 SIBC 最终实验包

实验结论、量化依据及可写入论文的范围见 [最终报告](FINAL_REPORT.md) 与 [主张和证据](CLAIMS_EVIDENCE.md)。运行的模型参数、种子、输入身份与编译环境见 [运行身份](RUN_IDENTITY.json)。

## 复算

以下命令从仓库根目录执行。完整重算会重建派生输出和计时，建议在单独的 Git 工作树复算。复算所需的本机历史正式源已随包保存，运行时从固定提交读取其余文件并编译原生库。Windows 需要 Visual Studio C++ 工具链，Linux 使用 C++17 编译器。交付在 Windows 11、Python 3.15.2、NumPy 2.5.5、SciPy 1.18.1 上验证。

```powershell
$p2ClosureDir = 'experiments/p2_final_closure_v2_20261212'
$p2ClosureUv = @('run', '--offline', '--python', '3.15', '--with', 'numpy==2.5.5', '--with', 'scipy==1.18.1')
uv @p2ClosureUv python -B "$p2ClosureDir/closure_runtime.py"
uv @p2ClosureUv python -B "$p2ClosureDir/replay_closure.py"
uv @p2ClosureUv python -B "$p2ClosureDir/e0_stats.py"
uv @p2ClosureUv python -B "$p2ClosureDir/e0_history_replay.py"
uv @p2ClosureUv --with mpmath==1.4.1 python -B "$p2ClosureDir/numeric_audit.py"
uv @p2ClosureUv python -B "$p2ClosureDir/verify_boundaries.py"
uv @p2ClosureUv python -B "$p2ClosureDir/reference_aligned.py"
uv @p2ClosureUv python -B "$p2ClosureDir/reference_aligned.py" --timing
uv @p2ClosureUv python -B "$p2ClosureDir/run_e5.py" both --out "$p2ClosureDir/cache/e5_reproduction"
uv @p2ClosureUv python -B "$p2ClosureDir/summarize_e5.py"
uv @p2ClosureUv python -B "$p2ClosureDir/run_event_information.py"
uv @p2ClosureUv --with matplotlib==3.11.2 python -B "$p2ClosureDir/summarize_closure.py"
```

E5 复算目录保存两份新生成的逐轨 CSV，可与交付逐字节对比。E5 汇总脚本读取交付目录内的逐轨表。计时及图文件元信息随环境变化。对原交付执行下列命令将核对统计和 [SHA-256 清单](DELIVERY_SHA256.json)。

```powershell
uv @p2ClosureUv python -B "$p2ClosureDir/verify_closure.py"
```

## 文件入口

- E0 正式调用链、数值与实际 MSE 退化。[证据审计](EVIDENCE_AUDIT.md)
- E1 同条件步长消融及风险精度图。[步长消融](STEP_ABLATION.md)
- E2 真参数参照及五级差距。[性能边界](PERFORMANCE_LIMIT_REPORT.md)
- E3 正式逐包参考对照。[参考模型](REFERENCE_ALIGNED_REVIEW.md)
- E4 原算法冻结及复验决策。[冻结决策](FINAL_METHOD_DECISION.md) [确认状态](CONFIRMATION_STATUS.md)
- E5 随机攻击起点及同记录宽先验。[适用范围](E5_REVIEW.md)
- E6 直接事件边缘概率贡献。[事件信息](EVENT_INFORMATION_REVIEW.md)
