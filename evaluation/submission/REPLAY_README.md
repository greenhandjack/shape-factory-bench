# 离线重放资源

三份源码快照包含 Astra 与 DeepSeek 重放所需的原版程序、地图和工单。Gemini 使用本包的 v1.2 程序。各会话由 `config.json` 中的 `suite_version` 选择运行版本。快照校验值见上级目录 `__init__.py`，随附字体的许可见 `LICENSE_DEJAVU`。

在包根目录运行 `python -X utf8 -B evaluation/verify_formal.py --suite --replay` 即可自动加载资源并核对图片摘要。
