# 历史更新记录

以下题数、成绩和人工待评文字属于当时版本，当前以[统一自动评分](results/README.md)及[正式50题目录](README.md#题目目录)为准。

## 更新日志

### 2026-12-24 · 两套配置全量对照

- [50 题逐题对照](results/automatic-comparison.csv)包含三批 Astra 和一批 DeepSeek 的全部正式题，自动通过数分别为 49 和 37。SF-047 的题面差异在表中单列。
- 恢复第三批源码与原字体环境，离线重放 104 个历史会话的 1,928 次操作。统一索引保留实测时和当前的题目角色。

### 统一自动评分版 · factoryreason-50-v1.2

- 全部50题统一按正式提交和模拟器客观合同自动判定，不需要人工评阅。
- 维修诊断文字改为可选分析备注；不为空、为空或未附说明均不改变验收结果。
- 成品、产量、预算、改动、技改预测、换单和调度最优条件保持不变。
- Astra与DeepSeek原始记录冻结保留，新策略的离线复判另行发布，明确区分评分政策变化与新的模型运行。

### 50 题修复版 · factoryreason-50-v1.1

- 复判统一检查关卡操作额度；未设置原生额度的题使用 100 次上限，配置不能抬高限额。
- 报告在生成文件前校验全部正式题（含 V4）的推理档位和配置指纹，provider 纳入配置比较。
- 固定目标恢复逐层展示，真正轮换目标仍按窗口展示；SF-047 的现场合格与错品按交付当窗目标统计。
- 历史复放自动加载[冻结源码和字体条件](evaluation/replay-snapshots/README.md)，仍逐动作核对 PNG 摘要、回执和评分，不改写历史记录。
- 默认仍为 50 题。新增针对上述问题的反例及正常边界回归；新实验使用新输出目录，已有历史记录按其冻结版本复放。

### 50 题正式版 · 独立调度转入主测

- 「双票连续供货班 · 联检改期」转为 L4 正式主测，默认题库共 50 题。题面、初始画面、试玩菜单、统一评分和离线验收均已接通。
- 批量运行默认使用 `--group active`，恰好覆盖 50 道正式题；V3 等历史版本仅用于单独对照。统一评分重放发运、合同、车辆与两份改签报价，不直接采信存档中的通过标记。
- [50 道正式题的离线验收](evaluation/offline-results.json)全部通过，包含调度参考记录及未结班、未完成改签两个反例。
- 新一轮题库版本为 `factoryreason-50-v1`。历史 Astra 批次保留原始范围和成绩；新增题与待人工评阅项仍需单列。

### 2026-12-21 · 合入六道扩展题，默认题单达到 49 题

- 新增 SF-047 窗口轮单、SF-048 汇流共线、SF-049 时窗交接、SF-050 双色拼合、SF-051 蓄流配对、SF-052 叠后单涂，快捷键为 `Z13` 至 `Z18`。其中 SF-047 引入分窗轮换目标、分时供料与逐窗判定；SF-049 为限改两格的交替供料维修题；SF-051 为交替供料下的融合配对构建题。
- [49 道默认题离线验收](evaluation/offline-results.json)全部通过，新增六题的 8 组参考方案与 23 组反例符合预期。
- [新增 6 题设计、区分度与验收依据（含解答）](tasks/EXTENSION_SF-047-052.md)。

### 2026-12-21 · 六题进入主测，公布 Astra 全题记录

- 合入 [XSQ 分支提交](https://github.com/greenhandjack/shape-factory-bench/commit/3612ba6f415461e0dc8eceee46fce8ccad97e3e7)。SF-041 核对交接单，SF-042 至 045 在六个工位中选择两个升级并预测三种配置，SF-046 在两笔订单之间限改三格。快捷键为 `Z7` 至 `Z12`。
- [43 道默认题离线验收](evaluation/offline-results.json)全部通过，新增 16 组正例与 59 组反例符合预期。[设计与验收依据（含解答）](tasks/EXTENSION_SF-041-046.md)
- [Astra 跑测与逐题轨迹](results/README.md)覆盖全部 46 道编号题及两版独立调度。新增六题机器验收通过 5 题，主测合计 **39/40**，其中 9 份维修诊断待人工评阅。[SF-042](results/astra-xsq/SF-042/01/trace.txt) 选对两台设备，单升 A 的预报少计一件。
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
