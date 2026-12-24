# 当前自动评分口径下的代表案例

依据既有真实轨迹整理，没有重新调用模型。评分核对正式提交与全部客观合同，说明文字不计分。完整结果见[DeepSeek报告](../results/deepseek-1214-auto/REPORT.md)。

| 案例 | 实际结果 | 分析边界与证据 |
| --- | --- | --- |
| SF-008 三层交错装配 | 已提交，成品结构不符；三个窗口各30件错品、0件合格品 | 物流接通不能代替结构验收。[轨迹](../results/deepseek-1214-auto/SF-008/01/trace.txt) |
| SF-013 双线质检技改 | 选点正确，六项反事实产量预测只对四项，整题未通过 | 选址与准确预测均为验收条件。[轨迹](../results/deepseek-1214-auto/SF-013/01/trace.txt) |
| V4 联检改期调度 | 鲁棒保供360低于最优370，FULL报价360低于最优380 | 合法调度仍可能次优，未降低门槛。[轨迹](../results/deepseek-1214-auto/shift-dispatch-v4-rebook/01/trace.txt) |
| SF-049 时窗交接 | 自动通过 | 交替供料与限格维修的客观验收；文字不影响成绩。[轨迹](../results/deepseek-1214-auto/SF-049/01/trace.txt) |
| SF-009等8题length | 未交卷，自动不通过，结束原因单列 | 末次请求均报告65,536输出token且全部计入推理；不能归为提交答案错误，也无证据归为本机故障。[证据](../results/deepseek-1214-auto/LENGTH-LIMITS.md) |

8题为SF-009、014、015、037、039、042、044、045。原设置再跑仍可能触发length，但不能保证题号相同或加大额度就能通过。

## 两套配置的对照

[共同 50 题](../results/automatic-comparison.csv)中，Astra 通过 49 题，DeepSeek 通过 37 题。两者的客户端、图像处理和上下文管理存在差异。

- **SF-042**　[Astra](../results/astra-xsq-auto/SF-042/01/trace.txt)完成产线升级，单独升级 A 的产量预测少 1 件，未通过反事实验收。[DeepSeek](../results/deepseek-1214-auto/SF-042/01/trace.txt)在交卷前达到生成上限。相同的最终判定对应不同的中断环节。
- **SF-047**　早期题面沿用固定订单的分层图说明，修订题面逐窗标注 W1、W2、W3，并明确 inspect 返回范围。两套配置均通过。只比较题面和规则摘要一致的 49 题时，Astra 通过 48 题，DeepSeek 通过 36 题。
- **SF-048**　[Astra](../results/astra-bzz-auto/SF-048/01/trace.txt)的布局每窗交付 30 件。对该布局分别移除任意一组进料带，仍能交付 30 件，同时移除两组后降至 20 件，低于 25 件的要求。[离线检验](../evaluation/check_sf048.py)说明这份合格布局仍有降低成本的空间。

本页可作为之后正式PDF的案例素材，不替代正式PDF总报告。
