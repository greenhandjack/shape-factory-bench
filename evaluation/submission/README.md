# 第 2 组 · 智能推理作业三提交包

FactoryReason 是面向多模态智能体的产线规划、诊断与优化 Benchmark。本压缩包面向课程提交整理，正式题单为 **50 题：47 道主测 + 3 道基础校准**；题号、角色、类别和难度以 `evaluation/catalog.json` 中 `role` 为 `main` 或 `calibration` 的记录为准。

## 交付内容

- `2_作业三.pdf`：最终项目报告；`report/FactoryReason.pdf` 是同一文件的源码目录副本。
- `report/`：LaTeX 源码、统计图表、背景与系统设计、案例分析和成员贡献记录。
- `README.md`、`DEVELOPMENT_LOG.md`、`GROUP_MEMBERS.md`：提交说明、开发更新日志和成员信息。
- `evaluation/`：目录、统一自动评分、题面校验、验证器、结果复核与打包脚本。
- `tasks/`、`basics/`、`advanced/`、`repairs/`、`upgrades/`、`dispatch/`、`candidate_v4/`、`references/`：正式题的题面、输入图、参考条件、反例和运行所需资源。
- `results/`：Astra、Gemini 4 Argon 与 DeepSeek V4.1 Flash 1214 的正式 50 题结果、逐动作轨迹及三模型对照。
- `engine.py`、`render.py`、`session.py` 等文件：模拟器、渲染器、交互会话及离线评测实现。
- `SUBMISSION-MANIFEST.sha256`：包内除自身外所有文件的 SHA-256 清单。

`basics/runs/` 与 `basics/validation/` 中的校准资源重复，提交包只保留验证器和正式题使用的 `basics/validation/`。包内也不含模型凭据、历史试跑和重复复判目录。

## 环境与安装

推荐 Python 3.14（要求 Python 3.10 或更高版本）及 Pillow 12.2.0。在解压目录执行：

```powershell
python -m pip install -r requirements.txt
```

离线验证不需要 API 密钥。重新编译报告需要 XeLaTeX；普通提交和评测无需 TeX。

## 评测与复现

在当前目录依次执行：

```powershell
python -X utf8 -B evaluation/verify_suite.py
python -X utf8 -B evaluation/compare_gemini.py results/gemini-4-argon
python -X utf8 -B -m unittest discover -v
python -X utf8 -B report/latex/generate.py
```

- `verify_suite.py`：检查正式 50 题的参考方案、维修存档、技改组合和反例。
- `compare_gemini.py`：从包内三模型正式轨迹重建逐题对照。
- `unittest discover`：运行随包保留的模拟器、接口、工具协议与 Gemini 适配测试。
- `report/latex/generate.py`：从当前正式记录重建报告统计表、附录 A 与部分矢量图。

依赖完整历史重放归档或早期试跑目录的回归测试保留在原仓库；提交包按课程容量限制未重复装入这些历史归档，因此 `verify_suite.py`、三模型对照、随包测试和报告数据重建是此包的独立离线验收流程。

三套配置各有 50 条正式会话，共 150 条、2,208 次操作。逐题对照见 `results/gemini-4-argon/THREE-MODEL-COMPARISON.md` 与 `results/automatic-comparison.csv`。

## 关于历史逐帧重放快照

课程提交包要求单份 ZIP 不大于 20 MiB。`evaluation/replay-snapshots/` 中保存的三个历史源码快照本身约 14 MiB，且内容是旧版本输入与程序的归档；为让本包保持单文件且保留全部正式轨迹，本包没有重复装入这些归档。三个历史快照及完整的 `check_results.py --replay` 流程仍保存在原仓库 `main`：

<https://github.com/greenhandjack/shape-factory-bench>

本包中的三模型正式结果、逐动作 `actions.jsonl`、回执 `events.jsonl`、配置、结果、指标和 `trace.txt` 均完整保留；当前 50 题验证器、三模型对照、随包单元测试和报告重建均可离线运行。
