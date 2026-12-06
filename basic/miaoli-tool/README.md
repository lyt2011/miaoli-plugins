# miaoli-tool

喵璃的工具注册器与表面层。

- `ToolRegistry`：工具收集端，`register` / `unregister` / `contains`，用 `to_surface()` 导出表面层；在顶层 `__all__` 中导出
- `ToolSurface`：对外可变副本（快照），`ToolSurface(tools_mapping)` 用一个映射构造；`tools` 返回按 `tool.name` 排序的列表副本，`tools_mapping` 是公开可变的 dict；改它不会污染 `ToolRegistry`

## 安装

需要 Python >= 3.12，依赖 `langchain-core>=1.6.5`。

```bash
pip install miaoli-tool
```

源码安装（在本包目录，即含 `pyproject.toml` 的目录下执行）：

```bash
pip install .
```

## 用法

```python
from miaoli_tool	import ToolRegistry


class MyTool:
	"""示例工具，实际项目中可换成 langchain_core.tools.BaseTool"""

	def __init__(self, name: str) -> None:
		self.name = name


my_tool = MyTool("my_tool")
t = MyTool("t")

registry = ToolRegistry()
registry.register(my_tool)
registry.contains(my_tool)	# 是否已按 name 注册

surface = registry.to_surface()
surface.tools		# 按 tool.name 排序的列表副本
surface.contains(t)	# 是否已按 name 持有（上面没加过 t，这里是 False）
surface.add(t)		# 幂等添加（相同 name 替换）
surface.delete(t)	# 幂等删除（只删自己持有的那一个）

registry.unregister(my_tool)	# 幂等注销（只注销自己注册的那一个）
```

## 内容

| 模块 | 导出 |
| --- | --- |
| `miaoli_tool` | `ToolRegistry`、`ToolSurface` |
| `miaoli_tool.core` | `ToolRegistry`、`ToolSurface` |
| `miaoli_tool.core.registry` | `ToolRegistry` |
| `miaoli_tool.core.surface` | `ToolSurface` |

## 结构

```
miaoli_tool/
├── __init__.py
├── py.typed
└── core/
    ├── __init__.py
    ├── registry.py	ToolRegistry
    └── surface.py	ToolSurface
```
