# 本次交付索引

面向多智能体的产线规划、诊断与优化评测 · 第2组 · factoryreason-50-v1.2

项目报告汇总 50 道正式题、三套配置的 150 个会话和 5 个代表性案例。

| 阅读目的 | 入口 |
| --- | --- |
| 项目、架构与全部正式题 | [README](README.md) |
| 课程提交压缩包 | [2_作业三.zip](2_作业三.zip) |
| 正式报告 | [PDF](report/FactoryReason.pdf) · [LaTeX 源码与编译说明](report/latex/) |
| 报告配套说明 | [背景与系统设计](report/BACKGROUND_AND_SYSTEM_DESIGN.md) · [案例与结果分析](report/CASES_AND_ANALYSIS.md) |
| 题目分工 | [成员贡献记录](report/TEAM_CONTRIBUTIONS.txt) |
| 三套配置逐题结果 | [对照表](results/gemini-4-argon/THREE-MODEL-COMPARISON.md) |
| 两模型统一评分结果 | [results/README.md](results/README.md) |
| 代表案例 | [REPRESENTATIVE_CASES.md](report/REPRESENTATIVE_CASES.md) |
| 评分政策与复现 | [automatic-scoring.md](evaluation/automatic-scoring.md)、[protocol-use.md](evaluation/protocol-use.md) |
| 课程提交待办 | [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) |
| 历史整理及恢复 | [history/README.md](history/README.md)、[cleanup.json](history/cleanup.json) |
| 包内完整性 | [RELEASE-MANIFEST.sha256](RELEASE-MANIFEST.sha256) |

[三套配置的逐题对照](results/gemini-4-argon/THREE-MODEL-COMPARISON.md)覆盖全部 50 题。Astra 通过 49 题（98%），Gemini 通过 43 题（86%），DeepSeek 通过 37 题（74%）。

使用Python 3.14与requirements.txt锁定的Pillow 12.2.0复现。离线检查不需要API密钥；主动发起新模型实验才需要服务配置。

评分迁移只离线复算已有记录，原始实验及评分原件不改写；早期试跑无损归档，本地原件也保留。

正式记录为 Astra、Gemini、DeepSeek 各 50 个会话。额外的 3 道专项诊断和调度 V3 只在 Astra 全量索引中保留。早期中断的 API/1.0 批次未计入。
