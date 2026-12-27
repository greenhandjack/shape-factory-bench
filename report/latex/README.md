# FactoryReason 报告源文件

在本目录用 XeLaTeX 连续编译两次。主文件为 `main.tex`，图表和首帧已包含在 `figures/`，直接编译无需访问实验目录。

```sh
xelatex -halt-on-error -interaction=nonstopmode main.tex
xelatex -halt-on-error -interaction=nonstopmode main.tex
```

定稿使用 Windows 11、TeX Live 2026、宋体和 Times New Roman。缺少这些字体时使用 Fandol 宋体及 TeX Gyre Termes，分页可能略有变化。

## 从当前仓库重建统计图表

在仓库根目录运行：

```sh
python -X utf8 -B report/latex/generate.py
```

该脚本使用 Python 标准库，读取 `evaluation/catalog.json`、`results/combined.csv` 和 `results/gemini-4-argon/summary.json`，按正式 50 题重建 `figures/` 中的统计表与附录 A。随后在本目录重新编译即可。正文图 4、5 和案例表格在 `main.tex` 中直接排版；SF-049 首帧随源码保存在 `figures/SF-049.png`。

## 离线复核

在仓库根目录执行：

```sh
python -X utf8 -B evaluation/verify_suite.py
python -X utf8 -B evaluation/check_results.py --replay
python -X utf8 -B evaluation/compare_gemini.py results/gemini-4-argon
python -X utf8 -B -m unittest discover -v
```

第一条检查正式 50 题的参考方案、维修存档、技改组合和反例；第二条校验并逐步重放 Astra 与 DeepSeek 原批次的 104 个会话；第三条按现有正式记录重建三模型对照；第四条运行自动评分、轨迹与结果完整性测试。所有命令均为只读，只有 `compare_gemini.py` 会重建三份派生对照文件。
