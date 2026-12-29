# 本次交付索引

面向多模态智能体的产线规划、诊断与优化评测 · 第2组 · factoryreason-50-v1.2

项目报告汇总 50 道正式题、三套配置的 150 个会话和 5 个代表性案例。

| 阅读目的 | 入口 |
| --- | --- |
| 项目、架构与全部正式题 | [README](README.md) |
| 课程提交压缩包 | [2_作业三.zip](2_作业三.zip) |
| 正式报告 | [PDF](report/FactoryReason.pdf) · [LaTeX 源码与编译说明](report/latex/) |
| 报告配套说明 | [背景与系统设计](report/BACKGROUND_AND_SYSTEM_DESIGN.md) · [案例与结果分析](report/CASES_AND_ANALYSIS.md) |
| 题目分工 | [成员贡献记录](report/TEAM_CONTRIBUTIONS.txt) |
| 三套配置逐题结果 | [50 题对照](results/comparison.csv) · [150 个会话](results/sessions.csv) · [汇总](results/summary.json) |
| 两模型统一评分结果 | [results/README.md](results/README.md) |
| 代表案例 | [REPRESENTATIVE_CASES.md](report/REPRESENTATIVE_CASES.md) |
| 评分政策与复现 | [automatic-scoring.md](evaluation/automatic-scoring.md)、[protocol-use.md](evaluation/protocol-use.md) |
| 课程提交待办 | [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) |
| 历史整理及恢复 | [history/README.md](history/README.md)、[cleanup.json](history/cleanup.json) |
| 仓库文件完整性 | [RELEASE-MANIFEST.sha256](RELEASE-MANIFEST.sha256) |

[三套配置的逐题对照](results/gemini-4-argon/THREE-MODEL-COMPARISON.md)覆盖全部 50 题。Astra 通过 49 题（98%），Gemini 通过 43 题（86%），DeepSeek 通过 37 题（74%）。

## 复核正式结果

仓库和提交包使用相同的命令。已验证环境为 Windows 11、Python 3.14 和 Pillow 12.2.0。安装依赖后可离线复核。

```sh
python -m pip install -r requirements.txt
python -X utf8 -B evaluation/verify_formal.py --suite --replay
python -X utf8 -B evaluation/cases.py
```

仅在仓库根目录执行 `python -X utf8 -B evaluation/build_submission.py` 可重建提交包。脚本核对三套配置的正式索引，从指定路径收集工单、验证器和轨迹，排除试跑记录与编译产物。ZIP 中的 `SUBMISSION-MANIFEST.sha256` 用于校验解压文件。仓库保留原批次和开发记录。
