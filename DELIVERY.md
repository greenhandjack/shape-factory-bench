# 本次交付索引

面向多智能体的产线规划、诊断与优化评测 · 第2组 · factoryreason-50-v1.2

本包为代码、题库、实验数据与阶段报告整理版。**正式PDF总报告按用户要求暂缓**，尚未补齐最终课程提交的所有材料。今日完成及后续待办报告单独发送，不放入本包。

| 阅读目的 | 入口 |
| --- | --- |
| 项目、架构与全部正式题 | [README](README.md) |
| 分工报告 | [TEAM_CONTRIBUTIONS.md](report/TEAM_CONTRIBUTIONS.md) |
| 两模型统一评分结果 | [results/README.md](results/README.md) |
| 代表案例 | [REPRESENTATIVE_CASES.md](report/REPRESENTATIVE_CASES.md) |
| 评分政策与复现 | [automatic-scoring.md](evaluation/automatic-scoring.md)、[protocol-use.md](evaluation/protocol-use.md) |
| 课程提交待办 | [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) |
| 历史整理及恢复 | [history/README.md](history/README.md)、[cleanup.json](history/cleanup.json) |
| 包内完整性 | RELEASE-MANIFEST.sha256 |

DeepSeek真实批次为37通过、5题已交未达标、8题length未交卷，37/50（74%）。维修10/10包含在总数。Astra覆盖当前44题、通过43题，尚未完成全50题。

使用Python 3.14与requirements.txt锁定的Pillow 12.2.0复现。离线检查不需要API密钥；主动发起新模型实验才需要服务配置。

评分迁移只离线复算已有记录，原始实验及评分原件不改写；早期试跑无损归档，本地原件也保留。

初轮API/1.0中断后已经整轮重跑50题；初轮未参与当前成绩。中断轮及其专属完整源码压缩包按用户要求仅本地保存，不放入本包。有效DeepSeek50题与两批Astra原始记录保持完整。
