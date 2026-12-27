# FactoryReason 报告源文件

在本目录用 XeLaTeX 连续编译两次。主文件为 `main.tex`，图表和首帧已包含在 `figures/`，直接编译无需访问实验目录。

```sh
xelatex -halt-on-error -interaction=nonstopmode main.tex
xelatex -halt-on-error -interaction=nonstopmode main.tex
```

定稿使用 Windows 11、TeX Live 2026、宋体和 Times New Roman。缺少这些字体时使用 Fandol 宋体及 TeX Gyre Termes，分页可能略有变化。

## 按正式记录重建表格和图像

将解压后的 `2_作业三` 与本目录并列，运行 `python -B -X utf8 generate.py ../2_作业三`，再重新编译。该脚本使用 Python 标准库，读取 `results/sessions.csv`、`results/comparison.csv`、各题的 `actions.jsonl` 和 SF-049 的首帧。图 4、5 与案例表格在主文件中直接排版，数值可在提交目录运行 `python -B -X utf8 benchmark/evaluation/cases.py` 核对。
