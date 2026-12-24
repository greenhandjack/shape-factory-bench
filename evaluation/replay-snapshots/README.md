# 冻结的历史重放源码

这些快照只由 `archive_replay.py` 在临时目录中加载，用于核对旧记录。当前实验、正式评分和界面均使用项目根目录中的修复后代码。快照不含凭据、运行记录或存档图片；重放不联网、不调用模型。

- `astra-20261220-21.zip`：来自本次收到的原始项目包的文本重放器及依赖；其中 engine.py、render.py、evaluation/scorecard.py 从仓库提交 `3612ba6f415461e0dc8eceee46fce8ccad97e3e7` 取回，逐一核对了 Astra 配置中记录的源文件 SHA-256。原包自带的首批适配兼容逻辑一并冻结。适用前两批 Astra 的旧关卡、公开输入和反馈画面。
- `astra-20261222.zip` 来自提交 `76a6f98`，用于第三批 SF-047 至 SF-052，对应配置中的题库标识 `1a5c7b4`。仅包含该批复核所需的源码和题目文件。
- `formal-50-v1.zip`：来自修复前的 `FactoryReason-main-50-active.zip`，供 `factoryreason-50-v1` 的已有调试记录使用。

整个压缩包的 SHA-256 固定在加载器中。Astra 归档使用 Pillow 内嵌 Aileron 字体；加载器只在历史子进程中恢复当时 DejaVu Sans 不可用的字体回退条件，不读取后来安装的机器字体。加载后仍由冻结的重放器逐动作校验题面、工具、关卡、回执、PNG 摘要和最终状态。任何不一致都会失败，不将当前画面摘要写回旧记录，也不跳过图片核验。原始 `results/` 文件保持不变。

第三批 Astra 同样使用内嵌 Aileron。DeepSeek 的 1214 批次依赖 [DejaVu Sans](DejaVuSans.ttf)（[字体许可](LICENSE_DEJAVU)）。加载器匹配原适配器与版本，验证字体 SHA-256 后仅将它复制到重放子进程的临时目录，无需系统安装。

## 统一自动评分之前的50题版本

`formal-50-v1.1.zip` 冻结DeepSeek实测使用的原源码和公开规则，SHA-256为 `b9393d27f6954cb425dccc7849a18459ddd4ba98f0d8492d28053e098534c3ee`。旧轨迹始终按当时实现逐帧复放；新版仅在独立派生报告中采用 automatic-contract-v1，不改写旧题面、动作、结果、图片摘要或人工待评历史。
