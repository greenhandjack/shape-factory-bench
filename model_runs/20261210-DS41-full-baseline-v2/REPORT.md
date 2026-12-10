# 独立模型盲测

配置：deepseek-v4.1-flash / high / baseline；codex-cli 0.146.0。
已尝试 10/10；证据和执行有效 9；自动产线通过 9。

每次独立上下文、空工作目录、仅 factory 图片接口；未提供参考解、历史轨迹或内部状态文本。

| 尝试 | 题目 | 状态 | 合格/窗口 | 错品/窗口 | 改动格 | 操作数 | 秒 |
|---|---|---|---|---|---:|---:|---:|
| [01-SF-001-r01](trials/01-SF-001-r01/replay.html) | SF-001 | passed | [18, 18] | [0, 0] | — | 6 | 21.9 |
| [02-SF-002-r01](trials/02-SF-002-r01/replay.html) | SF-002 | passed | [18, 18] | [0, 0] | — | 17 | 73.0 |
| [03-SF-003-r01](trials/03-SF-003-r01/replay.html) | SF-003 | passed | [18, 18] | [0, 0] | — | 9 | 31.1 |
| [04-SF-004-r01](trials/04-SF-004-r01/replay.html) | SF-004 | passed | [3, 3] | [0, 0] | — | 6 | 19.4 |
| [05-SF-005-r01](trials/05-SF-005-r01/replay.html) | SF-005 | passed | [18, 18] | [0, 0] | — | 23 | 131.6 |
| [06-SF-006-r01](trials/06-SF-006-r01/replay.html) | SF-006 | passed | [18, 18] | [0, 0] | — | 22 | 128.1 |
| [07-SF-007-r01](trials/07-SF-007-r01/replay.html) | SF-007 | passed | [30, 30, 30] | [0, 0, 0] | — | 66 | 487.0 |
| [08-SF-008-r01](trials/08-SF-008-r01/replay.html) | SF-008 | passed | [30, 30, 30] | [0, 0, 0] | — | 34 | 386.5 |
| [09-SF-009-r01](trials/09-SF-009-r01/replay.html) | SF-009 | execution_error | — | — | — | 74 | 900.6 |
| [10-SF-010-r01](trials/10-SF-010-r01/replay.html) | SF-010 | diagnosis_pending_review | [60, 60, 60] | [0, 0, 0] | 3 | 40 | 304.0 |

自动产线通过不代表维修诊断四项全部得分；diagnosis_pending_review 保留待人工评阅状态。
本次样本数量有限，不用于宣称稳定排名；不同提示协议单独报告。
