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

`onload()` / `unload()` 里可以放心用这几个实例属性，框架在调用前已经挂好了：

| 属性 | 类型 | 说明 |
| --- | --- | --- |
| `self.root` | `str` | 插件根目录 |
| `self.config` | `dict` | 传进来的配置 |
| `self.manifest` | `PluginManifest` | 解析后的清单 |
| `self.context` | `PluginContext` | 插件间的共享上下文（见「插件机制 → PluginContext」） |

### 加载

```python
import asyncio

from miaoli_plugin	import PluginLoader


loader = PluginLoader()

asyncio.run(loader.load_all([
	{"path": "plugins/my_plugin", "config": {}},
]))

for name, instance in loader.instances.items():
	print(name, type(instance).__name__)

asyncio.run(loader.unload_all())
```

`load_all()` 收的是一批 descriptor，每个是**原始 dict，只认两个字段**：`path` 和 `config`。
`path` 是插件目录，`config` 原样塞进 `PluginContext` 所属实例的 `self.config`。
其它字段（包括 `enabled`）加载器**不读、不认**，传了也当没看见，不会据此跳过插件——要不要加载由调用方自己筛。

`loader.instances` 是 `name -> BasePlugin 实例` 的**字典副本**，顺序即加载顺序。

## 插件间共享服务（`PluginContext`）

插件之间通过 `PluginContext` 协作：一个插件「提供」服务，别的插件「取用」。所有插件共享**同一份**服务注册表。

```python
# 插件 A：提供一个服务
class PluginA(BasePlugin):
	async def onload(self) -> None:
		self.context.provide("greeting", "hello from A")

# 插件 B：取用 A 的服务
class PluginB(BasePlugin):
	async def onload(self) -> None:
		text = self.context.require("greeting", check=False)	# 缺了会抛 NoServiceError
		print(text)
```

语义要点：

| 事项 | 行为 |
| --- | --- |
| `provide(name, value)` | 注册服务；**重名直接抛 `ServiceSameNameError`**（不静默覆盖）；自动挂一个 disposer，卸载时把该服务从注册表移除 |
| `require(name, check)` | 取服务；`check=False` 时缺服务抛 `NoServiceError`；`check=True` 时缺服务返回哨兵 `NoService`（自己判断，不报错） |
| 共享范围 | `load_all` 建一份注册表，所有插件共享；A 提供的服务，B 在 A 之后加载就能取到 |
| 加载顺序 | 靠 `dependence.mpm` 拓扑排序保证；没声明依赖就取用别人的服务，可能因顺序不对而取不到 |
| `add_disposer(disposer)` | 追加清理函数，返回一个「撤销器」；调用撤销器可提前把该 disposer 移出列表。`provide` 自动挂的 disposer 不暴露撤销器 |

`PluginContext` 的两个字段 `_services` / `_disposers` 以 `_` 开头，表示**归框架管理**——你可以改，但改坏逻辑框架不负责。

## 加载语义

| 行为 | 说明 |
| --- | --- |
| 收集阶段 | `load_all` 对每个 descriptor 调 `collect_plugin(root, config)` 读 `manifest.toml`，返回单个 `CollectedResult`（无副作用、还没 import 任何插件代码） |
| 建表 + 查重 | `load_all` 边收集边把结果塞进 `name -> CollectedResult` 映射表，**重名抛 `PluginSameNameError`** |
| 顺序 | 按 `dependence.mpm` 拓扑排序，**依赖在前** |
| 第一阶段出错 | 读 manifest / 校验阶段出错，**直接抛异常中断整次 `load_all`**：`FileNotFoundError`（目录没有 `manifest.toml`）、`pydantic.ValidationError`（`entry` 格式非法等）、`PluginSameNameError`（重名）。此时还没加载任何插件，没有回滚问题 |
| 第二阶段出错 | 单个插件 `prepare` 或 `onload` 出错：**打日志 + 无条件 `remove_module(name)` 清 `sys.modules` + 跳过该插件**，不中断其他插件，不回滚已加载的 |
| 依赖缺失 / 成环 | `tpsort` 抛 `DependenceMissingError` / `DependenceCircularError`，在拓扑排序那一步（第二阶段之前），中断整次 `load_all` |
| 卸载 | `unload_all()` 按**加载顺序的逆序**；单个插件卸载报错只记日志、继续卸下一个；无论如何都会从 `_instances` 移除并 `remove_module` |
| 服务注册表残留 | `unload_all()` 结束后若注册表还有服务，打一条 warning 并清空 |

`dependence.pip` 只是清单字段，加载器**不会替你装**；`dependence.mpm` 才参与拓扑排序。

## 插件机制

### disposer：卸载时的清理

`BasePlugin.__unload__` 除了 `await self.unload()`，还会执行 `self.context._disposers` 里的清理函数：

- 先 `await self.unload()`，再**逆序**执行 `self.context._disposers` 里的每个 disposer；
- 同步 / 异步混用，按返回值 `isawaitable` 判断，不是看 `iscoroutinefunction`；
- 每个执行完就从列表里移除；
- 所有异常最后合并成 `ExceptionGroup("插件卸载期间发生错误", ...)` 抛出。

插件可以在 `onload` 里用 `self.context.add_disposer(cleanup)` 注册清理函数，卸载时自动跑。

### 插件目录就是顶层包

`prepare_plugin` 把插件目录当**顶层包**注册进 `sys.modules`，包名 = `manifest.metadata.name`。所以插件名不能跟标准库重名，否则会遮住真的标准库。

### entry 格式

`ENTRY_POINT_PATTERN` 是本地实现（不是 `importlib.metadata.EntryPoint`）：

- `module` 部分 `\w+(?:\.\w+)*`，`attr` 部分 `\w+`；
- 不接受 extras（`[x]`）、不接受点结尾 / 连续点、不接受带点的方法名；
- `entry` 缺 attr 会报 `ValidationError("entry 必须带有 attr")`。

### PluginContext

`PluginContext` 是 `@dataclass(frozen=True)`，只有两个字段：

- `_services: Dict[str, Any]` —— 服务注册表（所有插件共享同一份，由 `load_all` 建立）；
- `_disposers: List[Disposer]` —— 清理函数列表（每个插件各一份）。

`frozen=True` 只防「重新绑定字段」（`ctx._services = {}` 会抛 `FrozenInstanceError`），防不住 `.clear()` / `.append()` 这类原地修改——所以字段用 `_` 前缀标明「框架内部件」。

构造用 `PluginContext.shared(services)`（共享一份服务注册表）或 `PluginContext()`（空）。

方法：`provide` / `require` / `add_disposer`。

## 内容

| 模块 | 导出 |
| --- | --- |
| `loader` | `PluginLoader` |
| `core` | `collect_plugin`, `prepare_plugin`, `load_plugin`, `unload_plugin` |
| `protocols` | `BasePlugin` |
| `models` | `PluginMetadata`, `PluginDependence`, `PluginManifest` |
| `runtimes` | `CollectedResult`, `PluginContext` |
| `sentinels` | `NoService` |
| `types` | `Disposer` |
| `errors` | `DependenceError`, `DependenceCircularError`, `DependenceMissingError`, `EntryPointNotFound`, `PluginSameNameError`, `ServiceSameNameError`, `NoServiceError` |
| `utils` | `tpsort`, `remove_module` |

包根 `miaoli_plugin` 导出 `PluginLoader`、`BasePlugin`、`PluginContext`，以及子包名 `core` / `errors` / `models` / `protocols` / `runtimes` / `sentinels` / `types` / `utils`。

`core` 里是**单个插件**的四个原语：`collect_plugin`（读 manifest 收集成 `CollectedResult`）、`prepare_plugin`（import 出类）、`load_plugin`（实例化 + onload）、`unload_plugin`（卸载）；`loader` 是**编排层**：把这些动作对一批插件跑一遍，并负责建表与重名检测。

## 结构

```
miaoli_plugin/
├── __init__.py			包导出：PluginLoader / BasePlugin / PluginContext / 各子包
├── py.typed			PEP 561 类型标记（空文件）
├── types/
│   └── disposer.py		Disposer 类型别名
├── sentinels/
│   └── no_service.py		NoService 哨兵
├── loader.py			PluginLoader
├── core/
│   ├── collect_plugin.py	collect_plugin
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
│   ├── collected_result.py	CollectedResult
│   └── plugin_context.py	PluginContext
├── errors/
│   ├── dependence_error/
│   │   ├── base.py			DependenceError
│   │   ├── circular_error.py		DependenceCircularError
│   │   └── missing_error.py		DependenceMissingError
│   ├── entry_point_not_found.py	EntryPointNotFound
│   ├── no_service.py			NoServiceError
│   ├── plugin_same_name.py		PluginSameNameError
│   └── service_same_name.py		ServiceSameNameError
└── utils/
    ├── tpsort.py		tpsort
    └── remove_module.py	remove_module
```

各子包目录（`core` / `protocols` / `models` / `runtimes` / `sentinels` / `errors` / `errors/dependence_error` / `utils`）都含一个 `__init__.py` 做包导出，上图为简洁省略。

## 注意

- `manifest.toml` 必须是 UTF-8、**不能带 BOM**。`tomllib` 遇到 BOM 会直接 `TOMLDecodeError`。
- 插件名会被直接当成 `sys.modules` 里的**顶层包名**用，别跟标准库重名（否则会遮住真的标准库）。
- `remove_module(name)` 会清掉 `name` 以及所有 `name.` 开头的子模块条目。
