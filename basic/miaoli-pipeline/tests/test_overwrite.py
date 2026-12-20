from miaoli_pipeline			import GraphPipeline
from miaoli_pipeline			import Overwrite as RootOverwrite
from miaoli_pipeline.actions	import Overwrite, Goto

from typing	import Annotated, TypedDict

import asyncio
import operator


class State(TypedDict, total=False):
	items: Annotated[list, operator.add]


def test_overwrite_is_local_and_exported() -> None:
	
	"""Overwrite 由本包自己实现，actions 与根导出同一个类"""
	
	assert Overwrite.__module__ == "miaoli_pipeline.actions.overwrite"
	assert RootOverwrite is Overwrite


def test_overwrite_equality() -> None:
	
	"""dataclass 语义：同值相等，不同值不等"""
	
	assert Overwrite(["a"]) == Overwrite(["a"])
	assert Overwrite(["a"]) != Overwrite(["b"])
	assert Overwrite(["a"]) != ["a"]


def test_pipeline_overwrite_replaces_channel_value() -> None:
	
	"""处理器返回 Overwrite 时，图通道里的旧值被整体替换（不经过 reducer）"""
	
	async def replace(state):
		return {"items": Overwrite(["new"])}
	
	async def append(state):
		return {"items": ["tail"]}
	
	pipeline = GraphPipeline[State, None, State, State](State)
	pipeline.register_node("start", replace, priority=10)
	pipeline.register_node("start", append, priority=5)
	pipeline.wire(["start"])
	pipeline.compile()
	
	result = asyncio.run(pipeline.ainvoke({"items": ["old"]}, thread_id="overwrite-1", context=None))
	assert result == {"items": ["new", "tail"]}


def test_pipeline_overwrite_last_wins() -> None:
	
	"""同一事件里多次 Overwrite 以最后一次为准"""
	
	async def first(state):
		return {"items": Overwrite(["first"])}
	
	async def second(state):
		return {"items": Overwrite(["second"])}
	
	pipeline = GraphPipeline[State, None, State, State](State)
	pipeline.register_node("start", first, priority=10)
	pipeline.register_node("start", second, priority=5)
	pipeline.wire(["start"])
	pipeline.compile()
	
	result = asyncio.run(pipeline.ainvoke({"items": ["old"]}, thread_id="overwrite-2", context=None))
	assert result == {"items": ["second"]}


def test_pipeline_goto_with_overwrite_update() -> None:
	
	"""Goto 携带的 Overwrite 增量同样被转换成通道的覆盖标记"""
	
	async def jump(state):
		return Goto(goto="next", updates={"items": Overwrite(["jumped"])})
	
	async def tail(state):
		return {"items": ["after"]}
	
	pipeline = GraphPipeline[State, None, State, State](State)
	pipeline.register_node("start", jump)
	pipeline.register_node("next", tail)
	pipeline.wire(["start", "next"])
	pipeline.compile()
	
	result = asyncio.run(pipeline.ainvoke({"items": ["old"]}, thread_id="overwrite-3", context=None))
	assert result == {"items": ["jumped", "after"]}
