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

需要 Python >= 3.12，依赖 `langgraph>=1.2.12` 与 `langchain-core>=1.6.5`。

## 用法

```python
import asyncio
from typing import Annotated, TypedDict

from miaoli_pipeline.actions	import Abort, Continue, Goto
from miaoli_pipeline			import GraphPipeline


def merge_sections(left: dict, right: dict) -> dict:	# 通道由调用方自行提供
	return {**left, **right}


class State(TypedDict, total=False):
	sections: Annotated[dict, merge_sections]


async def identity(state, runtime):
	return {"sections": {"identity": "你是喵璃"}}


pipeline = GraphPipeline[State, None, State, State](State)
pipeline.register_node("start", identity, priority=10)	# 返回 undo 撤销函数
pipeline.wire(["start"])
pipeline.compile()

# ainvoke 的 context 是必填的关键字参数
print(asyncio.run(pipeline.ainvoke({}, thread_id="demo", context=None)))
# {'sections': {'identity': '你是喵璃'}}
```

## 分层

| 层 | 内容 |
| --- | --- |
| `miaoli_pipeline` | `GraphPipeline`，以及 `actions` / `errors` / `runtimes` / `utils` 子包名 |
| `miaoli_pipeline.actions` | 动作类（`BaseNodeAction` / `Continue` / `Goto` / `GotoTarget` / `Abort`）与 `base` 模块 |
| `miaoli_pipeline.errors` | `PipelineAborted` |
| `miaoli_pipeline.runtimes` | `Handler` |
| `miaoli_pipeline.utils` | `apply_deltas` / `merge_into_state` / `merge_into_updates`（`_dispatch` 内的返回值判定是内联实现） |

本包不发布任何通道（如 `SectionPatch` / `UntrackedSectionPatch`）与检查点适配器，通道需由调用方自行提供。
