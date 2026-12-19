# SF-029 至 SF-040 逐题难度与验收

2026-12-19 · [完整题单](../README.md#题目目录) · [初始画面](../tasks/README.md) · [离线验收数据](offline-results.json)

两批共 12 题全部纳入主测。[PR #3](https://github.com/greenhandjack/shape-factory-bench/pull/3) 使用 SF-029 至 SF-034，快捷键 T 至 Y。[PR #4](https://github.com/greenhandjack/shape-factory-bench/pull/4) 的 6 道开发题通过验收后顺延为 SF-035 至 SF-040，快捷键 Z1 至 Z6。旧记录按来源、原编号和英文关卡名一起核对。

## 逐题预估

[设计等级](guide.md)按决策类型划分。下表另估计熟悉基础操作的多模态 Agent 在首次接触题目时的求解难度，考虑需要同时追踪的关系、能否分步试错、换单后还剩多少调整空间。五档从 1 到 5 依次为很低、较低、中等、较高、很高。分值仅用于安排测试，尚无本批统一模型的通过率数据。

表中题名链接到出题方验收用例，包含解法。正例和反例按模拟器判定计数。产量均指单个 60 拍计分窗，换单题展示第二单。

| 主线编号 | 来源与原号 | 题目 | 等级 | 预估 | 正例 / 反例 | 关键难点和可复核证据 |
| --- | --- | --- | --- | ---: | ---: | --- |
| SF-029 | #3 · 029 | [叠后裁边](../tasks/stack-then-trim/validation.json) | L3 | 3 | 1 / 2 | 两层需分开染色，裁切可以共用。参考布局正好用完 22 点。对调两种颜色后仍交付 10 件，却全部是错品。 |
| SF-030 | #3 · 030 | [双裁定位](../tasks/double-cut-quadrant/validation.json) | L3 | 4 | 1 / 3 | 两路分别提取单个象限再拼合，需连续追踪旋转后的坐标。少一次裁切会交付 10 件错品，漏掉末次旋转则完全断流。 |
| SF-031 | #3 · 031 | [三线涂装技改](../tasks/three-lane-paint-upgrade/validation.json) | L2 | 2 | 1 / 3 | 三条线独立，可以逐条比较供料和加工上限。三种提速结果为 50、40、30 件。选对工位但预测有误仍未通过。 |
| SF-032 | #3 · 032 | [走廊换型](../tasks/corridor-retool/validation.json) | L4 | 2 | 1 / 2 | 需等首单验收后读新图。走廊内三处工位都允许更换，几乎无须预留工位。颠倒裁切与旋转顺序会交付 10 件错品。 |
| SF-033 | #3 · 033 | [双线瓶颈提速](../tasks/bottleneck-boost/validation.json) | L2 | 2 | 1 / 3 | 两处看似同速，只有一处值得提速。改南线只从 20 件增至 25 件，改西线可达 40 件。允许试车比较。 |
| SF-034 | #3 · 034 | [单点提速](../tasks/single-paint-boost/validation.json) | L2 | 1 | 1 / 2 | 只有一条线和一个慢工位。保留蓝色提速可从 10 件增至 30 件，错换高速青漆会得到 30 件错品。适合检查维修说明与复测。 |
| SF-035 | #4 · 029 | [双模混检](../tasks/twin-mold-audit/validation.json) | L3 | 4 | 1 / 9 | 共享交付口混合了两条线的结果。修好东线后错品清零，但每窗仅 40 件，仍需找到西线的独立瓶颈才能达到 55 件。 |
| SF-036 | #4 · 030 | [三站联装](../tasks/three-stack-limit/validation.json) | L3 | 3 | 1 / 5 | 叠层要等待两路来料，提速收益受配套工序限制。三种方案实际为 30、50、35 件，不能直接把单机增量加到总产量上。 |
| SF-037 | #4 · 031 | [共口争料](../tasks/inlet-tiebreak/validation.json) | L3 | 4 | 1 / 5 | 同拍争用会改变进入共用工位的原料种类。选择 B 即使预测全对且交付 42 件合格品，仍会混入 10 件错品。提交前不能试装。 |
| SF-038 | #4 · 032 | [三层模具换单](../tasks/triple-die-change/validation.json) | L4 | 4 | 2 / 6 | 换单只能改两格，必须找出哪些层能共用一次整体旋转，哪些需单独换色。普通蓝漆可做对形状，却只交付 10 件，需达到 30 件。 |
| SF-039 | #4 · 033 | [错峰接驳](../tasks/staggered-feeds/validation.json) | L4 | 5 | 2 / 12 | 多路原料都有断供期，还要在首单留出换料路径。少一格缓存得到 30、29、30 件。分开转向可达标，但要改 5 格，超过上限 4 格。 |
| SF-040 | #4 · 034 | [脉冲调机](../tasks/burst-retool/validation.json) | L4 | 5 | 4 / 12 | 两个车间的到货批次、缓存和加工延迟共同决定分窗交付。38、41、38 件合计 117，仍有两窗低于 39 件。四个合格方案还可比较成本与产量。 |

SF-031、033 按独立支路的单点干预归到 L2。相比之下，SF-036 的提速效果取决于另一侧供料，SF-037 的共享入口还会改变产品组成，两题保留 L3。SF-032 可以作为换单流程的对照。若它通过而 SF-039、040 失败，优先查看首单布局、供料空档和改格记录，再判断失败原因。

## 验收与复核

| 来源 | 题数 | 参考方案通过 | 反例按预期未通过 |
| --- | ---: | ---: | ---: |
| [#3 · 7bdeced](https://github.com/greenhandjack/shape-factory-bench/commit/7bdeced5e12665b3b78410b90458431a0a1c0581) | 6 | 6 / 6 | 15 / 15 |
| [#4 · a105044](https://github.com/greenhandjack/shape-factory-bench/commit/a10504494d49de9713d069633d35ba57a3e6b5eb) | 6 | 11 / 11 | 49 / 49 |
| 合计 | 12 | 17 / 17 | 64 / 64 |

1. 每道题独立加载模拟器，对照 `validation.json` 逐步执行，检查回执、最终评分和动作重放。另用正式 MCP 接口回放全部 17 组参考方案，核对初始 PNG、工具参数、日志和评分。
2. SF-033、034、035 的正例表示产线达标。实际参测时按[维修核对依据](../tasks/REPAIR_ANSWER_KEYS.md)人工评阅说明，未评时整题待定，四项全中才严格通过。
3. SF-039、040 使用主线的分窗供料和换单接口。首单必须通过 `commission`，第二单独立验收产量、质量及相对首单布局的改动数。两单之间的设备布局可以调整，每次验收时保持固定。

在仓库根目录运行以下命令可核对来源、逐题验收和回归测试。

```sh
python evaluation/scorecard.py list --source-pr 3
python evaluation/scorecard.py list --source-pr 4
python evaluation/verify_suite.py --json
python -m unittest discover -v
```
