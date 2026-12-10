# DeepSeek 4.1 全题跑测结果

请求模型为deepseek-v4.1-flash，high思考配置，单题上限900秒；图片预检实际返回deepseek-v4.1-flash-1017，正确识别图片。使用独立提供方配置，全局配置保持不变。
全部10题均有实际执行记录，自动验收通过9/10；共297次动作，模型执行累计2483.2秒。超时或未提交不记通过，逐项证据核验状态保留。维修诊断评分另列待人工评阅。

| 题目 | DS 4.1结果 | 正确品/窗口 | 错品/窗口 | 成本 | 动作 | 秒 | 已有Sol参考 |
|---|---|---|---|---:|---:|---:|---|
| [SF-001](../../model_runs/20261210-DS41-full-baseline-v2/trials/01-SF-001-r01/replay.html) | 通过 | [18, 18] | [0, 0] | 1 | 6 | 21.9 | 通过，4动作 |
| [SF-002](../../model_runs/20261210-DS41-full-baseline-v2/trials/02-SF-002-r01/replay.html) | 通过 | [18, 18] | [0, 0] | 3 | 17 | 73.0 | 通过，4动作 |
| [SF-003](../../model_runs/20261210-DS41-full-baseline-v2/trials/03-SF-003-r01/replay.html) | 通过 | [18, 18] | [0, 0] | 2 | 9 | 31.1 | 通过，5动作 |
| [SF-004](../../model_runs/20261210-DS41-full-baseline-v2/trials/04-SF-004-r01/replay.html) | 通过 | [3, 3] | [0, 0] | 4 | 6 | 19.4 | 通过，4动作 |
| [SF-005](../../model_runs/20261210-DS41-full-baseline-v2/trials/05-SF-005-r01/replay.html) | 通过 | [18, 18] | [0, 0] | 5 | 23 | 131.6 | 通过，4动作 |
| [SF-006](../../model_runs/20261210-DS41-full-baseline-v2/trials/06-SF-006-r01/replay.html) | 通过 | [18, 18] | [0, 0] | 6 | 22 | 128.1 | 通过，4动作 |
| [SF-007](../../model_runs/20261210-DS41-full-baseline-v2/trials/07-SF-007-r01/replay.html) | 通过 | [30, 30, 30] | [0, 0, 0] | 57 | 66 | 487.0 | 通过，8动作 |
| [SF-008](../../model_runs/20261210-DS41-full-baseline-v2/trials/08-SF-008-r01/replay.html) | 通过 | [30, 30, 30] | [0, 0, 0] | 112 | 34 | 386.5 | 通过，9动作 |
| [SF-009](../../model_runs/20261210-DS41-full-baseline-v2/trials/09-SF-009-r01/replay.html) | 超时未提交 | — | — | — | 74 | 900.6 | 通过，12动作 |
| [SF-010](../../model_runs/20261210-DS41-full-baseline-v2/trials/10-SF-010-r01/replay.html) | 产线通过，诊断待评 | [60, 60, 60] | [0, 0, 0] | 230 | 40 | 304.0 | 产线3/3，诊断待评 |

SF-009实际已执行74次动作，达到原定时限后未完成；保留原始错误：Wall-clock limit (900 seconds)。没有补写提交或通过。证据核验状态：True。

## 过程指标

六道单设备基础题首次合法放置后布局通过1/6；全部题目动作被拒绝共18次。首次合法放置不包含格式错误等被拒绝的请求，也不用于衡量复杂题的分步建线；可能包含主动探测，不能直接等同于首次完整方案正确率。

切割题SF-002的原始轨迹包含字符串坐标、尝试超出单设备限制及错误设备，最终通过反馈修正。完整拒绝回执和试车结果都保留，不因最终通过抹掉过程错误。

## 比较范围

已有Sol九题是昨日单次实验（单题时限1800秒），维修题为本日原提示三次实验（单题时限900秒）；提供方路由、模型元数据与部分运行器版本不同，因此这里只做逐题结果参考，不能把时长差直接归因于模型，也不构成稳定排名。DS本轮每题仅一次。

只使用公开题面、factory工具与模型实际收到的PNG。原题目、预算和验收规则保持不变。人工诊断分数不由自动产线通过推断。

## 文件与复现

- [运行器原始汇总](../../model_runs/20261210-DS41-full-baseline-v2/REPORT.md)
- [图片与模型身份预检](integration-preflight.json)
- [提供方与全局配置核对](provider-route.json)
- [全部动作与截图审计](audit/audit.md)
- [自动回归测试](test-results.txt)
- [结构化结果](results.json)

- [错误与恢复过程案例](ERROR_STUDY.md)

- [四层题超时布局离线复判（非正式提交）](SF009-offline-recheck.json)

首个未执行任何模型动作的目录因CLI模型目录格式不匹配被排除，修正后从新目录启动，未计为模型题目失败。

```sh
python -B provider_benchmark.py --profile deepseek-v4.1-flash --out model_runs/new-ds41-run
```
