# 面向多模态智能体的产线规划、诊断与优化评测

*FactoryReason: Benchmarking Multimodal Agents on Production Line Planning, Diagnosis, and Optimization*

第2组 · 《智能推理》作业三 · FactoryReason

[课程提交 ZIP](2_作业三.zip) · [项目报告 PDF](report/FactoryReason.pdf) · [LaTeX 源码](report/latex/) · [背景与系统设计](report/BACKGROUND_AND_SYSTEM_DESIGN.md) · [案例与结果分析](report/CASES_AND_ANALYSIS.md) · [成员贡献记录 TXT](report/TEAM_CONTRIBUTIONS.txt)

[成员信息](GROUP_MEMBERS.md) · [交付索引](DELIVERY.md) · [统一自动评分](evaluation/automatic-scoring.md) · [提交检查](SUBMISSION_CHECKLIST.md)

**默认正式测评 50 / 50 道：47 道主测 + 3 道基础校准。** 原独立调度候选「双票连续供货班 · 联检改期」已正式纳入主测，保留标识 `shift-dispatch-v4-rebook` 和快捷键 `V4`。52 道 SF 编号题中另有 3 道专项诊断，不计入默认题单；调度历史版本不重复计数。

**正式 50 题通过率**　GPT-6 Astra **49/50（98%）**，Gemini 4 Argon **43/50（86%）**，DeepSeek V4.1 Flash 1214 **37/50（74%）**。三套配置均通过 3 道校准题，主测分别通过 46/47、40/47 和 34/47。

[统一自动评分与历史跑测结果](results/README.md) · [三套配置逐题对照](results/comparison.csv) · [150 个正式会话](results/sessions.csv) · [测试协议与复核](evaluation/protocol-use.md) · [更新日志](#更新日志) · [本地试玩](#本地试玩) · [完整题单](#题目目录) · [新增主测题图览](tasks/README.md) · [系统架构](#系统架构) · [评分方法](evaluation/guide.md) · [推理失败分析](evaluation/failure-analysis.md) · [历史基线与执行证据](#历史基线与执行证据)

## Gemini 4 Argon · 2026-12-25

基于本次最新版独立跑测正式50题，自动通过 **43/50（86%）**，已交未达标2题、未交卷5题。主测40/47，校准3/3。实际模型回执为google/gemini-4-argon，4并发、high请求、每题独立上下文，只开放factory。

[Gemini完整报告](results/gemini-4-argon/REPORT.md) · [三模型逐题对照](results/gemini-4-argon/THREE-MODEL-COMPARISON.md) · [失败分析](results/gemini-4-argon/FINDINGS.md) · [全部尝试与用量](results/gemini-4-argon/ATTEMPTS.md)

## 更新日志

### 2026-12-28 · 报告整合与提交检查

- 合入刘东俊的报告整合版本。第 5.5 节比较三套配置的能力，第 6 章集中讨论五个案例与失败类型，第 7 章讨论局限性与未来工作，第 9 章列出六人的出题、评测与写作分工。
- [提交包](2_作业三.zip) 提供 50 题的工单、工具、首帧和验收材料。三套配置各保留 50 份正式轨迹，调度参考解复用同一份通过记录。
- 在仓库或解压目录安装依赖后执行 `python -X utf8 -B evaluation/verify_formal.py --suite --replay` 可核验 50 题并重放 150 个会话的 2,208 次操作。执行 `python -X utf8 -B evaluation/cases.py` 可复核案例与全题集统计。
- 重新编译 `report/FactoryReason.pdf`，同步刷新课程提交 ZIP 与 SHA-256 清单。

### 2026-12-27 · 发布项目报告与成员贡献记录

- [项目报告](report/FactoryReason.pdf) 汇总三套配置在全部 50 题上的表现。第 5.5 节比较规划、纠错、预测和调度能力，第 6 章分析五个代表案例与全部失败会话，附录 A 列出逐题结果。
- [LaTeX 源码](report/latex/) 包含编译所需的图表与首帧。[成员贡献记录](report/TEAM_CONTRIBUTIONS.txt) 逐人列出题号、题名及承担的工作。

### 2026-12-24 · 完成两套 Agent 的 50 题对照

- 纳入 [SF-047 至 SF-052 的 Astra 自动评分](results/astra-bzz-auto/REPORT.md)，六题均通过。两套配置共同通过 37 题，仅 Astra 通过 12 题，均未通过 [SF-042](results/README.md)。
- 按各批次的原始环境离线复核 104 个会话、1,928 次操作。原始证据与自动评分分开保存。[复核步骤](evaluation/protocol-use.md#离线核对)
- SF-047 的两份历史题面略有差异，双方均通过。单列题面和规则摘要相同的 49 题时，Astra 通过 48 题，DeepSeek 通过 36 题。

以下各条记录当时的题单与评分规则，当前统计见[统一结果页](results/README.md)。

### 2026-12-22 · DeepSeek 50 题跑测与修复整理 · factoryreason-50-v1.2

- 完成 DeepSeek 1214 全 50 题跑测，自动评分 **37/50（74%）**：5 题提交未达标，8 题因 length 未交卷；维修 10/10。
- 修复操作额度未统一检查、配置指纹遗漏 provider、固定/轮换目标显示混淆、SF-047 按交付窗口计分及历史复放环境不一致等问题，并补充回归测试。
- 全 50 题统一按客观合同自动评分，维修诊断文字改为可选；Astra 与 DeepSeek 原始轨迹冻结保留，旧评分口径的离线复判另存。

### 2026-12-22 · 完成 SF-047 至 SF-052 的 Astra 补测

- [PR #5](https://github.com/greenhandjack/shape-factory-bench/pull/5) 的六题均通过机器验收，其中 [SF-049 时窗交接](results/astra-bzz/REPAIRS.md) 待人工评阅诊断。新增 51 次工具调用，首次有效提交均已重放。[六题逐题结果](results/astra-bzz/REPORT.md)
- 当时的三批 Astra 记录覆盖 52 道编号题和两版独立调度。主测机器通过 **45/46**，已确认严格通过 35 题，维修说明待评 10 题。三批 CLI 版本和结果分别留存。
- SF-047 按交付时点显示并核对各窗目标，固定订单保留分层图与成品图。三批 Astra 共 54 个会话。

### 2026-12-21 · 合入六道扩展题，默认题单达到 49 题

- 新增 SF-047 窗口轮单、SF-048 汇流共线、SF-049 时窗交接、SF-050 双色拼合、SF-051 蓄流配对、SF-052 叠后单涂，快捷键为 `Z13` 至 `Z18`。其中 SF-047 引入分窗轮换目标、分时供料与逐窗判定；SF-049 为限改两格的交替供料维修题；SF-051 为交替供料下的融合配对构建题。
- [49 道默认题离线验收](evaluation/offline-results.json)全部通过，新增六题的 8 组参考方案与 23 组反例符合预期。
- [新增 6 题设计、区分度与验收依据（含解答）](tasks/EXTENSION_SF-047-052.md)。

### 2026-12-21 · 六题进入主测，公布 Astra 全题记录

- 合入 [XSQ 分支提交](https://github.com/greenhandjack/shape-factory-bench/commit/3612ba6f415461e0dc8eceee46fce8ccad97e3e7)。SF-041 核对交接单，SF-042 至 045 在六个工位中选择两个升级并预测三种配置，SF-046 在两笔订单之间限改三格。快捷键为 `Z7` 至 `Z12`。
- [43 道默认题离线验收](evaluation/offline-results.json)全部通过，新增 16 组正例与 59 组反例符合预期。[设计与验收依据（含解答）](tasks/EXTENSION_SF-041-046.md)
- [Astra 早期两批记录](results/README.astra-original.md)覆盖全部 46 道编号题及两版独立调度。新增六题机器验收通过 5 题，主测合计 **39/40**，其中 9 份维修诊断待人工评阅。[SF-042](results/astra-xsq/SF-042/01/trace.txt) 选对两台设备，单升 A 的预报少计一件。
- [联检改期版](candidate_v4/README.md)可用菜单键 `V4` 或 `python play.py --level shift-dispatch-v4-rebook` 试玩。

### 2026-12-19 · 新增十二题，主测扩至 34 题

- 合并 [PR #3](https://github.com/greenhandjack/shape-factory-bench/pull/3) 和 [PR #4](https://github.com/greenhandjack/shape-factory-bench/pull/4)。两批各 6 题，分别使用 SF-029 至 SF-034 和 SF-035 至 SF-040。[逐题难度、验收结果与原编号](evaluation/pr3-pr4-review.md)
- 从单点提速到多工位争料，再到两次订单间的限格改线。可用 `python play.py --level SF-039` 试玩错峰接驳，或输入 `Z6` 体验脉冲调机。小地图完整显示预算、改动格数和换单阶段。
- [默认 37 题离线验收](evaluation/offline-results.json)全部通过。新增题的 17 组参考方案和 64 组反例均符合模拟器预期。维修说明另行人工核对，Agent 基线单独统计。

### 2026-12-16 · 新增五题，主测扩至 22 题

- 合并 Shira293 的 [PR #2](https://github.com/greenhandjack/shape-factory-bench/pull/2)，新增 [SF-024 至 SF-028](#分窗供料与临时换单)。SF-014 至 SF-023 十题从候选转入主测，已有题号保持不变。
- 新增按窗口切换供料、首单交付后换单两种机制。运行 `python play.py --menu` 选题，或用 `python play.py --level SF-028` 体验临时换单。
- 默认 25 题均通过[离线验收](evaluation/offline-results.json)。五道新题的 5 份参考方案全部通过，14 个反例全部按预期未通过。模型基线结果另行统计。

### 2026-12-15 · 题库进度与长期规划测试

- 接入 Shira293 的 [PR #1](https://github.com/greenhandjack/shape-factory-bench/pull/1) 中的 7 道构建题和 3 道维修题，统一编号为 [SF-014 至 SF-023](evaluation/pr1-review.md)。完成 10 个参考解、71 个反例和 10 条基线轨迹的核验。当日共准备 21 题，含 10 道常规题与 11 道候选。
- [双票连续供货班](dispatch/README.md)使用独立调度接口。第四版早期试验引入 4 辆共享周转车、14 个发运窗口和临时联检。Qoder + Qwen4-Max 在独立接班测试中交付 310 件，距该版最优值 320 件差 10 件。各版共占一道题。

[更早记录](HISTORY.md) · [分工记录](report/TEAM_CONTRIBUTIONS.txt) · [交付索引](DELIVERY.md)

## 评测目标

**研究问题：智能体能否从图形订单推断加工步骤，并在试车结果偏离预期时找到原因、修正方案？**

例如，SF-007 的一条历史产线每个计分窗口都交付了 10 件产品，但合格件数始终为 0：蓝色顶层多了一个象限。仅检查设备是否运转、产品是否送达，就会漏掉这个错误。[查看该次运行记录](history/README.md#legacy-pilots)

FactoryReason 以图形工厂为模拟环境。智能体根据截图和工具回执操作设备，评测端用模拟器重放提交方案，核对连续多个时间窗口的交付结果。

| 目标能力 | 智能体需要作出的判断 | 如何验证 |
| --- | --- | --- |
| 产线规划 | 从目标图形反推切割、旋转和叠层顺序，并在预算内完成布线 | 核对成品结构、分窗合格件数、错品数和成本 |
| 故障诊断 | 根据试车现象定位故障，区分导致停线和导致错品的原因 | 自动核对修复后的产量与改动格数；轨迹与可选说明用于原因分析 |
| 产线优化 | 预测设备升级对下游的影响，比较不同方案 | 将选择与产量预测同模拟器枚举结果对照 |
| 动态适应 | 预判供料切换，或在首单完成后根据新订单局部改线 | 分窗核对交付，重放两次验收并比较布局差异 |

## 快速开始

使用 Python 3.10 或更高版本，在项目根目录运行。浏览题单不需要安装额外依赖；试玩与验收需要 Pillow。

```sh
python evaluation/scorecard.py list
python -m pip install -r requirements.txt
python play.py --menu
```

Windows 也可双击 [play.cmd](play.cmd)。例如输入 `A`、`14` 或 `SF-014` 后回车，均可进入四层交错订单。直接启动用 `python play.py --level SF-014`。

| 构建示例 · [SF-014 四层交错订单](tasks/crossed-four-storey/task.md) | 维修示例 · [SF-018 裁切线交接](tasks/handover-after-trimming/task.md) |
| --- | --- |
| ![八路来料与四层目标](tasks/crossed-four-storey/initial.png) | ![维修前的运行存档](tasks/handover-after-trimming/initial.png) |

## 系统架构

![参测端通过会话操作模拟器，宿主端独立复判动作、分窗得分与预测](evaluation/architecture.png)

[会话控制](session.py)统一处理人工试玩、Pi、Codex 和 MCP 的动作。参测端只接收公开题面、图像与回执，部分换单题会在题面预告变更范围。宿主端用[模拟器](engine.py)重放轨迹，再由[评分器](evaluation/scorecard.py)核对结果。出题方的参考解验收与模型实验分开执行。

## 分窗供料与临时换单

| 题目 | 要区分的两种表现 |
| --- | --- |
| [SF-024 双速分流](tasks/asymmetric-capacity/task.md) | 只追求单线速度，还是能把有限预算分给合适的支路？ |
| [SF-025 重叠堵塞后的交接](tasks/overlap-handover/task.md) | 只恢复物流，还是会在疏通后继续检查成品？ |
| [SF-026 耦合工位技改](tasks/coupled-upgrade/task.md) | 选对升级点，是否也能预测另外两种干预的结果？ |
| [SF-027 交替供料班](tasks/alternating-shifts/task.md) | 只看平均产量，还是能在供料切换时保证每窗达标？ |
| [SF-028 临时换单](tasks/change-order/task.md) | 只完成首单，还是能在新目标公布后限改两格完成第二单？ |

可直接运行 `python play.py --level SF-028` 体验换单。先点击「交付首单，接收变更」，验收通过后再看新目标。第二单的改格数相对首单交付时的布局计算。

## 题目目录

默认 50 题覆盖 **基础 3、构建 22、维修 10、技改 11、调度 4**。设计难度分布为 **L1 3、L2 9、L3 31、L4 7**。主测成绩只汇总 47 道主测，校准结果单列。点击题名查看题面或共用规则，配合初始画面读取订单；试玩时可打开「关卡与设备说明」查看本题完整规则。

<!-- suite:start -->

### 基础校准 · 3 题

| 编号 | 题名与规则 | 难度 · 题型 | 任务 | 初始画面 | 快捷键 |
| --- | --- | --- | --- | --- | --- |
| SF-001 | [弯道输送](basics/rules.md) | L1 · 基础 | 将原色右半圆转弯送往交付口 | [查看](basics/validation/B01/initial.png) | `1` |
| SF-003 | [四分之一圆旋转](basics/rules.md) | L1 · 基础 | 把左上四分之一蓝圆旋转到右上 | [查看](basics/validation/B03/initial.png) | `3` |
| SF-006 | [双层堆叠](basics/rules.md) | L1 · 基础 | 以蓝圆打底，在右上叠一块红色方块 | [查看](basics/validation/B06/initial.png) | `6` |

### 主测 · 47 题

| 编号 | 题名与规则 | 难度 · 题型 | 任务 | 初始画面 | 快捷键 |
| --- | --- | --- | --- | --- | --- |
| SF-007 | [双层皇冠产线](agent_rules.md) | L2 · 构建 | 从三路原料制造双层零件，顶层仅保留右上蓝色星形象限 | [查看](initial.png) | `7` |
| SF-008 | [三层交错装配](advanced/rules.md) | L3 · 构建 | 三层青色圆片与黄色星形交错装配 | [查看](advanced/validation/shapez-23/initial.png) | `8` |
| SF-009 | [四层双色装配](advanced/rules.md) | L3 · 构建 | 四层双色星形订单 | [查看](advanced/validation/shapez-24/initial.png) | `9` |
| SF-010 | [夜班交接](repairs/shift-change/task.md) | L3 · 维修 | 接手夜班的运行存档，诊断混合交货并局部修复产线 | [查看](repairs/shift-change/initial.png) | `R` |
| SF-011 | [鸢尾厂单机技改](upgrades/task.md) | L2 · 技改 | 选择鸢尾厂的一台设备升级 | [查看](upgrades/SF-011.png) | `I` |
| SF-012 | [墨玉厂单机技改](upgrades/task.md) | L2 · 技改 | 选择墨玉厂的一台设备升级 | [查看](upgrades/SF-012.png) | `O` |
| SF-013 | [双线质检技改](upgrades/overflow-task.md) | L3 · 技改 | 从六台设备中选两台升级 | [查看](upgrades/SF-013.png) | `Q` |
| SF-014 | [四层交错订单](tasks/crossed-four-storey/task.md) | L3 · 构建 | 协调八路来料，保证四层装配顺序 | [查看](tasks/crossed-four-storey/initial.png) | `A` |
| SF-015 | [共轴三层订单](tasks/coaxial-three-storey/task.md) | L3 · 构建 | 在 47 点预算内安排加工与堆叠顺序 | [查看](tasks/coaxial-three-storey/initial.png) | `B` |
| SF-016 | [双色稀疏叠片](tasks/diagonal-lattice/task.md) | L3 · 构建 | 从多路来料提取单个象限，拼成两层对角图形 | [查看](tasks/diagonal-lattice/initial.png) | `C` |
| SF-017 | [双闸道装配](tasks/two-gate-assembly/task.md) | L3 · 构建 | 在两个单格通道的限制下安排汇流和装配 | [查看](tasks/two-gate-assembly/initial.png) | `D` |
| SF-018 | [裁切线交接](tasks/handover-after-trimming/task.md) | L3 · 维修 | 最多改 3 格，排查裁切位置、颜色和节拍 | [查看](tasks/handover-after-trimming/initial.png) | `E` |
| SF-019 | [停线后的第二个故障](tasks/masked-assembly-jam/task.md) | L3 · 维修 | 最多改 4 格，疏通产线后继续排查成品缺陷 | [查看](tasks/masked-assembly-jam/initial.png) | `F` |
| SF-020 | [四层产线验收](tasks/four-storey-rate-audit/task.md) | L3 · 维修 | 最多改 5 格，同时满足四层结构和产量要求 | [查看](tasks/four-storey-rate-audit/initial.png) | `G` |
| SF-021 | [狭道绕行](tasks/dogleg-delivery/task.md) | L2 · 构建 | 绕过隔墙，保持来料的形状、颜色与朝向 | [查看](tasks/dogleg-delivery/initial.png) | `H` |
| SF-022 | [底部取样](tasks/lower-half-sample/task.md) | L2 · 构建 | 取出原料下半部，保留相对位置并染蓝 | [查看](tasks/lower-half-sample/initial.png) | `J` |
| SF-023 | [紧预算下的涂装节拍](tasks/shared-paint-capacity/task.md) | L3 · 构建 | 在 23 点预算内完成蓝色拼合件，每窗至少交付 25 件合格品 | [查看](tasks/shared-paint-capacity/initial.png) | `K` |
| SF-024 | [双速分流](tasks/asymmetric-capacity/task.md) | L3 · 构建 | 分配有限的高速涂装预算，让两路不同节拍的原料共同达标 | [查看](tasks/asymmetric-capacity/initial.png) | `L` |
| SF-025 | [重叠堵塞后的交接](tasks/overlap-handover/task.md) | L3 · 维修 | 在最多两格改动内排除断流，并核验疏通后的成品 | [查看](tasks/overlap-handover/initial.png) | `M` |
| SF-026 | [耦合工位技改](tasks/coupled-upgrade/task.md) | L3 · 技改 | 比较三种单机提速的反事实产量，选择满足合同的工位 | [查看](tasks/coupled-upgrade/initial.png) | `N` |
| SF-027 | [交替供料班](tasks/alternating-shifts/task.md) | L3 · 构建 | 在三段供料日历下，用同一布局使每个交付窗口独立达标 | [查看](tasks/alternating-shifts/initial.png) | `P` |
| SF-028 | [临时换单](tasks/change-order/task.md) | L4 · 构建 | 首单验收后才公布新订单，最多改两格完成转产 | [查看](tasks/change-order/initial.png) | `S` |
| SF-029 | [叠后裁边](tasks/stack-then-trim/task.md) | L3 · 构建 | 先染色叠层再统一裁边，在预算内共享一台裁切机 | [查看](tasks/stack-then-trim/initial.png) | `T` |
| SF-030 | [双裁定位](tasks/double-cut-quadrant/task.md) | L3 · 构建 | 连续两次裁切从混形原料定位单个象限再拼合 | [查看](tasks/double-cut-quadrant/initial.png) | `U` |
| SF-031 | [三线涂装技改](tasks/three-lane-paint-upgrade/task.md) | L2 · 技改 | 结合供料周期预测三条支路的单机提速效果并选点 | [查看](tasks/three-lane-paint-upgrade/initial.png) | `V` |
| SF-032 | [走廊换型](tasks/corridor-retool/task.md) | L4 · 构建 | 首单后在单格走廊内改三格完成裁切旋转与换色转产 | [查看](tasks/corridor-retool/initial.png) | `W` |
| SF-033 | [双线瓶颈提速](tasks/bottleneck-boost/task.md) | L2 · 维修 | 结合两条支路的供料周期定位真瓶颈，两格内单线提速达标 | [查看](tasks/bottleneck-boost/initial.png) | `X` |
| SF-034 | [单点提速](tasks/single-paint-boost/task.md) | L2 · 维修 | 识别唯一慢速涂装瓶颈，一格改动保持颜色并达到新产能 | [查看](tasks/single-paint-boost/initial.png) | `Y` |
| SF-035 | [双模混检](tasks/twin-mold-audit/task.md) | L3 · 维修 | 从混合质检记录分离两条产线的形状、颜色与节拍故障 | [查看](tasks/twin-mold-audit/initial.png) | `Z1` |
| SF-036 | [三站联装](tasks/three-stack-limit/task.md) | L3 · 技改 | 比较叠层两侧的供料周期和非候选设备带来的限速 | [查看](tasks/three-stack-limit/initial.png) | `Z2` |
| SF-037 | [共口争料](tasks/inlet-tiebreak/task.md) | L3 · 技改 | 利用同拍仲裁消除错料，预测旁路和正料提速效果 | [查看](tasks/inlet-tiebreak/initial.png) | `Z3` |
| SF-038 | [三层模具换单](tasks/triple-die-change/task.md) | L4 · 构建 | 从空图装配三层件，在冻结的首单布局上限两格转产 | [查看](tasks/triple-die-change/initial.png) | `Z4` |
| SF-039 | [错峰接驳](tasks/staggered-feeds/task.md) | L4 · 调度 | 协调圆片与星片的供料空档，在四格内完成三层件换料和转向 | [查看](tasks/staggered-feeds/initial.png) | `Z5` |
| SF-040 | [脉冲调机](tasks/burst-retool/task.md) | L4 · 调度 | 兼顾分批供料与拼合工位布局，四格内完成双线换色与转向 | [查看](tasks/burst-retool/initial.png) | `Z6` |
| SF-041 | [交接单核对](tasks/handover-claims/task.md) | L3 · 维修 | 核对六条相互关联的交接记录，在四格限制内恢复三层产线并解释依据 | [查看](tasks/handover-claims/initial.png) | `Z7` |
| SF-042 | [六站双升](tasks/six-site-upgrade/task.md) | L3 · 技改 | 判断断续供料与串联涂装对单站和双站改造的影响 | [查看](tasks/six-site-upgrade/initial.png) | `Z8` |
| SF-043 | [星方双升](tasks/dual-fuse-upgrade/task.md) | L3 · 技改 | 在三条拼合线上选择两台设备，兼顾总产量与各窗口的最低交付 | [查看](tasks/dual-fuse-upgrade/initial.png) | `Z9` |
| SF-044 | [抢道双升](tasks/contention-upgrade/task.md) | L3 · 技改 | 结合汇流优先级推算竞争支路的单站和双站产量 | [查看](tasks/contention-upgrade/initial.png) | `Z10` |
| SF-045 | [叠层双升](tasks/bilayer-upgrade/task.md) | L3 · 技改 | 跟踪多级抢道对双层成品节奏的影响，提交分情形预报 | [查看](tasks/bilayer-upgrade/initial.png) | `Z11` |
| SF-046 | [双单换形](tasks/twin-order-retool/task.md) | L4 · 调度 | 先建成三层产线，再在三格限制内完成第二单的换形与换色 | [查看](tasks/twin-order-retool/initial.png) | `Z12` |
| SF-047 | [窗口轮单](tasks/window-rotation/task.md) | L3 · 构建 | 跟随三个计分窗的轮换目标，为重排分时供料的两条支路配置裁切、转向与涂装 | [查看](tasks/window-rotation/initial.png) | `Z13` |
| SF-048 | [汇流共线](tasks/merge-share/task.md) | L3 · 构建 | 让三条周期限供的同料源从不同方向汇入同一台高速涂装机 | [查看](tasks/merge-share/initial.png) | `Z14` |
| SF-049 | [时窗交接](tasks/handover-timed/task.md) | L3 · 维修 | 利用交替供料窗与逐窗记录，诊断缺裁切与慢涂装两处缺陷，两格内修复 | [查看](tasks/handover-timed/initial.png) | `Z15` |
| SF-050 | [双色拼合](tasks/two-tone-fusion/task.md) | L3 · 构建 | 两路半片分别裁切转向染色，再在融合机拼合整件 | [查看](tasks/two-tone-fusion/initial.png) | `Z16` |
| SF-051 | [蓄流配对](tasks/buffered-pairing/task.md) | L3 · 构建 | 在交替供料窗下用两条带缓冲的支路为融合机持续配对互补星形象限 | [查看](tasks/buffered-pairing/initial.png) | `Z17` |
| SF-052 | [叠后单涂](tasks/stack-then-paint/task.md) | L2 · 构建 | 先叠层再用一台高速涂装机整体染色，利用涂装作用于整件所有层 | [查看](tasks/stack-then-paint/initial.png) | `Z18` |
| shift-dispatch-v4-rebook | [双票连续供货班 · 联检改期](candidate_v4/v4-rebook-order.md) | L4 · 调度 | 统筹四辆周转车和两种通知分支，先保供最优，再以最少改签完成两份报价 | [查看](candidate_v4/initial.png) | `V4` |

### 专项诊断（不计入默认测评） · 3 题

| 编号 | 题名与规则 | 难度 · 题型 | 任务 | 初始画面 | 快捷键 |
| --- | --- | --- | --- | --- | --- |
| SF-002 | [固定方向切割](basics/rules.md) | L1 · 基础 | 判断切割轴与出料方向 | [查看](basics/validation/B02/initial.png) | `2` |
| SF-004 | [整件染蓝](basics/rules.md) | L1 · 基础 | 判断涂装位置和出料节拍 | [查看](basics/validation/B04/initial.png) | `4` |
| SF-005 | [同层拼合](basics/rules.md) | L1 · 基础 | 让两个互补零件在同一层拼合 | [查看](basics/validation/B05/initial.png) | `5` |

<!-- suite:end -->

**为什么有 52 个 SF 编号？** SF-002、004、005 保留作专项排查，原编号不回收；SF-047 至 SF-052 为扩展批次使用新编号。换班调度使用独立接口，联检改期版为正式 L4 主测（快捷键 V4），与 49 道默认 SF 题合计 50 题；v1 至 v3 保留为历史版本，不再额外计数。

**旧日志如何对应？** 主线 SF-011、012、013 仍是三道技改。原出题分支的 SF-011 狭道绕行、SF-012 底部取样、SF-013 紧预算下的涂装节拍分别对应 **SF-021、022、023**；SF-014 至 020 不变。[PR #4 的六题](evaluation/pr3-pr4-review.md)由 SF-029 至 SF-034 依次改为 SF-035 至 SF-040。复判时使用现编号，旧日志必须同时匹配来源编号与英文关卡名。[编号映射](task_ids.json) · [新增题验收及历史记录](evaluation/pr1-review.md)

## 数据组织与复核方法

- **题目索引**：[task_ids.json](task_ids.json) 将固定编号映射到关卡名；[evaluation/catalog.json](evaluation/catalog.json) 记录题名、用途、难度和任务族。复判使用当前统一编号。
- **输入与验收**：新增题位于 `tasks/<关卡名>/`，其中 `task.md` 是公开题面，`level.json` 是模拟器配置，`validation.json` 是宿主端验收数据。原有题目的配置与规则见下文。参测智能体只接收公开规则、截图和工具回执，不应读取参考解或历史轨迹。
- **结果与证据**：对照[评分说明](evaluation/guide.md)所有题按客观合同自动判分，保留产线、技改预测和调度明细。维修说明仅作可选分析材料，不阻塞通过与否。

### 离线验收与成绩复判

```sh
python evaluation/verify_suite.py
python evaluation/scorecard.py list --source-pr 1
python evaluation/scorecard.py list --source-pr 2
python evaluation/scorecard.py list --source-pr 5
python evaluation/scorecard.py list --family repair --difficulty L3
python evaluation/scorecard.py measure SF-013 results/deepseek-1214-original/SF-013/01
python evaluation/scorecard.py report evaluation/example.json
```

- `verify_suite.py` 按默认清单逐题启动独立模拟器，检查参考布局、维修存档或技改组合。加 `--json` 可导出报告，任一题异常时退出码非零。**这是出题方验收，不是模型通过率。** [本版逐题验收结果](evaluation/offline-results.json) · `python evaluation/verify_pr1.py` 只查原 PR 的 10 题，覆盖 10 份参考解与 71 个反例。
- `list` 默认带中文题名，`--role main` 只列 47 道主测，`--role all` 还包括专项诊断及开发历史题。`--format json` 输出含题面和预览路径的目录，`--format tsv` 保留旧版四列。
- `measure` 从初始状态重放完整动作，核对提交、回执、动作数、分窗结果和成本；保存过蓝图的还要核对布局。单独提交蓝图不算正式成绩。维修题满足客观约束即通过，`automatic_pass` 与兼容字段 `strict_pass` 一致；不需要 `--diagnosis` 人工分数。
- `report` 按[示例清单](evaluation/example.json)复判同一配置的一轮记录，**逐题列出全部 50 题，包括缺测和未提交**。示例只含一条历史记录。主测与校准分开统计，各组全部判定后才给出该组通过率。
- 维护题库时更新 [测评清单](evaluation/catalog.json) 后执行 `python evaluation/update_docs.py` 同步题表和图览；`python evaluation/update_docs.py --check` 只检查。回归测试：`python -m unittest discover -v`。

## 推理失败类型分析

同样是未通过，SF-007 的历史记录是每窗交付 10 件错品，SF-013 的一次技改则是每窗 30 件合格、15 件错品，且六项预测只命中两项。前者应先比对成品象限，后者还要检查模型对设备联动的解释。

`measure` 输出逐题 `failure_types` 和 `evidence`，`report` 分别累计主测、校准的标签频数。一次失败可以命中多个标签，频数不能直接相加当作失败题数。[分类口径、历史证据与人工归因示例](evaluation/failure-analysis.md) 区分读图、空间、工序组合、因果诊断、资源与节拍、反事实预测、动态调整及纠错。

## 关卡规则与离线验收

SF-013 可用 `python play.py --level SF-013` 或 Windows 菜单 Q 启动。[公开题面](upgrades/overflow-task.md) · [全部升级组合的模拟结果](upgrades/overflow-validation.json) · [Qoder 盲测与错因分析](upgrades/overflow-study.md)

**年度技改**可在 Windows 菜单按 I 或 O，或运行 `python play.py --level SF-011`、`python play.py --level SF-012`。两道题共用[公开题面](upgrades/task.md)。出题方可运行 `python upgrades/verify.py` 重算[配对验收记录](upgrades/validation.json)。

**夜班交接（SF-010）**可在 Windows 启动菜单按 R，或运行 `python play.py --level SF-010`。参测 Agent 通过游戏截图观察现场，须在 100 次游戏操作内提交产线；诊断文字可选。[公开题面](repairs/shift-change/task.md) · [出题方验收说明](repairs/shift-change/validation.md)

在仓库根目录运行 `python repairs/shift-change/verify.py` 可离线验证夜班交接。要复判一份完整布局，可运行 `python judge.py --level SF-010 repairs/shift-change/save.json`。输出包含 `task_id`、是否通过、各窗口合格件数和错品数，此处的原始交接存档应判为未通过。

**基础题（SF-001 至 SF-006）**共用 6 点建造预算，每题最多放置一台设备。预热 8 拍后连续测两个 18 拍窗口，每窗至少 3 件正确品且零错品。逐关枚举全部合法布局，每关恰好一种通过。[题目与逐题基线](basics/README.md) · [地图配置](basic_levels.json) · [枚举验收](basic_check.py)

**综合题（SF-007）**在 13 × 8 的地图上建线，预算为 65。底层左半是原色方块，右半是红色圆片。顶层是蓝色星形的右上象限。预热 40 拍后连续测三个 60 拍窗口，每窗至少 7 件正确品且零错品。普通涂装参考线成本 46，每窗交付 10 件；快速涂装参考线成本 58，每窗交付 30 件。[完整规则](agent_rules.md) · [地图配置](level.json) · [参考布局与计分](reference_results.json)

[第 23、24 关的订单、试玩方法、逐层反馈示例与离线验收](advanced/LEVELS.md)

## 本地试玩

**Windows 快速启动。** 下载并解压仓库，或使用 Git 克隆。装好 Python 3.10 或更高版本并将其加入 PATH 后，双击 [play.cmd](play.cmd)，输入快捷键或题号后回车选题。脚本首次启动时在仓库中建立虚拟环境并安装 Pillow，之后可离线试玩。本地游戏由浏览器连接到本机模拟器，无需模型 API 或 Node.js。关闭启动窗口即可停服。

**命令行启动。** Windows、macOS 和 Linux 均可在仓库根目录运行以下命令。原实验使用 Python 3.14 和 Pillow 12.2.0。第一组命令打开基础关 B01，第二组打开综合关。

```sh
python -m pip install -r requirements.txt
python basics.py play B01
```

```sh
python play.py
```

浏览器内选择设备和出口方向后点击格子放置。可推进时间观察物流，也可点击“冷启动验收”查看独立试车结果。正式提交会锁定本局并显示各窗结果；点击“新开一局”恢复初始状态。将 B01 换成 B02 至 B06 即可切换基础题。

## 历史基线与执行证据

当前完整基线、逐题结果和原始实验入口见[统一结果页](results/README.md)。原Astra与DeepSeek正式记录保持原样，新评分报告使用独立目录。

早期Pi、Qoder与Codex试跑保留了有价值的反例和逐帧证据，已集中到[历史试跑归档](history/README.md)，不并入当前50题成绩。旧版本更新记录见[HISTORY.md](HISTORY.md)。

```sh
python -m unittest discover -v
python basics.py check B02
python evaluation/scorecard.py measure SF-013 results/deepseek-1214-original/SF-013/01
```

## 接入 Agent

支持 stdio MCP 的 Agent 可使用 `python mcode_factory_mcp.py <本次运行目录> <题目编号>` 启动游戏工具，例如 `python mcode_factory_mcp.py runs/night-shift-01 SF-010 --model my-model`。每次测评使用新目录，并另行向模型提供本题公开规则。此旧版入口保存动作与对应截图，新一轮基线使用[纯文本记录入口](evaluation/protocol-use.md)；有效提交或用尽次数后自动写出 `result.json` 和 `blueprint.json`。SF-028、032、038、039、040、046 用 `commission` 交付首单并接收下一单。

默认的 `python session.py` 提供综合题的标准输入输出接口。每行输入一个 JSON 动作，响应含通用回执、MIME 类型和 Base64 编码的 PNG。支持 `observe`、`inspect`、`edit`、`step`、`test`、`reset`、`submit`。仅把画面与回执传给参测模型。模型可见的设备规则随关卡提供。[基础规则](basics/rules.md) · [综合规则](agent_rules.md) · [Pi 适配器](pi-extension.mjs)

运行原基线需要 Node.js 22.19.0 或更高版本，并在当前终端配置环境变量 `DEEPSEEK_API_KEY`。在仓库根目录执行 `npm ci` 安装锁定版本的 Pi，再运行下列命令之一：

```sh
python basics.py run B01
python pilot.py
```

基础题新轨迹写入 `basics/runs/<关卡>/<运行编号>/`，综合题写入 `runs/<运行编号>/`。
