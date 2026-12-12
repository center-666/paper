"""Replace duplicate, corrupted SIBC log entries with verified UTF-8 records."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "paper2_workspace/development_log.md"
MARKER = "### 2026-12-12?SIBC"

REPLACEMENT = """### 2026-12-12　固定方向 SIBC 性能瓶颈核查

- 基于正式轨迹重放，检查 5000 条物理记录、两个风险档下的参考证据越界、正投影证书、实际首动、MSE 和条件风险。证据越界先于正投影证书；首动中位数为 0.001 档大偏置 285/281 步、中偏置 352/331.5 步，0.01 档分别为 246/247 和 307.5/291 步。
- 在 900 条开发轨迹上比较原步长及 rho=0.5、0.25。两候选均提高攻击期平均 MSE 降幅，但在 0.01 风险档，最大正常单步条件损失由 5.258e-5 cm² 增至 1.056e-4 和 1.437e-4 cm²。沿用预登记门槛，保留 rho=1。
- MLE 方向与固定方向的 MSE 差异很小且配对区间跨零；有限历史似然扫描有大量未决区间，只作诊断。[瓶颈报告](../experiments/p2_sibc_bottleneck_20261212/BOTTLENECK_REPORT.md)

### 2026-12-12　参考证据、历史约束与步长联合比较

- 在独立种子 202612126301 上比较 R0、固定起点全路径混合 R1、因果预测核 R2。420 条物理轨迹分别在两个 epsilon 档运行，共保留 2520 条逐方法记录。R1/R2 未稳定缩短参考越界或首动，R0 保持为主算法。
- 使用种子 202612126302 对 rho=1、0.5、0.25 进行独立配对取舍比较。候选攻击 MSE 降幅增加 2.12–2.90 个百分点，独立正常组为 0/100 次非零修正。没有可信工程损失容限，也没有把该样本用作候选正式确认，因此继续保留 rho=1。
- 全历史外包诊断在每档 40 条攻击轨迹中仅比当前集合提前排除原点 2 条和 1 条，历史集合没有接入在线决策。新增报告、复现脚本、逐轨结果和数据清单见[实验目录](../experiments/p2_reference_history_step_20261212/README.md)。未改投稿稿件或冻结算法。
"""


def main():
    text = LOG.read_text(encoding="utf-8")
    count = text.count(MARKER)
    if count == 0 and "参考证据、历史约束与步长联合比较" in text:
        print(f"already repaired {LOG}")
        return
    if count != 2:
        raise RuntimeError(f"expected two duplicate corrupted entries, found {count}")
    prefix = text[:text.index(MARKER)].rstrip()
    LOG.write_text(prefix + "\n\n" + REPLACEMENT, encoding="utf-8", newline="\n")
    repaired = LOG.read_text(encoding="utf-8")
    if MARKER in repaired or "???" in repaired[-4000:]:
        raise RuntimeError("development log still contains the corrupted SIBC entry")
    print(f"repaired {LOG}")


if __name__ == "__main__":
    main()
