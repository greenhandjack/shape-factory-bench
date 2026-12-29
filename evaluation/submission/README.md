# FactoryReason · 面向多模态智能体的产线规划、诊断与优化评测

《智能推理》第 2 组 · 47 道主测题与 3 道校准题

[报告 PDF](2_作业三.pdf) · [题目与验收材料](tasks.csv) · [三套配置逐题对照](results/comparison.csv) · [150 份记录](results/sessions.csv) · [成员分工](report/TEAM_CONTRIBUTIONS.txt)

| 配置 | 通过 | 已交未达标 | 未交卷 | 通过率 |
| --- | ---: | ---: | ---: | ---: |
| GPT-6 Astra | 49 | 1 | 0 | 98% |
| Gemini 4 Argon | 43 | 2 | 5 | 86% |
| DeepSeek V4.1 Flash 1214 | 37 | 5 | 8 | 74% |

## 离线复核

在解压目录执行。已在 Windows 11、Python 3.14 和 Pillow 12.2.0 下验证。安装依赖后，复核过程无需网络或模型账号。

```sh
python -m pip install -r requirements.txt
python -X utf8 -B evaluation/verify_formal.py --suite --replay
python -X utf8 -B evaluation/cases.py
```

第二条命令核验文件摘要、50 题参考条件与反例，重算统计，再重放 150 个会话的 2,208 次操作。第三条命令复算正文五个案例、输送带对照和表 8、9、15。单独重放一题可用 `python -X utf8 -B evaluation/verify_formal.py --agent astra --task SF-042`。

## 题目与判定

- `tasks.csv` 每行一题，路径相对本目录。`inputs/<题号>/` 包含工单、首帧和工具定义。`reference` 指向验收材料。调度题 V4 全称 `shift-dispatch-v4-rebook`。
- `evaluation/catalog.json` 登记题号、类别、难度和运行入口。`evaluation/verify_suite.py` 检查可解性与反例。`evaluation/scorecard.py` 按正式提交和全部客观约束判定，诊断文字不计分。
- [结果字段与轨迹](results/README.md)说明如何定位实际输入和逐步动作。[报告源码](report/latex/README.md)可用 XeLaTeX 编译。

独立评测时每题使用新进程与空会话，只开放工单和 `factory` 工具。`python -X utf8 -B text_mcp.py prompt SF-042` 可查看题面。客户端为 `text_codex.py`、`text_gemini.py`、`text_deepseek.py`，参数为题号和新输出目录。新评测需要相应模型权限，配置见报告第 4 节。
