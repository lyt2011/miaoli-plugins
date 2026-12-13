# Changelog

本仓库是**包的存放与版本管理**用途，仓库自身的版本号与各包内部的版本号无关。

因此本文件只记录**当前状态**（最新一次提交的内容摘要），不保存历史版本：
每个版本改了什么，直接查 `git log` / `git show <提交>`。

> **提交前**：重写本文件的「当前版本」一节，把这次改动写进去。

## v1.7.0 - 2026-12-13

`miaoli-plugin` 支持宿主注入服务（破坏性）：`PluginLoader` 新增**必填**的 `host_services` 参数，`PluginContext` 拆成**宿主服务表 + 插件服务表**两张表，都走 `require()` 取用；`provide()` 对两张表查重并用 `ServiceSameNameError.source` 标明撞的是哪张。测试从 64 个补到 83 个。

### Changed

- **`PluginLoader.__init__` 新增必填参数 `host_services`（破坏性）**
  外部应用构造 loader 时注入宿主服务，`PluginLoader()` 这种无参写法现在直接 `TypeError`。传入的字典做**浅拷贝**：之后外部改原字典不影响 loader，但字典里的值对象仍是同一引用。插件服务表 `_services` 仍由 loader 自己建，两张表分开存（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。
- **`PluginContext` 拆成两张服务表**
  新增 `_host` 字段（宿主注入，约定只读）与原有 `_services` 字段（插件 `provide` 写入，同 loader 的所有插件共享）。`provide()` 只写插件表，不污染宿主表（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`PluginContext.shared` 改成两参数（破坏性）**
  签名从 `shared(services)` 改成 `shared(host, services)`，两个参数都必填，只存引用不拷贝；`load_all` 用它把两张表共享给所有插件（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`provide()` 对两张表查重**
  撞宿主服务名抛 `ServiceSameNameError(source="host")`，撞插件服务名抛 `ServiceSameNameError(source="plugin")`，不静默覆盖。
- **`require()` 改查两张表**
  先查插件表再查宿主表（两张表不会同名，因为 `provide` 查重）。判断方式从 `dict.get(name, NoService)` 改成 `name in`，值为 `None` 的服务按「存在」处理、原样返回（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`require()` 的 `check` 语义反转（破坏性）**
  `check` 现在是「**是否强制要求存在**」：`check=True` 缺服务抛 `NoServiceError`，`check=False` 缺服务返回 `NoService` 哨兵。此前是反的（`check=True` 返回哨兵、`check=False` 抛错），所有调用点要跟着换（`basic/miaoli-plugin/miaoli_plugin/runtimes/plugin_context.py`）。
- **`ServiceSameNameError` 新增 `source` 字段（破坏性）**
  构造签名从 `(name)` 改成 `(name, source: Literal["plugin", "host"])`，`provide()` 撞宿主表传 `"host"`、撞插件表传 `"plugin"`；消息从 `"服务重名: xxx"` 改成 `"host 服务重名: xxx"`（`basic/miaoli-plugin/miaoli_plugin/errors/service_same_name.py`）。
- **`unload_all()` 只清插件表**
  `_services` 与 `_instances` 照旧清空，`_host_services` 不动；宿主服务不算残留、不进 warning。同一个 loader 卸载后再加载，宿主服务仍然可用（`basic/miaoli-plugin/miaoli_plugin/loader.py`）。

### Added

- **宿主服务不参与拓扑排序**：它们在加载前就准备好，不塞进只给插件排序用的 `dependence.mpm`；插件用 `require("host.xxx", check=False)` 拿 `NoService` 就自己降级，插件照常加载。
- **测试从 64 个补到 83 个**：新增 `tests/test_host_services.py` 19 个用例，覆盖必填参数、浅拷贝语义、值对象共享、插件取宿主服务、`None` 值不误判、缺服务的两种 `check` 行为（`True` 抛错 / `False` 返哨兵）、`unload_all` 后宿主表保留、卸载重载后仍可用、插件表不污染宿主表、`shared` 两参数必填与引用语义、无参构造空表、同名键时插件表优先、加载失败不影响宿主表；`test_loader.py` 的 20 处 `PluginLoader()` 全部改成 `PluginLoader(host_services={})`（`basic/miaoli-plugin/tests/`）。

### Docs

- **`basic/miaoli-plugin/README.md`**：加载示例补 `host_services`、「插件间共享服务」章节改写成「共享服务（`PluginContext`）」并补两张表说明与宿主注入示例、`provide` / `require` / 共享范围 / 宿主服务生命周期表格行全部更新、`PluginContext` 字段说明从两个改三个、`shared` 签名更新、`ServiceSameNameError.source` 补进错误类字段、加载语义表里「卸载」与「服务注册表残留」两行明确只针对插件表、注意事项补宿主服务浅拷贝与「已知缺陷」对订阅回调的连带风险。
- **docstring**：`PluginLoader.__init__` 补构造说明与浅拷贝语义；`PluginContext` 类 docstring 补三个字段语义；`shared` / `provide` / `require` 补两张表与查找顺序；`ServiceSameNameError` 补 `source` 说明。
- **`_` 前缀契约写进 README**：`_` 开头的东西允许插件读写、框架不拦，但改坏了后果自负、框架不做保护或回滚；`_host` 的「只读」是使用约定而非技术限制。

### Note

- **破坏性**：`PluginLoader()` 必须改成 `PluginLoader(host_services={...})`；`PluginContext.shared(services)` 必须改成 `PluginContext.shared(host, services)`；`require(name, check)` 的 `check` 语义反了，`check=True/False` 要互换；`ServiceSameNameError` 必须多传 `source`。
- 包版本号：`miaoli-plugin` 提到 `0.7.0`，其余包版本不变。仓库版本号 `v1.7.0` 与包版本号无关。
- 当前可安装的包：`miaoli-channel`、`miaoli-disposer-stack`、`miaoli-graph-channel`、`miaoli-pipeline`、`miaoli-plugin`、`miaoli-saver`、`miaoli-tool`（共 7 个）。
- `.gitignore` 的草稿忽略规则覆盖 `__writing__*` / `__error__*`。
- `miaoli_plugin` 的根导出仍是 `PluginLoader` / `BasePlugin` / `PluginContext`，其余走子包；`tpsort` 在 `miaoli_plugin.utils` 下，与 `remove_module` 同级；`tpsort_collections` 在 `miaoli_plugin.core` 下。
- `__init__.py` 不写 docstring；`__all__` 用元组，按来源分组、组间留 `#` 注释；叶子模块不写 `__all__`。
- `manifest.toml` 必须是 UTF-8 无 BOM —— TOML 规范如此，`tomllib` 遇 BOM 直接报错，本包不加兼容层。
- `dependence.pip` 目前只是清单字段，加载器不会自动安装；只有 `dependence.mpm` 参与拓扑排序。
- 插件名会被直接当成 `sys.modules` 里的顶层包名用，别跟标准库重名。
- **已知缺陷**：插件在 `onload` 里 `provide` 了服务之后才报错时，`load_all` 只清 `sys.modules`，不会跑该插件的 disposer，服务会残留在插件服务表里；`unload_all` 结尾的 warning 能发现残留但不会自动修复。对「插件向宿主订阅回调」尤其危险：插件没加载成功，回调还挂在宿主上，框架不会替它退订。
- 构建时若在隔离环境里连默认 PyPI 源失败，带环境变量：
  `PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple PIP_TRUSTED_HOST=mirrors.aliyun.com`
- 因 `/sdcard` 是 FUSE 挂载（不支持 Unix 权限位），本仓库设了 `core.filemode=false` 与 `core.autocrlf=false`。
