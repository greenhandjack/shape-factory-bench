# Gemini 4 Argon · 结果与失败分析

正式50题自动通过43/50（86%），已交未达标2题，未交卷5题。统一采用automatic-contract-v1；诊断说明不计分。

主测40/47，校准3/3，维修10/10。维修已包含在总数。

## 未通过记录

| 题号 | 题目 | 判定 | 最后服务结束原因 | 证据标签 |
| --- | --- | --- | --- | --- |
| SF-009 | 四层双色装配 | unsubmitted | length |  |
| SF-039 | 错峰接驳 | unsubmitted | length |  |
| SF-040 | 脉冲调机 | unsubmitted | length |  |
| SF-042 | 六站双升 | failed | stop |  |
| SF-044 | 抢道双升 | unsubmitted | length |  |
| SF-045 | 叠层双升 | unsubmitted | length |  |
| shift-dispatch-v4-rebook | 双票连续供货班 · 联检改期 | failed | stop |  |

length表示供应商按生成长度停止，未交卷不等同提交答案错误；技术异常与模型能力结果分开。具体原始用量、结束原因及客观证据见FINDINGS.json与逐题events.jsonl。

## 解释与比较边界

Gemini的实际回执为google/gemini-4-argon，50题全部按首次有效尝试记分。原始图片只在内存传递，存档保留图片摘要；签名与隐藏推理不持久化。每个响应的provider_usage可复核标准化用量，不重复累计缓存和推理子项。

Astra、DS与Gemini的客户端、上下文、默认生成预算与历史题面存在差异，属于整套Agent配置的描述性比较，不是仅替换模型的受控消融。题面/工具/关卡/动作额度摘要是否完全一致在三模型CSV单列。

[完整逐题报告](REPORT.md) · [三模型比较](THREE-MODEL-COMPARISON.md) · [全部尝试](ATTEMPTS.md)
