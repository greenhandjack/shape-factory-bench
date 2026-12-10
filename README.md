# Shape Factory Bench · 图形工厂 Agent 测评

Agent 观察工厂截图，放置和转向设备，把原料加工为订单要求的零件。地图、订单、设备状态及验收结果通过 PNG 提供。评分器逐拍模拟实际产出，记录正确品、错品、建造成本和生产效率。当前题库已登记 **20 题**，另有30个规划位置；规划题不计入已完成题量。[50题建设路线](ROADMAP.md)

## 题目目录

统计使用固定编号 `task_id`。新题顺延编号，旧名称可继续用于启动和复判。[编号映射（JSON）](task_ids.json)

| 编号 | 原关卡名 | 任务 | 验收重点 | 初始地图 |
| --- | --- | --- | --- | --- |
| SF-001 | B01 | 将原色右半圆转弯送往交付口 | 侧面接料，物流转向后保持零件姿态 | [查看](basics/validation/B01/initial.png) |
| SF-002 | B02 | 把原色方块切成左半方块 | 固定切割轴与设备出口方向 | [查看](basics/validation/B02/initial.png) |
| SF-003 | B03 | 把左上四分之一蓝圆旋转到右上 | 区分传送方向与零件自身旋转 | [查看](basics/validation/B03/initial.png) |
| SF-004 | B04 | 将原色整方块染蓝并交付 | 颜色选择与涂装节拍 | [查看](basics/validation/B04/initial.png) |
| SF-005 | B05 | 拼出左半原色圆、右半红色方块的单层产品 | 双路进料与互补象限拼合 | [查看](basics/validation/B05/initial.png) |
| SF-006 | B06 | 以蓝圆打底，在右上叠一块红色方块 | 后方进底料、左侧进顶料 | [查看](basics/validation/B06/initial.png) |
| SF-007 | split-crown-01 | 从三路原料制造双层零件，顶层仅保留右上蓝色星形象限 | 多步加工、空间布线、成本与稳定产量 | [查看](initial.png) |
| SF-008 | shapez-23 | 三层青色圆片与黄色星形交错装配 | 对角象限、交替朝向、双次叠层 | [查看](advanced/validation/shapez-23/initial.png) |
| SF-009 | shapez-24 | 四层混形混色订单 | 多线进料、异色对角星形、四层顺序 | [查看](advanced/validation/shapez-24/initial.png) |
| SF-010 | shift-change | **夜班交接**：接手夜班的运行存档，诊断混合交货并局部修复产线 | 多线故障定位、质量与节拍、诊断证据 | [存档截图](repairs/shift-change/initial.png) |
| SF-011 | dogleg-delivery | 绕过隔墙，将原料保持原姿态交付 | 障碍路径规划与运输转向 | [初始图](reports/20261210-expansion-batch1/previews/SF-011/initial.png) |
| SF-012 | lower-half-sample | 提取原始下半部并染蓝 | 固定轴切割、加工顺序与朝向恢复 | [初始图](reports/20261210-expansion-batch1/previews/SF-012/initial.png) |
| SF-013 | shared-paint-capacity | 在紧预算下持续交付高产量蓝色混形零件 | 工序共享、瓶颈与预算 | [初始图](reports/20261210-expansion-batch1/previews/SF-013/initial.png) |
| SF-014 | crossed-four-storey | 八路来料制造四层混色订单 | 多子件、分组装配与节拍 | [初始图](reports/20261210-challenge-batch2/previews/SF-014/initial.png) |
| SF-015 | coaxial-three-storey | 三层非对称局部图形订单 | 加工顺序、整体变换与预算 | [初始图](reports/20261210-challenge-batch2/previews/SF-015/initial.png) |
| SF-016 | diagonal-lattice | 从完整原料制造两层稀疏混色叠片 | 象限提取、配对与跨层朝向 | [初始图](reports/20261210-challenge-batch2/previews/SF-016/initial.png) |
| SF-017 | two-gate-assembly | 经两个窄闸道完成双层装配 | 空间汇流与双输入层序 | [初始图](reports/20261210-challenge-batch2/previews/SF-017/initial.png) |
| SF-018 | handover-after-trimming | 修复混合交货的三层裁切线 | 质量、产能与后加工故障 | [存档图](reports/20261210-challenge-batch2/previews/SF-018/initial.png) |
| SF-019 | masked-assembly-jam | 修复停线并验证三层成品 | 堵塞掩盖后续故障、最多改4格 | [存档图](reports/20261210-challenge-batch2/previews/SF-019/initial.png) |
| SF-020 | four-storey-rate-audit | 局部修复四层混色产线 | 颜色、整体朝向与双瓶颈耦合 | [存档图](reports/20261210-challenge-batch2/previews/SF-020/initial.png) |

新增题的公开题面、来源与验收材料见[扩题目录](tasks/README.md)，实际试测状态见[首批报告](reports/20261210-expansion-batch1/RESULTS.md)。SF-008/009复用了原版订单，最终作为“新题”提交前须完成来源与新增设计审核；当前登记数不等于已完成全部课程交付。

新增题可用 `python play.py --level SF-011` 试玩，将编号换成SF-012至SF-020即可切换。

第二批7道挑战候选题的[题目与机制说明](tasks/CHALLENGE_BATCH2.md)和[真实基线结果](reports/20261210-challenge-batch2/RESULTS.md)独立保存。每题均有通过参考与合法反例；维修诊断的语义评分仍待人工评阅，不能由自动产线通过推断。

**维修题**可在 Windows 启动菜单按 R，或运行 `python play.py --level SF-010`。参测 Agent 只接收公开题面和游戏截图。该题同时验收产线并收集书面诊断。[公开题面](repairs/shift-change/task.md) · [出题方验收说明](repairs/shift-change/validation.md)

在仓库根目录运行 `python repairs/shift-change/verify.py` 可离线验证这道维修题。要复判一份完整布局，可运行 `python judge.py --level SF-010 repairs/shift-change/save.json`。输出包含 `task_id`、是否通过、各窗口合格件数和错品数，此处的原始交接存档应判为未通过。

**基础题**共用 6 点建造预算，每题最多放置一台设备。预热 8 拍后连续测两个 18 拍窗口，每窗至少 3 件正确品且零错品。逐关枚举全部合法布局，每关恰好一种通过。[题目与逐题基线](basics/README.md) · [地图配置](basic_levels.json) · [枚举验收](basic_check.py)

**综合题**在 13 × 8 的地图上建线，预算为 65。底层左半是原色方块，右半是红色圆片。顶层是蓝色星形的右上象限。预热 40 拍后连续测三个 60 拍窗口，每窗至少 7 件正确品且零错品。普通涂装参考线成本 46，每窗交付 10 件；快速涂装参考线成本 58，每窗交付 30 件。[完整规则](agent_rules.md) · [地图配置](level.json) · [参考布局与计分](reference_results.json)

[第 23、24 关的订单、试玩方法、逐层反馈示例与离线验收](advanced/LEVELS.md)

## 本地试玩

**Windows 快速启动。** 下载并解压仓库，或使用 Git 克隆。装好 Python 3.10 或更高版本并将其加入 PATH 后，双击 [play.cmd](play.cmd)，输入1–20选择对应题目；R仍可选择SF-010夜班交接。菜单从已登记题库动态生成。脚本首次启动时在仓库中建立虚拟环境并安装 Pillow，之后可离线试玩。本地游戏由浏览器连接到本机模拟器，无需模型 API 或 Node.js。关闭启动窗口即可停服。

**命令行启动。** Windows、macOS 和 Linux 均可在仓库根目录运行以下命令。原实验使用 Python 3.14 和 Pillow 12.2.0。第一组命令打开基础关 B01，第二组打开综合关。

独立模型运行器需要Python 3.11+；本次DS4.1记录使用Python 3.12.14和Pillow 13.0.0，对应依赖见[requirements-benchmark.txt](requirements-benchmark.txt)。各次实际版本保存在运行快照中。试玩依赖仍由requirements.txt固定。

```sh
python -m pip install -r requirements.txt
python basics.py play B01
```

```sh
python play.py
```

浏览器内选择设备和出口方向后点击格子放置。可推进时间观察物流，也可点击“冷启动验收”查看独立试车结果。将 B01 换成 B02 至 B06 即可切换基础题。

## 基线与执行证据

Pi 1.8.0 搭配 DeepSeek Flash（high），每题独立运行一次。基础题首次完整摆放通过 **4/6**，修改并提交后通过 **6/6**。综合题建成了稳定产线，三个窗口均为 0 件正确品、10 件错品；最终产品的蓝色顶层多出一个象限。[基础题逐帧回放索引](basics/README.md) · [综合题轨迹和错误分析](runs/20261209T032241573500Z/REPORT.md)

每个运行目录含动作记录、实际返回的 PNG、提交布局及结果。下载仓库后可用浏览器打开对应的 `replay.html` 逐帧回放。在 GitHub 网页中也可直接打开 PNG 和动作记录。以下命令运行模拟器测试、枚举一道基础题，以及从已保存的综合题动作重算得分，均可离线执行。

```sh
python test_factory.py
python basics.py check B02
python judge.py runs/20261209T032241573500Z/actions.jsonl
```

## 接入 Agent

支持 stdio MCP 的 Agent 可使用 `python mcode_factory_mcp.py <本次运行目录> <题目编号>` 启动游戏工具，例如 `python mcode_factory_mcp.py runs/night-shift-01 SF-010`。每次独立测评使用一个新目录，工具会保存动作与对应截图。

默认的 `python session.py` 提供综合题的标准输入输出接口。每行输入一个 JSON 动作，响应含通用回执、MIME 类型和 Base64 编码的 PNG。支持 `observe`、`inspect`、`edit`、`step`、`test`、`reset`、`submit`。仅把画面与回执传给参测模型。模型可见的设备规则随关卡提供。[基础规则](basics/rules.md) · [综合规则](agent_rules.md) · [Pi 适配器](pi-extension.mjs)

运行原基线需要 Node.js 22.19.0 或更高版本，并在当前终端配置环境变量 `DEEPSEEK_API_KEY`。在仓库根目录执行 `npm ci` 安装锁定版本的 Pi，再运行下列命令之一：

```sh
python basics.py run B01
python pilot.py
```

基础题新轨迹写入 `basics/runs/<关卡>/<运行编号>/`，综合题写入 `runs/<运行编号>/`。

## 全题验证与证据审计

无需模型 API 或 Node.js，可用 `python -B benchmark.py verify` 检查当前全部题目的参考产线、区分性反例和会话行为。加 `--exhaustive` 会重新穷举六道基础题的合法单设备布局。结果写入独立的 `reports/` 目录，不重写题库截图或已有实验记录。

`python -B benchmark.py audit <运行目录> [更多运行目录]` 会重放动作，核对回执、PNG 像素、提交结果和布局，并按模型配置分别报告覆盖缺口。维修题的产线通过与人工诊断评分分开记录。新运行会保存题目绑定、源码快照与运行环境，拒绝串题、并发控制、覆盖截图及不一致的续跑。[命令与判定说明](EVALUATION.md)

新增独立模型运行入口 `python -B model_benchmark.py --levels SF-010 --repeat 3`。已完成原提示与证据方法提示各三次真实盲测，六次产线验收均通过；逐项验证覆盖率和操作成本分别报告，诊断人工评分仍待复核。[实验协议](EXPERIMENTS.md) · [2026-12-10 实际结果](reports/20261210-blind-evaluation/RESULTS.md)

DeepSeek-v4.1-flash 已完成全部10题各一次的独立跑测，自动验收通过9/10；SF-009达到900秒时限后未正式提交，SF-010产线通过、诊断待人工评阅。全部297次动作与截图已核验。[DS4.1逐题结果与回放](reports/20261210-DS41/RESULTS.md)

SF-009已独立复测通用分层提示（`--protocol layered`）：同为high、900秒，60动作后仍超时未提交，九次试车均未通过；本次未观察到验收改善，原基线保留。[分层方法复测与证据](reports/20261210-DS41-SF009-layered/RESULTS.md)
