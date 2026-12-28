# FactoryReason 报告

在本目录执行两次 XeLaTeX 即可生成 `main.pdf`。图表和首帧已随源码提供。定稿环境为 Windows 11、TeX Live 2026、宋体及 Times New Roman。缺少对应字体时使用 Fandol 宋体及 TeX Gyre Termes，分页可能变化。

```sh
xelatex -halt-on-error -interaction=nonstopmode main.tex
xelatex -halt-on-error -interaction=nonstopmode main.tex
```

## 离线复核与图表重建

在仓库或提交包根目录安装 `requirements.txt` 中的依赖后执行。

```sh
python -X utf8 -B evaluation/verify_formal.py --suite --replay
python -X utf8 -B evaluation/cases.py
python -X utf8 -B report/latex/generate.py
```

前两条命令重放三套配置的正式 150 个会话，复核题目、五个案例和全题集统计。最后一条从 `results/sessions.csv`、`results/comparison.csv` 和逐题动作重建 `figures/` 下的统计表、图 2、图 3 和附录 A。案例表与图 4、图 5 在 `main.tex` 中排版。重建后重新编译即可。
