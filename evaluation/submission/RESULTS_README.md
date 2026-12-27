# FactoryReason · 正式结果

本目录保留三套配置的正式 50 题结果与轨迹。正式成绩以 `evaluation/catalog.json` 中角色为 `main` 或 `calibration` 的 50 题为准，未将专项诊断和历史调度版本计入总分。

| 配置 | 正式通过 | 主测 | 校准 | 已交未达标 | 未交卷 |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT-6 Astra | 49/50（98%） | 46/47 | 3/3 | 1 | 0 |
| Gemini 4 Argon | 43/50（86%） | 40/47 | 3/3 | 2 | 5 |
| DeepSeek V4.1 Flash 1214 | 37/50（74%） | 34/47 | 3/3 | 5 | 8 |

- [三模型逐题对照](gemini-4-argon/THREE-MODEL-COMPARISON.md) · [逐题 CSV](automatic-comparison.csv) · [正式会话索引](combined.csv)
- Astra：[首批正式及历史索引](astra-v1-auto/REPORT.md) · [SF-041 至 SF-046](astra-xsq-auto/REPORT.md) · [SF-047 至 SF-052](astra-bzz-auto/REPORT.md)
- Gemini 4 Argon：[完整报告](gemini-4-argon/REPORT.md) · [逐题 CSV](gemini-4-argon/results.csv)
- DeepSeek：[完整报告](deepseek-1214-auto/REPORT.md) · [逐题 CSV](deepseek-1214-auto/results.csv) · [输出上限记录](deepseek-1214-auto/LENGTH-LIMITS.md)

每个正式会话目录包含 `config.json`、`rules.md`、`tool.json`、`actions.jsonl`、`events.jsonl`、`result.json`、`metrics.json` 和 `trace.txt`。批次目录保留原始校验和与审计元数据。Astra 首批目录和 DeepSeek 目录中可能还存在未计入正式 50 题的专项诊断索引，汇总时统一按 `evaluation/catalog.json` 的正式角色筛选。
