# miaoli-plugin

喵璃的插件加载器：按 `manifest.toml` 发现、拓扑排序、加载和卸载**目录式插件**。

一个「插件」= 磁盘上一个含 `manifest.toml` 的目录，目录里放一个继承 `BasePlugin` 的类。
插件身份只由 `manifest.toml` 里的 `metadata.name` 决定，**目录名无所谓**。

## 安装

```bash
pip install miaoli-plugin
```

从源码安装：在本包目录（含 `pyproject.toml`）下执行 `pip install .`。

需要 Python >= 3.12，依赖 `pydantic >= 2.0`。

## 用法

### 写一个插件

目录 `plugins/my_plugin/`，先写清单 `manifest.toml`：

```toml
# manifest.toml
entry = "main:MyPlugin"

[metadata]
name = "my_plugin"
version = "1.0.0"
author = "超·乃依"
description = "示例插件"

[dependence]
pip = []
mpm = []
```

`name` / `version` 必填；`author` / `description` 可省略（默认 `None`）。`[dependence]` 段**必须写**，但里面的 `pip` / `mpm` 可省略（默认空集合）。

`entry` 是顶层的一个字符串字段，格式 `模块路径:类名`，类名必填。模块路径可以这样写：

- `main`：会补成 `插件名.main`；
- `pkg.main`：带点的相对路径，同样补成 `插件名.pkg.main`；
- 插件名本身：入口就在 `__init__.py` 里。

再写入口。`entry = "main:MyPlugin"` 表示入口在 `main.py` 里，类名 `MyPlugin`：

```python
# plugins/my_plugin/main.py
from miaoli_plugin	import BasePlugin


class MyPlugin(BasePlugin):

	async def onload(self) -> None:
		print(f"{self.manifest.metadata.name} 已加载")

	async def unload(self) -> None:
		print(f"{self.manifest.metadata.name} 已卸载")
```

插件目录里还得有一个 `__init__.py`（空文件也行）：加载时先把它当包执行，再按 `entry` 去 import 入口模块。

`onload()` / `unload()` 里可以放心用 `self.ctx` 和 `self.manifest`，框架在调用前已经挂好了。
`self.ctx` 是 `PluginContext`：`self.ctx.root` 是插件根目录（`Path`），`self.ctx.config` 是传进来的配置，`self.ctx.disposers` 是清理函数列表，`self.ctx.extra` 是宿主注入的共享服务字典（后两者见「插件机制」）。

### 加载

```python
import asyncio

from miaoli_plugin	import PluginLoader


loader = PluginLoader()

asyncio.run(loader.load_all([
	{"path": "plugins/my_plugin", "config": {}},
]))

for instance in loader.instances:
	print(type(instance).__name__)

asyncio.run(loader.unload_all())
```

`load_all()` 收的是一批 descriptor，每个是**原始 dict，只认两个字段**：`path` 和 `config`。
`path` 是插件目录，`config` 原样塞进 `PluginContext.config`。
其它字段（包括 `enabled`）加载器**不读、不认**，传了也当没看见，不会据此跳过插件——要不要加载由调用方自己筛。

### 注入共享服务（`context_extra`）

宿主如果要把自己的服务（工具注册表、配置、句柄……）交给所有插件，用 `PluginLoader(context_extra=...)` 注入一个字典：

```python
loader = PluginLoader(context_extra={
	"register_tool": registry.register,	# 可以是任意对象：函数、注册表、句柄……
})
```

插件侧两种读法，等价：

```python
self.ctx.extra["register_tool"](tool)	# 显式从 extra 字典取
self.ctx.register_tool(tool)		# 通过 __getattr__ 兜底，点出来
```

语义要点：

| 事项 | 行为 |
| --- | --- |
| 传 `dict` | `load_all` 时**每个插件各浅拷贝一份**，插件 A 往 `ctx.extra` 塞的键，插件 B 看不到，也污染不到 loader 的模板 |
| 值（如注册表） | **共享同一对象**，插件往里注册的东西宿主和其他插件实时可见（这正是想要的） |
| 传 `None` / 不传 | `ctx.extra` 就是 `None`，两边状态一致，不会被偷偷变成 `{}`；此时 `self.ctx.xxx` 点任何 extra 键都抛 `AttributeError` |
| 热重载 | `__init__` 只存引用不复制，**原地改**那个字典（`d["x"] = ...` / `d.update(...)`）即可生效；别 `d = {...}` 重新赋值，loader 还攥着旧对象 |
| `__getattr__` 兜底 | 真实字段（`root` / `extra` / `config` / `disposers`）优先；只查 `extra`；查不到抛 `AttributeError`；**不代理双下划线**（`__xxx__` 一律 `AttributeError`，避免被 `copy` / `pickle` 之类当成特殊方法） |

## 加载语义

| 行为 | 说明 |
| --- | --- |
| 顺序 | 按 `dependence.mpm` 拓扑排序，**依赖在前** |
| 两阶段 | 先遍历所有 descriptor 读 `manifest.toml` 并做重名检测（**无副作用、还没 import 任何插件代码**），再按拓扑序逐个 `prepare_plugin` + `load_plugin` |
| 第一阶段出错 | 读 manifest / 校验 / 重名阶段出错，**直接抛异常中断整次 `load_all`**：`FileNotFoundError`（目录没有 `manifest.toml`）、`pydantic.ValidationError`（`entry` 格式非法等）、`PluginSameNameError`（重名）。此时还没加载任何插件，没有回滚问题 |
| 第二阶段出错 | 单个插件 `prepare` 或 `onload` 出错：**打日志 + 无条件 `remove_module(name)` 清 `sys.modules` + 跳过该插件**，不中断其他插件，不回滚已加载的 |
| 依赖缺失 / 成环 | `tpsort` 抛 `DependenceMissingError` / `DependenceCircularError`，在拓扑排序那一步（第二阶段之前），中断整次 `load_all` |
| 卸载 | `unload_all()` 按**加载顺序的逆序**；单个插件卸载报错只记日志、继续卸下一个；无论如何都会从 `_instances` 移除并 `remove_module` |
| `instances` | 只读元组，顺序即加载顺序 |

`dependence.pip` 只是清单字段，加载器**不会替你装**；`dependence.mpm` 才参与拓扑排序。

## 插件机制

### disposer：卸载时的清理

`BasePlugin.__unload__` 除了 `await self.unload()`，还会执行 `self.ctx.disposers` 里的清理函数：

- 先 `await self.unload()`，再**逆序**执行 `self.ctx.disposers` 里的每个 disposer；
- 同步 / 异步混用，按返回值 `isawaitable` 判断，不是看 `iscoroutinefunction`；
- 每个执行完就从列表里移除；
- 所有异常最后合并成 `ExceptionGroup("插件卸载期间发生错误", ...)` 抛出。

插件可以在 `onload` 里往 `self.ctx.disposers` 塞清理函数，卸载时自动跑。

### 插件目录就是顶层包

`prepare_plugin` 把插件目录当**顶层包**注册进 `sys.modules`，包名 = `manifest.metadata.name`。所以插件名不能跟标准库重名，否则会遮住真的标准库。

### entry 格式

`ENTRY_POINT_PATTERN` 是本地实现（不是 `importlib.metadata.EntryPoint`）：

- `module` 部分 `\w+(?:\.\w+)*`，`attr` 部分 `\w+`；
- 不接受 extras（`[x]`）、不接受点结尾 / 连续点、不接受带点的方法名；
- `entry` 缺 attr 会报 `ValidationError("entry 必须带有 attr")`。

### PluginContext

`PluginContext` 是 dataclass，字段 `root: Path`（插件根目录）/ `extra: Optional[Dict[str, Any]]`（宿主注入的共享服务，默认 `None`）/ `config: Dict[str, Any]` / `disposers: List[Disposer]`。

`__getattr__` 兜底从 `extra` 取属性：真实字段优先，其次查 `extra` 字典，查不到抛 `AttributeError`；双下划线名字直接 `AttributeError`，不代理给 `extra`。

## 内容

| 模块 | 导出 |
| --- | --- |
| `loader` | `PluginLoader` |
| `core` | `prepare_plugin`, `load_plugin`, `unload_plugin` |
| `protocols` | `BasePlugin` |
| `models` | `PluginMetadata`, `PluginDependence`, `PluginManifest` |
| `runtimes` | `LoadingRecord`, `PluginContext` |
| `types` | `Disposer` |
| `errors` | `DependenceError`, `DependenceCircularError`, `DependenceMissingError`, `EntryPointNotFound`, `PluginSameNameError` |
| `utils` | `tpsort`, `remove_module` |

包根 `miaoli_plugin` 导出 `PluginLoader`、`BasePlugin`、`PluginContext`，以及子包名 `core` / `errors` / `models` / `protocols` / `runtimes` / `types` / `utils`。

`core` 里是**单个插件**的三个原语，`loader` 是**编排层**：把这三个动作对一批插件跑一遍。

## 结构

```
miaoli_plugin/
├── __init__.py			包导出：PluginLoader / BasePlugin / PluginContext / 各子包
├── py.typed			PEP 561 类型标记（空文件）
├── types/
│   └── disposer.py		Disposer 类型别名
├── loader.py			PluginLoader
├── core/
│   ├── prepare_plugin.py	prepare_plugin
│   ├── load_plugin.py		load_plugin
│   └── unload_plugin.py	unload_plugin
├── protocols/
│   └── base_plugin.py		BasePlugin
├── models/
│   ├── plugin_metadata.py	PluginMetadata
│   ├── plugin_dependence.py	PluginDependence
│   └── plugin_manifest.py	PluginManifest
├── runtimes/
│   ├── loading_record.py	LoadingRecord
│   └── plugin_context.py	PluginContext
├── errors/
│   ├── dependence_error/
│   │   ├── base.py			DependenceError
│   │   ├── circular_error.py		DependenceCircularError
│   │   └── missing_error.py		DependenceMissingError
│   ├── entry_point_not_found.py	EntryPointNotFound
│   └── plugin_same_name.py		PluginSameNameError
└── utils/
    ├── tpsort.py		tpsort
    └── remove_module.py	remove_module
```

各子包目录（`core` / `protocols` / `models` / `runtimes` / `errors` / `errors/dependence_error` / `utils`）都含一个 `__init__.py` 做包导出，上图为简洁省略。

## 注意

- `manifest.toml` 必须是 UTF-8、**不能带 BOM**。`tomllib` 遇到 BOM 会直接 `TOMLDecodeError`。
- 插件名会被直接当成 `sys.modules` 里的**顶层包名**用，别跟标准库重名（否则会遮住真的标准库）。
- `remove_module(name)` 会清掉 `name` 以及所有 `name.` 开头的子模块条目。
