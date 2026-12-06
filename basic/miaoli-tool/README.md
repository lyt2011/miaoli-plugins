# miaoli-tool

喵璃的工具注册器与表面层。

- `ToolRegistry`：内部收集用，可注册 / 注销
- `ToolSurface`：对外可变副本（快照），tools 返回排序后的列表副本；改它不会污染 `ToolRegistry`

## 安装

需要 Python >= 3.12。

```bash
pip install miaoli-tool
```

源码安装（需在仓库根目录执行）：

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

surface = registry.to_surface()
surface.tools		# 按 tool.name 排序的列表副本
surface.contains(t)	# 是否已持有
surface.add(t)		# 幂等添加（相同 name 替换）
surface.delete(t)	# 幂等删除（只删自己持有的那一个）
```

## 内容

| 模块 | 导出 |
| --- | --- |
| `core.registry` | `ToolRegistry` |
| `core.surface` | `ToolSurface` |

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
