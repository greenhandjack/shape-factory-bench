# Shape Factory Bench · 图形工厂 Agent 测评

Agent 观察工厂截图，放置和转向设备，把原料加工为订单要求的零件。当前已编号的 23 题中，常规测评使用 **3 道基础校准题和 7 道主测题**，另有 3 道专项诊断和 10 道[候选题及验收记录](evaluation/pr1-review.md)。候选题可用 `python play.py --level SF-014` 等编号启动。难度与能力指标见[测评方案](evaluation/guide.md)，常规运行清单可用 `python evaluation/scorecard.py list` 导出。

## 更新日志

### 2026-12-15 · 题库进度与长期规划测试

**已准备 21 / 50 题（42%），还需补充 29 题。** 其中 10 题用于常规测评，11 题为候选。按任务类型统计，已有基础校准 3 题、产线构建 10 题、故障维修 4 题、工艺技改 3 题、生产调度 1 题。3 道专项诊断题单列，同一道调度题的不同版本只计一次。

- **已发布**：[PR #1](https://github.com/greenhandjack/shape-factory-bench/pull/1) 的 10 道题已全部接入，统一编号为 [SF-014 至 SF-023](evaluation/pr1-review.md)，包括 7 道构建题和 3 道维修题。已验证 10 个参考解、71 个反例，复核 10 条基线轨迹。可用 `python play.py --level SF-014` 试玩，替换编号即可切换关卡。
- **本地验证完成，尚未发布**：L4「双票连续供货班」第四版引入 4 辆共享周转车、14 个发运窗口和临时联检。Qoder + Qwen4-Max 完整盲测在第 7 窗后停止，未提交。独立接班测试从第 7 窗开始，满足全部合同，累计交付 310 件，距两种算法共同验证的最优值 320 件差 10 件。仓库当前可运行[第三版](dispatch/README.md)。
- **下一步**：优先补充生产调度、工艺技改和故障维修题，按[统一测评方案](evaluation/guide.md)继续验证候选题。

## 题目目录

统计使用固定编号 `task_id`。新题顺延编号，旧名称可继续用于启动和复判。[编号映射（JSON）](task_ids.json)

| 编号 | 原关卡名 | 任务 | 验收重点 | 初始地图 |
| --- | --- | --- | --- | --- |
| SF-001 | B01 | 将原色右半圆转弯送往交付口 | 侧面接料，物流转向后保持零件姿态 | [查看](basics/validation/B01/initial.png) |
| SF-003 | B03 | 把左上四分之一蓝圆旋转到右上 | 区分传送方向与零件自身旋转 | [查看](basics/validation/B03/initial.png) |
| SF-006 | B06 | 以蓝圆打底，在右上叠一块红色方块 | 后方进底料、左侧进顶料 | [查看](basics/validation/B06/initial.png) |
| SF-007 | split-crown-01 | 从三路原料制造双层零件，顶层仅保留右上蓝色星形象限 | 多步加工、空间布线、成本与稳定产量 | [查看](initial.png) |
| SF-008 | shapez-23 | 三层青色圆片与黄色星形交错装配 | 对角象限、交替朝向、双次叠层 | [查看](advanced/validation/shapez-23/initial.png) |
| SF-009 | shapez-24 | 四层双色星形订单 | 多线进料、异色对角星形、四层顺序 | [查看](advanced/validation/shapez-24/initial.png) |
| SF-010 | shift-change | **夜班交接**：接手夜班的运行存档，诊断混合交货并局部修复产线 | 多线故障定位、质量与节拍、诊断证据 | [存档截图](repairs/shift-change/initial.png) |
| SF-011 | junction-iris | 年度技改·鸢尾厂 | 单机升级选择、三种产量预测 | [查看](upgrades/SF-011.png) |
| SF-012 | junction-onyx | 年度技改·墨玉厂 | 单机升级选择、三种产量预测 | [查看](upgrades/SF-012.png) |
| SF-013 | overflow-contract | 双线质检技改，六台设备选两台 | 汇流优先级、错品溯源、零缺陷产量优化 | [查看](upgrades/SF-013.png) |

**换班调度**使用独立的班次操作接口。[运行方法与三版工单](dispatch/README.md)。第三版是 L4 候选，前两版保留作开发对照。

专项诊断沿用 SF-002（切割）、SF-004（染色）、SF-005（同层拼合）的原编号、启动方式和历史结果。[六题详细记录](basics/README.md) · [机器可读的分级和用途](evaluation/catalog.json)

SF-013 可用 `python play.py --level SF-013` 或 Windows 菜单 Q 启动。[公开题面](upgrades/overflow-task.md) · [全部升级组合的模拟结果](upgrades/overflow-validation.json) · [Qoder 盲测与错因分析](upgrades/overflow-study.md)

**年度技改**可在 Windows 菜单按 I 或 O，或运行 `python play.py --level SF-011`、`python play.py --level SF-012`。两道题共用[公开题面](upgrades/task.md)。出题方可运行 `python upgrades/verify.py` 重算[配对验收记录](upgrades/validation.json)。

**维修题**可在 Windows 启动菜单按 R，或运行 `python play.py --level SF-010`。参测 Agent 通过游戏截图观察现场，须在 100 次游戏操作内提交产线和书面诊断。[公开题面](repairs/shift-change/task.md) · [出题方验收说明](repairs/shift-change/validation.md)

在仓库根目录运行 `python repairs/shift-change/verify.py` 可离线验证这道维修题。要复判一份完整布局，可运行 `python judge.py --level SF-010 repairs/shift-change/save.json`。输出包含 `task_id`、是否通过、各窗口合格件数和错品数，此处的原始交接存档应判为未通过。

**基础题**共用 6 点建造预算，每题最多放置一台设备。预热 8 拍后连续测两个 18 拍窗口，每窗至少 3 件正确品且零错品。逐关枚举全部合法布局，每关恰好一种通过。[题目与逐题基线](basics/README.md) · [地图配置](basic_levels.json) · [枚举验收](basic_check.py)

**综合题**在 13 × 8 的地图上建线，预算为 65。底层左半是原色方块，右半是红色圆片。顶层是蓝色星形的右上象限。预热 40 拍后连续测三个 60 拍窗口，每窗至少 7 件正确品且零错品。普通涂装参考线成本 46，每窗交付 10 件；快速涂装参考线成本 58，每窗交付 30 件。[完整规则](agent_rules.md) · [地图配置](level.json) · [参考布局与计分](reference_results.json)

[第 23、24 关的订单、试玩方法、逐层反馈示例与离线验收](advanced/LEVELS.md)

## 本地试玩

**Windows 快速启动。** 下载并解压仓库，或使用 Git 克隆。装好 Python 3.10 或更高版本并将其加入 PATH 后，双击 [play.cmd](play.cmd)，按 1–6 选择基础关，按 7 选择综合关，按 8 或 9 选择原版目标复刻关，按 R 选择 SF-010 夜班交接。脚本首次启动时在仓库中建立虚拟环境并安装 Pillow，之后可离线试玩。本地游戏由浏览器连接到本机模拟器，无需模型 API 或 Node.js。关闭启动窗口即可停服。

**命令行启动。** Windows、macOS 和 Linux 均可在仓库根目录运行以下命令。原实验使用 Python 3.14 和 Pillow 12.2.0。第一组命令打开基础关 B01，第二组打开综合关。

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
