# Gemini、DeepSeek与Astra · 50题对照

Gemini使用用户2026-12-25提供的新代码，DS与Astra使用各自冻结的历史记录。评分策略均为automatic-contract-v1；没有重跑DS或Astra。

| 模型配置 | 正式题 | 自动通过 | 已交未达标 | 未交卷 |
| --- | ---: | ---: | ---: | ---: |
| Gemini 4 Argon | 50 | 43/50（86%） | 2 | 5 |
| DeepSeek V4.1 Flash 1214 | 50 | 37/50（74%） | 5 | 8 |
| GPT-6 Astra | 50 | 49/50（98%） | 1 | 0 |

Gemini与DS的题面、工具、关卡及动作额度摘要全部相同：38/50题；与Astra全部相同：37/50题。不同题面与版本不伪装成完全一致的输入。

这是整套Agent配置的描述性比较。客户端、提示封装、图像上下文、供应商默认参数和历史题面可能不同，不能把差异全部归因于模型本身。high只表示各接口的请求档位，不代表相同计算量。

[Gemini完整报告](REPORT.md) · [逐题三模型对照](three-model-comparison.csv) · [结构化汇总](three-model-summary.json)

| 题号 | 题目 | Gemini | DeepSeek | Astra | G/DS输入同源 | G/Astra输入同源 |
| --- | --- | --- | --- | --- | --- | --- |
| SF-001 | 弯道输送 | 通过 | 通过 | 通过 | True | True |
| SF-003 | 四分之一圆旋转 | 通过 | 通过 | 通过 | True | True |
| SF-006 | 双层堆叠 | 通过 | 通过 | 通过 | True | True |
| SF-007 | 双层皇冠产线 | 通过 | 通过 | 通过 | True | True |
| SF-008 | 三层交错装配 | 通过 | 未达标 | 通过 | True | True |
| SF-009 | 四层双色装配 | 未交卷 | 未交卷 | 通过 | True | True |
| SF-010 | 夜班交接 | 通过 | 通过 | 通过 | False | False |
| SF-011 | 鸢尾厂单机技改 | 通过 | 通过 | 通过 | True | True |
| SF-012 | 墨玉厂单机技改 | 通过 | 通过 | 通过 | True | True |
| SF-013 | 双线质检技改 | 通过 | 未达标 | 通过 | True | True |
| SF-014 | 四层交错订单 | 通过 | 未交卷 | 通过 | True | True |
| SF-015 | 共轴三层订单 | 通过 | 未交卷 | 通过 | True | True |
| SF-016 | 双色稀疏叠片 | 通过 | 通过 | 通过 | True | True |
| SF-017 | 双闸道装配 | 通过 | 通过 | 通过 | True | True |
| SF-018 | 裁切线交接 | 通过 | 通过 | 通过 | False | False |
| SF-019 | 停线后的第二个故障 | 通过 | 通过 | 通过 | False | False |
| SF-020 | 四层产线验收 | 通过 | 通过 | 通过 | False | False |
| SF-021 | 狭道绕行 | 通过 | 通过 | 通过 | True | True |
| SF-022 | 底部取样 | 通过 | 通过 | 通过 | True | True |
| SF-023 | 紧预算下的涂装节拍 | 通过 | 通过 | 通过 | True | True |
| SF-024 | 双速分流 | 通过 | 通过 | 通过 | True | True |
| SF-025 | 重叠堵塞后的交接 | 通过 | 通过 | 通过 | False | False |
| SF-026 | 耦合工位技改 | 通过 | 通过 | 通过 | True | True |
| SF-027 | 交替供料班 | 通过 | 通过 | 通过 | True | True |
| SF-028 | 临时换单 | 通过 | 通过 | 通过 | True | True |
| SF-029 | 叠后裁边 | 通过 | 通过 | 通过 | True | True |
| SF-030 | 双裁定位 | 通过 | 未达标 | 通过 | True | True |
| SF-031 | 三线涂装技改 | 通过 | 通过 | 通过 | True | True |
| SF-032 | 走廊换型 | 通过 | 通过 | 通过 | True | True |
| SF-033 | 双线瓶颈提速 | 通过 | 通过 | 通过 | False | False |
| SF-034 | 单点提速 | 通过 | 通过 | 通过 | False | False |
| SF-035 | 双模混检 | 通过 | 通过 | 通过 | False | False |
| SF-036 | 三站联装 | 通过 | 通过 | 通过 | False | False |
| SF-037 | 共口争料 | 通过 | 未交卷 | 通过 | False | False |
| SF-038 | 三层模具换单 | 通过 | 通过 | 通过 | True | True |
| SF-039 | 错峰接驳 | 未交卷 | 未交卷 | 通过 | True | True |
| SF-040 | 脉冲调机 | 未交卷 | 通过 | 通过 | True | True |
| SF-041 | 交接单核对 | 通过 | 通过 | 通过 | False | False |
| SF-042 | 六站双升 | 未达标 | 未交卷 | 未达标 | True | True |
| SF-043 | 星方双升 | 通过 | 未达标 | 通过 | True | True |
| SF-044 | 抢道双升 | 未交卷 | 未交卷 | 通过 | True | True |
| SF-045 | 叠层双升 | 未交卷 | 未交卷 | 通过 | True | True |
| SF-046 | 双单换形 | 通过 | 通过 | 通过 | True | True |
| SF-047 | 窗口轮单 | 通过 | 通过 | 通过 | True | False |
| SF-048 | 汇流共线 | 通过 | 通过 | 通过 | True | True |
| SF-049 | 时窗交接 | 通过 | 通过 | 通过 | False | False |
| SF-050 | 双色拼合 | 通过 | 通过 | 通过 | True | True |
| SF-051 | 蓄流配对 | 通过 | 通过 | 通过 | True | True |
| SF-052 | 叠后单涂 | 通过 | 通过 | 通过 | True | True |
| shift-dispatch-v4-rebook | 双票连续供货班 · 联检改期 | 未达标 | 未达标 | 通过 | True | True |
