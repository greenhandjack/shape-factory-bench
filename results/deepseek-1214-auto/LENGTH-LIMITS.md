# length 结束的实际证据

本轮8题的最后一次请求均正常返回模型身份和usage，finish_reason=length；每次恰好上报65536个输出token，且推理子项同为65536，没有正式submit。该特征支持单次生成额度耗尽，而不是本机或网络报错。服务端具体默认配置未披露，客户端没有另设max_tokens。

| 题号 | 本次输出token | 其中推理token | 已交卷 |
| --- | ---: | ---: | --- |
| [SF-009](SF-009/01/events.jsonl) | 65536 | 65536 | False |
| [SF-014](SF-014/01/events.jsonl) | 65536 | 65536 | False |
| [SF-015](SF-015/01/events.jsonl) | 65536 | 65536 | False |
| [SF-037](SF-037/01/events.jsonl) | 65536 | 65536 | False |
| [SF-039](SF-039/01/events.jsonl) | 65536 | 65536 | False |
| [SF-042](SF-042/01/events.jsonl) | 65536 | 65536 | False |
| [SF-044](SF-044/01/events.jsonl) | 65536 | 65536 | False |
| [SF-045](SF-045/01/events.jsonl) | 65536 | 65536 | False |

这些题在本配置下属于未完成，不能直接归为提交答案错误，也不能推断提高额度后必定通过。若改变额度，应使用新配置、新批次单列实验；本轮数据保持原样。

[结构化证据](length-limits.json) · [完整尝试列表](ATTEMPTS.md)
