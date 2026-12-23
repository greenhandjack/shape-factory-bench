# 运行与复盘

[原始测试协议](protocol-v1.md)保留首批冻结题单。12 月 21 日的[增补批次](../results/astra-xsq/REPORT.md)沿用同一协议，以 `3612ba6` 的关卡和工具定义加入 SF-041 至 046。两批配置、逐步图像摘要与结果分开归档。[完整索引](../results/README.md)按题号汇总。以下命令均在仓库根目录运行，使用 Python 3.14、Pillow 12.2.0，输出目录与代码分离。每种配置使用一个新目录。仅将工厂工具和公开任务输入交给模型。

## 当前默认 50 题

当前版本 `factoryreason-50-v1.2` 默认覆盖 47 道主测和 3 道校准，包含已转正的 `shift-dispatch-v4-rebook`，历史 V3 不计入默认题单。以下运行命令使用新目录；已有 Astra 两批的冻结题单与归档不改写。

## Codex

本次模型为 `gpt-6-astra`，Codex CLI 0.179.0-alpha.5.1，High，官方账户登录。独立临时配置沿用本机 CLI 登录，不读取既有工作目录、历史或仓库指令。模型服务可联网，受测模型没有网页、终端或外部文件工具。若要发起新一轮真实调用，使用新目录。

```powershell
python -X utf8 -B text_batch.py ../factory_results/new-run --model gpt-6-astra --jobs 4 --group active
```

`--group active` 为正式默认 50 题；`--group numbered` 为全部 52 道 SF 编号题（含 3 道诊断，不含独立调度）。`--group historical` 单列两个调度版本作对照，兼容旧名 `--group candidates`；`--group all` 包含编号题与两版调度，标识去重。仅跑新增六题时，将上述分组改为 `--group xsq`。单题可用 `python -X utf8 -B text_codex.py SF-039 ../factory_results/single/SF-039/01 --model gpt-6-astra --parallel 1`。批次同一路径续跑时跳过已经提交、主动结束或用尽预算的有效会话。运行前确认没有旧队列同时写入这一目录。

## 其他多模态 Agent

1. 在宿主端准备 `agent.json`，填入确切的 `agent`、`model`、`reasoning`、`temperature`、`provider` 和运行参数。不要写入密钥。另存框架版本、工具权限与隔离检查结果。只有确认了空会话、工具白名单及模型回执，才可将 `isolation_verified` 置为 true。
2. 使用下列第一条命令的标准输出作为唯一公开任务输入。第二条命令是注册给框架的 stdio MCP 服务，须按题从新进程启动。使用绝对路径注册，目录必须是宿主端的新路径。客户端只允许 factory，直接传递工具返回的图片和回执。

```powershell
python -X utf8 -B text_mcp.py prompt SF-039
python -X utf8 -B text_mcp.py serve SF-039 --folder ../factory_results/other/SF-039/01 --config ../agent.json
```

3. 客户端在发送题面时开始计时，1800 秒时结束尝试。正常关闭 MCP 的标准输入，让服务写出复判结果。服务从启动开始额外保护工具调用时限，客户端应在发题时同步启动。禁用客户端的截图、会话回放与图片编码存档。服务只知道工厂调用，框架层须另接入公开发言、最后答复、实际起止、异常及用量。若框架不能提供某项数据，保留缺测，避免用 MCP 进程寿命代替模型运行时间。
4. 自定义 API 可直接复用 [Recorder](../text_session.py)。新建后调用 `start(config)`，发送 `public_input(log.game)` 及 `log.game.tool`。每次调用 `log.call(request, call_id)` 得到回执和内存 PNG 编码。发送模型前保留图片类型。公开发言用 `log.event("message", phase=..., text=...)`，累计用量写入 `log.usage`。调用 `log.finish(...)` 后按相同规则核验。只向模型返回工具原始结果，宿主端生成的复盘说明不随工具发出。

## 离线核对

历史 Astra 两批及修复前的 `factoryreason-50-v1` 记录由 `text_session.py` 自动选用[已固定摘要的历史源码快照](replay-snapshots/README.md)，在临时目录逐动作复核，结束后清理；重放无需联网。Astra 同时恢复当时 Pillow 内嵌 Aileron 的字体回退条件。当前实验不使用这些旧代码或历史字体设置。源码快照、题面、工具、图片摘要或最终状态不符时仍报错，不能通过改写记录消除不一致。

只读核验已发布的任一题可直接运行 `python -X utf8 -B text_session.py SF-042 results/astra-xsq/SF-042/01`。若需整批重建报告，先将 `results/astra-v1` 或 `results/astra-xsq` 复制到仓库外，再操作该副本。增补批次不运行 `audit_shifts.py`。

以下离线命令依次执行单题重放、维修单格回退、双票调度独立验收、整轮复判、证据完整性检查和回归测试。整轮复核需等测试完成后再运行。跨机器若只有图片摘要不同，先核对操作系统、字体、Python 与 Pillow，再检查截图对应的数值和状态。结果写入相应运行目录。

```powershell
python -X utf8 -B text_session.py SF-039 ../factory_results/astra-v1/SF-039/01
python -X utf8 -B review_repairs.py ../factory_results/astra-v1
python -X utf8 -B audit_shifts.py ../factory_results/astra-v1
python -X utf8 -B text_report.py ../factory_results/astra-v1 --audit
python -X utf8 -B text_audit.py ../factory_results/astra-v1
python -X utf8 -B -m unittest discover
```

| 文件 | 用途 |
| --- | --- |
| REPORT.md、results.csv、summary.json | 分组结果、逐题指标和文本轨迹入口 |
| plan.json、batch.jsonl | 测试范围、分组、队列运行情况。首次单题接入的时间在该题 config.json 和 events.jsonl 内 |
| active.json、official.json | 本批默认题的评分清单及逐题评分结果 |
| REPAIRS.md、repair-controls.json | 每项维修提交的原文、试车与单格回退结果 |
| audit.json、checksums.txt | 会话、工具与用量检查，文本文件的 SHA-256 清单 |
| 每题的 trace.txt | 依时间排列的公开发言、动作、工具回执、复盘状态、最终输出和用量 |
| 每题的 actions.jsonl、events.jsonl | 机器可读动作和对应时间线，使用 call_id 和 seq 对齐 |
| 每题的 rules.md、tool.json、config.json | 完整公开输入、工具定义、版本、参数和摘要 |
| 每题的 result.json、blueprint.json 或 shipments.json | 最终分数、调用和用量、复判状态及布局或发货数据 |

## 指标口径

- 所有题按 `automatic-contract-v1` 评分：正式提交且客观合同通过即通过。`automatic_pass`、兼容字段 `strict_pass` 和 `machine_pass` 一致；诊断说明可选、不计分。历史记录在独立副本重新评分，原始轨迹、评分和报告保持不变。
- `edits` 是 edit 请求数，`edit_rows` 是请求涉及的操作行数，包含被拒的批次。实际生效的格子变化见动作文件中的 `host.delta`。换单和维修用 `changed` 报告最终差异。
- `first_test` 指第一次有效冷启动试车是否达标。技改的试车只测原线。换单题的 `first_order` 为首单正式验收，`good` 和 `wrong` 为最终验收。调度班次使用自己的发运合同。
- `elapsed` 为发题至会话结束时间，`to_submit` 为发题至有效提交时间，均为秒。并行运行的耗时不能相加当作批次历时。`tool_ms` 仅为宿主处理工具的时间。
- 用量取 CLI 最后上报的累计计数。输入含重复上下文和缓存，输出含推理子项。上下文长度、累计用量、提供方计费是三个不同指标。每次实际发出的观察请求都计次，重连提示单列。
- `initial_observes` 为开场直至首次其他操作前连续 observe 数量，`repeated_initial` 只统计这段中图像摘要重复的次数。它可用于考察交互成本，不能直接证明模型看不懂图。
