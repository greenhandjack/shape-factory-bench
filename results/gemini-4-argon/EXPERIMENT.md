# Gemini 4 Argon正式50题实验约定

基于用户2026-12-25指定的shape-factory-bench-main (1).zip。题库factoryreason-50-v1.2，47主测及3校准；模拟器、题面、关卡、评分器和DS/Astra原记录保持原字节。仅新增Gemini客户端、批处理和离线检查/对照脚本。

请求模型gemini-4-argon；每次实际响应必须严格为google/gemini-4-argon，否则立即停用该响应并停止新任务。使用用户已有Gemini配置，通过雷火OpenAI兼容接口请求，不切换本机Codex或Gemini配置。

每题独立进程、空上下文，只开放factory。请求reasoning_effort=high；温度和生成上限为服务默认。每题1800秒、题面动作额度（无原生上限时100次），4并发；观察、无效操作、重置均计次。原生PNG在内存发送，不持久化图片、编码、隐藏推理或供应商思考签名。签名及必需隐藏字段只在内存中用于连续工具调用。

保留公开输入、模型标识、配置、动作、回执、事件、图片SHA-256、最终布局/调度、分数、相对时间和用量。所有正式提交逐动作重放后按automatic-contract-v1自动验收，无人工评阅。

Gemini网关的completion_tokens可能仅含可见输出，reasoning_tokens另计。仅在total=prompt+completion+reasoning明确成立时，将推理加入标准outputTokens；若total=prompt+completion则不重复加。每个响应原usage也保留。缓存属于输入子项，推理属于统一输出子项，总token始终沿用服务原值；用量不等于计费金额。

保留首次有效尝试。已交错答、正常未交卷、动作耗尽、length或模型超时不择优重跑。仅技术异常至多另开一次尝试；所有尝试均披露。认证、额度、模型身份或通道全局阻塞时停止启动后续任务，已在途请求按真实回执处理。

预检为独立的非题目视觉代码/工具往返，不计50题成绩。预检含一个名称前缀校验失败请求及后续两个成功请求；计数差异和已返回用量在preflight.json披露。DS与Astra在本轮只读历史数据，不重新调用。
