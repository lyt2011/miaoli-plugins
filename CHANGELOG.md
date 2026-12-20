# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.10.0 - 2026-12-20

`miaoli-plugin` 0.8.0 服务声明契约（破坏性）、`miaoli-pipeline` 0.1.4 风格统一、`miaoli-graph-channel` 0.2.2 / `miaoli-saver` 0.1.4 元数据更新；`plugins/basic-agent-loop` 首次纳入版本库，仓库根新增 `ruff.toml`。

### Changed

- **`miaoli-plugin` 0.8.0（破坏性）**
  - `manifest.toml` 新增必填 `[service]` 表声明服务需求/提供（`require` / `provide` 可省略，默认空；两者不能同名、不能有空名）；新增 `PluginService` 模型并导出；`Collection` 新增 `service` property。
  - `load_all` 改为按 `[service]` 的提供/需求做拓扑排序（提供者在先），`dependence.mpm` 不再参与排序；宿主服务与已加载插件的服务表计入可用服务。
  - 收集期处理缺失服务（`DependenceMissingError`）、重复提供或与宿主/已加载服务撞名（`ServiceSameNameError`）、循环依赖（`DependenceCircularError`）；失败 fast-fail 按服务判定，`Failure.reason` 改为 `插件所需服务不可用: [...]`。
  - 修复 `load_all` 失败残留：失败插件逆序执行其 `context._disposers`（含 `provide` 自动清理），disposer 报错只 warning 不掩盖原始异常。
  - `tpsort` / `tpsort_collections` 改为服务图签名；README 更新到 0.8.0，补「服务声明与加载顺序」「服务命名约定 `host.*` / `<metadata.name>.*`」，移除已修的「已知缺陷」。
  - 测试 83 → 117；风格按 `MIAOLI_STYLE.md` 清零；`Homepage` 改为本仓库。
- **`miaoli-pipeline` 0.1.4**
  - 存量代码按 `MIAOLI_STYLE.md` 统一风格（import 分组与 Tab 对齐、双引号、并列赋值对齐、`BaseNodeAction` 去掉无抽象方法的 `ABC` 继承），无功能变化；`Homepage` 改为本仓库。测试 42 项通过。
- **`miaoli-graph-channel` 0.2.2 / `miaoli-saver` 0.1.4**
  - 仅版本号与 `Homepage` 更新为本仓库；功能不变。
- **`plugins/basic-agent-loop` 首次纳入版本库**
  - 目录式插件骨架：`manifest.toml`（`metadata.name = basic_agent_loop`、`entry = main:BasicAgentLoop`、版本 0.1.0、`[service] provide = ["basic_agent_loop.loop"]`）、`__init__.py`、`main.py`、`core/`（循环事件与 state）、`runtimes/`（checkpointer）、`README.md`、`tests/test_plugin.py`（4 项通过）。不是 PyPI 包。
- **仓库根新增 `ruff.toml`**
  - 只做 lint 不做 format（Tab 缩进/对齐、双引号由 `/root/workspace/miaoli-style/check.py` 负责）；`plugins/**` 豁免 N999。

### Released

- 已发布到 PyPI：`miaoli-graph-channel` 0.2.1、`miaoli-pipeline` 0.1.3、`miaoli-saver` 0.1.3（均从对应已提交状态构建）。
- 本次提交的 `miaoli-plugin` 0.8.0、`miaoli-pipeline` 0.1.4、`miaoli-graph-channel` 0.2.2、`miaoli-saver` 0.1.4 将在提交推送后由各包 owner 发布。

### Note

- 当前可安装的包 4 个：`miaoli-graph-channel` 0.2.2、`miaoli-pipeline` 0.1.4、`miaoli-plugin` 0.8.0、`miaoli-saver` 0.1.4；仓库版本号 `v1.10.0` 与包版本号无关。
- 许可证统一为 MITNC-1.0（SPDX: `LicenseRef-MITNC-1.0`），各包根目录带 `LICENSE`。
- 外部 `miaoli_bot` 的处理器仍使用 `runtime` 参数，需要同步迁移为 `state` / `context` / `thread_id`；使用 `miaoli-plugin` 的插件 `manifest.toml` 需要补 `[service]` 表。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
