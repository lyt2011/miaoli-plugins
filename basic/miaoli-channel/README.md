# miaoli-channel

喵璃的消息渠道抽象：渠道协议、注册器、并发批量拉取的表面层。

一个「渠道」= 跟某个外部平台（QQ、Discord、命令行 …）的连接，双向：
`drain()` 把平台送进来的消息拉走，`reply()` 把回复写回去。

> 与 `miaoli-graph-channel` 里的 langgraph **state channel** 无关 ——
> 那个是 `SectionPatch` / `UntrackedSectionPatch`，跟这里的 `BaseChannel` 不是一回事。

## 安装

需要 Python >= 3.12。

```bash
pip install miaoli-channel
```

从仓库源码安装（需在本包目录 `basic/miaoli-channel` 下执行）：

```bash
pip install .
```

## 用法

实现一个渠道：

```python
from miaoli_channel	import BaseChannel, BaseChannelMessage, Content


class MyChannel(BaseChannel):

	@property
	def platforms(self) -> frozenset[str]:
		return frozenset({"qq"})

	@property
	def name(self) -> str:
		return "my_channel"

	async def drain(self) -> list[BaseChannelMessage]:
		return []

	async def reply(self, platform: str, thread_id: str, content: Content) -> None:
		...
```

注册并批量拉取：

```python
import asyncio

from miaoli_channel	import ChannelRegistry


registry = ChannelRegistry()
registry.register(MyChannel())

surface = registry.to_surface()


async def main() -> None:
	result = await surface.batch_drain(atimeout=30.0)	# {成功拉取的渠道: [消息, ...]}
	print(result)


asyncio.run(main())
```

拉取超时或抛异常的渠道不会出现在结果里（超时记 warning 日志，异常记 exception 日志）。

## 内容

| 模块 | 导出 |
| --- | --- |
| `protocols.channel` | `BaseChannel` |
| `protocols.message` | `BaseChannelMessage`, `Content` |
| `core.registry` | `ChannelRegistry` |
| `core.surface` | `ChannelSurface`, `ChannelDrainResult` |
| `utils.drain` | `drain`（单个渠道的超时/异常保护 + platform 过滤） |

## 结构

```
miaoli_channel/
├── __init__.py	顶层导出
├── py.typed	PEP 561 类型标记（空文件）
├── protocols/
│   ├── __init__.py	包导出
│   ├── channel.py	BaseChannel
│   └── message.py	BaseChannelMessage, Content
├── core/
│   ├── __init__.py	包导出
│   ├── registry.py	ChannelRegistry
│   └── surface.py	ChannelSurface, ChannelDrainResult
└── utils/
    ├── __init__.py	包导出
    └── drain.py	drain
```
