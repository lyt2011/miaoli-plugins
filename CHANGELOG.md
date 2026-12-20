# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.8.0 - 2026-12-20

破坏性清理与许可证统一：删除 `miaoli-channel`、`miaoli-disposer-stack`、`miaoli-tool` 三个包；仓库及 4 个包的许可证元数据统一为 MITNC-1.0（MIT + NO CLAUDE，SPDX: `LicenseRef-MITNC-1.0`）。

### Changed

- **删除 3 个包（破坏性）**
  `basic/miaoli-channel`、`basic/miaoli-disposer-stack`、`basic/miaoli-tool` 从仓库移除，不再维护；PyPI 上已有版本仍可安装，但不再更新。当前可安装的包 4 个：`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`。
- **许可证统一为 MITNC-1.0**
  仓库根新增 `LICENSE`（SPDX: `LicenseRef-MITNC-1.0`）；4 个包的 `pyproject.toml` 中 `license = { text = "MIT" }` 改为 `license = { text = "LicenseRef-MITNC-1.0" }`，每个包内新增一份与仓库根逐字节一致的 `LICENSE`；`miaoli-pipeline` / `miaoli-plugin` / `miaoli-saver` 显式配置 `[tool.setuptools] license-files = ["LICENSE"]`（`miaoli-graph-channel` 由 setuptools 默认匹配 `LICENSE*`）。

### Note

- 包版本号不变：`miaoli-graph-channel` 0.2.0、`miaoli-pipeline` 0.1.2、`miaoli-plugin` 0.7.0、`miaoli-saver` 0.1.2；仓库版本号 `v1.8.0` 与包版本号无关。
- 本次未发布新的包版本；许可证元数据变更随各包下一次发布进入 PyPI。
- `plugins/` 目录暂未纳入版本库，等 `basic-agent-loop` 补齐 `manifest.toml` / `__init__.py` 后再提交。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
