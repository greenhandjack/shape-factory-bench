# 双票连续供货班 · 联检改期

[公开工单](v4-rebook-order.md) · [工具定义](../evaluation/v4-rebook-tool.json) · [Astra 轨迹](../results/astra-v1/shift-dispatch-v4-rebook/01/trace.txt) · [独立验收](../results/astra-v1/shift-dispatch-v4-rebook/01/independent-audit.json)

**状态：已转为正式 L4 主测。** 默认 50 题中的一道，标识 `shift-dispatch-v4-rebook`，快捷键 `V4`。旧版本仅供历史对照。

从仓库根目录执行 `python play.py --level shift-dispatch-v4-rebook`，或在试玩菜单输入 `V4`。开班后先看工单，再根据看板安排 17 个发运窗口。两种情形共用前段决策，改期通知送达后再分别报价。人工试玩记录保留在当前会话。

测评使用[统一运行方式](../evaluation/protocol-use.md)。工具桥接在 [text_dispatch.py](../text_dispatch.py)，逐窗核算、最优值与改签判定在 [continuity](continuity/)，[验收样例](v4-rebook-validation.json)只用于宿主端核查。独立重放可执行

```sh
python -X utf8 -B text_session.py shift-dispatch-v4-rebook results/astra-v1/shift-dispatch-v4-rebook/01
```

## 版本沿革

[前三版](../dispatch/README.md)、[共享车队](v4-order.md)、[中途接班](v4-handoff.md)、[双日历](v4-final-order.md)与联检改期使用同一题目谱系。正式测评仅计联检改期版一次。历史测试材料分别见[共享车队验收](v4-validation.json)和[双日历验收](v4-final-validation.json)。
