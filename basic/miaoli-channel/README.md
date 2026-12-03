# miaoli-channel

喵璃的消息渠道抽象：渠道协议、注册器、并发批量拉取的表面层。

一个「渠道」= 跟某个外部平台（QQ、Discord、命令行 …）的连接，双向：
`drain()` 把平台送进来的消息拉走，`reply()` 把回复写回去。

> 与 `miaoli-graph-channel` 里的 langgraph **state channel** 无关 ——
> 那个是 `SectionPatch` / `UntrackedSectionPatch`，跟这里的 `BaseChannel` 不是一回事。

## 安装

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
		...

	async def reply(self, platform: str, thread_id: str, content: Content) -> None:
		...
```

注册并批量拉取：

```python
from miaoli_channel	import ChannelRegistry


registry = ChannelRegistry()
registry.register(MyChannel())

surface = registry.to_surface()
result = await surface.batch_drain(atimeout=30.0)	# {渠道: [消息, ...]}
```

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
├── protocols/
│   ├── channel.py	BaseChannel
│   └── message.py	BaseChannelMessage, Content
├── core/
│   ├── registry.py	ChannelRegistry
│   └── surface.py	ChannelSurface, ChannelDrainResult
└── utils/
    └── drain.py	drain
```
