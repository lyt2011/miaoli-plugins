# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.0.0 - 2026-12-03

仓库初建，收进三个可独立安装的基础包（发行名用连字符，导入名用下划线）。

### Added

- **`basic/miaoli-pipeline`**（`miaoli-pipeline` / `miaoli_pipeline`）
  基于优先级的异步事件管线。每个事件在图里对应一个节点，节点内按 `priority` 降序调用处理器，把它们返回的增量折叠成一份更新交给 langgraph 落盘。
  - 事件名由调用方 `wire(events)` 传入，本包不预设任何业务事件；`events[0]` 是 `START` 的落点。
  - 处理器返回值：裸 `dict`（纯增量）、`BaseNodeAction` 子类、`None`（无操作）。
  - 动作：`Continue`（停止本事件剩余处理器）、`Goto`（跳转到指定事件）、`Abort`（中止整轮图）。
  - `Abort` 转成 `PipelineAborted` 抛出，该异常继承 `GraphBubbleUp`，不会被 `_dispatch` 的 `except Exception` 吞掉，而是冒到 `ainvoke` 调用处。
  - 子模块：`actions` / `errors` / `runtimes` / `utils`。

- **`basic/miaoli-saver`**（`miaoli-saver` / `miaoli_saver`）
  给 langgraph 的 checkpointer 套一层统一的 `connect` / `close` 接口，其余方法全部委托给内部真实 saver。
  - `BaseSaverAdapter`（抽象基类，同时继承 `ABC` 与 `BaseCheckpointSaver`）。
  - `InMemoryAdapter` / `SQLiteAdapter` / `PostgresqlAdapter`。
  - `postgresql` 适配器的 `connect` 额外接受 `autocommit` / `max_size` / `min_size` / `row_factory`。

- **`basic/miaoli-graph-channel`**（`miaoli-graph-channel` / `miaoli_graph_channel`）
  langgraph 状态通道，按 key 打补丁的分段字典；只依赖 `langgraph`。
  - `SectionPatch`：普通通道，`checkpoint()` 返回当前值，进 checkpoint。
  - `UntrackedSectionPatch`：子类，`checkpoint()` 返回 `MISSING`，不落盘。
  - 写入 `None` 表示删除该 key；`update()` 内部用快照对比，内容没变不 bump 版本。
  - 与 `miaoli_bot` 里表示「消息平台」的 `BaseChannel` / `notice_channel` 无关 —— 这里说的是 langgraph 的 state channel。

### Note

- 三个包各自带 `pyproject.toml` / `README.md` / `py.typed`，均可 `pip install .` 或构建 wheel + sdist。
- 当前 `pyproject.toml` 里的 `version` 均为 `0.1.0`，与仓库版本号 `v1.0.0` 无关。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
