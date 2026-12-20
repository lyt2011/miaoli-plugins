# miaoli-pipeline

喵璃的图管线：按优先级分发事件处理器的 langgraph 管线，可独立安装的 Python 库。

## 安装

```bash
pip install miaoli-pipeline
```

源码安装需在本包目录（含 `pyproject.toml` 的目录）下执行：

```bash
pip install .
```

需要 Python >= 3.12，依赖 `langgraph>=1.2.12,<1.3` 与 `langchain-core>=1.6.5,<2`。

## 用法

```python
import asyncio
from typing import Annotated, TypedDict

from miaoli_pipeline	import GraphPipeline


def merge_sections(left: dict, right: dict) -> dict:	# 通道由调用方自行提供
	return {**left, **right}


class State(TypedDict, total=False):
	sections: Annotated[dict, merge_sections]


async def identity(state):
	return {"sections": {"identity": "你是喵璃"}}


pipeline = GraphPipeline[State, None, State, State](State)
pipeline.register_node("start", identity, priority=10)	# 返回 undo 撤销函数
pipeline.wire(["start"])
pipeline.compile()

# ainvoke 的 context 是必填的关键字参数
print(asyncio.run(pipeline.ainvoke({}, thread_id="demo", context=None)))
# {'sections': {'identity': '你是喵璃'}}
```

### 处理器签名

处理器按**函数签名按需注入**，参数名固定为下面三个，声明哪个就注入哪个，没声明的参数不传：

| 参数名 | 注入内容 |
| --- | --- |
| `state` | 当前节点视图：同一事件里排在前面的处理器产生的增量已经折叠进来 |
| `context` | `ainvoke(..., context=...)` 传入的运行时上下文 |
| `thread_id` | `ainvoke(..., thread_id=...)` 传入的会话 id |

```python
async def handler(state, context, thread_id):
	return {"sections": {"thread": thread_id}}
```

- 三个注入参数可以任意组合、任意顺序（按关键字传入），例如只声明 `state`、只声明 `state` 和 `context`。
- 除这三个名字外的参数必须带默认值，否则 `register_node` 直接抛 `TypeError`；`state` / `context` / `thread_id` 不能写成位置专用参数（`/`）。
- `*args` / `**kwargs` 不参与注入。

### 替换增量（Overwrite）

处理器返回的字典里，普通值会交给通道的 reducer 叠加；想让某个键**直接替换**成新值（绕过 reducer），把值包成 `Overwrite`：

```python
from miaoli_pipeline.actions	import Overwrite


async def reset(state):
	return {"sections": Overwrite({"identity": "你是喵璃"})}
```

`Overwrite` 由本包自己实现（`miaoli_pipeline.actions.overwrite`，不依赖 `langgraph.types.Overwrite`），也可从 `miaoli_pipeline` 顶层导入；替换语义与 langgraph 的覆盖标记一致：同一事件里多次覆盖以最后一次为准。

### 动作（Continue / Goto / Abort）

处理器除了返回字典，还可以返回动作对象：

- `Continue(updates=...)`：把增量合并后停止本事件剩余处理器。
- `Goto(goto=..., updates=...)`：把增量合并后跳转到指定事件（或 `Send` / 目标列表）。
- `Abort(reason=..., updates=...)`：把增量合并后中止这一轮图运行，管线抛出 `PipelineAborted`。

`Abort` 的 `updates` 会和同一事件里前面处理器已累积的增量按同样规则合并（含 reducer 与 `Overwrite`），结果放在异常的 `PipelineAborted.updates` 里（通道格式，和节点正常返回的增量一致）；**不会自动写入检查点**，调用方可以自行处理（例如交给 `aupdate_state`）。

```python
from miaoli_pipeline.errors	import PipelineAborted

try:
	await pipeline.ainvoke({}, thread_id="demo", context=None)
except PipelineAborted as aborted:
	print(aborted.reason, aborted.updates)
```

### 运行约束

- `wire(events)` 只能调用一次，事件名不能重复；第一个事件是 `START` 的落点。
- `ainvoke()` 之前必须先 `compile()`，否则抛 `RuntimeError`。
- 处理器在节点执行时才读取，`register_node` 可以在 `wire()` / `compile()` 前后调用；`register_node` 返回的函数可撤销该次注册。

## 分层

| 层 | 内容 |
| --- | --- |
| `miaoli_pipeline` | `GraphPipeline`、`Overwrite`，以及 `actions` / `errors` / `runtimes` / `utils` 子包名 |
| `miaoli_pipeline.actions` | 动作类（`BaseNodeAction` / `Continue` / `Goto` / `GotoTarget` / `Abort`）、替换增量 `Overwrite` 与 `base` 模块 |
| `miaoli_pipeline.errors` | `PipelineAborted`（带 `reason` / `updates`） |
| `miaoli_pipeline.runtimes` | `Handler` 与签名解析 `resolve_injected` |
| `miaoli_pipeline.utils` | `apply_deltas` / `merge_into_state` / `merge_into_updates`（`_dispatch` 内的返回值判定是内联实现） |

本包不发布任何通道（如 `SectionPatch` / `UntrackedSectionPatch`）与检查点适配器，通道需由调用方自行提供。
