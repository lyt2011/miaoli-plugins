# basic-tool

miaoli-plugin 的目录式插件：提供工具列表服务 `tool`。服务值是一个 `ToolList`
（`list` 的子类，元素是 `langchain_core.tools.BaseTool`），其他插件可以直接把它当工具列表使用，
也可以调用它的方法注册 / 注销工具。

插件本身不是 PyPI 包，不发布；由 `miaoli-plugin` 的 `PluginLoader` 从目录加载。

## 依赖

`manifest.toml` 的 `dependence.pip` 只是声明，加载器不会代装。运行前需要：

```bash
pip install miaoli-plugin langchain-core
```

需要 Python >= 3.12。

## 清单

```toml
entry = "main:BasicTool"

[metadata]
name = "basic_tool"
version = "0.1.0"
author = "超·乃依"
description = "喵璃的基础工具插件：提供工具列表服务 tool，供其他插件注册与注销 BaseTool"

[dependence]
pip = ["langchain-core"]
mpm = []

[service]
require = []
provide = ["tool"]
```

`[service]` 声明本插件不依赖任何服务，提供全局短名服务 `tool`；`load_all` 按它做拓扑排序，
两个插件同时提供 `tool` 会在收集期抛 `ServiceSameNameError`。

## 目录

```
basic-tool/
├── manifest.toml        # entry = "main:BasicTool"
├── __init__.py          # 空文件（与 basic-agent 一致）
├── main.py              # BasicTool(BasePlugin)
├── core/
│   ├── __init__.py      # 导出 SERVICE_NAME / SameToolNameError / ToolList
│   └── tool_list.py     # ToolList / SameToolNameError / SERVICE_NAME
└── tests/
    └── test_tool.py
```

根目录 `__init__.py` 保持空文件，导出统一放在 `basic_tool.core`。

## 服务

加载成功后插件把 `ToolList()` 注册为服务 `tool`（插件服务表）。其他插件在自己的 `onload` 里取用：

```python
async def onload(self) -> None:
    tool_list = self.context.require("tool", check=True)
    
    undo = tool_list.register_tool(tool)
    # 之后可调用 undo() 撤销注册
```

- 服务值是 `ToolList` 实例，`ToolList` 继承自 `list`，所以 `isinstance(tool_list, list)` 为真，
  可以直接当 `List[BaseTool]` 使用（例如作为 `context={"tool": tool_list}` 传下去）。
- `require("tool", check=True)` 在插件尚未加载 / 已卸载时抛 `NoServiceError`。
- 卸载时 `provide` 自动挂的 disposer 会移除 `tool` 服务。

## API

`ToolList`（`basic_tool.core.ToolList`，`basic_tool.main` 也导入）：

```python
class ToolList(list[BaseTool]):
    
    def register_tool(self, tool: BaseTool) -> Callable[[], None]: ...
    
    def unregister_tool(self, tool: BaseTool) -> None: ...
```

- `register_tool(tool)`：先用 `{t.name: t for t in self}` 检查重名；已有同名工具时抛
  `SameToolNameError` 且不修改列表。否则把 `tool` append 到列表，返回一个幂等的 disposer；
  disposer 在工具已不在列表里时 no-op。
- `unregister_tool(tool)`：按 `tool` 对象移除（同一对象身份）；工具不在列表里时也不报错，
  可重复调用。
- 没有单独的注册器类，`ToolList` 本身就是服务对象。

`SameToolNameError`（`basic_tool.core.SameToolNameError`）：

- 继承 `ValueError`。
- 属性 `name`：发生重名的工具名；`existing`：列表里已注册的同名工具（可能为 `None`）。
- 消息：`工具重名: <name>`。

## 用法

注册工具：

```python
async def onload(self) -> None:
    tool_list = self.context.require("tool", check=True)
    undo = tool_list.register_tool(tool)
    self._undo = undo
```

注销工具（两种方式任选）：

```python
tool_list.unregister_tool(tool)   # 按对象注销，幂等
undo()                            # 调用注册时返回的 disposer，幂等
```

配合 `basic-agent`：`Agent.run_graph` 会 `require("tool", check=True)` 并把 `ToolList`
作为 `context={"tool": tools}` 传给管线，处理器按签名注入的 `context` 收到 `{"tool": ToolList}`。
因为 `ToolList` 直接就是 list，不需要额外转换。

## 生命周期与清理

- `onload` 创建 `ToolList`，最后才 `context.provide("tool", tool_list)`，服务只在就绪后对外可见。
- `unload` 清掉插件对 `ToolList` 的引用；`provide` 自动挂的 disposer 负责移除 `tool` 服务。
- 插件加载失败时，加载器会逆序执行已挂的 disposer，不会留下半截服务。

## 测试

```bash
python -m pytest plugins/basic-tool/tests
```

测试覆盖：注册 / 注销、重名抛 `SameToolNameError`、disposer 幂等、`unregister_tool` 幂等、
`PluginLoader` 加载 / 卸载服务可用与移除、无服务依赖，以及两个插件同时 `provide "tool"`
时抛 `ServiceSameNameError`。
