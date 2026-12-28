# 正式结果与轨迹

- [comparison.csv](comparison.csv) 每题一行。`pass` 为通过，`failed` 为已交未达标，`unsubmitted` 为未交卷。`identical_public` 标记三套配置的关卡、操作额度、动作上限、工单、规则与工具定义是否一致。
- [sessions.csv](sessions.csv) 每次会话一行。`seconds` 为秒，输入含缓存，输出按总量减输入计算。不适用的字段留空。`trace` 是相对提交包根目录的路径。
- [summary.json](summary.json) 按配置、主测与校准、任务类型和难度汇总。每题等权，未交卷保留在分母中。

以 [Astra 的 SF-042](astra-xsq-auto/SF-042/01/trace.txt) 为例，同目录的 `config.json` 给出实际配置，`rules.md` 和 `tool.json` 保存工单与工具。`actions.jsonl` 与 `events.jsonl` 分别记录动作回执与运行事件。`result.json` 保存最终状态与模拟器结果，`metrics.json` 中的 `automatic_pass` 为正式判定。
