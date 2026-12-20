# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.9.0 - 2026-12-20

`miaoli-pipeline` 0.1.3：处理器改为按函数签名按需注入 `state` / `context` / `thread_id`（不再传 `runtime`），`Abort(updates=...)` 保留增量，`Overwrite` 改为包内自维护，依赖加版本上限，测试补到 42 项。

### Changed

- **`miaoli-pipeline` 处理器签名注入（破坏性）**
  处理器不再接收 `runtime` 参数，改为按函数签名按需注入 `state` / `context` / `thread_id`（按关键字传，未声明的参数不传；其余参数必须有默认值，否则 `register_node` 抛 `TypeError`；`state` / `context` / `thread_id` 不能是位置专用参数；`*args` / `**kwargs` 不参与注入）。`Function` 类型别名改为 `Callable[..., Awaitable[ActionResult]]`。新增 `runtimes/handler.py` 的 `resolve_injected()` 与 `Handler.injected`。
- **`Abort(updates=...)` 保留增量**
  `Abort` 携带的增量会与同一事件里前面处理器已累积的增量合并（含 reducer 与 `Overwrite`），随 `PipelineAborted.updates` 以通道格式交给调用方；不会自动写入检查点，可用 `aupdate_state` 应用。`Abort` docstring 修正为 `PipelineAborted`。
- **`Overwrite` 改为包内自维护**
  新增 `actions/overwrite.py`（dataclass，`value` 字段，替换语义），不再依赖 `langgraph.types.Overwrite`；`actions` 与包根均可导出。`graph_pipeline.py` 用 `_to_graph_updates()` 把本地 `Overwrite` 转成 langgraph 通道覆盖标记。
- **运行约束明确化**
  `wire` 只能调用一次（重复调用 `RuntimeError`）；事件名不能重复（`ValueError`）；空列表 `ValueError`；未 `compile` 的 `ainvoke` 抛 `RuntimeError`；`register_node` 可在 `wire` / `compile` 前后调用。
- **依赖版本上限**
  `miaoli-pipeline` 依赖改为 `langgraph>=1.2.12,<1.3`、`langchain-core>=1.6.5,<2`。
- **版本与测试**
  `miaoli-pipeline` 0.1.2 → 0.1.3；新增 `tests/test_graph_pipeline.py`（19 项）、`tests/test_merge_into.py`（9 项）、`tests/test_overwrite.py`（6 项），更新 `test_errors.py` / `test_runtimes.py`，共 42 项通过；README 重写用法、处理器签名、`Overwrite`、动作与运行约束。

### Note

- 当前可安装的包 4 个：`miaoli-graph-channel` 0.2.0、`miaoli-pipeline` 0.1.3、`miaoli-plugin` 0.7.0、`miaoli-saver` 0.1.2；仓库版本号 `v1.9.0` 与包版本号无关。
- 本次未发布新的包版本。
- 许可证统一为 MITNC-1.0（SPDX: `LicenseRef-MITNC-1.0`），各包根目录带 `LICENSE`。
- 外部 `miaoli_bot` 的处理器仍使用 `runtime` 参数，需要同步迁移为 `state` / `context` / `thread_id`；`plugins/` 目录暂未纳入版本库。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
