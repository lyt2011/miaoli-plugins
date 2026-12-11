# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.6.1 - 2026-12-11

`miaoli-plugin` 纯文档修复：0.6.0 已发布到 PyPI，README 里「PyPI 上还没发 0.6.0、装到的是旧 0.5.0」那句已过时，改成说明当前 `pip install` 就是 0.6.x；顺带校正 `loader.instances` 与 `collect_plugin` 的 docstring 措辞。**无代码行为变化**，包版本 `0.6.0 → 0.6.1`（仅为了让 PyPI 上的 README 变正确），仓库版本 `v1.6.0 → v1.6.1`。

### Docs

- **`basic/miaoli-plugin/README.md` 安装说明更新**：原文「PyPI 上如果还没发 0.6.0，`pip install miaoli-plugin` 装到的 0.5.0 还是旧的 `load_all(List[dict])` API」已不成立（0.6.0 已于 2026-12-11 发布），改为「本 README 描述的是 0.6.1，已发布到 PyPI，`pip install miaoli-plugin` 装到的就是这一版；0.5.0 及更早是旧 API」。
- **docstring / 注释整理**：删掉 `PluginLoader.instances` property 上多余的 docstring（其语义 README 已写明）（`basic/miaoli-plugin/miaoli_plugin/loader.py`）；`load_all` 里的注释「安全的插件准备、加载与回退」改成「安全的插件准备与加载」（同文件）；`collect_plugin` 的四类异常说明补空行、拆行更易读（`basic/miaoli-plugin/miaoli_plugin/core/collect_plugin.py`）。

### Note

- **无代码行为变化**：本次只改 README 与 docstring/注释，`miaoli_plugin` 的公开 API、异常类型、加载语义全部不变；`pytest` 64 passed。
- 包版本号：`miaoli-plugin` 提到 `0.6.1`（0.6.0 是 2026-12-11 发布的重构版），其余包版本不变。仓库版本号 `v1.6.1` 与包版本号无关。
- 当前可安装的包：`miaoli-channel`、`miaoli-disposer-stack`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`（共 7 个）。
- 破坏性变更请看上一个版本 `v1.6.0`：`load_all` 入参从 `List[Dict[str, Any]]` 改成 `Dict[str, dict]` 并返回 `List[Failure]`，`CollectedResult` 改名 `Collection`。
- `.gitignore` 的草稿忽略规则覆盖 `__writing__*` / `__error__*`。
- `miaoli_plugin` 的根导出仍是 `PluginLoader` / `BasePlugin` / `PluginContext`，其余走子包；`tpsort` 在 `miaoli_plugin.utils` 下，与 `remove_module` 同级；`tpsort_collections` 在 `miaoli_plugin.core` 下。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- **已知缺陷**：插件在 `onload` 里 `provide` 了服务之后才报错时，`load_all` 只清 `sys.modules`，不会跑该插件的 disposer，服务会残留在共享注册表里；`unload_all` 结尾的 warning 能发现残留但不会自动修复。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
