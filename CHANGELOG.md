# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.2.2 - 2026-12-06

README 与代码对齐，新增 `miaoli-plugin-manager` 草稿。

### Fixed

- **`basic/miaoli-channel` / `basic/miaoli-graph-channel` / `basic/miaoli-pipeline` / `basic/miaoli-plugin` / `basic/miaoli-saver` / `basic/miaoli-tool` 的 `README.md`**
  六份 README 会原样显示在 PyPI 页面上，逐项与源码核对后修正：
  - 安装命令 `pip install .` 改为真实发行名（PyPI 页面上的读者没有源码目录，原命令照抄必失败），源码安装另起一行注明需在仓库根目录执行；补上 `requires-python >= 3.12` 与各自的运行时依赖。
  - `miaoli-pipeline`：示例里的 `register_handler` 改为 `register_node`（`GraphPipeline` 并没有前者，返回 undo 撤销函数）；分层表按 `__init__.py` 的实际导出重写 —— 顶层只有 `GraphPipeline` 与子包名，`BaseNodeAction` / `Goto` / `Continue` / `Abort` 在 `actions`、`PipelineAborted` 在 `errors`、`Handler` 在 `runtimes`；`utils` 只负责增量折叠，返回值判定是 `_dispatch` 内联实现；示例中裸用的 `SectionPatch` 补来源注释。
  - `miaoli-graph-channel`：`notice_channel` 本就只在那一行出现过，改指 `miaoli-channel` 的 `BaseChannel`；`SectionPatch.checkpoint()` 未更新过时返回 `MISSING`（不是「当前值」）。
  - `miaoli-saver`：`InMemoryAdapter.connect_to` 不是「忽略」，仍是必需位置参数；补 `BaseSaverAdapter` 与模块划分；Postgresql 的 `autocommit` / `max_size` / `min_size` / `row_factory` 补默认值，注明 `min_size` 会被 `max_size` 截断、未知关键字被忽略；示例里的制表符换成空格。
  - `miaoli-tool`：`ToolSurface` 不是只读视图（有 `add` / `delete`，`tools_mapping` 可变）；`ToolRegistry` 在顶层 `__all__` 里，去掉「不对外暴露」；示例补 `my_tool` / `t` 的定义。
  - `miaoli-plugin`：`enabled` 只是字段，加载器不据此跳过（补注）；清单读取/校验阶段的错误（`manifest.toml` 缺失、缺 `[dependence]`、TOML 解析失败）直接抛出并中断整次 `load_all`，不走「打日志 + 跳过」。
  - 结构树统一补上真实存在的 `__init__.py` 与 `py.typed`，`errors/topology_error/` 展开成三个文件。

### Added

- **`basic/miaoli-plugin-manager`**（草稿，未打包）
  `core/get_plugin_manifest.py` 与 `utils/clone_manifest.py`，暂无 `pyproject.toml`。
- **`basic/miaoli-plugin/miaoli_plugin/utils/version_compare.py`**
  空文件占位，待实现。

### Note

- 当前六个可安装的包：`miaoli-channel`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`；各自 `pyproject.toml` 里的 `version` 均为 `0.1.0`，与仓库版本号无关。
- 六个包各自带 `pyproject.toml` / `README.md` / `py.typed`，均可 `pip install .` 或构建 wheel + sdist。
- `miaoli_plugin` 的根只导出 `PluginLoader` 与 `BasePlugin`，其余走子包。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
