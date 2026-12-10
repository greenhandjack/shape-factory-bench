# 全题验证、证据审计与后续评测

需要 Python 3.10+ 和 Pillow，无新增第三方依赖。原有关卡、订单、预算、评分阈值和已保存的实验记录保留。下面的验证与审计命令不调用模型，不产生新的模型通过率。

## 全部题目离线验收

```sh
python -B benchmark.py verify --output reports/validation
python -B benchmark.py verify --exhaustive --output reports/exhaustive
python -B -m unittest test_factory test_reliability -v
```

每题在独立子进程中加载，避免 `FACTORY_LESSON` 和 Python 模块缓存使不同题目混用配置。

- 六道基础题重算参考解；`--exhaustive` 进一步枚举全部合法单设备布局并检查唯一解。
- 综合题和两道高级题重算普通/快速参考线，并检查错误加工反例。
- 维修题重算 13 种修复组合、替代解、支路隔离及改动边界，对照归档数值。
- 原创场景题从 tasks/ 各题的validation.json重算参考布局与两个合法反例，核对预先记录的产量、错品和成本。SF-011—013分别覆盖障碍布线、非交换几何加工和预算内的产能选择。
- 全部题目检查空布局不能通过、冷试车不改变现场以及 reset 恢复初始状态。

输出 `verify.json` 和 `verify.md`。任何核验失败都会返回非零退出码。只核验部分题目可加 `--levels SF-001 SF-010`，报告按实际核验数量显示。`repairs/shift-change/verify.py --no-write` 也可单独运行维修验收，不重建原始截图。

## 模型运行目录与续跑

```sh
python mcode_factory_mcp.py runs/my-repair-attempt SF-010
```

每次独立模型尝试使用新目录。工具仍只返回通用回执和 PNG，不把内部得分、参考解或布局 JSON 作为文本返回模型。

新目录包含 `manifest.json`、`snapshot/`、`actions.jsonl` 和逐动作 PNG。清单绑定题目、评测源码哈希、Python/Pillow 版本与字体；快照保存本次评测器和题面配置。目录内进程锁在进程退出时由操作系统释放，锁文件本身可以保留。

同题同环境重启后会核对快照、重新执行日志并比对原截图，接着使用下一个截图序号。已提交会话保持关闭。串题、评测源码/环境变化、证据缺失、截图被改、第二个控制进程或已有同名截图都会阻止写入。写盘失败时不提交内存状态，遗留的孤立文件应人工检查，不能覆盖后继续声称证据完整。

旧目录没有题目绑定时继续保留原样，可只读审计；新适配器拒绝自动续写它，以免追认不确定的历史环境。Pi 的 bridge 使用同一存储机制；它每次启动会重放已有轨迹，长任务优先使用常驻 MCP 进程。

## 审计一份或多份轨迹

```sh
python -B benchmark.py audit basics/runs/B01/20261209T035409469451Z --output reports/audit-basic
python -B benchmark.py audit runs/my-repair-attempt --output reports/audit-repair
python -B benchmark.py audit /path/to/attempt-a /path/to/attempt-b --output reports/comparison
```

题目优先由清单和结果中的编号/名称确定，冲突时拒绝审计。缺少元数据的单份轨迹可显式加 `--level SF-010`。重复指定同一目录会被拒绝，避免重复计数。

核验范围包括：首个 observe、全部动作回执、PNG 像素、每步独立截图、提交次数、保存得分、动作数和最终布局。存在 Pi 请求日志或 Codex 事件日志时，还会检查工具范围和图像返回证据；没有日志则明确标为工具隔离与模型身份未核验。这里核对的是日志能证明的范围，不保证外部运行器没有提供其他上下文。

有新清单的轨迹使用已核验源码快照重放。旧轨迹使用当前评测器，并在报告中保留版本未绑定的说明。PNG 压缩字节可以随 Pillow 改变，因此逐像素比较，并额外报告字节完全一致的帧数。仅尝试渲染器原字体和其原有的 Pillow 回退字体；两者都不匹配时核验失败，不能用“环境可能不同”跳过截图。

报告为 `audit.json` 和 `audit.md`，按 Agent、模型、思考强度、提示协议、提供方和绑定评测版本分别统计，避免将不同条件合并成一个成功率。重复尝试不增加覆盖题数；没有跑到的题目列为未覆盖，不算模型失败。字段 `ok` 表示证据核验成功，**不是题目通过**；业务结论在 `completion`：

| completion | 含义 |
|---|---|
| passed | 已提交，自动验收通过，且没有额外人工诊断要求 |
| failed | 已提交，自动产线验收不通过 |
| incomplete | 没有真实提交，不能作为通过结果 |
| diagnosis_pending_review | 维修产线通过，诊断内容尚待人工对照证据评阅 |

维修题自动接口只检查诊断非空。四项诊断评分仍由评阅人根据实际动作、截图和最终布局评价，工具不会通过关键词匹配伪造人工得分。

上表是轨迹审计口径。模型运行器的result.json还会保留budget_exhausted或execution_error等执行状态；例如900秒内未提交时，正式score为null，轨迹审计可通过但业务仍未完成。不能把证据完整与模型成功混为一谈。

## 渲染性能复现

```sh
python -B render_benchmark.py --output reports/render-performance.json
```

同一进程交替测试字体缓存开启/关闭，默认各 5 组、每组 8 帧，记录中位数和全部样本，并要求两种方式的 PNG 哈希一致。这是本机重复静态截图的微基准，不能外推为模型整体执行加速。

## 下一批工作

SF-010 已完成请求配置为 gpt-6.1-sol / high 的六次独立有效盲测：原提示和证据方法提示各三次，产线验收均通过，诊断人工评分仍待评阅。方法提示提高了本组样本的逐项验证覆盖，也增加操作和耗时；详见[实际结果](reports/20261210-blind-evaluation/RESULTS.md)。样本数量有限，后续可扩大重复、加入不同故障机制，并保留相同条件与全部失败记录。

已新增SF-011—020，当前20题均完成离线验收。首批三题属于基础校准；后续7题覆盖多层装配、整体加工、窄通道和受限维修，见[挑战批次报告](reports/20261210-challenge-batch2/RESULTS.md)。其余30个规划位置见[50题路线](ROADMAP.md)，尚未制作的题不计为完成。维修题的自动接口只要求diagnosis非空，语义评分另列待评。
