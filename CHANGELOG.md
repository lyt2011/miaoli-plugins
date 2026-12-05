# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.2.0 - 2026-12-05

新增 `miaoli-plugin`：目录式插件的加载器，清单驱动，按 `manifest.toml` 发现、拓扑排序、加载和卸载。

### Added

- **`basic/miaoli-plugin`**（`miaoli-plugin` / `miaoli_plugin`）
  一个「插件」= 磁盘上一个含 `manifest.toml` 的目录，目录里放一个继承 `BasePlugin` 的类。
  插件身份只看 `metadata.name`，**目录名无关**。
  - `loader.py`：`PluginLoader`，编排层。`load_all()` 收 `PluginContext` 的原始字典列表，按 `dependence.mpm` 拓扑排序后逐个 prepare + load；`unload_all()` 按加载顺序的逆序卸载。
  - `core/`：三个单插件原语 —— `prepare_plugin`（造 `ModuleSpec`、执行包、取入口类）、`load_plugin`（实例化 + `__onload__`）、`unload_plugin`（`__unload__`）。
  - `protocols/base_plugin.py`：`BasePlugin`，抽象 `onload()` / `unload()`；框架侧 `__onload__` 挂 `ctx` / `manifest`，`__unload__` 无论成败都清 `sys.modules`。
  - `models/`：`PluginManifest` / `PluginMetadata` / `PluginDependence` / `PluginEntry` / `PluginContext`，全部 pydantic 模型。
  - `runtimes/plugin_record.py`：`PluginRecord`（`ctx` + `manifest`），加载期的中间态。
  - `errors/`：`TopologyError` 及其两个子类（循环 / 缺失）、`EntryPointNotFound`、`PluginSameNameError`。
  - `utils/`：Kahn 拓扑排序（`topology_sort` / `topology_once` / `missing_check`）、`read_manifest`、`remove_package`。
  - 唯一第三方依赖是 `pydantic>=2.0`。

### Changed

- 草稿目录 `basic/__writing__miaoli-plugin` 转正为 `basic/miaoli-plugin`，并按标准包布局收进 `miaoli_plugin/` 子目录。
- `PluginLoader` 从 `core/` 提到包根：`core/` 只留单插件原语，编排层独立，层次关系对齐 `miaoli-pipeline` 的 `graph_pipeline.py`。

### Note

- 六个包各自带 `pyproject.toml` / `README.md` / `py.typed`，均可 `pip install .` 或构建 wheel + sdist。
- `miaoli_plugin` 的根只导出 `PluginLoader` 与 `BasePlugin`，其余走子包。
- 子包由 setuptools 的 `packages.find` 自动收集（`include = ["miaoli_xxx*"]`）。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- 当前各 `pyproject.toml` 里的 `version` 均为 `0.1.0`，与仓库版本号 `v1.2.0` 无关。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
