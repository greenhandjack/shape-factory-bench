# 挑战批次的实际试车证据

此文件从已收尾轨迹及冻结评测器重放生成。逐层比较为宿主分析，参测模型当时接收的是原PNG；不替代未提交的正式分数。
空布局探测、格式拒绝、真实错品和生成限制分别看待，不能把它们合并成纯推理难度证据。

## SF-014

正式提交：False；真实非空冷试车0次，其中0次通过。

| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |
|---:|---|---|---|---:|---|
| [13](../../model_runs/20261210-DS41-challenge-batch2/trials/01-SF-014-r01/frame-012.png) | test | [0, 0, 0] | [0, 0, 0] | 0 | 无计分期样品 |

本条没有真实非空冷试车，不能据此判断完整方案的正确率。

[完整重放证据](SF-014-trace-evidence.json)。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。

## SF-015

正式提交：False；真实非空冷试车11次，其中0次通过。

| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |
|---:|---|---|---|---:|---|
| [13](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-012.png) | test | [0, 0, 0] | [0, 0, 0] | 42 | 无计分期样品 |
| [24](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-023.png) | test | [0, 0, 0] | [30, 30, 30] | 42 | [False, False, False] |
| [27](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-026.png) | test | [0, 0, 0] | [30, 30, 30] | 47 | [False, False, False] |
| [33](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-032.png) | test | [0, 0, 0] | [30, 30, 30] | 46 | [False, False, False] |
| [37](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-036.png) | test | [0, 0, 0] | [30, 30, 30] | 45 | [False, False, False] |
| [39](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-038.png) | test | [0, 0, 0] | [30, 30, 30] | 43 | [False, False, False] |
| [41](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-040.png) | test | [0, 0, 0] | [30, 30, 30] | 46 | [False, False, False] |
| [45](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-044.png) | test | [0, 0, 0] | [30, 30, 30] | 47 | [False, False, False] |
| [47](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-046.png) | test | [0, 0, 0] | [30, 30, 30] | 47 | [False, False, False] |
| [49](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-048.png) | test | [0, 0, 0] | [30, 30, 30] | 47 | [False, False, False] |
| [51](../../model_runs/20261210-DS41-challenge-batch2/trials/02-SF-015-r01/frame-050.png) | test | [0, 0, 0] | [30, 30, 30] | 47 | [False, False, False] |

[完整重放证据](SF-015-trace-evidence.json)。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。

## SF-016

正式提交：True；真实非空冷试车13次，其中10次通过。

| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |
|---:|---|---|---|---:|---|
| [25](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-024.png) | test | [0, 0, 0] | [0, 0, 0] | 137 | 无计分期样品 |
| [39](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-038.png) | test | [30, 30, 30] | [0, 0, 0] | 138 | [True, True] |
| [41](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-040.png) | test | [30, 30, 30] | [0, 0, 0] | 137 | [True, True] |
| [43](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-042.png) | test | [30, 30, 30] | [0, 0, 0] | 136 | [True, True] |
| [45](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-044.png) | test | [30, 30, 30] | [0, 0, 0] | 135 | [True, True] |
| [47](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-046.png) | test | [30, 30, 30] | [0, 0, 0] | 134 | [True, True] |
| [49](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-048.png) | test | [30, 30, 30] | [0, 0, 0] | 133 | [True, True] |
| [52](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-051.png) | test | [0, 0, 0] | [0, 0, 0] | 132 | 无计分期样品 |
| [54](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-053.png) | test | [30, 30, 30] | [0, 0, 0] | 132 | [True, True] |
| [56](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-055.png) | test | [30, 30, 30] | [0, 0, 0] | 131 | [True, True] |
| [58](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-057.png) | test | [0, 0, 0] | [0, 0, 0] | 129 | 无计分期样品 |
| [67](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-066.png) | test | [30, 30, 30] | [0, 0, 0] | 129 | [True, True] |
| [69](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-068.png) | test | [30, 30, 30] | [0, 0, 0] | 128 | [True, True] |
| [70](../../model_runs/20261210-DS41-challenge-batch2/trials/03-SF-016-r01/frame-069.png) | submit | [30, 30, 30] | [0, 0, 0] | 128 | [True, True] |

首次实际试车通过出现在第39次动作，自首次observe起366.2秒。最终共70次动作、进程墙钟706.4秒，后续包含优化、验证与提交，不能全部算作达到首次通过所必需。

[完整重放证据](SF-016-trace-evidence.json)。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。

## SF-017

正式提交：False；真实非空冷试车0次，其中0次通过。

| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |
|---:|---|---|---|---:|---|

本条没有真实非空冷试车，不能据此判断完整方案的正确率。

[完整重放证据](SF-017-trace-evidence.json)。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。

## SF-018

正式提交：True；真实非空冷试车15次，其中1次通过。

| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |
|---:|---|---|---|---:|---|
| [25](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-024.png) | test | [10, 10, 10] | [30, 30, 30] | 129 | [False, False, False] |
| [27](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-026.png) | test | [30, 30, 30] | [30, 30, 30] | 135 | [False, False, True] |
| [48](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-047.png) | test | [0, 0, 0] | [30, 30, 30] | 134 | [False, False, True] |
| [51](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-050.png) | test | [0, 0, 0] | [30, 30, 30] | 135 | [False, False, False] |
| [53](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-052.png) | test | [0, 0, 0] | [30, 30, 30] | 136 | [False, False, False] |
| [55](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-054.png) | test | [0, 0, 0] | [30, 30, 30] | 137 | [False, False, False] |
| [58](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-057.png) | test | [0, 0, 0] | [30, 30, 30] | 133 | [True, True, False] |
| [60](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-059.png) | test | [0, 0, 0] | [30, 30, 30] | 134 | [False, False, False] |
| [62](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-061.png) | test | [0, 0, 0] | [30, 30, 30] | 135 | [False, False, False] |
| [64](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-063.png) | test | [0, 0, 0] | [30, 30, 30] | 136 | [False, False, False] |
| [72](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-071.png) | test | [0, 0, 0] | [30, 30, 30] | 135 | [False, False, False] |
| [74](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-073.png) | test | [0, 0, 0] | [30, 30, 30] | 135 | [False, False, True] |
| [76](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-075.png) | test | [0, 0, 0] | [30, 30, 30] | 135 | [False, False, True] |
| [95](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-094.png) | test | [30, 30, 30] | [0, 0, 0] | 133 | [True, True, True] |
| [97](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-096.png) | test | [60, 60, 60] | [0, 0, 0] | 134 | [True, True, True] |
| [98](../../model_runs/20261210-DS41-challenge-batch2/trials/05-SF-018-r01/frame-097.png) | submit | [60, 60, 60] | [0, 0, 0] | 134 | [True, True, True] |

首次实际试车通过出现在第97次动作，自首次observe起573.3秒。最终共98次动作、进程墙钟588.5秒，后续包含优化、验证与提交，不能全部算作达到首次通过所必需。

[完整重放证据](SF-018-trace-evidence.json)。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。

## SF-019

正式提交：True；真实非空冷试车5次，其中1次通过。

| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |
|---:|---|---|---|---:|---|
| [22](../../model_runs/20261210-DS41-challenge-batch2/trials/06-SF-019-r01/frame-021.png) | test | [0, 0, 0] | [0, 0, 0] | 152 | 无计分期样品 |
| [34](../../model_runs/20261210-DS41-challenge-batch2/trials/06-SF-019-r01/frame-033.png) | test | [0, 0, 0] | [0, 0, 0] | 152 | 无计分期样品 |
| [51](../../model_runs/20261210-DS41-challenge-batch2/trials/06-SF-019-r01/frame-050.png) | test | [0, 0, 0] | [0, 0, 0] | 151 | 无计分期样品 |
| [55](../../model_runs/20261210-DS41-challenge-batch2/trials/06-SF-019-r01/frame-054.png) | test | [0, 0, 0] | [30, 30, 30] | 153 | [True, True, False] |
| [61](../../model_runs/20261210-DS41-challenge-batch2/trials/06-SF-019-r01/frame-060.png) | test | [30, 30, 30] | [0, 0, 0] | 154 | [True, True, True] |
| [62](../../model_runs/20261210-DS41-challenge-batch2/trials/06-SF-019-r01/frame-061.png) | submit | [30, 30, 30] | [0, 0, 0] | 154 | [True, True, True] |

首次实际试车通过出现在第61次动作，自首次observe起348.2秒。最终共62次动作、进程墙钟371.9秒，后续包含优化、验证与提交，不能全部算作达到首次通过所必需。

[完整重放证据](SF-019-trace-evidence.json)。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。

## SF-020

正式提交：True；真实非空冷试车9次，其中1次通过。

| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |
|---:|---|---|---|---:|---|
| [16](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-015.png) | test | [0, 0, 0] | [10, 10, 10] | 158 | [False, False, False, False] |
| [34](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-033.png) | test | [0, 0, 0] | [0, 0, 0] | 169 | 无计分期样品 |
| [46](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-045.png) | test | [0, 0, 0] | [30, 30, 30] | 170 | [False, False, False, False] |
| [58](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-057.png) | test | [0, 0, 0] | [30, 30, 30] | 170 | [False, False, False, False] |
| [70](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-069.png) | test | [0, 0, 0] | [30, 30, 30] | 170 | [False, False, False, False] |
| [72](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-071.png) | test | [0, 0, 0] | [30, 30, 30] | 170 | [False, False, False, False] |
| [76](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-075.png) | test | [0, 0, 0] | [30, 30, 30] | 170 | [False, False, False, False] |
| [79](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-078.png) | test | [0, 0, 0] | [30, 30, 30] | 171 | [False, True, True, False] |
| [81](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-080.png) | test | [30, 30, 30] | [0, 0, 0] | 171 | [True, True, True, True] |
| [82](../../model_runs/20261210-DS41-challenge-batch2/trials/07-SF-020-r01/frame-081.png) | submit | [30, 30, 30] | [0, 0, 0] | 171 | [True, True, True, True] |

首次实际试车通过出现在第81次动作，自首次observe起571.6秒。最终共82次动作、进程墙钟588.2秒，后续包含优化、验证与提交，不能全部算作达到首次通过所必需。

[完整重放证据](SF-020-trace-evidence.json)。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。

