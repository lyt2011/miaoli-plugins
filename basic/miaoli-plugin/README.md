# miaoli-plugin

喵璃的插件加载器：按 `manifest.toml` 发现、拓扑排序、加载和卸载**目录式插件**。

一个「插件」= 磁盘上一个含 `manifest.toml` 的目录，目录里放一个继承 `BasePlugin` 的类。
插件身份只由 `manifest.toml` 里的 `metadata.name` 决定，**目录名无所谓**。

## 安装

```bash
pip install miaoli-plugin
```

从源码安装：需在仓库根目录执行 `pip install .`。

需要 Python >= 3.12，依赖 `pydantic >= 2.0`。

## 用法

### 写一个插件

目录 `plugins/my_plugin/`，先写清单：

```toml
# manifest.toml
[metadata]
name = "my_plugin"
version = "1.0.0"
author = "超·乃依"
description = "示例插件"

[dependence]
pip = []
mpm = []

[entry]
entry_cls = "MyPlugin"
entry_module = "my_plugin"
```

再写入口：

```python
# plugins/my_plugin/__init__.py
from miaoli_plugin	import BasePlugin


class MyPlugin(BasePlugin):

	async def onload(self) -> None:
		print(f"{self.manifest.metadata.name} 已加载")

	async def unload(self) -> None:
		print(f"{self.manifest.metadata.name} 已卸载")
```

`onload()` / `unload()` 里可以放心用 `self.ctx` 和 `self.manifest`，框架在调用前已经挂好了。

### 加载

```python
import asyncio

from miaoli_plugin	import PluginLoader


loader = PluginLoader()

asyncio.run(loader.load_all([
	{"enabled": True, "path": "plugins/my_plugin", "config": {}},
]))

for instance in loader.instances:
	print(type(instance).__name__)

asyncio.run(loader.unload_all())
```

`load_all()` 收的是 `PluginContext` 的原始字典，字段：`enabled` / `path` / `config`。
`enabled` 目前只是字段，加载器不会据此跳过插件，要不要加载由调用方自己筛。
`path` 必须是**存在的目录**，加载时用 pydantic 的 `DirectoryPath` 校验。

## 加载语义

| 行为 | 说明 |
| --- | --- |
| 顺序 | 按 `dependence.mpm` 拓扑排序，**依赖在前** |
| 失败 | 打日志 + 清理 `sys.modules` 残留 + **跳过该插件**，不回滚已加载的。清单读取/校验阶段的错误（`manifest.toml` 缺失、缺 `[dependence]` 段、TOML 解析失败）会直接抛出并中断整次 `load_all`，不走「打日志 + 跳过」 |
| 连锁失败 | 依赖了失败插件的插件照样尝试加载，通常也会失败 |
| 卸载 | `unload_all()` 按**加载顺序的逆序**，也就是反向拓扑序 |
| `instances` | 只读元组，顺序即加载顺序 |
| 重名 | 两个目录声明了同一个 `name` 直接抛 `PluginSameNameError`，不覆盖 |

`dependence.pip` 目前只是清单字段，**加载器不会替你装**；`dependence.mpm` 才会参与拓扑排序。

## 内容

| 模块 | 导出 |
| --- | --- |
| `loader` | `PluginLoader` |
| `core` | `prepare_plugin`, `load_plugin`, `unload_plugin` |
| `protocols` | `BasePlugin` |
| `models` | `PluginContext`, `PluginMetadata`, `PluginDependence`, `PluginEntry`, `PluginManifest` |
| `runtimes` | `PluginRecord` |
| `errors` | `TopologyError`, `TopologyCircularError`, `TopologyMissingError`, `EntryPointNotFound`, `PluginSameNameError` |
| `utils` | `topology_sort`, `topology_once`, `missing_check`, `read_manifest`, `remove_package` |

`core` 里是**单个插件**的三个原语，`loader` 是**编排层**：把这三个动作对一批插件跑一遍。

## 结构

```
miaoli_plugin/
├── __init__.py			包导出：`PluginLoader` / `BasePlugin` / 各子包
├── py.typed			PEP 561 类型标记（空文件）
├── loader.py			PluginLoader
├── core/
│   ├── prepare_plugin.py	prepare_plugin
│   ├── load_plugin.py		load_plugin
│   └── unload_plugin.py	unload_plugin
├── protocols/
│   └── base_plugin.py		BasePlugin
├── models/
│   ├── plugin_manifest.py	PluginManifest
│   ├── plugin_metadata.py	PluginMetadata
│   ├── plugin_dependence.py	PluginDependence
│   ├── plugin_entry.py		PluginEntry
│   └── plugin_context.py	PluginContext
├── runtimes/
│   └── plugin_record.py	PluginRecord
├── errors/
│   ├── topology_error/
│   │   ├── base.py			TopologyError
│   │   ├── circular_error.py		TopologyCircularError
│   │   └── missing_error.py		TopologyMissingError
│   ├── entry_point_not_found.py
│   └── plugin_same_name.py
└── utils/
    ├── read_manifest.py	read_manifest
    ├── topology_sort.py	topology_sort
    ├── topology_once.py	topology_once
    ├── missing_check.py	missing_check
    └── remove_package.py	remove_package
```

## 注意

- `manifest.toml` 必须是 UTF-8、**不能带 BOM**。TOML 规范要求 UTF-8 无 BOM，`tomllib` 遇到 BOM 会直接 `TOMLDecodeError`。
- 插件名会被直接当成 `sys.modules` 里的**顶层包名**用，别跟标准库重名（否则会遮住真的标准库）。
- 卸载时 `remove_package()` 会**无条件**清掉该名字在 `sys.modules` 里的所有条目，包括插件自己 import 的子模块。
