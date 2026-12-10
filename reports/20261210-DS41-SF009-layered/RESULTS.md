# DS4.1 四层题分层方法复测

本报告比较原 SF-009 单次基线和独立分层提示复测。请求配置均为 deepseek-v4.1-flash / high / 900秒；原全题基线的9/10成绩保持原样。

| 条件 | 正式提交 | 自动验收 | 动作 | 秒 | 检查次数 | 拒绝 |
|---|---|---|---:|---:|---:|---:|
| [历史baseline](../../model_runs/20261210-DS41-full-baseline-v2/trials/09-SF-009-r01/replay.html) | 否 | 超时未提交 | 74 | 900.6 | 47 | 0 |
| [layered复测](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/replay.html) | 否 | 超时未提交 | 60 | 900.4 | 12 | 13 |

本次分层提示未带来验收改善：两次尝试均超时未提交。检查次数由47降到12，但拒绝由0增至13，实际冷试车由3次增至9次，九次均为每窗0正确/10错品；不能把动作减少解释为效率提升。最后一次编辑后未再试车，宿主对最终布局复判无交货，不把缺少样品写成四层全部错误。

分层提示增加固定象限核对、子件验证、输入口与层序检查及通过后及时提交；不含目标编码、坐标和参考布局。参测模型只获得公开题面与factory图片。

两份轨迹共核验134帧，逐帧重放通过。原基线result.json与actions.jsonl的SHA-256保持一致。
固定条件核对：{"model": true, "effort": true, "provider": true, "codex_version": true, "python": true, "pillow": true, "timeout_seconds": true, "evaluator_hashes": true}；完整运行器快照变化文件：model_benchmark.py。

| 条件 | 正式合格品/窗口 | 正式错品/窗口 | 最终样品逐层匹配（宿主复判） | 最长动作间隔/秒 |
|---|---|---|---|---:|
| baseline | 未提交 | 未提交 | [False, False, True, True] | 445.7 |
| layered | 未提交 | 未提交 | 无交货样品 | 308.0 |

未提交时正式分数保持null，离线重算仅用于分析。动作间隔不能独立解释远端推理或网络耗时。

| 条件 | 动作序号（从1开始） | 实际试车/提交 | 正确品/窗口 | 错品/窗口 | 成本 |
|---|---:|---|---|---|---:|
| baseline | [25](../../model_runs/20261210-DS41-full-baseline-v2/trials/09-SF-009-r01/frame-024.png) | test | [0, 0, 0] | [10, 10, 10] | 129 |
| baseline | [56](../../model_runs/20261210-DS41-full-baseline-v2/trials/09-SF-009-r01/frame-055.png) | test | [0, 0, 0] | [10, 10, 10] | 128 |
| baseline | [70](../../model_runs/20261210-DS41-full-baseline-v2/trials/09-SF-009-r01/frame-069.png) | test | [0, 0, 0] | [10, 10, 10] | 124 |
| layered | [39](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-038.png) | test | [0, 0, 0] | [10, 10, 10] | 89 |
| layered | [41](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-040.png) | test | [0, 0, 0] | [10, 10, 10] | 91 |
| layered | [43](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-042.png) | test | [0, 0, 0] | [10, 10, 10] | 92 |
| layered | [47](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-046.png) | test | [0, 0, 0] | [10, 10, 10] | 98 |
| layered | [50](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-049.png) | test | [0, 0, 0] | [10, 10, 10] | 99 |
| layered | [52](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-051.png) | test | [0, 0, 0] | [10, 10, 10] | 100 |
| layered | [54](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-053.png) | test | [0, 0, 0] | [10, 10, 10] | 101 |
| layered | [57](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-056.png) | test | [0, 0, 0] | [10, 10, 10] | 98 |
| layered | [59](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/frame-058.png) | test | [0, 0, 0] | [10, 10, 10] | 114 |

每种条件仅一次且采用历史基线。结果描述本次尝试，不能确认方法具有稳定优势，也不能把差异全部归因于提示。原始失败没有被覆盖；本次没有追加隐藏重试或延长预算。

31项回归测试通过（13.483秒）。全局模型配置核对：保持不变。

- [试验设计](DESIGN.md)
- [结构化结果](results.json)
- [逐帧审计](audit/audit.md)
- [提供方核对](provider-route.json)
- [完整方法提示](../../model_runs/20261210-DS41-SF009-layered/trials/01-SF-009-r01/prompt.txt)
- [原全题结果](../20261210-DS41/RESULTS.md)
