# 图形工厂轨迹审计

核验成功 22/22。这些结果来自离线重算，不是新的模型测试。

| 题目 | 模型 | 业务结果 | 已核验截图 | 源码快照 |
|---|---|---|---:|---|
| SF-001 | deepseek-flash | 通过 | 5 | 无绑定快照 |
| SF-002 | deepseek-flash | 通过 | 13 | 无绑定快照 |
| SF-003 | deepseek-flash | 通过 | 13 | 无绑定快照 |
| SF-004 | deepseek-flash | 通过 | 5 | 无绑定快照 |
| SF-005 | deepseek-flash | 通过 | 8 | 无绑定快照 |
| SF-006 | deepseek-flash | 通过 | 7 | 无绑定快照 |
| SF-007 | deepseek-flash | 产线未通过 | 86 | 无绑定快照 |
| SF-001 | gpt-6.1-sol | 通过 | 4 | 无绑定快照 |
| SF-002 | gpt-6.1-sol | 通过 | 4 | 无绑定快照 |
| SF-003 | gpt-6.1-sol | 通过 | 5 | 无绑定快照 |
| SF-004 | gpt-6.1-sol | 通过 | 4 | 无绑定快照 |
| SF-005 | gpt-6.1-sol | 通过 | 4 | 无绑定快照 |
| SF-006 | gpt-6.1-sol | 通过 | 4 | 无绑定快照 |
| SF-007 | gpt-6.1-sol | 通过 | 8 | 无绑定快照 |
| SF-008 | gpt-6.1-sol | 通过 | 9 | 无绑定快照 |
| SF-009 | gpt-6.1-sol | 通过 | 12 | 无绑定快照 |
| SF-010 | gpt-6.1-sol | 产线通过，诊断待人工评阅 | 12 | 已核验 |
| SF-010 | gpt-6.1-sol | 产线通过，诊断待人工评阅 | 8 | 已核验 |
| SF-010 | gpt-6.1-sol | 产线通过，诊断待人工评阅 | 11 | 已核验 |
| SF-010 | gpt-6.1-sol | 产线通过，诊断待人工评阅 | 13 | 已核验 |
| SF-010 | gpt-6.1-sol | 产线通过，诊断待人工评阅 | 12 | 已核验 |
| SF-010 | gpt-6.1-sol | 产线通过，诊断待人工评阅 | 13 | 已核验 |

## 按模型配置统计

- Pi 1.8.0 / deepseek-flash / high / legacy_unspecified / unspecified / 历史版本未绑定：有效轨迹 7，自动产线通过 6；覆盖 7/10 题。未覆盖：SF-008, SF-009, SF-010。
- codex-cli 0.146.0 / gpt-6.1-sol / high / legacy_unspecified / custom / 历史版本未绑定：有效轨迹 9，自动产线通过 9；覆盖 9/10 题。未覆盖：SF-010。
- codex-cli 0.146.0 / gpt-6.1-sol / high / baseline / custom / 8414f80f6f19：有效轨迹 3，自动产线通过 3；覆盖 1/10 题。未覆盖：SF-001, SF-002, SF-003, SF-004, SF-005, SF-006, SF-007, SF-008, SF-009。
- codex-cli 0.146.0 / gpt-6.1-sol / high / evidence / custom / 8414f80f6f19：有效轨迹 3，自动产线通过 3；覆盖 1/10 题。未覆盖：SF-001, SF-002, SF-003, SF-004, SF-005, SF-006, SF-007, SF-008, SF-009。

维修题的自动产线通过不代表整题通过；诊断内容仍需人工对照证据评分。
重复运行按尝试统计，不增加题目覆盖数；不同模型配置分别统计。
旧轨迹无绑定快照时只说明当前评测器能够重放，不能追认当时的源码版本。
- B01：Legacy run has no bound source snapshot; replay uses the current evaluator
- B02：Legacy run has no bound source snapshot; replay uses the current evaluator
- B03：Legacy run has no bound source snapshot; replay uses the current evaluator
- B04：Legacy run has no bound source snapshot; replay uses the current evaluator
- B05：Legacy run has no bound source snapshot; replay uses the current evaluator
- B06：Legacy run has no bound source snapshot; replay uses the current evaluator
- split-crown-01：Legacy run has no bound source snapshot; replay uses the current evaluator
- B01：Legacy run has no bound source snapshot; replay uses the current evaluator
- B02：Legacy run has no bound source snapshot; replay uses the current evaluator
- B03：Legacy run has no bound source snapshot; replay uses the current evaluator
- B04：Legacy run has no bound source snapshot; replay uses the current evaluator
- B05：Legacy run has no bound source snapshot; replay uses the current evaluator
- B06：Legacy run has no bound source snapshot; replay uses the current evaluator
- split-crown-01：Legacy run has no bound source snapshot; replay uses the current evaluator
- shapez-23：Legacy run has no bound source snapshot; replay uses the current evaluator
- shapez-24：Legacy run has no bound source snapshot; replay uses the current evaluator
