# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.2.1 - 2026-12-05

`prepare_plugin` 的 `path` 参数类型注解与实际用法对齐。

### Fixed

- **`basic/miaoli-plugin`**
  `prepare_plugin(path: str, ...)` 改为 `prepare_plugin(path: Path, ...)`。
  `PluginContext.path` 是 pydantic 的 `DirectoryPath`（`Path` 子类），`PluginLoader.load_all()` 原样传进来，
  `str` 注解与调用方不符，函数体里还得多套一层 `Path(path)`。类型改准之后：
  - `str(path / "__init__.py")` 直接可用；
  - `submodule_search_locations=[str(path)]` 显式转字符串（`importlib` 只认 `str`，传 `Path` 会找不到子模块）；
  - `EntryPointNotFound(path=str(path), ...)` 同步收敛。

### Note

- 当前六个包：`miaoli-channel`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`；各自 `pyproject.toml` 里的 `version` 均为 `0.1.0`，与仓库版本号无关。
- 六个包各自带 `pyproject.toml` / `README.md` / `py.typed`，均可 `pip install .` 或构建 wheel + sdist。
- `miaoli_plugin` 的根只导出 `PluginLoader` 与 `BasePlugin`，其余走子包。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
