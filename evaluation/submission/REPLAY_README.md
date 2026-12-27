# 历史重放快照说明

课程提交 ZIP 为保持单文件不超过 20 MiB，没有重复打包三个已压缩的历史源码快照。完整的 `evaluation/replay-snapshots/`、原始重判目录和 `check_results.py --replay` 流程仍保存在 GitHub 仓库 `main`：

<https://github.com/greenhandjack/shape-factory-bench>

提交包中的正式结果与原始逐动作证据已经保留，可用以下命令复核当前 50 题和三模型对照：

```powershell
python -X utf8 -B evaluation/verify_suite.py
python -X utf8 -B evaluation/compare_gemini.py results/gemini-4-argon
```
