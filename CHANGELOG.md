# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.12.0 - 2026-12-20

新增 `plugins/basic-tool` 0.1.0（提供 `tool` 服务），`plugins/basic-agent` 0.3.0 依赖 `tool` 服务并通过 context 传给管线；两者均为目录式插件，不是 PyPI 包。

### Changed

- **新增 `plugins/basic-tool` 0.1.0**
  - `manifest.toml`：`metadata.name = basic_tool`、`entry = main:BasicTool`、版本 0.1.0、`[service] require = []`、`provide = ["tool"]`、`[dependence] pip = ["langchain-core"]`、`mpm = []`。
  - `BasicTool(BasePlugin)` 提供 `ToolList`（`list` 子类）作为 `tool` 服务；`ToolList` 提供 `register_tool` / `unregister_tool`，重名抛 `SameToolNameError`（继承 `ValueError`）；`SERVICE_NAME` 常量。
  - 测试 6 项通过（含与 `basic-agent` 联调）。
- **`plugins/basic-agent` 0.3.0**
  - `manifest.toml`：版本 0.2.0 → 0.3.0，`[service] require = ["tool"]`、`provide = ["agent"]`。
  - `main.py` 的 `onload` 创建 `Agent(pipeline, self.context)`；`Agent` 持有 `PluginContext`，`run_graph` 里 `ctx.require("tool", check=True)` 并调用 `pipeline.ainvoke(..., context={"tool": tools})`；处理器通过依赖注入的 `context["tool"]` 取工具列表。
  - 测试 5 项通过（缺失 `tool` 服务抛 `DependenceMissingError`、handler 收到 `context["tool"]`）。
- **插件目录与服务名**
  - `plugins/basic-agent`：`metadata.name = basic_agent`、入口 `main:BasicAgent`、服务名 `agent`；
  - `plugins/basic-tool`：`metadata.name = basic_tool`、入口 `main:BasicTool`、服务名 `tool`；
  - 插件不是 PyPI 包，不发布；两个插件测试合计 11 项通过。

### Released

- 已发布到 PyPI（均从对应已提交状态构建）：
  - `miaoli-plugin` 0.8.0、0.8.1
  - `miaoli-pipeline` 0.1.3、0.1.4
  - `miaoli-graph-channel` 0.2.1、0.2.2
  - `miaoli-saver` 0.1.3、0.1.4

### Note

- 当前可安装的包 4 个：`miaoli-graph-channel` 0.2.2、`miaoli-pipeline` 0.1.4、`miaoli-plugin` 0.8.1、`miaoli-saver` 0.1.4；仓库版本号 `v1.12.0` 与包版本号无关。
- 许可证统一为 MITNC-1.0（SPDX: `LicenseRef-MITNC-1.0`），各包根目录带 `LICENSE`。
- 使用 `miaoli-plugin` 的插件 `manifest.toml` 需要必填 `[service]` 表（`require` / `provide` 可省略默认空），服务名建议用全局短名（如 `tool` / `agent`）；`load_all` 按服务提供/需求拓扑排序，缺失/重复/撞名/成环在收集期报错。
- 外部 `miaoli_bot` 的处理器仍使用 `runtime` 参数，需要同步迁移为 `state` / `context` / `thread_id`。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
