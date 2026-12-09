# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.5.0 - 2026-12-09

`miaoli-plugin` 插件上下文（`ctx`）彻底重构（破坏性）：去掉外部 `extra` 注入，改成插件自己 `provide` / `require` 共享服务；`ctx` 改名为 `context`，`PluginContext` 只保留 `_services` / `_disposers` 两个私有字段；`LoadingRecord` 改名 `CollectedResult`，收集逻辑拆出 `collect_plugin`；`instances` 从元组改成字典。测试同步修到全绿。

### Changed

- **`ctx` 改名为 `context`，`PluginContext` 字段全部私有化（破坏性）**
  `BasePlugin.ctx` 改名 `BasePlugin.context`（`basic/miaoli-plugin/miaoli_plugin/protocols/base_plugin.py`）。`PluginContext` 从 `dataclass` 字段 `root` / `extra` / `config` / `disposers` 改成只剩两个：`_services: Dict[str, Any]` / `_disposers: List[Disposer]`，都以 `_` 开头，表示**归框架管理、插件可改但不保证逻辑**。`root` / `config` 不再进 ctx，改挂在插件实例上（`instance.root` / `instance.config`）。`frozen=True` 保留（只防重新绑定，防不住 `.clear()` / `.append()`，所以靠 `_` 前缀标明内部件）（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`services` 字典改为跨插件共享（破坏性）**
  `load_all` 建一份 `_services` 字典，每个插件 `PluginContext.shared(self._services)` 引用**同一个**字典；A 插件 `provide` 的服务，B 插件在 A 之后加载就能 `require` 到。`disposers` 仍每插件各一份（`basic/miaoli-plugin/miaoli_plugin/loader.py`、`runtimes/plugin_context.py`）。
- **`LoadingRecord` 改名 `CollectedResult`（破坏性）**
  `runtimes/loading_record.py` 改名为 `runtimes/collected_result.py`；`CollectedResult` 是 `NamedTuple(root: str, config: Dict[str, Any], manifest: PluginManifest)`，带 `name`（取 `manifest.metadata.name`）/ `dependence`（取 `manifest.dependence`）两个 property。NamedTuple 与裸 tuple 等价（可下标 / 解包 / 迭代），不额外占内存；名字只存在 `manifest.metadata.name` 里，避免 dict 键与 manifest 名字双重真相不一致（`basic/miaoli-plugin/miaoli_plugin/runtimes/collected_result.py`）。
- **`collect_plugin` 从 `load_all` 拆出（破坏性）**
  新增 `core/collect_plugin.py`：`collect_plugin(root: str, config: Dict[str, Any]) -> CollectedResult`，**单个插件**读 manifest、纯收集不查重。`load_all` 遍历 descriptor 逐个调它，边收集边建 `name -> CollectedResult` 映射表，**重名在 `load_all` 里抛 `PluginSameNameError`**（`basic/miaoli-plugin/miaoli_plugin/core/collect_plugin.py`、`loader.py`）。
- **`BasePlugin.__onload__` 改成多参数（破坏性）**
  签名从 `(cls, ctx=..., manifest=...)` 改成 `(cls, root, config, context, manifest)`，`load_plugin` 相应改成 `await cls.__onload__(root=..., config=..., context=..., manifest=...)`；`__onload__` 里把四个值挂到实例上（`basic/miaoli-plugin/miaoli_plugin/protocols/base_plugin.py`、`core/load_plugin.py`）。
- **`PluginLoader.instances` 从元组改成字典（破坏性）**
  现在是 `name -> BasePlugin 实例` 的**字典副本**（`dict(self._instances)`），顺序即加载顺序；原先是只读元组。`unload_all` 改成按 `reversed(list(self._instances.items()))` 逆序卸载（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`unload_all` 卸载后清服务注册表**
  卸载完所有插件后若 `_services` 还有残留服务，打一条 warning 并清空，避免下次 `load_all` 拿到脏数据（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。

### Added

- **`PluginContext.provide(name, value)`（新功能）**
  注册服务；**重名直接抛 `ServiceSameNameError`**（不静默覆盖）；内部自动挂一个 disposer（调用时把该服务从 `_services` 移除），走统一的 `add_disposer` 入口，`provide` 的 disposer **不暴露撤销器**（禁止提前撤销）（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`PluginContext.require(name, check)`（新功能）**
  取服务；`check` 必填无默认。`check=False` 时缺服务抛 `NoServiceError`；`check=True` 时缺服务返回哨兵 `NoService`（不报错，调用方自己判断）。用 `NoService` 哨兵解决「服务值本身是 `None`」被误判为不存在的问题（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`PluginContext.add_disposer(disposer)`（新功能）**
  追加 disposer 到 `_disposers`，返回一个「撤销器」；调用撤销器可提前把该 disposer 从列表移除（按相等性 `remove`，幂等，不在列表里则无操作）（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`PluginContext.shared(services)` 工厂方法（新功能）**
  构造一个 `_services` 引用外部共享字典的上下文，供 `load_all` 让所有插件共享同一份注册表；内部 `return cls(services)` 位置传参，不碰 `object.__setattr__` 魔法（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **新增 `miaoli_plugin/sentinels/`**：`sentinels/no_service.py` 定义 `NoService = object()` 哨兵，供 `require` 用（`basic/miaoli-plugin/miaoli_plugin/sentinels/`）。
- **新增 `NoServiceError` / `ServiceSameNameError`**：`errors/no_service.py`（`NoServiceError(RuntimeError)`）、`errors/service_same_name.py`（`ServiceSameNameError(RuntimeError)`），均从 `miaoli_plugin.errors` 导出（`basic/miaoli-plugin/miaoli_plugin/errors/`）。
- **测试补到 42 个用例全绿**：修掉 13 个仍用旧 API 的用例——`instances` 元组→字典（6 个 `== ()` 改 `== {}`、`isinstance` 改 `dict`）、`instance.ctx`→`instance.context` 且 `PluginContext(root=...)`→`PluginContext()`、`instances[0]`→`instances["plain"]`、拓扑序断言 `instances` 迭代改 `.values()`（`basic/miaoli-plugin/tests/test_loader.py`）。

### Removed

- **`PluginLoader(context_extra=...)` 依赖注入整个删掉（破坏性）**
  不再由宿主塞一份共享字典进 ctx，改由插件自己 `provide` / `require`。连带删除：`PluginContext.extra` 字段、`PluginContext.__getattr__` 兜底（`self.ctx.xxx` 取 extra 的写法彻底没了）、`loader.py` 里 `context_extra` 的浅拷贝逻辑（`basic/miaoli-plugin/miaoli_plugin/loader.py`、`runtimes/plugin_context.py`）。
- `runtimes/loading_record.py`（改名 `collected_result.py`）、`runtimes` 里 `LoadingRecord` 导出。

### Docs

- **`basic/miaoli-plugin/README.md` 整份按新 API 重写**：`ctx`→`context`、实例属性表（`root` / `config` / `manifest` / `context`）、`provide` / `require` / `add_disposer` 用法与语义表、`instances` 是字典、`collect_plugin` 与 `load_all` 查重的分工、`PluginContext` 只剩 `_services` / `_disposers` 两字段、内容表补 `sentinels` / `CollectedResult` / `NoServiceError` / `ServiceSameNameError`、结构树同步。

### Note

- **破坏性**：`miaoli-plugin` 这次改动不兼容老插件——`self.ctx` 改 `self.context`，`self.ctx.config` / `self.ctx.root` 改 `self.config` / `self.root`，`context_extra` 注入与 `self.ctx.xxx` 点取服务全部删除，改用 `context.provide` / `context.require`。`manifest.toml` 格式不变（仍是顶层 `entry = "模块:类名"`）。
- 当前可安装的包：`miaoli-channel`、`miaoli-disposer-stack`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`（共 7 个）。
- `basic/miaoli-plugin-cli` 是草稿，没有 `pyproject.toml`，不可安装。
- 包版本号：`miaoli-plugin` 提到 `0.5.0`（PyPI 上 0.4.0 是 12-08 的旧包、不含本次重构；本次是破坏性重构），其余包版本不变。仓库版本号 `v1.5.0` 与包版本号无关。
- `miaoli_plugin` 的根导出 `PluginLoader` / `BasePlugin` / `PluginContext`，其余走子包；`tpsort` 在 `miaoli_plugin.utils` 下，与 `remove_module` 同级。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
