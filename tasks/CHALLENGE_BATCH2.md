# 七道挑战题：SF-014—020

本批参照既有复杂装配题和夜班交接题的风格，覆盖多路装配、加工顺序、空间约束与证据诊断。公开题面仅说明目标和规则；下述参考信息、反例和authoring脚本属于出题方材料，不提供给参测模型。实际难度以[真实基线](../reports/20261210-challenge-batch2/RESULTS.md)为准。

| 编号与公开题面 | 场景 | 主要评测差异 | 初始图 |
|---|---|---|---|
| [SF-014 四层交错订单](crossed-four-storey/task.md) | 8路来料，4层混形混色 | 多个互补子件和双输入装配的依赖、层序、朝向、节拍共同约束 | [查看](../reports/20261210-challenge-batch2/previews/SF-014/initial.png) |
| [SF-015 共轴三层订单](coaxial-three-storey/task.md) | 3路非对称来料，3层局部图形 | 多层加工与预算耦合，逐支路处理和整体处理的成本不同 | [查看](../reports/20261210-challenge-batch2/previews/SF-015/initial.png) |
| [SF-016 双色稀疏叠片](diagonal-lattice/task.md) | 4路完整原料，2层稀疏零件 | 单象限提取、对角配对、异色染色与跨支路朝向追踪 | [查看](../reports/20261210-challenge-batch2/previews/SF-016/initial.png) |
| [SF-017 双闸道装配](two-gate-assembly/task.md) | 4路来料，2个单格通道，2层混色 | 空间汇流、双输入接法与层序相互影响，不能只解出加工配方 | [查看](../reports/20261210-challenge-batch2/previews/SF-017/initial.png) |
| [SF-018 裁切线交接](handover-after-trimming/task.md) | 双线交货，3层订单，最多改3格 | 错品、慢支路及后加工的交互；质量修好仍可能产能不达标 | [查看](../reports/20261210-challenge-batch2/previews/SF-018/initial.png) |
| [SF-019 停线后的第二个故障](masked-assembly-jam/task.md) | 5路来料，3层订单，最多改4格 | 上游堵塞掩盖后续颜色与姿态问题，必须验证修复后的完整产品 | [查看](../reports/20261210-challenge-batch2/previews/SF-019/initial.png) |
| [SF-020 四层产线验收](four-storey-rate-audit/task.md) | 8路来料，4层订单，最多改5格 | 多处颜色、整体朝向和两个瓶颈相互掩盖，要求局部修复与整批验证 | [查看](../reports/20261210-challenge-batch2/previews/SF-020/initial.png) |

## 验收依据

7份参考产线均在正常编辑规则、实际预算和最终改动约束下通过全部计分窗口；允许参考布局之外的解。4道建造题各配慢但正确、形状/颜色错误、装配断流三类合法反例。3道维修题分别检查7、15、31个不完整修复组合，并记录预期正确品和错品数。

维修题的反例区别故障原因：SF-018仅修复质量时每窗40件、低于50件门槛，仅修复速度时仍混有30件错品；SF-019先处理堵塞后才可能观察到后续错品；SF-020仅修颜色和朝向后仍每窗10件，不达25件门槛。这些是宿主因果核验，不是模型跑测结果。

[维修题标准解的因果核对依据](REPAIR_ANSWER_KEYS.md)属于出题方材料，不进入参测模型的题面；人工评分仍须根据真实模型轨迹填写。

## 来源、相关性与限制

地图、订单、参考线路和故障设置为本项目编写，沿用既有工厂机制。SF-019复用SF-016的子装配并增加第三层、故障存档和维修约束；SF-020复用SF-014的装配拓扑，并增加整体变换和受限维修。它们是明确披露的配对任务，不能当成七种互不相关的新游戏机制。独立模型试验不共享上下文。

本批采用与既有DS4.1实验相同的900秒单题上限，不按某次模型结果反向改题。通过与失败都保留；预设为挑战候选不代表模型必然失败。维修说明的语义质量需要另外人工评阅。

```sh
python -B benchmark.py verify --levels SF-014 SF-015 SF-016 SF-017 SF-018 SF-019 SF-020
python play.py --level SF-014
```

公开规则、资源、参考布局与反例随项目打包；[authoring/challenge_batch2.py](../authoring/challenge_batch2.py)记录出题构造，拒绝覆盖已有题，避免重跑脚本改写既有基线。
