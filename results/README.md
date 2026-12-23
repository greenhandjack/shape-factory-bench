# FactoryReason · 统一自动评分结果

当前策略 **automatic-contract-v1**：全部题目正式提交并满足模拟器客观合同即通过。诊断文字可选，不计分、不需要人工阅卷。
本页为既有轨迹的离线重新评分，未发起新的模型调用；各题原有产量、质量、成本、改动、预测与调度约束不变。

| 当前题单范围 | DeepSeek 1214 | Astra |
| --- | ---: | ---: |
| 全部50题 | 37/50（74%） | 有实测44题，通过43题；另6题未测 |
| 共同44题 | 31/44 | 43/44 |

DeepSeek的50题中，37题通过，5题交卷后未达标，8题未交卷（结束原因见原始事件及length证据）。维修题通过10/10，已包含在总通过数中，不重复加分。主测34/47，校准3/3。
Astra原有维修题通过9/9；SF-049为新增题，Astra尚未测。当前44道共同题包含转正V4，旧V3不重复计入。

## 报告与复现

- [DeepSeek完整50题自动报告](deepseek-1214-auto/REPORT.md) · [逐题数据](deepseek-1214-auto/results.csv)
- [Astra首批自动报告](astra-v1-auto/REPORT.md) · [Astra增补自动报告](astra-xsq-auto/REPORT.md)
- [共同题逐题对照](automatic-comparison.csv) · [全部实验记录CSV](combined.csv) · [结构化汇总](automatic-summary.json)
- [评分策略与迁移说明](../evaluation/automatic-scoring.md) · [作业提交缺口](../SUBMISSION_CHECKLIST.md)
- [length的65,536-token证据](deepseek-1214-auto/LENGTH-LIMITS.md)
- [代表案例分析素材（原实验口径）](deepseek-1214-original/FINDINGS.md)：其中人工待评属于旧口径，当前结果以本页自动报告为准。

API客户端、提示封装、渲染与上下文管理不同，因此Astra与DeepSeek是描述性Agent配置对照，不是只改变模型的受控消融。37/50是模型通过率，不是课程分数。

## 原始实验归档

- [Astra原始结果说明](README.astra-original.md) · [原首批报告](astra-v1/REPORT.md) · [原增补报告](astra-xsq/REPORT.md)
- [DeepSeek原始50题报告](deepseek-1214-original/REPORT.md)；初轮API/1.0中断记录按用户要求仅本地保留，不纳入本交付包。
原始记录不改写。旧报告中的诊断待评和严格通过是当时的评分规则；新版把说明移到分析层，未假填人工4分。每批policy-delta.json列出仅由评分策略引起的pending→pass变化；其他已判失败和未交卷保持不变。
