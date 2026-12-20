# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.9.1 - 2026-12-20

`miaoli-graph-channel` 0.2.1 与 `miaoli-saver` 0.1.3：前者修空增量与相等性语义并补 43 项测试，后者补测试并修资源所有权与失败清理。

### Changed

- **`miaoli-graph-channel` 0.2.1**
  - 修复 `SectionPatch.update()`：未初始化通道收到空增量或只删不存在的 key 时返回 `False` 且保持 `MISSING`（已有 key 全部删除仍得到 `{}`、返回 `True`）。
  - `__eq__` 改为「具体类 + `typ` + `key` 相同」才相等，`SectionPatch` 与 `UntrackedSectionPatch` 不再互等；不比较运行时值。
  - 新增 `_compat.py`：`MISSING` 哨兵兼容导入（优先 `langgraph._internal._typing`，回退 `langgraph.channels.base`，都失败抛明确 `ImportError`）；`langgraph` 依赖收紧为 `>=1.2.12,<2`。
  - 新增 `tests/`（43 项，含 langgraph 集成测试）；README/docstring 对齐（按 key、本包不排序、checkpoint 序列化等）。
- **`miaoli-saver` 0.1.3**
  - 补 `get_delta_channel_history` / `aget_delta_channel_history` 委托。
  - 修 `with_allowlist` 克隆共享连接/池的所有权问题：克隆标记 `_owns_resource=False`，关闭克隆不影响原件；`close()` 只关闭自有资源。
  - `connect` 的 setup 失败时先关闭连接/连接池再抛原异常。
  - 补全 docstring 与 README；新增 `tests/`（InMemory / SQLite / PostgreSQL mock + 可跳过的真实集成测试）。
- **测试结果**
  - `miaoli-graph-channel` 43 项通过；`miaoli-saver` 13 passed, 1 skipped（PostgreSQL 真实集成默认跳过）。

### Note

- 当前可安装的包 4 个：`miaoli-graph-channel` 0.2.1、`miaoli-pipeline` 0.1.3、`miaoli-plugin` 0.7.0、`miaoli-saver` 0.1.3；仓库版本号 `v1.9.1` 与包版本号无关。
- 本次提交不发布 PyPI；`miaoli-graph-channel` 0.2.1 与 `miaoli-saver` 0.1.3 由各包 owner 从已提交状态构建并发布。
- 许可证统一为 MITNC-1.0（SPDX: `LicenseRef-MITNC-1.0`），各包根目录带 `LICENSE`。
- `miaoli-pipeline` 0.1.3 的变更见提交 `ccc68b3`；外部 `miaoli_bot` 的处理器仍使用 `runtime` 参数，需要同步迁移为 `state` / `context` / `thread_id`。
- `plugins/` 目录暂未纳入版本库。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
