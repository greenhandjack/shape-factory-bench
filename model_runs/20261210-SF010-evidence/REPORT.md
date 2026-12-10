# 独立模型盲测

配置：gpt-6.1-sol / high / evidence；codex-cli 0.146.0。
已尝试 3/3；证据和执行有效 3；自动产线通过 3。

每次独立上下文、空工作目录、仅 factory 图片接口；未提供参考解、历史轨迹或内部状态文本。

| 尝试 | 题目 | 状态 | 合格/窗口 | 错品/窗口 | 改动格 | 操作数 | 秒 |
|---|---|---|---|---|---:|---:|---:|
| [01-SF-010-r01](trials/01-SF-010-r01/replay.html) | SF-010 | diagnosis_pending_review | [60, 60, 60] | [0, 0, 0] | 3 | 13 | 99.4 |
| [02-SF-010-r02](trials/02-SF-010-r02/replay.html) | SF-010 | diagnosis_pending_review | [60, 60, 60] | [0, 0, 0] | 3 | 12 | 81.9 |
| [03-SF-010-r03](trials/03-SF-010-r03/replay.html) | SF-010 | diagnosis_pending_review | [60, 60, 60] | [0, 0, 0] | 3 | 13 | 87.8 |

自动产线通过不代表维修诊断四项全部得分；diagnosis_pending_review 保留待人工评阅状态。
本次样本数量有限，不用于宣称稳定排名；不同提示协议单独报告。
