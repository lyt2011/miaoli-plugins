# miaoli-tool

喵璃的工具注册器与表面层。

- `ToolRegistry`：内部收集用，可注册 / 注销，不对外暴露
- `ToolSurface`：对外只读视图，持有 `Dict[tool.name, tool]` 的副本，改动不会污染注册器

## 安装

```bash
pip install .
```

## 用法

```python
from miaoli_tool	import ToolRegistry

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
└── core/
    ├── registry.py	ToolRegistry
    └── surface.py	ToolSurface
```
