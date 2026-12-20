# miaoli-plugin

喵璃的插件加载器：按 `manifest.toml` 发现、拓扑排序、加载和卸载**目录式插件**。

一个「插件」= 磁盘上一个含 `manifest.toml` 的目录，目录里放一个继承 `BasePlugin` 的类。
插件身份只由 `manifest.toml` 里的 `metadata.name` 决定，**目录名无所谓**。

## 安装

```bash
pip install miaoli-plugin
```

从源码安装：在本包目录（含 `pyproject.toml`）下执行 `pip install .`。

> 本 README 描述的是 **0.8.1**。0.7.0 及更早按 `dependence.mpm` 排序；0.8.0 起改为按 `manifest.toml` 的 `[service]` 服务提供/需求排序，并且 `[service]` 表必填，旧 manifest 需要补上。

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

[service]
require = []
provide = ["my_plugin.greeting"]
```

`name` / `version` 必填；`author` / `description` 可省略（默认 `None`）。`[metadata]` / `[dependence]` / `[service]` 三个表都**必须写**，缺了 `ValidationError`；`[dependence]` 里的 `pip` / `mpm` 可省略（默认空集合），`[service]` 里的 `require` / `provide` 也可省略（默认空集合）。`service.require` 与 `service.provide` 不能有同名服务（写反了会 `ValidationError`），也不能有空服务名。`dependence.pip` / `dependence.mpm` 只是清单字段，**不再参与加载排序**（0.8.0 起按 `[service]` 排序）；`mpm` 里写的仍是**插件名**（`metadata.name`），不是目录路径。清单里多写的字段会被 pydantic 静默忽略，字段名拼错不一定报错。

`entry` 是顶层的一个字符串字段（**必填**，缺了 `ValidationError`），格式 `模块路径:类名`，类名必填。模块路径可以这样写：

- `main`：会补成 `插件名.main`；
- `pkg.main`：带点的相对路径，同样补成 `插件名.pkg.main`（若第一段恰好就是插件名，则按下面的完整写法处理，不会再补）；
- `插件名.main`：已经带插件名前缀的完整写法，原样使用、不会重复加前缀；
- 插件名本身：入口就在 `__init__.py` 里。

`PluginManifest` 另外提供 `module` / `attr` 两个 property，分别取 `entry` 里的模块路径和类名。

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

子类有几个硬性约束：

- `onload` / `unload` 都是 `@abstractmethod`，必须都实现，少一个实例化时直接 `TypeError`；
- 两个方法都必须是 `async def`，写同步的会在 `await` 处 `TypeError`，表现为加载 / 卸载 `Failure`；
- `__init__` 必须能无参调用（框架用 `cls()` 实例化），要参数就 `TypeError`；
- 四个实例属性在 `__init__` **之后**才注入，`__init__` 里读 `self.root` 之类会 `AttributeError`。

`metadata.name` 会被直接当成 `sys.modules` 里的**顶层包名**用，加载器不做任何格式校验：名字里带点、带空格、带 `/` 之类都能"加载成功"，但会污染 `sys.modules` 命名空间（带点的名字还会踩 `remove_module` 的前缀删除，见「注意」）；空名字或 `.` 开头会在加载期抛 `TypeError`，表现为一条 `Failure`。**建议只用合法 Python 标识符**（`[A-Za-z_][A-Za-z0-9_]*`），别带点。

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


# host_services 是宿主提供给插件的服务 必填 没有就传空表
loader = PluginLoader(host_services={})

failures = asyncio.run(loader.load_all({
	"plugins/my_plugin": {},
}))

for name, instance in loader.instances.items():
	print(name, type(instance).__name__)

asyncio.run(loader.unload_all())
```

`load_all()` 收的是 **`path -> config` 的映射表**：键是插件目录，值是该插件的配置，原样塞进实例的 `self.config`。
表里每个键都会被当成插件目录；没有 `enabled` 之类的旁路字段——要跳过插件，调用方自己从表里删掉。

`load_all()` 返回 `List[Failure]`：**空列表 = 全部成功**；加载失败的插件各占一条 `Failure`，不抛异常。只有收集期错误（读不到 `manifest.toml`、清单校验失败、重名、服务重复提供、服务缺失 / 成环）才会直接抛异常，且此时**本次调用**还没加载任何插件（此前已加载的实例不受影响）。只捕获 `Exception`；`CancelledError` 等 `BaseException` 会直接穿出，留下已加载实例和 `sys.modules` 条目。

`loader.instances` 是 `name -> BasePlugin 实例` 的**字典副本**（内部 `_instances` 是 `List`，按加载顺序存），字典顺序即加载顺序。

第二次调 `load_all()` 是增量加载：`instances` 里已有的名字会被静默跳过。需求的服务只要在宿主服务表或已加载插件的插件服务表里就满足，**不必**再传一次已加载插件；已加载插件如果又在 `descriptors` 里出现，它的 manifest 仍会被收集校验，但不参与本批排序。

增量加载还有三个坑：收集发生在跳过之前，本批所有条目都会先读 `manifest.toml` 并校验，已加载插件的目录被删或清单被改坏，第二次 `load_all` 照样会在收集期抛异常；已加载插件的 `config` 不会更新（实例保留第一次的）；改 `metadata.name` 再调 `load_all` 会把同一目录再实例化一遍，旧实例和旧模块都留着。

### 服务声明与加载顺序

`manifest.toml` 的 `[service]` 表声明插件**需要的服务**与**提供的服务**：

```toml
[service]
require = ["host.notify", "other_plugin.tool"]
provide = ["my_plugin.greeting"]
```

- `require` / `provide` 都是服务名字符串集合，可省略（默认空）；`require` 与 `provide` 不能有同名服务。
- `load_all` 只按这张表做拓扑排序：**提供者在先**。`dependence.mpm` 不再参与排序，也不再触发缺失 / 成环错误。
- 一个服务可以由**宿主**（`host_services`）或**已加载的插件**（插件服务表）提供；命中这两者时需求直接满足，不产生排序边。否则必须在本批插件里恰好有一个 `provide` 它的插件：缺失抛 `DependenceMissingError`，同一批多个插件提供同一服务（或声明 `provide` 的服务已在宿主 / 已加载插件服务表里）抛 `ServiceSameNameError`，成环抛 `DependenceCircularError`。
- 声明只是**排序契约**，运行时仍要靠 `context.provide()` / `context.require()`：声明了 `provide` 却不在 `onload` 里真的 `provide`，依赖它的插件运行时会拿不到服务；没声明 `require` 的运行时取用不参与排序。
- 服务名命名约定（加载器不校验，建议遵守）：宿主服务用 `host.<域>`（如 `host.llm`、`host.tool_registry`）；插件提供的服务用 `<metadata.name>.<服务>`，跨插件通用的全局服务可用不带前缀的短名（如 `agent`）。重名由 `ServiceSameNameError` 拦截，不会静默覆盖。
- 插件加载失败后，所需服务由它提供的插件会被 fast-fail（记一条 `Failure`，`reason` 形如 `插件所需服务不可用: ['服务名']`），沿服务依赖链逐级传递。

## 共享服务（`PluginContext`）

服务分**两张表**，都通过 `PluginContext.require()` 取用：

- **宿主服务表**（`_host`）—— `PluginLoader(host_services={...})` 注入，插件**只读**。宿主决定提供什么，插件决定「没有这个服务时怎么办」。
- **插件服务表**（`_services`）—— 插件自己 `provide()` 写入，该 loader 的所有插件共享。

```python
# 宿主：注入外部能力
loader = PluginLoader(host_services={
	"host.notify": notifier,
})

# 插件 A：提供一个服务给别的插件
class PluginA(BasePlugin):
	async def onload(self) -> None:
		self.context.provide("greeting", "hello from A")

# 插件 B：取用宿主服务和插件服务
class PluginB(BasePlugin):
	async def onload(self) -> None:
		text	= self.context.require("greeting", check=True)	# 缺了会抛 NoServiceError
		notify	= self.context.require("host.notify", check=False)	# 缺了拿到 NoService
		
		if notify is not NoService:
			notify("B 已加载")
```

语义要点：

| 事项 | 行为 |
| --- | --- |
| `PluginLoader(host_services)` | **必填**（没有就传 `{}`）。loader 对传入的字典做**浅拷贝**：外部之后改原字典不影响 loader，但字典里的**值对象**仍是同一引用，宿主原地改对象插件立刻能看到 |
| `provide(name, value)` | 注册到**插件表**（返回 `None`）；**两张表都查重**，撞了直接抛 `ServiceSameNameError`（不静默覆盖，`.source` 是 `"host"` 或 `"plugin"`）；自动挂一个 disposer，卸载时把该服务从注册表移除 |
| `require(name, check)` | 取服务，**先查插件表再查宿主表**（两张表同名不可能，因为 `provide` 查重）；`check` **必填无默认值**，语义是「**是否强制要求存在**」：`check=True` 缺服务抛 `NoServiceError`；`check=False` 缺服务返回哨兵 `NoService`（裸 `object()`，必须用 `is NoService` 判断，拿它做 `if not value` 永远为假）。值为 `None` 的服务按「存在」处理，原样返回，不会误判成缺服务 |
| 共享范围 | 插件表由 `PluginLoader.__init__` 建一份 `self._services`，该 loader 的所有插件共享（跨多次 `load_all` 也是同一份，直到 `unload_all()` 才清空）；A 提供的服务，B 在 A 之后加载就能取到 |
| 宿主服务生命周期 | `unload_all()` **只清插件表**，宿主表原样保留；同一个 loader 卸载后再加载，宿主服务仍然可用。宿主服务不由插件关闭，也不算 `unload_all()` 结尾 warning 里的「残留」 |
| 加载顺序 | 靠 `manifest.toml` 的 `[service]`（provide/require）拓扑排序保证，提供者在先；`dependence.mpm` 不再参与。宿主服务与已加载插件提供的服务算已可用，不参与排序 |
| `add_disposer(disposer)` | 追加清理函数，返回一个「撤销器」；调用撤销器可提前把该 disposer 移出列表。`provide` 自动挂的 disposer 不暴露撤销器 |

`PluginContext` 的三个字段 `_host` / `_services` / `_disposers` 以 `_` 开头，表示**框架内部件**。这是本包贯穿始终的契约：

- **`_` 开头的东西允许插件读写**，框架不拦；
- 但**改坏了后果自负**——框架不为你的越界操作做任何保护或回滚。

`frozen=True` 只防「重新绑定字段」（`ctx._services = {}` 会抛 `FrozenInstanceError`），防不住 `.clear()` / `.append()` 这类原地修改。所以 `_host` 的「只读」是**使用约定**，不是技术限制：插件技术上能 `context._host.clear()`（实测会把 loader 的宿主服务表一起清空），但那是绕过框架，出了事别找框架。

## 加载语义

| 行为 | 说明 |
| --- | --- |
| 收集阶段 | `load_all` 对每个 `path -> config` 条目调 `collect_plugin(root, config)` 读 `manifest.toml`，返回单个 `Collection`（无副作用、还没 import 任何插件代码） |
| 查重 | 插件重名由 `tpsort_collections` 在排序前做，**重名抛 `PluginSameNameError`**（`load_all` 也先查一遍整批名字）；同一批重复声明 `provide` 同一服务抛 `ServiceSameNameError`，声明 `provide` 撞宿主 / 已加载插件服务也抛它（`.source` 标明 `"host"` / `"plugin"`） |
| 顺序 | `tpsort_collections` 按 `[service]` 的 provide/require 拓扑排序，**提供者在先** |
| 第一阶段出错 | 读 manifest / 校验 / 查重 / 拓扑排序阶段出错，**直接抛异常中断整次 `load_all`**：`FileNotFoundError`（目录没有 `manifest.toml`）、`tomllib.TOMLDecodeError`（TOML 语法错 / 带 BOM）、`UnicodeDecodeError`（不是 UTF-8）、`pydantic.ValidationError`（`entry` 格式非法、缺 `[service]`、`require`/`provide` 同名等）、`PluginSameNameError`（重名）、`ServiceSameNameError`（服务重复提供 / 与宿主或已加载插件撞名）、`DependenceMissingError` / `DependenceCircularError`（服务缺失 / 服务依赖成环）。此时**本次调用**还没加载任何插件，没有回滚问题；此前已加载的实例不受影响 |
| 第二阶段出错 | 单个插件 `prepare` 或 `onload` 出错：**记一条 `Failure` + 逆序执行该插件的 `context._disposers`（回滚 `provide` 的服务和注册的清理函数）+ 全部加载结束后统一 `remove_module(name)` 清 `sys.modules` + 跳过该插件**，不中断其他插件，不回滚已加载的。disposer 自己报错只打 warning，不掩盖原始异常。只捕获 `Exception`，`CancelledError` 等 `BaseException` 会中断整次加载 |
| 依赖失败 fast-fail | 某插件加载失败后，所需服务由它提供的插件（`[service]` 的 `require` 命中失败插件的 `provide`）不再尝试加载，直接记一条 `Failure`（`reason` 是 `插件所需服务不可用: [...]`）；沿服务依赖链逐级传递 |
| 增量加载 | 第二次 `load_all` 时 `instances` 里已有的名字静默跳过，不重复实例化；需求的服务可由宿主服务表或已加载插件服务表满足，不必在本批 `descriptors` 里再次出现 |
| 卸载 | `unload_all()` 按**加载顺序的逆序**；单个插件卸载报错只记一条 `Failure`、继续卸下一个；无论如何都会 `remove_module`，最后清空 `_instances` 与**插件服务表** `_services`（宿主服务表 `_host_services` 不动）。只捕获 `Exception`，`CancelledError` 等 `BaseException` 会中断整次卸载并留下未清理状态 |
| 服务注册表残留 | `unload_all()` 结束后若**插件服务表**还有服务，打一条 warning 并清空；**残留只告警，不计入 `Failure`**，返回的列表仍可能是空的。加载失败插件的 `provide` 服务会在失败清理里由 disposer 移除；只有绕过 `provide` 直接改表（`_` 前缀）之类才可能留到卸载后。宿主服务不算残留 |

`dependence.pip` / `dependence.mpm` 都只是清单字段：加载器**不会替你装** `pip` 依赖，`mpm` 也**不再参与**拓扑排序；只有 `[service]` 参与排序。

## 插件机制

### disposer：卸载时的清理

`BasePlugin.__unload__` 除了 `await self.unload()`，还会执行 `self.context._disposers` 里的清理函数：

- 先 `await self.unload()`，再**逆序**执行 `self.context._disposers` 里的每个 disposer；
- 同步 / 异步混用，按返回值 `isawaitable` 判断，不是看 `iscoroutinefunction`；
- 每个 disposer 跑完（抛 `Exception` 也算）都从列表里移除；`unload()` 本身抛 `Exception` 也照样继续跑 disposer；
- 捕获到的 `Exception` 最后合并成 `ExceptionGroup("插件卸载期间发生错误", ...)` 抛出；`CancelledError` 等 `BaseException` 不捕获，会直接中断后续清理。

插件可以在 `onload` 里用 `self.context.add_disposer(cleanup)` 注册清理函数，卸载时自动跑。

插件加载失败时（`prepare` / `onload` 抛 `Exception`），`load_all` 也会**逆序**执行该插件的 `context._disposers`（不调用 `unload()`），用来回滚 `provide` 自动挂的服务清理和插件自己注册的清理函数；disposer 报错只打 warning，不掩盖原始异常。

### 插件目录就是顶层包

`prepare_plugin` 把插件目录当**顶层包**注册进 `sys.modules`，包名 = `manifest.metadata.name`。所以插件名不能跟标准库重名，否则会遮住真的标准库。

### entry 格式

`ENTRY_POINT_PATTERN` 是本地实现（不是 `importlib.metadata.EntryPoint`）：

- `module` 部分 `\w+(?:\.\w+)*`，`attr` 部分 `\w+`；
- `:` 两侧和行尾都允许空白（`"main : P"`、`"main:P "` 都能过校验）；
- 不接受 extras（`[x]`）、不接受点结尾 / 连续点、不接受带点的方法名；
- `entry` 匹配不上会报 `ValidationError`（消息 `无法匹配 entry 入口点`），匹配上但缺 attr 会报 `ValidationError`（消息 `entry 必须带有 attr`）。

### PluginContext

`PluginContext` 是 `@dataclass(frozen=True)`，有三个字段：

- `_host: Dict[str, Any]` —— **宿主服务表**（`PluginLoader(host_services=...)` 浅拷贝进来的，插件只读；`unload_all()` 不碰它）；
- `_services: Dict[str, Any]` —— **插件服务表**（`PluginLoader.__init__` 建一份，该 loader 的所有插件共享同一份，`unload_all()` 时清空）；
- `_disposers: List[Disposer]` —— 清理函数列表（每个插件各一份）。

`Disposer` 的类型是 `Callable[[], Awaitable[None] | None]`：同步函数返回 `None`，异步函数返回可 await 的协程，两种都支持。

`frozen=True` 只防「重新绑定字段」（`ctx._services = {}` 会抛 `FrozenInstanceError`），防不住 `.clear()` / `.append()` 这类原地修改——所以字段用 `_` 前缀标明「框架内部件」。

构造用 `PluginContext.shared(host, services)`（两个参数都必填，只存引用，外部原地改字典对 context 生效；`load_all` 就是用它把两张表共享给所有插件）或 `PluginContext()`（两张表都是空字典）。

方法：`provide` / `require` / `add_disposer`。

## 内容

| 模块 | 导出 |
| --- | --- |
| `loader` | `PluginLoader` |
| `core` | `collect_plugin`, `prepare_plugin`, `load_plugin`, `unload_plugin`, `tpsort_collections` |
| `protocols` | `BasePlugin` |
| `models` | `PluginMetadata`, `PluginDependence`, `PluginManifest`, `PluginService` |
| `runtimes` | `Collection`, `Failure`, `PluginContext` |
| `sentinels` | `NoService` |
| `types` | `Disposer` |
| `errors` | `DependenceError`, `DependenceCircularError`, `DependenceMissingError`, `EntryPointNotFound`, `PluginSameNameError`, `ServiceSameNameError`, `NoServiceError` |
| `utils` | `tpsort`, `remove_module` |

错误类的字段：`PluginSameNameError.name`、`ServiceSameNameError.name` / `.source`（`"host"` 或 `"plugin"`，标出撞的是哪张表；同一批重复声明 `provide` 时也是 `"plugin"`）、`NoServiceError.name`、`EntryPointNotFound.path` / `.name` / `.entry`；`DependenceMissingError.missing` 是 `{节点: {缺失的服务名}}`，`DependenceCircularError.remaining` 是 `{节点: {尚未满足的服务名}}`（含卡在环下游的节点，不止环内）。`DependenceError` 是 `DependenceMissingError` / `DependenceCircularError` 的基类。

`utils.tpsort(provides, requires, available)` 是底层服务拓扑排序：`provides` 是 `插件 -> 提供的服务名集合`，`requires` 是 `插件 -> 需要的服务名集合`，`available` 是加载前已可用的服务名集合（宿主服务 + 已加载插件提供的服务）。返回提供者在前的插件名列表（同层无依赖的节点按输入顺序输出；不修改入参）。同一服务被多个插件提供或与 `available` 撞名抛 `ServiceSameNameError(source="plugin")`；需求的服务 `provides` 和 `available` 都没覆盖抛 `DependenceMissingError(missing={插件: {服务名}})`，成环抛 `DependenceCircularError(remaining={插件: {尚未满足的服务名}})`。`tpsort_collections` 就是「按 `Collection` 查重名 + 检查 `provide` 与已可用服务重名 + 拼出 provides/requires 再调它」。

包根 `miaoli_plugin` 导出 `PluginLoader`、`BasePlugin`、`PluginContext`，以及子包名 `core` / `errors` / `models` / `protocols` / `runtimes` / `sentinels` / `types` / `utils`。

`core` 里是**单个插件**的原语加拓扑工具：`collect_plugin`（读 manifest 收集成 `Collection`）、`prepare_plugin`（import 出类）、`load_plugin`（实例化 + onload）、`unload_plugin`（卸载）、`tpsort_collections`（对一批 `Collection` 查重名 + 检查 `provide` 与已可用服务重名 + 按服务提供/需求拓扑排序，返回的是**原来那批 `Collection` 对象**，不复制、不改入参）；`loader` 是**编排层**：把这些动作对一批插件跑一遍。

注意这些原语**不负责 `sys.modules` 清理**：`prepare_plugin` 在 `exec_module` 之前就把包注册进去，失败时条目留着；`load_plugin` 的 `onload` 抛异常时同样留着；`unload_plugin` 完全不碰 `sys.modules`。直接调用它们要自己 `remove_module(name)`，失败插件注册的 disposer 也要自己跑——`load_all` 只清**失败插件**的条目并跑它们的 disposer，`unload_all` 清**所有已加载插件**的条目。

### `Collection` / `Failure`

两个都是 `NamedTuple`，从 `miaoli_plugin.runtimes` 导出：

- `Collection(root: str, config: Dict[str, Any], manifest: PluginManifest)` —— 收集期的产物，带 `name` / `dependence` / `service` 三个 property（分别取 `manifest.metadata.name` / `manifest.dependence` / `manifest.service`）。
- `Failure(name: str, root: str, reason: str, exception: Optional[Exception] = None)` —— 加载 / 卸载失败的记录，`load_all` / `unload_all` 都返回它的列表。`reason` 的取值：加载失败 `"插件加载失败"`、fast-fail `"插件所需服务不可用: ['服务名']"`（就是 Python 列表的 repr，多个服务会全部列出）、卸载失败 `"插件卸载失败"`。`exception` 的含义分两种：**加载失败**是 `prepare_plugin` / `load_plugin` 抛出的原始异常（可能是框架抛的，如缺 `__init__.py` 的 `FileNotFoundError`、入口模块不存在的 `ModuleNotFoundError`、入口类不对的 `EntryPointNotFound`）；**卸载失败**是 `ExceptionGroup("插件卸载期间发生错误", [...])`（由 `__unload__` 合并，里面可能混着 `unload()` 和各个 disposer 的异常；插件把 `context` 改坏导致 `__unload__` 自己崩掉这类极端情况除外）。fast-fail 的条目 `exception` 为 `None`。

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
│   ├── unload_plugin.py	unload_plugin
│   └── tpsort_collections.py	tpsort_collections
├── protocols/
│   └── base_plugin.py		BasePlugin
├── models/
│   ├── plugin_metadata.py	PluginMetadata
│   ├── plugin_dependence.py	PluginDependence
│   ├── plugin_manifest.py	PluginManifest
│   └── plugin_service.py	PluginService
├── runtimes/
│   ├── collection.py	Collection
│   ├── failure.py		Failure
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

各子包目录（`core` / `protocols` / `models` / `runtimes` / `sentinels` / `types` / `errors` / `errors/dependence_error` / `utils`）都含一个 `__init__.py` 做包导出，上图为简洁省略。

## 注意

- `manifest.toml` 必须是 UTF-8、**不能带 BOM**。`tomllib` 遇到 BOM 会直接 `TOMLDecodeError`。
- 插件名会被直接当成 `sys.modules` 里的**顶层包名**用，别跟标准库重名：加载会遮住真的标准库（`sys.modules["json"]` 变成插件包）；之后 `unload_all()` 的 `remove_module(插件名)` 会把这条记录删掉，真正的标准库模块不会自动回来（要再 `import` 一次才恢复；但如果插件目录的**父目录**在 `sys.path` 上，重新 import 又会拿到插件包）。如果该插件加载失败，`prepare_plugin` 可能已经把插件包写进同名键，`load_all` 的清理照样 `remove_module(插件名)`；如果该插件被 fast-fail（根本没走到 `prepare_plugin`），`remove_module(插件名)` 仍会把同名的真标准库条目删掉。
- `remove_module(name)` 会清掉 `name` 以及所有 `name.` 开头的子模块条目。所以别用带点的插件名：同时有 `a` 和 `a.b` 两个插件时，`unload_all` 按加载顺序逆序卸，**先加载 `a.b`、后加载 `a`** 就会先卸 `a`、把 `a.b` 的模块一起删掉，`a.b` 的 `unload` 再 import 自己的子模块就会失败（记一条 `Failure`，异常是 `ExceptionGroup`）。同样的前缀删除也发生在 `load_all` 的失败清理里：`a` 加载失败时，即使 `a.b` 已经成功加载，`a.b` 的模块也会被一并删掉，但实例还留在 `instances` 里。
- **加载失败的清理**（0.8.0 修复）：插件在 `onload` 里 `provide` 了服务之后才报错时，`load_all` 现在会逆序执行该插件的 `context._disposers`，`provide` 自动挂的 disposer 会把服务从**插件服务表**移除，不再残留。插件自己向宿主订阅的回调仍要靠它自己用 `add_disposer` 注册退订函数，框架不知道宿主对象上的副作用。`unload_all` 结尾的 warning 仍能发现绕过 `provide` 手动改表留下的残留。
- `[service]` 只是排序契约：声明了 `provide` 但 `onload` 里没真的 `context.provide()`，依赖它的插件运行时会拿不到服务（记 `Failure`）；运行时 `provide()` 没在 manifest 声明也不影响排序。
- 宿主服务是**浅拷贝**进 loader 的：之后外部改原字典不影响 loader，但字典里的值对象仍是同一引用。要换实现就换对象本身，别指望改字典能生效。
