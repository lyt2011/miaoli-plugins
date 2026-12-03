# miaoli-pipeline

喵璃的图管线：按优先级分发事件处理器的 langgraph 管线，可独立安装的 Python 库。

## 安装

```bash
pip install .
```

## 用法

```python
from typing import Annotated, TypedDict

from miaoli_pipeline.actions	import Abort, Continue, Goto
from miaoli_pipeline			import GraphPipeline


class State(TypedDict, total=False):
	sections: Annotated[dict, SectionPatch]	# 通道由调用方自行提供


async def identity(state, runtime):
	return {"sections": {"identity": "你是喵璃"}}


pipeline = GraphPipeline[State, None, State, State](State)
pipeline.register_handler("start", identity, priority=10)
pipeline.wire(["start"])
pipeline.compile()
```

## 分层

| 层 | 内容 |
| --- | --- |
| `miaoli_pipeline` | `GraphPipeline`、`BaseNodeAction`、`Goto` / `Continue` / `Abort`、`PipelineAborted`、`Handler` |
| `miaoli_pipeline.actions` | 动作类与 `base`（`BaseNodeAction` 所在模块） |
| `miaoli_pipeline.errors` | `PipelineAborted` |
| `miaoli_pipeline.runtimes` | `Handler` |
| `miaoli_pipeline.utils` | 增量折叠与返回值判定辅助函数 |

通道（`SectionPatch` / `UntrackedSectionPatch`）与检查点适配器不随本包发布。
