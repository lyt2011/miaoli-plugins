# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.6.0 - 2026-12-11

`miaoli-plugin` 加载器又一轮重构（破坏性）：`load_all` 改成收 `path -> config` 映射表并返回 `List[Failure]`，`CollectedResult` 改名 `Collection`，新增 `Failure` 与 `core/tpsort_collections`，`_instances` 从 dict 改成 `List`；测试从 42 个补到 64 个。

### Changed

- **`load_all` 参数与返回值全改（破坏性）**
  入参从 `List[Dict[str, Any]]`（每个 descriptor 带 `path` / `config` 两个键）改成 `Dict[str, dict]`：键是插件目录、值是该插件配置，原样塞进实例的 `self.config`（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。返回值从 `None` 改成 `List[Failure]`：**空列表 = 全部成功**，单插件 prepare / onload 失败只记一条 `Failure` 不抛异常。收集期错误（`FileNotFoundError` / `tomllib.TOMLDecodeError` / `UnicodeDecodeError` / `pydantic.ValidationError` / `PluginSameNameError` / `DependenceMissingError` / `DependenceCircularError`）仍然直接抛异常中断整次加载。
- **`unload_all` 返回值从 `None` 改成 `List[Failure]`**
  单个插件卸载报错不再只打日志，改为记一条 `Failure(name, root, reason="插件卸载失败", exception=exc)` 并继续卸下一个；无论成功失败都 `remove_module(name)`，最后清空 `_services` 与 `_instances`（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`PluginLoader._instances` 从 `Dict[str, BasePlugin]` 改成 `List[BasePlugin]`**
  内部持久状态用列表按加载顺序存，`instances` property 每次由 `_instances` 派生 `{manifest.metadata.name: instance}` 字典副本。`unload_all` 改成按 `reversed(list(self.instances.items()))` 逆序卸载（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`CollectedResult` 改名 `Collection`（破坏性）**
  `runtimes/collected_result.py` 改名为 `runtimes/collection.py`；字段不变，仍是 `NamedTuple(root: str, config: Dict[str, Any], manifest: PluginManifest)`，带 `name` / `dependence` 两个 property（`basic/miaoli-plugin/miaoli_plugin/runtimes/collection.py`）。
- **`load_all` 新增依赖失败 fast-fail**
  某插件加载失败后，`dependence.mpm` 命中失败名单的插件不再尝试加载，直接记一条 `Failure`（`reason` 里带上失败的依赖名），并沿依赖链逐级传递；`failed` 名单与 `failures` 记录分开维护，fast-fail 条目的 `exception` 为 `None`（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`load_all` 支持增量加载**
  第二次调 `load_all` 时 `instances` 里已有的名字静默跳过，不重复实例化（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`load_all` 失败清理时机改成统一收尾**
  不再在 `except` 块里立刻 `remove_module`，改为全部加载结束后遍历 `failures` 统一清 `sys.modules`，避免清理动作打断后续插件加载（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。

### Added

- **新增 `core/tpsort_collections(collections: List[Collection]) -> List[Collection]`**
  对一批 `Collection` 先做**重名检测**（重名抛 `PluginSameNameError`），再按 `dependence.mpm` 拓扑排序返回依赖在前的列表；内部 `name -> Collection` 映射表只在函数内用，排完即丢。`load_all` 的查重与排序职责整个挪到这里，`load_all` 自己不再查重（`basic/miaoli-plugin/miaoli_plugin/core/tpsort_collections.py`）。
- **新增 `runtimes/failure.py` 的 `Failure`**
  `NamedTuple(name: str, root: str, reason: str, exception: Optional[Exception] = None)`，`load_all` / `unload_all` 的失败记录统一用它；加载失败的 `exception` 是 `prepare_plugin` / `load_plugin` 抛出的原始异常（含框架自己抛的 `FileNotFoundError` / `ModuleNotFoundError` / `EntryPointNotFound`），卸载失败的 `exception` 一般是 `ExceptionGroup`（`__unload__` 合并 `unload()` 与各 disposer 的异常；`__unload__` 自身崩掉的极端情况除外），fast-fail 条目为 `None`（`basic/miaoli-plugin/miaoli_plugin/runtimes/failure.py`）。
- **`core` / `runtimes` 包导出补齐**：`core.__all__` 加 `tpsort_collections`，`runtimes.__all__` 把 `CollectedResult` 换成 `Collection` 并加 `Failure`（`basic/miaoli-plugin/miaoli_plugin/core/__init__.py`、`runtimes/__init__.py`）。
- **测试从 42 个补到 64 个**：`test_loader.py` 19→26（fast-fail 直接 / 链式 / reason、增量加载、空 descriptors、缺 manifest、重名在加载前中断、`_instances` 是 List、卸载失败记 `Failure`），新增 `test_tpsort_collections.py` 15 个（普通排序 / 重复排序 / 成环 / 依赖缺失 / 重名 / 不改入参），新增 `tests/cases/tpsort_collections_cases.py` 共享数据；`tests/cases/loader_cases.py` 的 `make_descriptor` 换成 `make_plugins(*roots, config=None) -> Dict[str, Dict[str, Any]]`（`basic/miaoli-plugin/tests/`）。

### Docs

- **`basic/miaoli-plugin/README.md` 按新 API 重写**：加载示例改成 dict 入参 + `failures` 返回值、加载语义表补「查重由 `tpsort_collections` 做」「fast-fail」「增量加载」「收集期 vs 加载期错误」、内容表补 `tpsort_collections` / `Collection` / `Failure`、新增 `Collection` / `Failure` 字段说明小节、结构树同步、注意事项补 `load_all` 失败后服务残留的已知缺陷。
- **`basic/miaoli-plugin/README.md` 按独立审查结果补齐行为细节**：`BasePlugin` 子类约束（两个生命周期方法都抽象且必须 `async`、`__init__` 必须无参、实例属性在 `__init__` 之后注入）、插件名格式（不做校验、建议合法标识符、别带点）、`entry` 的完整写法与空白规则、增量加载的三个坑（收集先于跳过、config 不更新、改名会重复实例化）、`core` 原语不负责 `sys.modules` 清理、`Failure.exception` / `Failure.reason` 在加载 / 卸载两种场景下的真实取值、`CancelledError` 等 `BaseException` 会穿透、`remove_module` 前缀删除与标准库重名的连带后果、`dependence.mpm` 填插件名、`NoService` 必须 `is` 判断、`Disposer` 类型、`tpsort` 的两种异常与 `.remaining` / `.missing` 字段且不改入参、各错误类的公开属性。
- **docstring 全量校正**：`load_all` / `unload_all` 补增量依赖、服务残留不计入、`BaseException` 穿透、`sys.modules` 清理时机；`prepare_plugin` 补 `__init__.py` 缺失、注册先于执行、`EntryPointNotFound`；`collect_plugin` 补四类异常（缺文件 / 非 UTF-8 / TOML 解析 / 清单校验）；`tpsort` 补两种异常与「只支持可重复迭代容器」的限制；`PluginContext` 补 frozen 语义与 `require` 的 `check` 方向；`BasePlugin` / `PluginManifest` / `Collection` / `Failure` / 各异常类补缺失 docstring。
- **`miaoli-全插件化架构设计.md` 同步**：bootstrap 六步里的 `load_all` 说明改成 dict 入参 + `List[Failure]` 返回值，并注明加载期错误不再抛异常。

### Note

- **破坏性**：`load_all` 的入参形状与返回值、`unload_all` 的返回值都变了——所有调用方（bootstrap、测试、第三方）都要改；`CollectedResult` 改名为 `Collection`，`from miaoli_plugin.runtimes import CollectedResult` 会直接 ImportError。
- 当前可安装的包：`miaoli-channel`、`miaoli-disposer-stack`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`（共 7 个）。
- `basic/miaoli-plugin-cli` 草稿目录已删除（一直没有 `pyproject.toml`，从未可安装）；本次提交顺带删掉它遗留的 0 字节 `cli.py`。
- 包版本号：`miaoli-plugin` 提到 `0.6.0`（PyPI 上 0.5.0 是 12-09 14:46 传的旧包、仍含 `CollectedResult`；本次是破坏性重构），其余包版本不变。仓库版本号 `v1.6.0` 与包版本号无关。
- `.gitignore` 的草稿忽略规则扩展为同时覆盖错误草稿目录。
- `miaoli_plugin` 的根导出仍是 `PluginLoader` / `BasePlugin` / `PluginContext`，其余走子包；`tpsort` 在 `miaoli_plugin.utils` 下，与 `remove_module` 同级；`tpsort_collections` 在 `miaoli_plugin.core` 下。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- **已知缺陷**：插件在 `onload` 里 `provide` 了服务之后才报错时，`load_all` 只清 `sys.modules`，不会跑该插件的 disposer，服务会残留在共享注册表里；`unload_all` 结尾的 warning 能发现残留但不会自动修复。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
