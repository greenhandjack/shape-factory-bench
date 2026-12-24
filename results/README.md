# FactoryReason · 统一自动评分结果

两套 Agent 均覆盖当前 50 题。按 **automatic-contract-v1** 离线复判，正式交卷且满足全部客观约束才通过。诊断文字可选，不计分。未新增模型调用。

| 题组 | DeepSeek V4.1 Flash 1214 | GPT-6 Astra |
| --- | ---: | ---: |
| 全部正式题 | 37/50（74.0%） | 49/50（98.0%） |
| 主测 | 34/47（72.3%） | 46/47（97.9%） |
| 校准 | 3/3（100.0%） | 3/3（100.0%） |
| 其中 · 维修 | 10/10（100.0%） | 10/10（100.0%） |
| 其中 · 公开题面与规则摘要相同 | 36/49（73.5%） | 48/49（98.0%） |

两者均通过 37 题，仅 Astra 通过 12 题，仅 DeepSeek 通过 0 题，均未通过 1 题。维修题和同题面子集已包含在总数中。

- [SF-042 的 Astra 轨迹](astra-xsq-auto/SF-042/01/trace.txt)中，产线达标，单独升级 A 的产量预测为 118，实测为 119，六项预测命中五项。该题是 Astra 唯一未通过的题目。
- DeepSeek 有 5 题已提交但未达标，另有 8 题达到[单次生成上限](deepseek-1214-auto/LENGTH-LIMITS.md)未交卷，后者包括 [SF-042](deepseek-1214-auto/SF-042/01/trace.txt)。
- 所有关卡的地图配置、工具定义及操作上限一致。SF-047 的[早期题面](deepseek-1214-auto/SF-047/01/rules.md)和[修订题面](astra-bzz-auto/SF-047/01/rules.md)在窗口目标标注和 inspect 说明上不同，两次均通过。客户端、渲染和上下文管理也有差异，结果反映两套 Agent 配置的表现。

## 逐题数据与复核

- [正式题逐题对照](automatic-comparison.csv) · [结构化汇总](automatic-summary.json) · [全部会话及轨迹路径](combined.csv)
- [Astra 首批](astra-v1-auto/REPORT.md) · [SF-041 至 SF-046](astra-xsq-auto/REPORT.md) · [SF-047 至 SF-052](astra-bzz-auto/REPORT.md)
- [DeepSeek 完整报告](deepseek-1214-auto/REPORT.md) · [逐题数据](deepseek-1214-auto/results.csv)
- [评分策略](../evaluation/automatic-scoring.md) · [复核命令](../evaluation/protocol-use.md) · [典型案例](../report/REPRESENTATIVE_CASES.md)

全量索引保留 104 个会话、1,928 次操作。按 in_formal_suite 筛选正式记录，role 为当前题单角色，batch_role 为实测时角色。调度 V4 计入主测，V3 和 SF-002、004、005 只保留在历史记录中。轨迹路径相对于本目录。

## 原始实验归档

[Astra 首批](astra-v1/REPORT.md) · [第二批](astra-xsq/REPORT.md) · [第三批](astra-bzz/REPORT.md) · [DeepSeek](deepseek-1214-original/REPORT.md)

Astra 历史汇总按当时题单保存。前两批见[报告](README.astra-original.md)及[48 个会话](combined.astra-original.csv)，三批见[报告](README.pre-v1.2.md)及[54 个会话](combined.pre-v1.2.csv)。

历史报告保留原有诊断待评状态。各自动报告目录的 policy-delta.json 列出判定变化，regrade-origin.json 记录原始证据摘要。[DeepSeek 早期分析](deepseek-1214-original/FINDINGS.md)中的人工诊断规则仅适用于原实验。
