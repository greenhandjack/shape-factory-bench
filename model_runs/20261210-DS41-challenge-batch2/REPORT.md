# 独立模型盲测

配置：deepseek-v4.1-flash / high / baseline；codex-cli 0.146.0。
已尝试 7/7；证据和执行有效 4；自动产线通过 4。

每次独立上下文、空工作目录、仅 factory 图片接口；未提供参考解、历史轨迹或内部状态文本。

| 尝试 | 题目 | 状态 | 合格/窗口 | 错品/窗口 | 改动格 | 操作数 | 秒 |
|---|---|---|---|---|---:|---:|---:|
| [01-SF-014-r01](trials/01-SF-014-r01/replay.html) | SF-014 | budget_exhausted | — | — | — | 18 | 900.4 |
| [02-SF-015-r01](trials/02-SF-015-r01/replay.html) | SF-015 | budget_exhausted | — | — | — | 51 | 900.4 |
| [03-SF-016-r01](trials/03-SF-016-r01/replay.html) | SF-016 | passed | [30, 30, 30] | [0, 0, 0] | — | 70 | 706.4 |
| [04-SF-017-r01](trials/04-SF-017-r01/replay.html) | SF-017 | budget_exhausted | — | — | — | 8 | 900.4 |
| [05-SF-018-r01](trials/05-SF-018-r01/replay.html) | SF-018 | diagnosis_pending_review | [60, 60, 60] | [0, 0, 0] | 3 | 98 | 588.5 |
| [06-SF-019-r01](trials/06-SF-019-r01/replay.html) | SF-019 | diagnosis_pending_review | [30, 30, 30] | [0, 0, 0] | 4 | 62 | 371.9 |
| [07-SF-020-r01](trials/07-SF-020-r01/replay.html) | SF-020 | diagnosis_pending_review | [30, 30, 30] | [0, 0, 0] | 5 | 82 | 588.2 |

自动产线通过不代表维修诊断四项全部得分；diagnosis_pending_review 保留待人工评阅状态。
本次样本数量有限，不用于宣称稳定排名；不同提示协议单独报告。
