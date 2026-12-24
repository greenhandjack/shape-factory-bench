# 统一自动评分：automatic-contract-v1

50题都使用同一原则：**正式提交，并经模拟器重放满足本题全部客观约束，自动判通过；否则不通过。** 各题约束值和任务内容可以不同，判定过程全部自动，不需要人工查阅。

| 题型 | 保留的自动验收条件 |
| --- | --- |
| 基础、构建、维修 | 成品结构、形状、颜色、层序、朝向；每窗合格产量和零错品；预算、动作上限以及适用的最终改动格数 |
| 技改 | 合法升级组合、产线合同和所有要求的反事实预测 |
| 换单 | 首单验收、第二单合同以及换单改动上限 |
| 独立调度 | 合法发运、质量、路由、截止时间、共享车辆、鲁棒最优以及两份改签报价 |

维修诊断与技改说明保留为可选分析文字，不设置语义分数。维修不填说明也可提交；写了正确或错误的说明都不能替代产线客观验收。旧版`--diagnosis 0..4`仅为兼容注释，不影响结果，也不再生成`pending_review`。

`automatic_pass`为最终布尔值，`strict_pass`保留为相同值的兼容字段。批次中的`pass`表示通过，`failed`表示已提交但合同未达标，`unsubmitted`表示未交卷且自动不通过；`missing`表示没有该题实测，不伪造失败记录。服务端length等停止原因另存证据，不能直接归因为答案错误。

## 原始实验与新评分口径

这是明确的评分政策修订，不伪称旧题面当时没有说明要求。旧Astra与DeepSeek的原配置、公开输入、动作、事件、布局、原评分、图片摘要和旧报告完整保留。新版报告位于独立的`*-auto`目录，只更新派生指标与汇总；没有重新调用模型，也没有给旧人工诊断补填4分。

旧轨迹始终使用对应冻结源码验证，包含原提交协议和字体条件。新评分器从经过原实现复算的客观合同结果派生自动通过与否。两套模型对同一道题采用相同新口径；其他错品、预测错误、调度次优和未交卷结果不改变。

新版本`factoryreason-50-v1.2`的公开题面已标明说明可选；既有实测仍标记其原始题库版本，不将离线重评分说成新版重新跑测。后续若对新题面或生成预算再做实验，必须另建批次保留记录。

## 离线重评分

在项目根目录运行，输出目录须不存在且与原目录分开：

```sh
python evaluation/regrade.py results/astra-v1 results/astra-v1-auto-new --adapter text_codex.py
python evaluation/regrade.py results/astra-xsq results/astra-xsq-auto-new --adapter text_codex.py
python evaluation/regrade.py results/astra-bzz results/astra-bzz-auto-new --adapter text_codex.py
python evaluation/regrade.py results/deepseek-1214-original results/deepseek-1214-auto-new --adapter text_deepseek.py
```

每批先逐动作核对历史帧摘要和回执，再复算客观合同、生成维修回退分析和证据审计。`regrade-origin.json`记录原文件哈希，`policy-delta.json`列出评分变化，并检查原始文件及复制的核心证据均未改写。

## 本次验证

- 三批 Astra 和一批 DeepSeek 合计 104 个会话，1,928 次操作通过历史重放核对。
- 全50题参考方案和反例的离线验收通过。
- 10道维修题均检查不附说明的正确修复可以通过、坏产线不能被说明文字或旧人工分数放行。
- 历史源码快照、原提交协议、回执防伪、额度上限、技改预测和独立调度校验保留。

[当前正式题单](../results/README.md)中，Astra 通过 49/50（98%），DeepSeek 通过 37/50（74%）。两套配置的 10 道维修题均已计入各自的通过总数。
