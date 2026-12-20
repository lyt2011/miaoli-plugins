# basic-agent

miaoli-plugin 的目录式插件：提供 agent 循环事件，并通过独立的 `Agent` 服务对象提供节点注册与跑图。

## 安装依赖

插件本身由 `miaoli-plugin` 的 `PluginLoader` 从目录加载，不需要 pip 安装；
`manifest.toml` 的 `dependence.pip` 只是声明，加载器不会代装。运行前需要：

```bash
pip install miaoli-pipeline langchain-core langgraph
```

需要 Python >= 3.12。

`manifest.toml` 的 `[service]` 声明本插件提供的服务，加载器按它做拓扑排序：

```toml
[service]
require = ["tool"]
provide = ["agent"]
```

`dependence.mpm` 从 0.8.0 起不再参与排序。
`tool` 服务提供 `ToolList`（`List[BaseTool]`），由 `basic-tool` 插件提供；
加载器会保证提供 `tool` 的插件先于本插件加载。

## 目录

```
basic-agent/
├── manifest.toml        # entry = "main:BasicAgent"
├── __init__.py
├── main.py              # BasicAgent(BasePlugin)
├── core/
│   ├── agent.py         # Agent 服务对象（register_node / run_graph）
│   ├── events.py        # 8 个循环事件字符串 + GRAPH_EVENTS
│   └── state.py         # AgentState（messages 通道）
├── runtimes/
│   └── checkpointer.py  # resolve_checkpointer
└── tests/
```

## 配置

`config` 由宿主经 `PluginLoader.load_all({插件目录: config})` 传入，插件在 `onload`
开头校验。目前只识别一个可选键：

| 键 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- |
| `checkpointer` | `langgraph.checkpoint.base.BaseCheckpointSaver` | `InMemorySaver()` | 会话检查点存储；宿主传入时由宿主负责关闭/清理 |

类型不对会在 `onload` 抛 `TypeError`，该插件记为 `Failure`，不会注册服务。

## 服务

加载成功后插件把独立的 `Agent` 服务对象注册为服务 `agent`（插件服务表），
不是插件实例、也不是裸函数。其他插件可在自己的 `onload` 里取用：

```python
from langchain_core.messages import AIMessage

async def onload(self) -> None:
    agent = self.context.require("agent", check=True)
    
    async def on_request(state):
        return {"messages": [AIMessage(content="你好")]}
    
    self._undo = agent.register_node(agent.ON_REQUEST, on_request)
```

## 循环事件

8 个事件字符串与 `miaoli_bot` 的 `consts/graph_events.py` 一致，
顺序即图里节点的声明顺序（第一个事件是 `START` 的落点）：

| 常量 | 字符串 |
| --- | --- |
| `ON_AGENT_START` | `__on_agent_start__` |
| `ON_TURN_START` | `__on_turn_start__` |
| `ON_BEFORE_REQUEST` | `__on_before_request__` |
| `ON_REQUEST` | `__on_request__` |
| `ON_AFTER_REQUEST` | `__on_after_request__` |
| `ON_TOOL_CALLING` | `__on_tool_calling__` |
| `ON_TURN_END` | `__on_turn_end__` |
| `ON_AGENT_END` | `__on_agent_end__` |

可从 `basic_agent.core.events`、`Agent` 类/实例属性或插件实例属性取得。

## API

`Agent` 对象（`basic_agent.core.agent.Agent`，也从 `basic_agent.core` 导出）提供：

```python
async def run_graph(
    self,
    messages: List[BaseMessage],
    thread_id: str,
) -> List[BaseMessage]
```

以 `{"messages": messages}` 作为输入调用 `GraphPipeline.ainvoke`，返回跑完后的
`messages` 列表。`thread_id` 交给 checkpointer 恢复/保存会话状态。
`GraphPipeline` 抛出的异常（包括 `PipelineAborted`）原样向上传播。

`run_graph` 会先通过插件上下文执行 `ctx.require("tool", check=True)` 取工具列表，
再以 `context={"tool": tools}` 调 `GraphPipeline.ainvoke`；处理器声明 `context`
参数即可收到 `{"tool": List[BaseTool]}`。缺少 `tool` 服务时加载期报
`DependenceMissingError`，运行期 `require` 抛 `NoServiceError`。

```python
def register_node(
    self,
    event: str,
    func: Function,
    priority: int = 0,
) -> Callable[[], None]
```

与 `miaoli_pipeline.GraphPipeline.register_node` 同签名，返回撤销函数。
`event` 必须是 `GRAPH_EVENTS` 里的字符串，未知事件抛 `ValueError`。

处理器签名与 miaoli-pipeline 一致：按函数签名按需注入 `state`、`context`、`thread_id`
（声明哪个注入哪个，没声明的参数必须带默认值，否则 `register_node` 抛 `TypeError`），
返回 `dict | Action | None`。注入的 `context` 是 `{"tool": List[BaseTool]}`；
状态只暴露 `messages` 通道。

## 生命周期与清理

- `onload` 先解析配置并构建/编译图，再创建 `Agent` 对象（传入 `self.context`），最后才 `provide` 服务，
  确保服务只在图就绪后对外可见；0.8.0 起框架也会在加载失败时逆序执行 disposer 回滚 `provide`。
- `unload` 只丢弃管线与 Agent 引用；图没有后台任务，宿主传入的 checkpointer 不由插件关闭。
- `provide` 自动挂的 disposer 会在卸载时移除 `agent` 服务。

## 测试

```bash
python -m pytest plugins/basic-agent/tests
```

测试用 `PluginLoader(host_services={})` 做加载/卸载冒烟，并在前后清理
`basic_agent` 前缀的 `sys.modules` 条目。
