# LDJ 新增题目工作区（最终版 · 6 题）

本目录存放 LDJ 负责的 6 道新增主测题，编号为连续的 SF-029 至 SF-034。目录独立于共享题库文件，当前仅保留在本地，**尚未上传、尚未合入共享题库、尚未运行正式验收或基线跑测**。

## 题目清单（SF-029 至 SF-034）

| 编号 | 题名 | 难度 · 题型 | 快捷键 | 关卡目录 | 考核重点 |
| --- | --- | --- | --- | --- | --- |
| SF-029 | 叠后裁边 | L3 · 构建 | `T` | `tasks/stack-then-trim/` | 先染色叠层再统一裁边，预算 22 迫使两层共享一台裁切机 |
| SF-030 | 双裁定位 | L3 · 构建 | `U` | `tasks/double-cut-quadrant/` | 两次裁切配合旋转，从混形原料定位单个象限再拼合 |
| SF-031 | 三线涂装技改 | L3 · 技改 | `V` | `tasks/three-lane-paint-upgrade/` | 结合各支路供料周期，预测三处单机提速的逐窗产量并选点 |
| SF-032 | 走廊换型 | L4 · 构建 | `W` | `tasks/corridor-retool/` | 首单后最多改 3 格，在单格走廊内完成裁切、旋转与换色转产 |
| SF-033 | 双线瓶颈提速 | L3 · 维修 | `X` | `tasks/bottleneck-boost/` | 存档成品正确但产能不足；结合供料周期识别真瓶颈，两格内单线提速达标 |
| SF-034 | 单点提速 | L2 · 维修 | `Y` | `tasks/single-paint-boost/` | 入门残局；唯一慢速涂装瓶颈，一格改动同时保持颜色与产能达标 |

难度分布为 L2 1 题、L3 4 题、L4 1 题，覆盖空间规划、供料预测、换单适应、残局瓶颈优化与入门维修。

每题目录包含：`task.md`（公开题面）、`level.json`（关卡与验收配置）、`validation.json`（参考解与反例的验收用例）、`initial.png`（初始画面）。

## 目录内容

- `tasks/`：6 道题的完整题目材料，目录名与仓库 `tasks/<关卡名>/` 约定一致。
- `catalog-entries.json`：6 道题在 `evaluation/catalog.json` 中对应的条目（SF-029 至 SF-034，快捷键 T 至 Y）。
- `task-ids-entries.json`：6 道题在 `task_ids.json` 中对应的编号映射。
- `repair-answer-keys.md`：SF-033、SF-034 的出题方维修核对依据（不提供给参测模型）。

## 后续合入共享题库时

1. 将 `LDJ/tasks/*` 复制到仓库 `tasks/` 下。
2. 把 `catalog-entries.json` 的条目并入 `evaluation/catalog.json`，把 `task-ids-entries.json` 的映射并入 `task_ids.json`。
3. 运行 `python evaluation/update_docs.py` 刷新 README 题表与图览。
4. 运行 `python evaluation/verify_suite.py` 做离线验收，确认无误后再进行基线跑测与上传。
