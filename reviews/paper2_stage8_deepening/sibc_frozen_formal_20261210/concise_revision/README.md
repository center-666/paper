# 第二篇论文双栏精简稿

[六页 PDF](revision.pdf) · [可编辑 Word](revision.docx) · [统一稿源](revision.md) · [逐轨迹指标](trajectory_results.csv) · [六方法统计](summary.csv)

## 修改记录

以相邻目录的十页审读稿为底稿。按最后一份减法意见，将正文收束为两个引理、一个主定理、一个短附录、三图两表。删去旧补偿分支、加权推广、机器级认证和项目验收措辞。物理背景按设定参数的二维耦合液位数值例表述。文献缩为七篇直接用于正文论述的来源。图2绘制预先选定的正强偏置第0号轨迹，首次实际补偿发生于第256时刻。

新版 SIBC 由 `double_sibc.py` 从原始帧独立递推。继承双侧网格、参考预测、三个固定下限、区间交集及径向限幅；复用既有双精度似然分段上界与网格方向提议。方向在成功检验之间固定。求根容差与对数阈值余量分别为 1e-14 cm、1e-9。在零响应类仍相容时保留旧约束；未能排除低投影候选时当前时刻输出零，下一时刻仍使用已经接受的约束。理论结论针对正确执行连续检验时的数学模型。

## 样本与统计

使用上轮相同的种子、轨迹编号、物理模型、已知泵输入和观测历史，逐条从初始时刻回放。正常3000条，正负强偏置及正负中偏置各500条，共5000条；其中4000条对应十页稿。每条核验冻结记录中的发送数、标称窗口MSE和逐时标称平方误差。六种方法均保存；PC指窗口校准版本。各方法窗口分母均包含未补偿轨迹。基线取原冻结组且未使用旧 SIBC 区间作输入。中正档高精度参照曾有一条轨迹出现原始相容集遗漏，表2单步或累计退化均按实际位移与真参数后验单独统计。原始实现的动作哈希与新实现实际位移的字节哈希有1191条不同；该统计含浮点舍入与表示差，不能解读为1191条实质性补偿决策改变。文稿所有 SIBC 统计均重算。

`inputs/` 保存五组原始结果及动作核对记录、预定代表轨迹的压缩分卷和 SHA-256。原始完整归档中有旧高精度实现的查询记录，双精度接收器的输入只有当拍时间、发送位、中心和载荷。`replays/` 由代码重建，每块包含两分量估计误差、实际补偿量、逐拍条件改善、发送标志、查询方向和区间更新。`curves.csv` 保存全样本逐时曲线。`timing_steps.csv` 与 `timing.json` 为独立单进程、单计算线程的全入口回放；系统调度和设备硬实时上界未验证。

## 复现

在本目录执行；依赖 Python 3.15、NumPy 2.5.5、SciPy 1.18.1、Matplotlib 3.11.2。构建沿用仓库双栏模板、Windows 中文字体、XeLaTeX 与 Poppler。初次下载依赖需要联网。

```powershell
uv run --python 3.15 python -B inputs.py
uv run --python 3.15 --with numpy==2.5.5 --with scipy==1.18.1 python -B replay.py --workers 12
uv run --python 3.15 --with numpy==2.5.5 --with scipy==1.18.1 python -B summarize.py
uv run --python 3.15 --with numpy==2.5.5 --with scipy==1.18.1 python -B timing.py
uv run --python 3.15 --with numpy==2.5.5 --with matplotlib==3.11.2 python -B figures.py
uv run --python 3.15 --with python-docx==1.2.0 --with pypandoc-binary==1.17 --with pymupdf==1.28.2 python -B build.py
```

PDF 六页已渲染并目检，两张表均无跨页，三幅图及图注在版心内。[边界记录](figure_bounds.json) · [渲染记录](render_checks.json) · [逐页拼图](layout.png)。Word 通过分节、可编辑公式和图对象尺寸检查。
