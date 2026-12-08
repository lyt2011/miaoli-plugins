# miaoli-graph-channel

喵璃的 langgraph 状态通道：按 key 打补丁的分段字典。

> 与 `miaoli-channel` 里表示「消息平台」的 `BaseChannel` 无关 ——
> 这里说的是 **langgraph 的 state channel**，负责把多个处理器写同一份 dict 的增量折叠进图状态。

## 安装

```bash
pip install miaoli-graph-channel
```

源码安装需在本包目录（含 `pyproject.toml` 的目录）下执行：

```bash
pip install .
```

需要 Python >= 3.12；依赖 `langgraph>=1.2.12` 会自动安装。

## 用法

```python
from typing import Annotated, TypedDict

from miaoli_graph_channel import UntrackedSectionPatch


class GraphState(TypedDict):
    # 每段是 (文本, order)：order 只是给下游渲染用的约定字段，本包不排序
    prompts: Annotated[dict[str, tuple[str, int]], UntrackedSectionPatch]  # 不落盘
```

处理器返回增量时，`None` 表示删除该 key：

```python
return {"prompts": {"style": ("简短些", 200)}}  # 写入/覆盖 style 这一段
return {"prompts": {"style": None}}             # 删掉 style 这一段
```

值里的 `order` 只是**给调用方 / 下游渲染用的约定字段**，本包不负责排序：原样存、原样取，`get()` 返回的就是插入顺序。
排序（比如按 `order` 升序）由真正用到它的地方自己去做。

## 两个通道

| 类 | 行为 |
| --- | --- |
| `SectionPatch` | 普通通道，`checkpoint()` 更新过后返回当前值拷贝；从未更新时返回 `MISSING`，进 checkpoint |
| `UntrackedSectionPatch` | 子类，`checkpoint()` 返回 `MISSING`，**不进 checkpoint** |

两者都只接受 `dict` 类型（`dict[str, tuple[str, int]]` 这类带参数的写法也认），构造时类型不符会抛 `TypeError`，`update()` 的增量不是 `dict` 同样抛 `TypeError`；从未更新过时 `get()` 抛 `EmptyChannelError`。`update()` 内部用快照对比，内容没变就返回 `False`（有变化才返回 `True`）。
