# 20题项目开发快照

本包保留原项目、历次实验记录，以及新增的SF-014—020七道挑战候选题。当前登记20题，距离50题目标还剩30个规划位置；SF-008/009的原版订单来源审核、最终课程PDF和团队贡献记录仍属后续工作。这里不是50题课程最终交付。

## 从哪里看

- [20题目录与启动方法](README.md)
- [新增7题的公开题面、机制和配对关系](tasks/CHALLENGE_BATCH2.md)
- [新增7题真实DS4.1基线结果](reports/20261210-challenge-batch2/RESULTS.md)
- [全部20题离线验收](reports/20261210-challenge-batch2/validation-all/verify.md)
- [36项回归记录](reports/20261210-challenge-batch2/test-results.txt)
- [50题建设路线](ROADMAP.md)

## 运行与复核

建议使用Python 3.12。独立模型运行器要求Python 3.11+；仅本地试玩支持Python 3.10+。本次DS4.1实验记录的环境为Python 3.12.14、Pillow 13.0.0、Codex CLI 0.146.0，各次真实配置和哈希以model_runs内metadata.json及manifest.json为准。

```sh
python -m pip install -r requirements-benchmark.txt
python -B benchmark.py verify
python -B -m unittest discover -v
python play.py --level SF-014
```

Windows双击play.cmd会按原试玩依赖requirements.txt创建虚拟环境，菜单可输入1—20选择题目。requirements.txt固定Pillow 12.2.0，requirements-benchmark.txt固定本次基线的Pillow 13.0.0；两种版本分别核对，不把历史图像版本混为一谈。

## 数据和判定边界

每道新题包括公开题面task.md、宿主level.json和私有参考/反例validation.json。模型只能通过factory看到公开规则、PNG及通用回执，不能访问私有文件。四道建造题和三道维修题共提供65个显式反例；维修题还检查全部不完整修复组合的窗口产出。

真实模型轨迹、截图、快照和回放保存在model_runs/20261210-DS41-challenge-batch2。未提交、超时及未通过保留原始状态，不用参考解替模型提交。维修题自动只检查维修说明非空，其语义诊断分数保留待人工复核。第一次实际test可能是空布局探测，不直接解释为第一次完整方案的成败。

本批7题已全部试测收尾：4题正式产线验收通过，3题超时未提交；SF-014和SF-017均出现生成长度上限后的重试，不能单独作为纯推理失败证据。SF-015的11次非空试车均未通过；SF-016及3道维修题均经过多次试车后提交通过。完整结果与首次通过时间见本包的RESULTS.md和CASES.md，维修文字诊断仍待人工评分。

SF-019与SF-016、SF-020与SF-014包含披露的子装配配对关系，各次模型上下文独立。每题仅一次试测，不能宣称稳定难度或模型排名；课程指定模型版本还需对照真实课程通知。

## 压缩包完整性

打包脚本authoring/package_release.py要求本批7份模型结果均收尾且通过证据审计，随后生成PACKAGE_MANIFEST.json，列出包内文件大小与SHA-256。打包后检查ZIP CRC、完整解压、逐文件哈希，并在解压副本重新运行20题验收、回归与控制台/链接检查。节点依赖、虚拟环境、字节码、凭据文件和运行锁不打包；安装依赖后可重跑。

压缩包旁的.checks.json记录实际解压检查和ZIP SHA-256，发送回执另存于交付目录。ZIP内的PACKAGE_MANIFEST.json可用于独立核对文件，不依赖原电脑的绝对路径。
