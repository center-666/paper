# 第二篇论文工作区

论文主题为随机事件触发远程状态估计中的可信历史、向量污染评估与安全校正。

## 开始维护

- [第二篇资料总入口](PAPER2_WORKSPACE.md)
- [当前 v11 PDF](reviews/paper2_stage8_deepening/manuscript_submission_v11.pdf)
- [目录结构与维护手册](paper2_workspace/maintenance.md)
- [开发记录](paper2_workspace/development_log.md)
- [原仓库项目概览](paper2_workspace/06_history/repository_overview_before_organization.md)

当前本机工作目录为 D:/wenxian/paper2，分支为 paper2-stage8-deepening-20261125。目录包含独立 Git 元数据，远端为 center-666/paper。

论文稿件、理论、代码实验、文献、审计和历史材料由 paper2_workspace 下的六类索引统一导航。实验的原始 reviews 结构保留跨阶段依赖。文献 PDF、用户原始附件、其他工作树差异和本地迁移清单归入 paper2_workspace/local_only。

## 工作区检查

    uv run --python 3.14 python -B tools/verify_paper2_workspace.py

首次迁移清单校验使用 --migration。实验复算命令由相应阶段 README 与登记文件确定。
