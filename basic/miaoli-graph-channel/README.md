# miaoli-graph-channel

喵璃的 langgraph 状态通道：按 key 打补丁的分段字典。

> 与 `miaoli-channel` 里表示「消息平台」的 `BaseChannel` 无关 ——
> 这里说的是 **langgraph 的 state channel**，负责把多个处理器写同一份 dict 的增量折叠进图状态。

## 安装

```bash
pip install miaoli-graph-channel
```

源码安装需在仓库根目录：

```bash
pip install .
```

需要 Python >= 3.12；依赖 `langgraph>=1.2.12` 会自动安装。

## 用法

```python
from typing import Annotated, TypedDict

from miaoli_graph_channel	import UntrackedSectionPatch


class GraphState(TypedDict):
	prompts: Annotated[dict[str, str], UntrackedSectionPatch]	# 不落盘
```

处理器返回增量时，`None` 表示删除该 key：

```python
return {"prompts": {"style": None}}	# 删掉 style 这一段
```

## 两个通道

| 类 | 行为 |
| --- | --- |
| `SectionPatch` | 普通通道，`checkpoint()` 更新过后返回当前值拷贝；从未更新时返回 `MISSING`，进 checkpoint |
| `UntrackedSectionPatch` | 子类，`checkpoint()` 返回 `MISSING`，**不进 checkpoint** |

两者都只接受 `dict` 类型，构造时类型不符会抛 `TypeError`；`update()` 内部用快照对比，内容没变就不 bump 版本。
