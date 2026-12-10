# DS4.1 过程案例：错误与恢复

此文件只整理已经结束的用例，不代替当前整轮进度；数据由各用例冻结评测器重放，未反馈给测试中的模型。

## SF-002：工具参数与单设备任务

实际动作包含字符串坐标、同时增加多台设备以及先放传送带进行检查。格式或位置不合法的原子编辑被拒绝后，模型曾反复重置。最后仅在(7,5)放cut N，试车和正式提交通过，共17动作、73秒。拒绝原因与模型实际理解不能混为一谈；这里只陈述请求和回执。

## SF-007：试车反馈与最终恢复

最终passed，66动作、487.0秒、成本57。

| 动作 | 图像 | 正确品/窗口 | 错品/窗口 | 成本 | 通过 |
|---:|---|---|---|---:|---|
| 14 | [frame-014.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-014.png) | [0, 0, 0] | [0, 0, 0] | 10 | False |
| 17 | [frame-017.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-017.png) | [0, 0, 0] | [10, 10, 10] | 43 | False |
| 22 | [frame-022.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-022.png) | [0, 0, 0] | [10, 10, 10] | 42 | False |
| 26 | [frame-026.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-026.png) | [0, 0, 0] | [10, 10, 10] | 46 | False |
| 30 | [frame-030.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-030.png) | [0, 0, 0] | [10, 10, 10] | 43 | False |
| 34 | [frame-034.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-034.png) | [0, 0, 0] | [10, 10, 10] | 42 | False |
| 36 | [frame-036.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-036.png) | [0, 0, 0] | [10, 10, 10] | 44 | False |
| 38 | [frame-038.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-038.png) | [0, 0, 0] | [10, 10, 10] | 45 | False |
| 40 | [frame-040.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-040.png) | [0, 0, 0] | [10, 10, 10] | 40 | False |
| 42 | [frame-042.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-042.png) | [0, 0, 0] | [10, 10, 10] | 45 | False |
| 47 | [frame-047.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-047.png) | [0, 0, 0] | [10, 10, 10] | 43 | False |
| 52 | [frame-052.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-052.png) | [0, 0, 0] | [10, 10, 10] | 47 | False |
| 54 | [frame-054.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-054.png) | [10, 10, 10] | [0, 0, 0] | 48 | True |
| 56 | [frame-056.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-056.png) | [30, 30, 30] | [0, 0, 0] | 60 | True |
| 58 | [frame-058.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-058.png) | [0, 0, 0] | [0, 0, 0] | 58 | False |
| 60 | [frame-060.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-060.png) | [30, 30, 30] | [0, 0, 0] | 58 | True |
| 62 | [frame-062.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/frame-062.png) | [30, 30, 30] | [0, 0, 0] | 57 | True |

## SF-008：试车反馈与最终恢复

最终passed，34动作、386.5秒、成本112。

| 动作 | 图像 | 正确品/窗口 | 错品/窗口 | 成本 | 通过 |
|---:|---|---|---|---:|---|
| 11 | [frame-011.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-011.png) | [0, 0, 0] | [0, 0, 0] | 0 | False |
| 15 | [frame-015.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-015.png) | [0, 0, 0] | [60, 60, 60] | 3 | False |
| 18 | [frame-018.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-018.png) | [0, 0, 0] | [10, 10, 10] | 7 | False |
| 21 | [frame-021.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-021.png) | [0, 0, 0] | [10, 10, 10] | 79 | False |
| 24 | [frame-024.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-024.png) | [0, 0, 0] | [10, 10, 10] | 80 | False |
| 27 | [frame-027.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-027.png) | [10, 10, 10] | [0, 0, 0] | 80 | True |
| 30 | [frame-030.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-030.png) | [10, 10, 10] | [0, 0, 0] | 76 | True |
| 32 | [frame-032.png](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/frame-032.png) | [30, 30, 30] | [0, 0, 0] | 112 | True |

SF-007多次形成稳定错品产出，最终修正到每窗30件正确品；SF-008从空布局或原料直送、错误加工的布局逐步恢复到合格的三层产线。最终成功不应抹掉中间错误，过程错误也不应被写成最终失败。

基础题的“首次合法放置通过”是首个合法建造动作后布局的客观验收指标，其中可能包含主动探测；不应直接解释为模型第一次完整方案的正确率。

## SF-009：预算耗尽与部分正确

本条实际执行74次动作，达到900秒时限后没有正式提交。最后记录的冷试车仍为三窗0正确/10错品。宿主对超时后的布局单独复判，成本124、后两层与目标吻合、前两层仍不符；这些是离线分析，不是模型正式得分，也没有替模型提交。原始结果、74帧和最后布局保持原样。

[离线复判JSON](SF009-offline-recheck.json)记录了逐层一致性。一次短请求可正常返回只说明当时短请求通路可用，不能独立断定四层长请求等待的全部原因。
