# 原创场景扩题

这里保存从SF-011开始的新场景，不复用原版Shapez的订单。标准设备和模拟规则沿用现有工厂；每题的地图、订单与约束单独设计。

| 题目 | 机制 | 相较已有题的新增要求 |
|---|---|---|
| [SF-011 狭道绕行](dogleg-delivery/task.md) | 障碍路线规划 | 从一台转弯设备扩展到穿越唯一通道的连续布线，并保持非对称零件朝向 |
| [SF-012 底部取样](lower-half-sample/task.md) | 非交换加工顺序 | 从单次切割扩展到选取原始下半部，需追踪旋转、固定轴裁切及朝向恢复 |
| [SF-013 涂装节拍](shared-paint-capacity/task.md) | 工序共享与资源取舍 | 预算内同时满足质量和高产量，普通涂装的正确品也不能通过整批验收 |

每题目录包含公开题面task.md、宿主场景level.json和私有验收样例validation.json。后者保存参考布局、期望结果与两个合法反例，不提供给参测模型。验收器按实际产物评分，允许不同的正确布局，不按参考解坐标匹配答案。

新增题登记在catalog.json和根目录task_ids.json；source_files会将资源纳入每次运行快照。不要把规划中的题目提前登记为可运行题。[50题路线](../ROADMAP.md)

[本批设计依据与反例核对](QUALITY.md)解释各题与既有题的差异、资源下界及已知限制。

```sh
python -B benchmark.py verify --levels SF-011 SF-012 SF-013
python -B tasks/preview.py --output reports/my-new-task-previews
python -B provider_benchmark.py --profile deepseek-v4.1-flash --levels SF-011 SF-012 SF-013 --protocol baseline --out model_runs/new-batch
```

preview输出含公开初始图和宿主参考/反例图，属于离线验收证据，不是模型实际运行轨迹。每次使用新输出目录，避免覆盖证据。基线及验证状态见[首批报告](../reports/20261210-expansion-batch1/RESULTS.md)。

## 第二批挑战候选

已新增SF-014—020，共4道建造和3道受限维修，详见[机制与公开题面索引](CHALLENGE_BATCH2.md)及[第二批实测报告](../reports/20261210-challenge-batch2/RESULTS.md)。整体登记20题，尚未完成50题目标。维修任务由catalog的mode=repair注册，复用相同模拟规则并开放diagnosis提交字段；新任务不改写旧运行的冻结快照。
