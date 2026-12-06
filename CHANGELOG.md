# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.3.0 - 2026-12-06

`miaoli-plugin` 把 `ctx` 改名成 `spec`，三个拓扑工具函数合并成 `tpsort`，错误族整体改名。

### Changed

- **`basic/miaoli-plugin` 全链路的 `ctx` → `spec`**（破坏性）
  `PluginContext` 改名 `PluginSpec`（`models/plugin_context.py` → `models/plugin_spec.py`），字段不变：`enabled` / `path` / `config`。
  同步改动：`BasePlugin.ctx` → `BasePlugin.spec`、`__onload__(spec=..., manifest=...)`、`load_plugin(cls, spec, manifest)`、`PluginRecord.spec`、`PluginLoader.load_all(specs)`，以及日志里的 `record.spec.path` / `instance.spec.path`。
- **错误族整体改名**（破坏性）
  `errors/topology_error/` → `errors/dependence_error/`；`TopologyError` / `TopologyCircularError` / `TopologyMissingError` → `DependenceError` / `DependenceCircularError` / `DependenceMissingError`。
- **`DependenceCircularError`**
  形参 `circular` 改名 `remaining`，类型由 `Dict[str, List[str]]` 改为 `Dict[str, Set[str]]`，文案改为 `检测到循环依赖 剩余: {...}`。
- **`DependenceMissingError`**
  形参 `missing` 类型改为 `Dict[str, Set[str]]`，文案改为 `以下插件依赖缺失: {...}`；只记录真的缺依赖的插件，不再把全部插件列出来。

### Added

- **`basic/miaoli-plugin/miaoli_plugin/utils/tpsort.py`**
  `tpsort(data: Dict[str, List[str]]) -> List[str]`，一次调用完成「缺失检查 → 拓扑排序 → 环检测」，返回依赖在前的顺序。
  名字取拓扑排序（topological sort）的意思，不叫 `resolve` —— 它不做版本解析、不回溯。
- **`basic/miaoli-plugin/tests/`**
  `test_tpsort.py` 与 `test_remove_package.py`，共 17 个用例。覆盖普通排序、重复依赖、多次排序结果一致、成环、缺失、入参不被修改，以及 `remove_package` 的多层子包与前缀撞名。

### Removed

- `utils/topology_sort.py` / `utils/topology_once.py` / `utils/missing_check.py`，由 `tpsort` 取代；`utils.__all__` 只剩 `tpsort` / `read_manifest` / `remove_package`。
- `utils/version_compare.py`（空文件占位）。

### Fixed

- **旧 `topology_sort` 会污染调用方的数据**
  `topology_once` 里的 `data = dict(data)` 只浅拷贝外层，随后的 `_dependences.remove(name)` 改的是调用方传进来的 `list`。排一次之后所有依赖都被清空，同一份数据再排一次会退化成字典插入序，而且永远不会报环（环的信息已经被抹掉了）。
  `tpsort` 用 `{name: set(deps) for ...}` 深拷贝，入参不再被改动；`loader.py` 也就不用再自己套一层 `list(...)`。
- **重复依赖被误判成环**
  `{"b": ["a", "a"]}` 旧实现只删掉一个 `"a"`，剩下那个永远清不掉，直接报 `circular`。`tpsort` 的 `set` 天然去重。

### Docs

- **六份 README 全部重核**（它们就是 PyPI 页面上的长描述）
  共同错误：六份都写着「源码安装需在仓库根目录执行」，但仓库根只有 `.git` / `.gitignore` / `CHANGELOG.md` / `basic`，没有 `pyproject.toml`，照抄必报 `Directory '.' is not installable`；统一改成「在本包目录下执行」。
  - `miaoli-channel`：`drain` 示例写成 `...`（返回 `None`），`batch_drain` 会 `TypeError`，改成 `return []`；第二个示例在模块顶层 `await`，作为脚本直接 SyntaxError，包进 `async def main()`。
  - `miaoli-graph-channel`：「内容没变就不 bump 版本」不成立 —— 根本没有版本字段，`update()` 返回 `bool`；补上 `update()` 增量不是 `dict` 同样抛 `TypeError`、从未更新过时 `get()` 抛 `EmptyChannelError`。代码块里的制表符改成空格（PyPI 按 8 列渲染 tab，看着像语句错位）。
  - `miaoli-pipeline`：示例里的 `SectionPatch` 本包不发布、也没说从哪来，照抄必 `NameError`，改成调用方自己写折叠函数；补上漏掉的 `langchain-core>=1.6.5` 依赖；补注 `ainvoke` 的 `context` 是必填关键字参数。
  - `miaoli-plugin`：整段还是旧的 `ctx` / `PluginContext` / `topology_*` / `TopologyError`，全部按新 API 重写。
  - `miaoli-saver`：示例里 `pipeline` 从未定义、顶层 `await` 也不可执行，改成自包含的 `async main`。
  - `miaoli-tool`：把 `ToolRegistry` 说成「内部收集用」（实际在顶层 `__all__` 里公开导出）、把 `ToolSurface` 说成只读视图（实际有 `add` / `delete`，`tools_mapping` 可变）；补上 `langchain-core>=1.6.5` 依赖。
- **`basic/miaoli-tool/pyproject.toml` 的 `description`** 同步修正：`ToolSurface 对外只读视图` → `ToolSurface 对外可变副本`。这句话会作为 PyPI 页面顶部的 Summary 显示，比 README 还显眼。

### Note

- **破坏性**：`miaoli-plugin` 0.2.x 只挂 `spec`，不再有 `ctx`。老插件不改就用不了 —— `self.ctx` 要改成 `self.spec`，`PluginContext` / `PLUGIN_CONTEXT` 要改成 `PluginSpec` / `PLUGIN_SPEC`，否则 `onload` 里直接抛 `AttributeError: ... has no attribute 'ctx'`。
- 当前六个可安装的包：`miaoli-channel`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`。
  本次 `miaoli-plugin` 提到 `0.2.1`（0.2.0 已抢先发布、无法覆盖旧 README），其余五个各提一个 patch 到 `0.1.1` —— 全部是 README 修正触发的重新发布。包的版本号与仓库版本号无关。
  `basic/miaoli-plugin-manager` 仍是草稿，无 `pyproject.toml`。
- `miaoli_plugin` 的根只导出 `PluginLoader` 与 `BasePlugin`，其余走子包；`tpsort` 在 `miaoli_plugin.utils` 下，与 `read_manifest` 同级。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- `enabled` 只是 `spec` 上的一个字段，加载器不据此跳过；插件自己决定要不要在 `onload` 里提前返回。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
