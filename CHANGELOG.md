# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.1.0 - 2026-12-04

从三个基础包扩到五个。新增 `miaoli-channel` 与 `miaoli-tool`，并把 `miaoli-saver` 重排成 `protocols/` + `savers/` 的分层结构。

### Added

- **`basic/miaoli-channel`**（`miaoli-channel` / `miaoli_channel`）
  外部消息平台的渠道抽象，双向：`drain()` 拉取平台送进来的消息，`reply()` 把回复写回去。
  - `protocols/channel.py`：`BaseChannel`，成员是 `platforms` / `name` / `drain()` / `reply()`。
  - `protocols/message.py`：`BaseChannelMessage`（`thread_id` / `platform` / `to_content()`），以及 `Content` 类型别名。
  - `core/registry.py`：`ChannelRegistry`，以 `name` 为唯一证据，同名注册即替换。
  - `core/surface.py`：`ChannelSurface.batch_drain()` 用 `asyncio.gather` 并发拉取，返回 `{渠道: [消息]}`，类型别名 `ChannelDrainResult`。
  - `utils/drain.py`：单个渠道的超时/异常保护，并过滤掉 `platform` 不在 `c.platforms` 里的消息。
  - 与 `miaoli-graph-channel` 无关 —— 那个说的是 langgraph 的 state channel，这里是外部平台连接。
  - 依赖为空，纯标准库。

- **`basic/miaoli-tool`**（`miaoli-tool` / `miaoli_tool`）
  工具注册器与表面层，只依赖 `langchain-core`。
  - `core/registry.py`：`ToolRegistry`，内部 `Dict[tool.name, tool]` 收集；同名替换，注销按对象引用判定，幂等。
  - `core/surface.py`：`ToolSurface`，持有映射副本，`tools` 按 `name` 排序返回；对 surface 的增删不会污染 registry。
  - 带 `tests/`：注册 / 注销 / registry→surface / surface 增删共 4 个用例，`FakeTool` 抽在 `tests/fake_tool.py` 共用。

### Changed

- **`basic/miaoli-saver`**：目录重排为 `protocols/` + `savers/`。
  - `base_adapter.py` → `protocols/base.py`（`BaseSaverAdapter`）。
  - `in_memory.py` / `sqlite.py` / `postgresql.py` → `savers/`。
  - 对外导出不变：`from miaoli_saver import BaseSaverAdapter, InMemoryAdapter, SQLiteAdapter, PostgresqlAdapter`。

- **`basic/miaoli-pipeline`**：只修格式，行为零变化。
  - `actions/__init__.py` / `graph_pipeline.py` / `utils/merge_into.py` 的 import 对齐；
  - `tests/test_runtimes.py` 与两个 `tests/__init__.py` 补上缺失的末尾换行。

### Note

- 五个包各自带 `pyproject.toml` / `README.md` / `py.typed`，均可 `pip install .` 或构建 wheel + sdist。
- 子包由 setuptools 的 `packages.find` 自动收集（`include = ["miaoli_xxx*"]`），新增的 `core/` / `protocols/` / `savers/` / `utils/` 都会进 wheel。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释。
- 当前各 `pyproject.toml` 里的 `version` 均为 `0.1.0`，与仓库版本号 `v1.1.0` 无关。
- `__writing__*` 是草稿目录（正在写的插件加载器），已由 `.gitignore` 排除。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
