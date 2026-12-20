# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.11.0 - 2026-12-20

`miaoli-plugin` 0.8.1 修复与文档/测试补充；`plugins/basic-agent-loop` 改名并升级为 `plugins/basic-agent`（独立 Agent 服务对象，非 PyPI 包）。

### Changed

- **`miaoli-plugin` 0.8.1**
  - 修复 32 个 `QTE001` 风格告警：测试中含转义双引号的字符串改单引号外层（`tests/cases/loader_cases.py`、`tests/test_host_services.py`、`tests/test_loader.py`）。
  - README 服务命名示例从 `basic_agent_loop.loop` 改为全局短名 `agent`，补充全局短名说明（重名由 `ServiceSameNameError` 拦截）；版本说明同步为 0.8.1。
  - 新增 `test_duplicate_agent_service_raises`（两个插件同时 `provide "agent"` 抛 `ServiceSameNameError`）；测试 117 → 118。
  - 沿用 0.8.0 的服务声明契约：`manifest.toml` 必填 `[service]` 表（`require` / `provide` 可省略默认空），`load_all` 按服务提供/需求拓扑排序（`dependence.mpm` 不再参与），服务缺失/重复/撞宿主/成环在收集期报错，失败时逆序执行失败插件 disposer 清理残留；`tpsort` / `tpsort_collections` 为服务图签名；`PluginService` 模型已导出。
- **`plugins/basic-agent-loop` → `plugins/basic-agent`**
  - 目录改名；`manifest.toml`：`metadata.name = basic_agent`、`entry = main:BasicAgent`、版本 0.2.0、`[service] provide = ["agent"]`。
  - `main.py` 的 `BasicAgent(BasePlugin)` 不再直接提供 `register_node` / `run_graph`，只负责构建图并提供独立 Agent 对象；新增 `core/agent.py` 的 `Agent` 类（`register_node` / `run_graph` / 循环事件常量，服务名 `agent`），`core/state.py` 提供 `AgentState`，`runtimes/` 提供 checkpointer。
  - 插件内测试 4 项通过；不是 PyPI 包，不发布。

### Released

- 已发布到 PyPI（均从对应已提交状态构建）：
  - `miaoli-plugin` 0.8.0
  - `miaoli-pipeline` 0.1.3、0.1.4
  - `miaoli-graph-channel` 0.2.1、0.2.2
  - `miaoli-saver` 0.1.3、0.1.4
- `miaoli-plugin` 0.8.1 为本次提交版本，提交推送后由 `plugin-core-owner` 发布。

### Note

- 当前可安装的包 4 个：`miaoli-graph-channel` 0.2.2、`miaoli-pipeline` 0.1.4、`miaoli-plugin` 0.8.1、`miaoli-saver` 0.1.4；仓库版本号 `v1.11.0` 与包版本号无关。
- 许可证统一为 MITNC-1.0（SPDX: `LicenseRef-MITNC-1.0`），各包根目录带 `LICENSE`。
- 外部 `miaoli_bot` 的处理器仍使用 `runtime` 参数，需要同步迁移为 `state` / `context` / `thread_id`；使用 `miaoli-plugin` 的插件 `manifest.toml` 需要补 `[service]` 表，服务名建议用全局短名（如 `agent`）。
- `plugins/basic-agent/` 使用服务名 `agent`，`metadata.name` 为 `basic_agent`。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
