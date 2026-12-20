from miaoli_saver	import BaseSaverAdapter, InMemoryAdapter

from langgraph.checkpoint.memory	import InMemorySaver
from langgraph.graph				import StateGraph

from typing	import Any, TypedDict

import asyncio
import pytest


class _State(TypedDict, total=False):
	value: int


class _DeltaSaver(InMemorySaver):
	"""记录 delta 历史委托调用的内层 saver"""
	
	def __init__(self) -> None:
		super().__init__()
		self.calls: list[tuple[str, Any]] = []
	
	def get_delta_channel_history(self, *, config: Any, channels: Any) -> Any:
		self.calls.append(("sync", (config, channels)))
		return {"value": "sync"}
	
	async def aget_delta_channel_history(self, *, config: Any, channels: Any) -> Any:
		self.calls.append(("async", (config, channels)))
		return {"value": "async"}


def _node(state: _State) -> dict[str, int]:
	return {"value": state.get("value", 0) + 1}


def test_base_adapter_is_abstract() -> None:
	"""BaseSaverAdapter 是抽象类，不能直接实例化"""
	
	with pytest.raises(TypeError):
		BaseSaverAdapter(inner=InMemorySaver())


def test_in_memory_connect_and_close() -> None:
	"""InMemoryAdapter.connect 包装 InMemorySaver，close 可重复调用"""
	
	async def run() -> None:
		saver = await InMemoryAdapter.connect("")
		assert isinstance(saver, InMemoryAdapter)
		assert isinstance(saver.inner, InMemorySaver)
		await saver.close()
		await saver.close()
	
	asyncio.run(run())


def test_in_memory_graph_roundtrip() -> None:
	"""InMemoryAdapter 作为 checkpointer 参与图运行并保存检查点"""
	
	async def run() -> None:
		saver = await InMemoryAdapter.connect("")
		graph = StateGraph(_State)
		graph.add_node("inc", _node)
		graph.set_entry_point("inc")
		graph.set_finish_point("inc")
		app = graph.compile(checkpointer=saver)
		config = {"configurable": {"thread_id": "thread-1"}}
		
		result = await app.ainvoke({"value": 1}, config=config)
		assert result == {"value": 2}
		assert await saver.aget_tuple(config) is not None
		assert saver.get_tuple(config) is not None
		await saver.close()
	
	asyncio.run(run())


def test_delta_channel_history_is_delegated() -> None:
	"""delta 通道历史方法直接委托给内层 saver（同步与异步）"""
	
	async def run() -> None:
		inner = _DeltaSaver()
		saver = InMemoryAdapter(inner=inner)
		config = {"configurable": {"thread_id": "t"}}
		
		assert saver.get_delta_channel_history(config=config, channels=["value"]) == {"value": "sync"}
		assert await saver.aget_delta_channel_history(config=config, channels=["value"]) == {"value": "async"}
		assert [name for name, _ in inner.calls] == ["sync", "async"]
		assert inner.calls[0][1] == (config, ["value"])
		assert inner.calls[1][1] == (config, ["value"])
	
	asyncio.run(run())


def test_with_allowlist_returns_self_when_unchanged() -> None:
	"""allowlist 未改变 serde 时 with_allowlist 返回原实例"""
	
	async def run() -> None:
		saver = await InMemoryAdapter.connect("")
		assert saver.with_allowlist(set()) is saver
		await saver.close()
	
	asyncio.run(run())
