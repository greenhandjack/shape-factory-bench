# 本次交付索引

面向多智能体的产线规划、诊断与优化评测 · 第2组 · factoryreason-50-v1.2

本目录包含代码、题库、实验数据与阶段报告。正式 PDF 总报告待补充。

| 阅读目的 | 入口 |
| --- | --- |
| 项目、架构与全部正式题 | [README](README.md) |
| 分工报告 | [TEAM_CONTRIBUTIONS.md](report/TEAM_CONTRIBUTIONS.md) |
| 两模型统一评分结果 | [results/README.md](results/README.md) |
| 代表案例 | [REPRESENTATIVE_CASES.md](report/REPRESENTATIVE_CASES.md) |
| 评分政策与复现 | [automatic-scoring.md](evaluation/automatic-scoring.md)、[protocol-use.md](evaluation/protocol-use.md) |
| 课程提交待办 | [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) |
| 历史整理及恢复 | [history/README.md](history/README.md)、[cleanup.json](history/cleanup.json) |
| 包内完整性 | [RELEASE-MANIFEST.sha256](RELEASE-MANIFEST.sha256) |

[50 题逐题对照](results/automatic-comparison.csv)中，Astra 通过 49 题（98%），DeepSeek 通过 37 题（74%）。两者均通过全部 10 道维修题。DeepSeek 另有 5 题提交后未达标，8 题达到单次生成上限未交卷。

使用Python 3.14与requirements.txt锁定的Pillow 12.2.0复现。离线检查不需要API密钥；主动发起新模型实验才需要服务配置。

评分迁移只离线复算已有记录，原始实验及评分原件不改写；早期试跑无损归档，本地原件也保留。

有效记录包括 DeepSeek 的 50 个会话及 Astra 三批共 54 个会话。额外的 3 道专项诊断和调度 V3 只在 Astra 全量索引中保留。早期中断的 API/1.0 批次未计入。
