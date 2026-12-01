# 工作区维护手册

## 1　目录结构

    paper2/
      .git/                          独立 Git 对象与本地配置
      AGENTS.md                      当前开发约定
      PAPER2_WORKSPACE.md             第二篇总入口
      paper2_workspace/
        catalog.json                 分类入口的机器可读配置
        01_manuscripts/README.md      当前及历史稿件
        02_theory/README.md           理论、证明和模型
        03_code_experiments/README.md  源码、配置和实验
        04_literature/README.md        原文与书目入口
        05_audits/README.md           验收及数值审计
        06_history/README.md          历史方向和用户要求
        maintenance.md               本手册
        development_log.md           人工可读开发记录
        migration_summary.json       迁移校验摘要
        local_only/
          literature/                本机文献 PDF
          user_requests/             原始用户附件
          historical_worktrees/      其他工作树差异版本
          render_cache/              顶层排版检查图
          *_index.json               本机资料检索表
          migration_inventory.*      原始来源、相对去向、字节数和 SHA-256
      reviews/paper2_stage*/         冻结实验及各阶段可执行代码
      reviews/paper2_ercr_final_*/    理论统一及查新
      reviews/paper2_trsr_design_*/   TRSR 与 Oracle
      papers/                        仓库原有论文方向
      research/                      共享文献及研究记录
      code/, simulation/, tools/     仓库共享代码和维护工具

本轮分类采用入口文档组织资料，保留各阶段脚本依赖的原始相对路径。复制来的历史分支差异与本地资料使用单独索引管理。

## 2　开始一次开发

1. 在编辑器中打开 D:/wenxian/paper2。
2. 在终端执行 git status --short --branch，确认当前分支和未提交内容。
3. 先阅读 PAPER2_WORKSPACE.md、对应分类页和目标实验 README。
4. 记录本轮问题、范围、基线提交和预期产物。
5. 有历史登记的输入、已冻结结果按对应任务约束维护；新增试验使用独立注册与输出目录。
6. 完成后核对报告中的统计口径、配对符号、数值容差和样本量。

## 3　稿件修改

当前阅读入口为 v12。沿现有版本链修改时，把新的 Markdown、DOCX、PDF、图表构建脚本和审阅记录作为一组登记。选择已有 build_submission 或 figure 脚本前先看其输入路径与参数。每轮应检查中文字体、公式、交叉引用、图表来源、页数和实际 PDF。目录中的版本号表示文件版本；是否适合作为导师稿或投稿稿，以开发记录的明确状态为准。

## 4　实验维护

双容液位主集 92 条、补充集 24 条与 V2 130 条各有冻结身份。116 条回放包含原主集和补充集，Stage B 又复用了部分种子。沿用已登记数据做统计时保留这些来源标签。复算指令和依赖版本按对应实验 README 使用。将产生写入的 rebuild 或 check 脚本放在独立任务副本核验，或者先确认其输出目录。

v12 稿件实验由 `paper2_workspace/03_code_experiments/reproducibility_package/` 建立统一索引。源码和数据权威版本仍在各 Stage 原目录。修改统计脚本或冻结输入后，重新运行 `build_manifest.py` 更新身份清单，再运行 `verify_and_rebuild.py --rebuild` 检查派生报告。需要重新打包时运行 `build_bundle.py`。ZIP 是便携副本，后续开发应先回到原 Stage 源码，不要在解压包中形成第二个维护分支。

在本机根目录进行轻量工作区校验：

    uv run --python 3.14 python -B tools/verify_paper2_workspace.py

同时检查迁移时所有副本的原始字节哈希：

    uv run --python 3.14 python -B tools/verify_paper2_workspace.py --migration

哈希校验是迁移一致性验证。随着后续正常开发，当前版本文件可能与迁移快照不同；此时按 Git 差异和开发记录核实改动，原始快照保存在 local_only 中。

## 5　Git 与上传

当前 origin 为 https://github.com/center-666/paper.git。正常操作在该目录执行。

    git status --short --branch
    git diff --stat
    git add -- 本轮确定需要上传的文件
    git diff --cached --stat
    git diff --cached --check
    git commit -m "Describe the completed paper2 change"
    git push origin HEAD:paper2-stage8-deepening-20261125

分类导航、维护记录和迁移摘要可以提交。本机全文、用户原始附件、历史工作树差异在 local_only 中；该目录受 .gitignore 管理。原工作树未提交的 v6 文件与检查缓存已复制到其原相对位置，并在 .git/info/exclude 中逐文件登记，上传前主动确认其用途和内容。可用 git status --ignored 或 local_only/preexisting_untracked_files.json 查看这些资产。

历史分支已经包含在本仓库的 Git 对象中。查看历史材料可用 git show 提交:路径。需要完整运行旧算法时，用 git worktree add 到指定目录创建对应提交的工作树，并将分支、输入和运行时写入新任务记录。

## 6　文献与附件

本机全文的去向、DOI、Zotero key 及 SHA-256 在 local_only/literature_index.json。旧来源注册表是冻结研究证据，使用时结合本轮新发现的本机全文状态。原文公式级审读需要另附页码、公式、定理和算法位置。需求附件按附件 ID 保存，attachment_index.json 记录首段标题和校验值。

## 7　开发记录模板

每次有实质修改，在 development_log.md 追加以下条目。

- 日期及任务名称。
- 基线分支与提交，当前目标和适用边界。
- 修改文件及理由，新增或复用的输入数据。
- 实际执行的命令与运行环境。
- 样本、结果、成功项、失败项和数值容差。
- 结果文件位置和校验方式。
- 结果提交、远端状态与剩余事项。

配置变更时一并更新 catalog.json 与相应分类页，检查相对链接。将实际数据与结论按同一提交发布，日后可从文件名、目录和 Git 提交三条线追溯。

## 8　后续搬迁与备份

本目录的 .git 为独立仓库元数据，Git 对象由本机复制得到，后续 Git 操作从该目录执行。备份需要同时包含整个工作目录及 .git。local_only 中有仅存在于本机的归档内容，应包含在完整本地备份中。C 盘三个第二篇专用工作树已按用户确认清理。完整来源备份及删除记录在 local_only/c_cleanup。共享工作树、Zotero 和附件的旧 C 路径通过目录链接读取 D 盘内容。Stage 8 旧路径还剩一个无文件的占用空目录。第一篇共享 Git 对象由 C 盘原仓库继续维护。
