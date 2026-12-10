# 第二篇论文开发记录

## 2026-11-29　工作区归拢与维护入口

### 用户目标

将第二篇论文的文档、文献、代码、实验与历史要求归拢到 D:/wenxian/paper2，并以该目录作为后续 GitHub 开发入口。新增清晰的目录结构、开发记录与维护说明。

### 基线

源工作区分支为 paper2-stage8-deepening-20261125，提交为 809789005df4e12fe871fe7c431cfce99a365c8d。该提交的最新稿件为 v11。另扫描 Stage 7、文献封口、TRSR 等相关工作树，登记各自分支和提交。迁移开始前源工作树的未提交文件包括早期稿件、构建脚本、排版检查与恢复材料。

### 迁移和分类

1. 在目标目录创建独立 Git 克隆，复制 Git 对象并将 origin 配置为 center-666/paper。
2. 逐字节复制当前工作树全部 paper2 review、paper2 稿件方向及其本地未提交材料。
3. 将其他工作树的差异文件按 SHA-256 去重保存，逐项保留来源工作树、分支、提交、原路径和新路径映射。
4. 从 Zotero 抽取论文来源注册表涉及的全文附件，同时归拢 D 盘 JFI 2024 PDF。
5. 查找本机任务附件中与第二篇论文相关的要求和审阅内容，按原始字节与附件 ID 归档。
6. 建立稿件、理论、代码实验、文献、审计、历史资料六类导航。
7. 新增维护手册、catalog.json、迁移摘要和只读校验脚本。
8. 通过 AGENTS.md 明确后续第二篇工作区位置和文档维护要求。

### 归拢统计

| 项目 | 数量 |
|---|---:|
| 当前 paper2 文件及顶层检查材料 | 2744 |
| 历史来源映射 | 3221 |
| 历史唯一差异文件 | 278 |
| Zotero 和 D 盘全文 | 7 |
| 用户任务、设计和审阅附件 | 42 |
| 逐文件复制并核验的文件总数 | 3071 |
| 复制文件字节总数 | 151520876 |

不同统计口径有重叠，历史来源映射包含内容相同的多来源记录。全部复制清单见 local_only/migration_inventory.json 和 CSV。

### 版本与文献发现

当前阅读稿按原源分支 HEAD 选择 v11。本机 Zotero 已有 TASE 2025 DOI 10.1109/TASE.2024.3424190 全文附件，归入文献索引。JFI 2024 DOI 10.1016/j.jfranklin.2024.106817 原 D 盘文件也归拢到文献目录。全文可访问状态已更新为本机入库事实；公式审读结果继续以具体审查记录为准。

### 验证要求和记录

- 所有复制文件在写入时执行 SHA-256 字节级核对。
- 独立 Git 仓库的 .git 位于目标目录，origin 指向 GitHub。
- 分类文档链接由 tools/verify_paper2_workspace.py 逐项检查。
- --migration 参数逐文件校验来源快照与归拢副本。
- 迁移后执行双容模型导入与精确控制输入、双侧污染夹具，验证依赖从目标工作区读取。
- 新提交只包含本轮维护入口和工具，实验及原稿的复制内容沿既有仓库身份处理。
- 初始迁移的源位置等本机信息保存在 local_only，供后期追溯。

结果核验的汇总保存于 workspace_validation.json。提交身份可用下列命令定位：

    git log -1 --format="%H %s" -- PAPER2_WORKSPACE.md paper2_workspace tools/verify_paper2_workspace.py

### 后续维护

继续开发时先打开 PAPER2_WORKSPACE.md。新任务把数据、源码和文档的变化登记为独立条目，附对应提交与实际运行命令。完整细则见 maintenance.md。

### 实际执行与核验结果

迁移命令依次为 git clone --no-hardlinks --branch paper2-stage8-deepening-20261125、git remote set-url origin、git fetch origin，以及本地 migration_tools 中保存的两段归拢脚本。克隆以当前本机仓库作为对象来源，随后 origin 指向 GitHub。

工作区校验实际执行：

    uv run --python 3.14 python -B tools/verify_paper2_workspace.py --migration

该命令检查 6 类导航、96 个显式入口、146 个相对链接、3071 份复制文件和 3221 条历史来源映射。复制文件总量为 151520876 字节。Git 连通性检查实际执行 git fsck --connectivity-only --no-dangling，通过。

运行核验通过 importlib 按路径加载 Stage 8 code/check.py，调用 run_trace 对 industrial_two_tank 和 v2_regression 两个对象分别计算 ±1/4 幅值，共四项精确有理数误差均为 0。此前直接 import check 会因旧模块插入 sys.path 而选中 Stage 7 同名文件，已改用显式模块路径核验。原模块和代码文件按迁移清单逐字节核对。

本机 TASE PDF 首页题名匹配、12 页；JFI PDF DOI 及题名匹配、18 页。保留的 225 份原工作区未提交文件可在 local_only/preexisting_untracked_files.json 逐项查找。Explorer 本地快捷入口位于 local_only/Explorer导航，编辑器可打开根目录 paper2.code-workspace。

根目录 README.md 已切换为第二篇导航，原根目录内容完整保存至 06_history/repository_overview_before_organization.md，Git 历史也可追溯原版本。本轮采取复制归拢策略，C 盘源工作区作为迁移来源保留。后续主要编辑与 Git 提交在 D 盘目录执行。

研究和稿件的关键历史提交另见 [research_timeline.md](research_timeline.md)，便于核对 Stage 6–8、独立确认、审计、稿件 v9–v11 的来源。

### Git 身份配置补充

首次从独立克隆创建迁移提交 b364f8d4 时，Git 使用了系统自动生成的作者 unknown。独立克隆复制 Git 历史，但原仓库的本地 config 中 user.name/user.email 需要单独迁移。收尾时已读取并同步原工作区的这两项配置到新仓库，后续提交采用原项目身份 center-666。本次通过后续提交补充记录，已推送的首次迁移提交仍可直接追溯。

新目录提交推送后，git status --short --branch 显示当前分支同步。git ls-remote origin refs/heads/paper2-stage8-deepening-20261125 与本地 HEAD 核对一致。最终再次执行 --migration 校验通过，3071 个归拢副本与 3221 条来源映射均匹配。

## 2026-11-29　验证后清理 C 盘第二篇副本

用户明确要求清理第二篇，迁移工作区统一为 D:/wenxian/paper2。

复查发现三个专用旧工作树的构建缓存、其他文件及 8 项临时输出尚需完整归档。本轮把这些文件、34 个共享工作树的 paper2 子目录、6 个 Zotero 存储目录和 42 个附件目录全部按原始字节存入 local_only/c_cleanup，逐一核对 SHA-256。补充归档共 11662 份文件、1750556044 字节。

执行步骤为 prepare.py 归档、cleanup_verified.ps1 预检，再以 -Execute 清理。专用工作树先核对其 HEAD 在 D 盘 Git 对象中可读取，再用 git worktree remove 注销。共享目录通过 PowerShell Junction 指向 D 盘归档，兼容第一篇引用、Zotero 和附件原路径，C 盘旧目录的数据实体删除。第一篇工作文件及已有修改经清理前后 Git 状态核对保留，C 盘共享 Git 历史仍由第一篇仓库维护。

处理三次恢复问题：Git 删除 Stage 8 时注销成功但留下文件，后续对每个残余文件重新核验后清理；后台自动化 Word 占用 v6.docx，将只读但有内部未保存状态的文档另存至 D 盘 open_document_recovery 后正常关闭该实例；原 Stage 8 路径最终只留下被进程占用的空目录，递归文件数为零。10 条此前 Decimal 溢出的研究失败记录属于原实验归档，随完整副本迁移。

最终核验读取计划中全部 11662 个 D 盘文件，验证 82 个 C 盘目录链接的真实目标在 D 盘，三个专用工作树已不在 C 盘 Git worktree 列表中，8 项临时目标已删除。14 个其他工作树的第一篇相关未提交状态核对一致。C 盘主仓库在路径刷新后将两张 paper2 SVG 显示为修改，但其内容仍匹配删除前的归档哈希；该变化仅记录，没有执行写入或提交。

本地删除逐项记录在 local_only/c_cleanup/deletion_actions.json，源文件级计划在 plan.json，复核结果在 final_validation.json。对外摘要在 c_cleanup_summary.json。原始迁移检查再次通过，3071 份副本和 3221 条历史映射可读取。首次归拢时“保留 C 盘来源”的描述记录了前一阶段状态，现按本条更新。

### 2026-11-29　中文旧资料归档与 D 盘去重

补查发现旧目录“第二篇小论文”及同名 ZIP。已从 C 盘迁入本地归档 `paper2_workspace/local_only/中文旧资料/`，其中 6947 个展开文件及 1 个 ZIP 共 2032579560 字节。ZIP 的 7591 个条目通过 CRC 检查。D 盘迁移暂存目录 retained_originals 中的第二套副本逐项与保留版及清单比较 SHA-256 后删除，删除的文件逻辑大小约 1.89 GiB。保留的清单位于该归档下的“清理前校验.json”。

C 盘另移走 18 个指向旧位置的最近使用快捷方式，并移除 36 个第二篇专用附件链接。共享 Git 工作树、Zotero 和涉及第一篇的附件兼容链接仍从 D 盘取数据。原 Stage 8 路径还留有零文件的空目录层级。第二篇日常工作区为 D:/wenxian/paper2。



## 2026-11-29　v12 稿件精修与留白收口

基于v11（80978900）落实本轮完整修改要求。生成v12的Markdown、DOCX、9页PDF、四幅矢量图和600 DPI PNG，记录于submission_evidence/v12_audit.md。英文摘要后移至参考文献后并采用通栏，正文矩阵向量统一黑斜体，第5节改为两段式结束语。

核对原代码与注册记录后，修正算例2参考偏移为已知微扰而非零；评估窗口随攻击起点平移，微弱偏置为0.10。66次大偏置样本两法累计条件改善均非负。漂移50%时κ_b=1/2920，28/1202的分母为非零补偿下界核验次数，不能称为达到阈值的有效步数。

为消除整图后移造成的大块留白，图2前移至第4.1节引入处，算法允许跨栏连续排布，正文9.5 pt/13.8 pt。参考文献8.5 pt/9.2 pt，英文摘要8.5 pt/9.6 pt。各页大块空白横带合计低于20%，页尾最大14.44%。运行code/check_submission_v12.py通过38项检查，编译无Overfull及缺字。

本轮先在从共享Git恢复的临时工作树C:/Users/zhongxin/shixidoc/mypaper_stage8_v12完成。推送前发现D盘迁移提交已更新远端，已变基保留迁移工作，并将新稿同步到主工作区D:/wenxian/paper2。旧v11三个正式稿哈希均与原提交一致。

D盘同步时发现14个同名v12未跟踪文件，已逐一复制到local_only/v12_pre_sync_20261129_210959并核对SHA-256，保留清单后完成快进。主工作区运行tools/verify_paper2_workspace.py通过6类、96个入口和151个链接检查。

## 2026-12-01　最终稿去除漂移实验并完成理论与题录精修

### 目标与基线

基于分支 `paper2-stage8-deepening-20261125`、提交 `27bac927`，按本轮任务删除偏置衰减实验，重构第2–3节的陈述和证明结构，修订图2、图3，规范题录缩进并重建匿名审读稿。

### 修改内容

1. 删除第4.3节、图4及中英文摘要、结束语中的漂移松弛内容。图件构建链现在生成图1–图3，清除最终图件目录中的衰减图。样本数据目录、116次与130次仿真记录未改动。
2. 将引理1的辅助记号放到陈述前，简化引理1、引理2、性质1、定理1、推论1–2和定理2，并将性质1的凹性推导、定理证明和段后解释分开。式号整理为（1）–（13），第2.1节和第3.1节过渡及幅值区间端点定义已同步。
3. 图2(a)纵轴下限改为0.06 cm，标出511时刻更新；移动子图标签与有效阈值标注。图3图例移至坐标框上方。实验文字说明表1中条件MSE恶化与实际累计误差改善的不同统计量，并注明200次正常工况离线仿真和第二算例的大偏置幅值0.25。
4. 参考文献仍为27条，正文题录内容与冻结v12逐条比对一致。DOCX使用0.75 cm悬挂缩进和制表位，PDF采用左对齐悬挂缩进，DOI按可断行URL排版。英文摘要缩至190词，文末英文题名和作者栏保持在摘要前。

### 构建与核验

依次运行：

```text
uv run --script reviews/paper2_stage8_deepening/code/build_final_figures.py
uv run --python 3.14 python reviews/paper2_stage8_deepening/code/prepare_submission_final.py
uv run --script reviews/paper2_stage8_deepening/code/build_submission_final.py
uv run --python 3.14 python -B tools/verify_paper2_workspace.py
git diff --check
```

重建产物为10页A4 PDF、DOCX、Markdown以及3幅图的矢量PDF和600 DPI PNG。DOCX自动检查包含3幅图和2张表。PDF通过 `pdftotext` 检查无 `??` 占位符，XeLaTeX日志无Overfull或缺字提示。逐页渲染核对了第6–10页的图2、图3、双栏题录与英文摘要。算例1的34.9/28.4、0.380/0.509、29.75 ms及1.08 ms和算例2的97.1/89.2、33/56、0/66均与冻结稿和仓库记录一致。

题录DOI照原文保留，例如DOI `10.1109/TIFS.2024.3427005` 内自然包含字符子串 `4.3`。本轮删除范围按章节标题和图题识别，未改写DOI元数据。

## 2026-12-01　C 盘第二篇资料最终复核

用户再次要求核对并清理 C 盘第二篇。对 2026-11-29 清理计划中的三个专用工作树、旧 v12 工作区、中文历史目录及 ZIP 逐项复查，均不存在或为空。D 盘“中文旧资料”中 6948 项记录（含展开文件和 ZIP）SHA-256 与归档清单一致，ZIP 7591 项通过 CRC 检验。

C 盘当前没有 paper2 专用工作树目录、共享仓库里的 paper2 子目录、第二篇文献 PDF 或任务附件副本。仍存在 6 个 Zotero storage junction 和 6 个 Codex attachment junction，均指向 D 盘归档实体，作为兼容路径保留；实体数据只在 D 盘。C 盘用户目录中没有再发现以旧工作树名、v12 稿名、中文旧稿名匹配的非缓存文件。独立 D 盘工作区的分类链接和迁移哈希检查通过。

Windows 与 Office Recent 中还有指向 D 盘稿件的快捷方式，以及一个历史 JFI 快捷方式指向不存在的 D:/data 路径。尝试移除这些 Recent 快捷方式的命令被工具自动审查拒绝，故未变更。该项仅为系统最近文件记录，不包含源代码、稿件、结果数据或文献实体。最终检查记录为 local_only/c_cleanup/final_user_check_20261201.json。

### 2026-12-02 - Large-sample bundle synchronization

- Updated the reproducibility package to include the current final manuscript, its figures, the registered 6,000-attack batch, 2,000 calibration rows, theory/source maps, and verification tooling. Kept the earlier v12 bundle as historical evidence.
- Verified the archived row counts, registration-to-summary hash, manuscript assets, ZIP CRC, and all manifest entries. The portable ZIP contains 1,644 entries and 1,635 SHA-256 manifest records.
- The registered SHA-256 for `large_sample_6000/run_large_sample.py` differs from the current repository file. The registration source commit predates that runner. Archived records are auditable, but exact seed-by-seed reproduction remains unresolved.
- Added a pre-registered FI online timing extension with 200 fixed IDs per system. The serial run reached 140/400 trajectories and was stopped before aggregate files were produced. The partial checkpoints remain local and are excluded from the deliverable archive.
- The current modified final-manuscript preparation script requires the complete timing summary. Do not rebuild the archived final manuscript from that script until the timing batch is complete.

### 2026-12-02　最终稿修订、独立计时与参考文献排版

- 以大样本结果为依据修订正文。推论2补回输出限幅条件，算例1恢复累计实际改善量的定义与中、微弱偏置统计，并区分传播约束的真参数核验和引理2的覆盖保证。
- 采用单进程、单线程分层抽样计时。双容200条与弱不稳定100条的区间认证实现平均每608步分别耗时10.443 s和61.856 s。双容双精度实现复核了3000条归档轨迹的有效步数、非零补偿步数及实际累计改善量，以同一组200条独立计时，平均22.05 ms。
- 参考文献采用两端对齐和悬挂缩进，DOI整体换行。重建PDF与Word，复核两者均为10页，Word包含3幅图、2张表及339个数学对象。
- 运行 `tools/verify_paper2_workspace.py` 和复现包清单验证。最终包包括300条区间认证计时、双容双精度计时及对应脚本。区间认证和批量仿真源文件的散列核验分别记录于计时汇总与复现报告。

### 2026-12-03　投稿稿理论叙事与消融统计修订

- 基于投稿分支的 `53c2ec58` 修订最终稿。引言补入工业信息物理系统与远程监测背景，第2–3节补齐方向检验和投影传播的推导，第4节集中说明半空间消融和完整方法的备选输出规则。表1按单步条件MSE恶化重新汇总，表2成对给出末期有效轨迹数。
- 双容快速实现复核了3000条轨迹，608步平均耗时27.67 ms。弱不稳定系统的移植试验完成3000条对照，累计实际改善量最大绝对误差为3.77，超过1e−9的核验容差。稿件第4.1节简述已核验的双容耗时。完整记录见[终稿核验](../reviews/paper2_stage8_deepening/final_audit.md)。
- 依次运行 `code/build_final_figures.py`、`code/prepare_submission_final.py` 和 `code/build_submission_final.py` 生成定稿。XeLaTeX输出10页PDF，Microsoft Word实排9页。核对图1–3、表1–2、式（1）至（13）及27条参考文献。`tools/verify_paper2_workspace.py` 校验通过。
- 推送前复核留白。PDF将图1移到第2页，与补偿输出说明相邻，重新安排第6–7页的图2说明，微调图题、正文及尾页行距。Word缩小连续分节的空段高度。重新构建并渲染两版，页数分别为10页和9页。

### 2026-12-03　投稿前定点校订

- 基于投稿分支的 `6c962141`，在算法1之前定义半空间传播备选下界，第4.1节回引。同步两份摘要和结束语的双算例统计及双容计时，简化表2末列。图件、逐轨数据、既有公式编号和两条定理主体与基线一致。
- 运行 `code/prepare_submission_final.py` 与 `uv run --script code/build_submission_final.py`。PDF为10页，Word实排9页。使用 `pdftoppm -r 180 -png` 和Word页面图像核对分页、表题、公式及英文尾页。详见[终稿核验](../reviews/paper2_stage8_deepening/final_audit.md)。

### 2026-12-03　控制估计术语统一与终稿复核

- 在正文生成器中以单次映射统一HS基线、FI方法、候选补偿量、事件触发检验和共享预测中心等表述，并清理“拍”、修正/补偿混用、似然得分、事后评估及实验达标措辞。图1与图2、图3图例同步术语。仅更新标签与行文，仿真结果文件及图中曲线数据未改。
- 更新图1共享预测中心与逐时刻补偿标签，图2采用真实状态评估标签；表1标题改为估计性能改善与单步条件MSE恶化。表1、表2数据及式（1）–（13）编号经构建校验。
- 依次运行 `uv run --script reviews/paper2_stage8_deepening/code/build_final_figures.py`、`uv run --python 3.14 python -B reviews/paper2_stage8_deepening/code/prepare_submission_final.py`、`uv run --script reviews/paper2_stage8_deepening/code/build_submission_final.py`。产物为10页PDF和DOCX。构建检查确认3幅图、2张表、13个公式编号和27条参考文献。
- 以180 dpi渲染并目检PDF第1、2、7、8、9、10页。全文指定术语检索无残留，`git diff --check` 通过。验收记录见[终稿核验](../reviews/paper2_stage8_deepening/final_audit.md)。

### 2026-12-09　去除HS后的SIBC方法审查与配对诊断

- 基于提交 `7c6f955a` 建立独立分支 `paper2-sibc-method-audit`。按作者最新附件先交付技术审查，最终算法和投稿主稿改写待作者确认。
- 新增[方法审查报告](../reviews/paper2_stage8_deepening/sibc_method_audit_20261210/REPORT.md)、完整理论推导、诊断脚本、116次配对结果及结构化验证记录。复用原确认集92次和补充集24次，比较原FI、纯SIBC、固定最近有效方向和受限鲁棒优化参照。
- 原FI输出哈希116/116复现，纯SIBC与原FI输出116/116一致。固定方向在正、负大偏置下的MSE降幅为6.693%和7.020%，接近鲁棒优化参照。四种规则正常误补偿0/36，大中偏置单步和累计条件MSE退化均为0/64。单个99.9%窗口阈值点补偿参照取得更大实际MSE降幅，同时出现5/64单步和4/64累计条件MSE退化。
- 复核混合观测密度、参考密度归一化、有限时域覆盖与安全性推导，给出凸包几何证明及一范数限幅下射线缩放非全局最优的反例。连续检验的快速浮点余量分析和两项近邻全文查新仍待补齐。
- 依次运行审查目录的 `run_methods.py --workers 6`、`diagnose_parameter_set.py`、`check_theory.py`、`check_pc_window_risk.py` 和 `summarize_audit.py`。运行环境为Python 3.15、NumPy 2.5.5和SciPy 1.18.1。16项清单哈希、5个脚本语法、116项输入记录哈希及63项启动文件保护核验通过。原规范分支的工作区验证器通过119项入口和161项相对链接。
- 现有普通二维系统2500次结果的覆盖为2499/2500，大、中偏置MSE降幅为0.68%和0.14%。现有DOCX/PDF仍对应双容与弱不稳定稿，新构建脚本存在缩进错误。相关问题及后续有限验证方案已列入审查报告。

### 2026-12-10　固定方向SIBC独立验证与直接竞争文献核查

- 基于 `ca3cd894` 建立独立分支 `paper2-sibc-independent-validation`，试验前以 `0d43631a` 登记种子、工况、方法和二分检验的筛选标准。采用新种子完成正常及正负大、中偏置各5次配对试验，全部方向检验从在线观测重新计算。
- 固定方向正、负大偏置平均实际MSE相对标称下降10.288%和10.062%，负向大偏置配对区间跨零。二分相对三档的合并降幅增加0.938个百分点，达到预登记筛选线，但配对区间跨零且检验开销增加。25次全部保留真参数，正常误补偿0/5，20次攻击未观察到单步或累计条件MSE退化。
- 使用128位Arb球区间独立核对33项原网格证书、42项二分证书及各3115次非零输出，均通过。新增在线数值保护入口，重新运行25次，两版本逐次窗口MSE与原结果一致。并行耗时只作诊断，正式单核独占计时待算法确认。
- 新增[独立验证报告](../reviews/paper2_stage8_deepening/sibc_independent_validation_20261210/REPORT.md)、理论核查、JFI及TASE全文公式差异核查、结果数据和正式实验预注册草案。Friedland全文公式级比较、其余近邻查新和正式大样本验证仍待完成。原稿及原始数据未由本轮覆盖。
- 按报告所列命令运行独立试验、球区间核查、在线保护重跑、统计汇总和有限理论检查。`verify_results.py` 验证25项试验、25项数值复核、25项在线保护回放、15项输入哈希、18项成果哈希、15项相对链接和63项原文件保护。


### 2026-12-10　固定方向 SIBC 导师审读稿

- 在独立工作树复建十页底稿（2560c6c5），按六页实验版本（81c98e6b）的冻结记录修订。投稿分支使用独立正文模板和从十页工程迁出的 LaTeX 导言区。入口见[本版构建与文件清单](../reviews/paper2_stage8_deepening/sibc_advisor_fixed_direction/README.md)。
- 重算 5000 条轨迹的两表统计，正大偏置第 0 条首动为 256，四组共启用 1191 条。图 3 从正负各 500 条的轨迹误差汇总。负中档 AF 降幅按未舍入数为 17.22%。详见[一页核验说明](../reviews/paper2_stage8_deepening/sibc_advisor_fixed_direction/verification.pdf)。
- 运行 `uv run --offline reviews/paper2_stage8_deepening/sibc_advisor_fixed_direction/build.py` 和 `uv run --offline --python 3.14 python -B tools/verify_paper2_workspace.py`。PDF 6 页，Word 实排 7 页，3 幅图、2 张表与 7 个带号公式。逐页核对图表、公式和英文摘要。
