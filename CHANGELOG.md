# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.4.0 - 2026-12-08

`miaoli-plugin` 的 `spec` 又改回 `ctx` 并整体重构（破坏性），`miaoli-graph-channel` 段值改成 `(文本, order)` 元组，新增 `miaoli-disposer-stack` 包，删掉 `miaoli-plugin-manager` 草稿，测试与 README 一并补齐。

### Changed

- **`miaoli-plugin` 的 `spec` 又改回 `ctx`（破坏性）**
  v1.3.0 刚从 `ctx` 改成 `spec`，这次改回去。`PluginSpec` 改名 `PluginContext`，并从 pydantic 模型换成 `dataclass`，字段变为 `root: Path` / `extra: Optional[Dict[str, Any]]` / `config: Dict[str, Any]` / `disposers: List[Disposer]`；`enabled` 字段彻底删除，`path` 改名 `root`（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
  同步改动：`BasePlugin.spec` → `BasePlugin.ctx`（`basic/miaoli-plugin/miaoli_plugin/protocols/base_plugin.py`）；`PluginRecord` 改名 `LoadingRecord`（`NamedTuple`，字段 `root` / `config` / `manifest`，`basic/miaoli-plugin/miaoli_plugin/runtimes/loading_record.py`）；`load_all(descriptors)` 不再把入参 `dict` 校验成 `PluginSpec`，直接读原始 `dict` 的 `path` 与 `config` 两个键（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`PluginEntry` 模型删除，`manifest.toml` 的 `[entry]` 表改成顶层字符串 `entry = "模块:类名"`（破坏性）**
  `PluginManifest.entry` 从 `PluginEntry` 类型改成 `str`，新增 `module` / `attr` 两个 property，用本地正则 `ENTRY_POINT_PATTERN`（`r'(?P<module>\w+(?:\.\w+)*)\s*(?::\s*(?P<attr>\w+))?\s*$'`）解析；`@model_validator(mode="after") check_entry_format` 匹配失败抛 `ValueError("无法匹配 entry 入口点")`，缺 attr 抛 `ValueError("entry 必须带有 attr")`（`basic/miaoli-plugin/miaoli_plugin/models/plugin_manifest.py`）。不再用 `importlib.metadata.EntryPoint`（从未采用过，它的元组下标接口在 3.12 已弃用），改用本地正则；正则的 `module` 段也收紧过，拒绝尾部/连续点、拒绝带点的方法名、拒绝 extras `[x]`。`EntryPointNotFound` 参数随之改成 `(path, name, entry)`（`basic/miaoli-plugin/miaoli_plugin/errors/entry_point_not_found.py`）。
- **`BasePlugin.__onload__` 改成 `@classmethod`**
  原来是对已存在实例注入属性，现在是 `cls()` 自己实例化、注入 `ctx` / `manifest`、`await instance.onload()`、返回实例；`load_plugin` 相应改成 `await cls.__onload__(ctx=..., manifest=...)`（`basic/miaoli-plugin/miaoli_plugin/protocols/base_plugin.py`、`basic/miaoli-plugin/miaoli_plugin/core/load_plugin.py`）。
- **`BasePlugin.__unload__` 新增 disposer 执行**
  `await self.unload()` 之后逆序执行 `self.ctx.disposers`，同步/异步按 `isawaitable` 判断，每个执行完移除；所有异常合并成 `ExceptionGroup("插件卸载期间发生错误", ...)` 抛出。`sys.modules` 的清理从 `__unload__` 里移出，改由 `PluginLoader.unload_all` 统一做（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`utils.read_manifest` / `utils.remove_package` 删除，改成 `utils.remove_module(name)`**
  `remove_module` 清 `name` 与所有 `name.` 前缀的子模块；`utils.__all__` 现在是 `("tpsort", "remove_module")`（`basic/miaoli-plugin/miaoli_plugin/utils/remove_module.py`、`basic/miaoli-plugin/miaoli_plugin/utils/__init__.py`）。
- **`load_all` 改成两阶段**
  先遍历读 manifest + 重名检测（无副作用），再按拓扑序 prepare+load；单个插件失败只打日志 + `remove_module` + 跳过，不整体抛错（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`PluginDependence.pip` / `mpm` 从 `List[str]` 改成 `Set[str]`**
  清单里重复写的依赖会自动去重；`tpsort` 的入参类型也从 `Dict[str, List[str]]` 放宽到 `Dict[str, Iterable[str]]`（`basic/miaoli-plugin/miaoli_plugin/models/plugin_dependence.py`、`basic/miaoli-plugin/miaoli_plugin/utils/tpsort.py`）。
- **`miaoli-graph-channel` 的 `SectionPatch` 段值从 `str` 改成 `(文本, order)` 元组（破坏性）**
  `ValueType` / `UpdateType` / `get` / `update` 同步改成 `Dict[str, Tuple[str, int]]` 与 `Optional[...]`；`order` 只是给下游渲染的约定字段，本包不排序，原样存原样取（`basic/miaoli-graph-channel/miaoli_graph_channel/section_patch.py`）。

### Added

- **`PluginLoader(context_extra=...)` 依赖注入 + `PluginContext.extra` + `__getattr__` 兜底（新功能）**
  宿主把一个 `Dict[str, Any]` 服务字典交给 `PluginLoader`，`load_all` 时浅拷贝一份塞进每个插件的 `PluginContext.extra`，插件既可用 `self.ctx.extra[key]`，也可直接 `self.ctx.key`（走 `__getattr__` 兜底）。目的：让插件**正向**从宿主拿服务，不必再反向 `from miaoli_bot.api import ...` 摸全局单例（`basic/miaoli-plugin/miaoli_plugin/loader.py`、`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
  - 传 `dict`：`load_all` 里**每插件各浅拷贝一份**，插件之间塞的键互不可见，也污染不到 loader 模板；值（如注册表）仍是**同一对象共享**，注册内容宿主实时可见。
  - 传 `None` / 不传：`ctx.extra` 保持 `None`，不擅自改成 `{}`，loader 与 ctx 两边状态一致。
  - `__init__` **只存引用不复制**，热重载时**原地改**该字典即生效。
  - `__getattr__`：真实字段优先，其次查 `extra`，查不到抛 `AttributeError`；双下划线名字直接 `AttributeError`，避免被 `copy` / `pickle` 等当成特殊方法劫持。
- **新增 `miaoli_plugin/types/`**：`types/disposer.py` 定义 `Disposer = Callable[[], Awaitable[None] | None]`，给 `PluginContext.disposers` 和 `__unload__` 用（`basic/miaoli-plugin/miaoli_plugin/types/`）。
- **`basic/miaoli-plugin/tests/` 补到 42 个用例**：`test_plugin_manifest.py`（12 个，入口点正则与清单校验）、`test_tpsort.py`（11 个）、`test_loader.py`（19 个，加载 / 卸载 / 重名 / disposer）。
- **新增 `basic/miaoli-plugin/tests/cases/`** 放共享测试数据：`tpsort_cases.py` / `manifest_cases.py` / `loader_cases.py`，一个 py 文件放一类示例，供多个测试文件复用。
- **新包 `basic/miaoli-disposer-stack/`（0.1.0）**：`DisposerStack`，同步/异步 disposer 混用的 LIFO 清理栈，`add()` 返回只做移除的 cancel，`aclose()` 逆序执行、异常合并成 `ExceptionGroup`，无第三方依赖。
- **`basic/miaoli-plugin-cli/`（草稿，占位）**：没有 `pyproject.toml`，`cli.py` 是 0 字节空文件，还没有任何功能。

### Removed

- **`basic/miaoli-plugin-manager/` 整个目录删了**：原来就是草稿，没有 `pyproject.toml`。
- `utils/read_manifest.py` / `utils/remove_package.py`，由 `remove_module` 取代；`models/plugin_entry.py`；`models/plugin_spec.py`；`runtimes/plugin_record.py`。
- `basic/miaoli-plugin/tests/test_remove_package.py`：`remove_package` 已经不存在。

### Fixed

- **`PluginContext` 的 `field(...)` 与 `__getattr__` 判断写反，整个包 import 不了 / 兜底永远失效**
  `root: Path = field(...)` 给 `field()` 传了位置参数，`TypeError: field() takes 0 positional arguments`，`import miaoli_plugin` 直接崩；`__getattr__` 里写成 `if isinstance(extra, dict) or name not in extra: raise`，只要 `extra` 是字典就 raise，`self.ctx.xxx` 永远拿不到。分别改成 `field()` 与 `if not isinstance(extra, dict) or ...`；顺带把裸 `except:` 收窄成 `except AttributeError:`，免得吞掉 `KeyboardInterrupt`（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`loader.py` 的 except 块会删错插件的 `sys.modules` / 直接崩**
  重构过程中 `except` 块里一度写成 `instance.manifest.metadata.name`，但 `instance` 是在同一个 `try` 里才赋值的：`prepare_plugin` 失败时 `instance` 还没绑定，直接 `UnboundLocalError`；更阴的是前面有插件加载成功时，`instance` 还绑着上一个插件，会删错插件的 `sys.modules`。改成 `remove_module(manifest.metadata.name)`（`manifest` 在 `try` 外就有）（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。

### Docs

- **7 份 README 全部对着代码重核**（有的改、有的确认与代码一致）。
  - `basic/miaoli-plugin/README.md`：整份按新 API 重写——`ctx` / `PluginContext`（`root` / `config` / `disposers`）、顶层 `entry = "模块:类名"`、`load_all` 收原始 `dict`（只认 `path` / `config`）。
  - `basic/miaoli-graph-channel/README.md`：段值示例改成 `(文本, order)` 元组；新增说明本包不排序、`order` 只是下游渲染约定（原 README 未涉及 order）。
  - `basic/miaoli-disposer-stack/README.md`：`cancel` 语义写对——只移除不执行、按相等性 `remove`、返回 `None`（不是立即执行 / 不用 token / 异步 `cancel` 不返回协程）。
  - `basic/miaoli-pipeline/README.md`：层表补全 `actions` 与 `utils` 的实际成员（`BaseNodeAction` / `Continue` / `Goto` / `GotoTarget` / `Abort`，`apply_deltas` / `merge_into_state` / `merge_into_updates`）。
  - `basic/miaoli-saver/README.md`：安装段原本一条依赖都没写，补全 7 条依赖（`langgraph` / `langchain-core` / `langgraph-checkpoint-sqlite` / `langgraph-checkpoint-postgres` / `aiosqlite` / `psycopg` / `psycopg-pool`）及各自用途。
  - `basic/miaoli-channel/README.md` / `basic/miaoli-tool/README.md`：逐条核对，确认与代码一致，未改动。

### Note

- **破坏性**：`miaoli-plugin` 0.2.1 上 `spec` 又变回 `ctx`，`PluginSpec` 变 `PluginContext`（`dataclass`，字段 `root` / `extra` / `config` / `disposers`，**没有 `enabled`**），`manifest.toml` 的 `[entry]` 表要改成顶层 `entry = "模块:类名"`。老插件和老清单都不兼容。
- 当前可安装的包：`miaoli-channel`、`miaoli-disposer-stack`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`（共 7 个，比 v1.3.0 多了 `miaoli-disposer-stack`）。
- `basic/miaoli-plugin-cli` 是草稿，没有 `pyproject.toml`，不可安装。
- 包版本号：`miaoli-plugin` 提到 `0.4.0`（PyPI 上 0.3.0 是 12-08 的旧包、不含本次改动；本次新增 `context_extra` 注入、修 `PluginContext` 两个致命 bug、补顶层导出 `PluginContext`），其余包版本不变。仓库版本号 `v1.4.0` 与包版本号无关。
- `miaoli_plugin` 的根导出 `PluginLoader` / `BasePlugin` / `PluginContext`，其余走子包；`tpsort` 在 `miaoli_plugin.utils` 下，与 `remove_module` 同级。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
