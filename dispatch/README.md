# 北港工厂换班调度

[单闸工单](order.md) · [双闸工单](v2-order.md) · [连续供货工单](v3-order.md)

当前正式 L4 主测为[联检改期版](../candidate_v4/v4-rebook-order.md)。运行 `python play.py --level shift-dispatch-v4-rebook` 试玩。v1 到 v3 保留为历史版本，各版不重复计数。[Astra 分版记录](../results/astra-v1/REPORT.md)

v3 冷试车按三个窗口各有产出且零错品显示判定，旧存档保留原显示。

从仓库根目录运行。使用项目的 Python 和 Pillow。离线校验不需要模型账号。

```powershell
python dispatch/check.py
python dispatch/check_lanes.py
python dispatch/check_incident.py
```

本机已登录的 Qoder CN CLI 可分别启动独立会话，用 `v1`、`v2` 或 `v3` 选择题目。

```powershell
python dispatch/pilot.py v2 --cli ../runtime/qoder-cn-bench/node_modules/@qodercn-ai/qoderclicn/bundle/qoderclicn.js
```

使用本机已登录的 Codex CLI 可对第三版运行相同工厂接口。该命令创建独立的空会话，默认模型为 `gpt-6-astra`，推理强度为 high；结果保存在 `codex_runs/shift-dispatch-v3/`。

```powershell
python dispatch/codex_run.py v3
```

模型通过 MCP 操作工厂；每次操作返回 PNG，签发通知另附文字。工作目录为空。运行器在 `qoder_runs/shift-dispatch-v*/` 下保存工单、配置、逐步截图、动作、发运明细和评分。打开每次运行内的 `replay.html` 查看回放。`python dispatch/audit.py <运行目录>` 可重新核对实际发货。出题组使用的场景文件和评分代码保存在宿主侧。
