from miaoli_pipeline			import GraphPipeline
from miaoli_pipeline.actions	import Abort, Continue, Goto, Overwrite
from miaoli_pipeline.errors		import PipelineAborted

from langgraph.checkpoint.memory	import InMemorySaver

from dataclasses	import dataclass
from typing			import Annotated, TypedDict

import asyncio
import logging
import operator
import pytest


class State(TypedDict, total=False):
	items: Annotated[list, operator.add]
	note: str


@dataclass
class Context:
	tag: str


def make_pipeline(handlers=(), events=("start",), context_schema=None, checkpointer=None):
	
	pipeline = GraphPipeline(State, context_schema)
	
	for event, func, priority in handlers:
		pipeline.register_node(event, func, priority=priority)
	
	pipeline.wire(list(events))
	pipeline.compile(checkpointer=checkpointer)
	
	return pipeline


def test_handler_injection_by_signature() -> None:
	
	"""只注入函数显式声明的 state / context / thread_id"""
	
	seen = {}
	
	async def full(state, context, thread_id):
		seen["full"] = (state, context, thread_id)
		return {"items": ["full"]}
	
	async def only_context(context):
		seen["only_context"] = context
		return {"items": ["context"]}
	
	async def only_thread(thread_id):
		seen["only_thread"] = thread_id
		return {"items": ["thread"]}
	
	async def nothing():
		seen["nothing"] = True
		return {"items": ["none"]}
	
	async def with_default(state, marker="default"):
		seen["marker"] = marker
		return {"items": [f"default:{state["items"][0]}"]}
	
	context = Context(tag="demo")
	pipeline = make_pipeline(
		[
			("start", full, 50),
			("start", only_context, 40),
			("start", only_thread, 30),
			("start", nothing, 20),
			("start", with_default, 10),
		],
		context_schema=Context,
	)
	
	result = asyncio.run(pipeline.ainvoke({}, thread_id="t-1", context=context))
	
	assert seen["full"][1] is context
	assert seen["full"][2] == "t-1"
	assert seen["full"][0].get("items", []) == []
	assert seen["only_context"] is context
	assert seen["only_thread"] == "t-1"
	assert seen["nothing"] is True
	assert seen["marker"] == "default"
	assert result == {"items": ["full", "context", "thread", "none", "default:full"]}


def test_handler_state_view_includes_previous_updates() -> None:
	
	"""同一个事件里后面的处理器拿到的 state 视图包含前面处理器的增量"""
	
	seen = []
	
	async def first(state):
		seen.append(("first", list(state.get("items", []))))
		return {"items": ["a"]}
	
	async def second(state):
		seen.append(("second", list(state.get("items", []))))
		return {"items": ["b"]}
	
	pipeline = make_pipeline([("start", first, 10), ("start", second, 0)])
	result = asyncio.run(pipeline.ainvoke({"items": ["init"]}, thread_id="t", context=None))
	
	assert seen == [("first", ["init"]), ("second", ["init", "a"])]
	assert result == {"items": ["init", "a", "b"]}


def test_handler_priority_order() -> None:
	
	"""priority 降序执行；同优先级按注册顺序"""
	
	order = []
	
	def recorder(name):
		async def handler():
			order.append(name)
		return handler
	
	pipeline = make_pipeline(
		[
			("start", recorder("zero"), 0),
			("start", recorder("high"), 10),
			("start", recorder("low"), -5),
			("start", recorder("high-2"), 10),
		]
	)
	asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert order == ["high", "high-2", "zero", "low"]


def test_continue_stops_remaining_handlers() -> None:
	
	"""Continue 合并增量后停止本事件剩余处理器"""
	
	called = []
	
	async def stopper():
		called.append("stopper")
		return Continue(updates={"items": ["stop"]})
	
	async def later():
		called.append("later")
		return {"items": ["later"]}
	
	pipeline = make_pipeline([("start", stopper, 10), ("start", later, 0)])
	result = asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert called == ["stopper"]
	assert result == {"items": ["stop"]}


def test_goto_jumps_and_carries_updates() -> None:
	
	"""Goto 合并增量后跳到目标事件，且不再执行本事件剩余处理器"""
	
	called = []
	
	async def jumper(state):
		called.append("jumper")
		return Goto(goto="next", updates={"items": ["jump"]})
	
	async def skipped():
		called.append("skipped")
		return {"items": ["skipped"]}
	
	async def target(state):
		called.append("target")
		return {"items": ["next"]}
	
	pipeline = make_pipeline(
		[("start", jumper, 10), ("start", skipped, 0), ("next", target, 0)],
		events=("start", "next"),
	)
	result = asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert called == ["jumper", "target"]
	assert result == {"items": ["jump", "next"]}


def test_abort_keeps_merged_updates() -> None:
	
	"""Abort 的增量与前面处理器已累积的增量合并后随异常交给调用方"""
	
	called = []
	
	async def before(state):
		called.append("before")
		return {"items": ["before"]}
	
	async def aborter():
		called.append("aborter")
		return Abort(reason="stop", updates={"items": ["abort"]})
	
	async def after():
		called.append("after")
		return {"items": ["after"]}
	
	pipeline = make_pipeline([("start", before, 10), ("start", aborter, 5), ("start", after, 0)])
	
	with pytest.raises(PipelineAborted) as exc_info:
		asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert called == ["before", "aborter"]
	assert exc_info.value.reason == "stop"
	assert exc_info.value.updates == {"items": ["before", "abort"]}


def test_abort_without_updates_keeps_previous_updates() -> None:
	
	"""Abort 自己不带增量时，异常里仍保留前面处理器已累积的增量"""
	
	async def before():
		return {"items": ["before"]}
	
	async def aborter():
		return Abort(reason="stop")
	
	pipeline = make_pipeline([("start", before, 10), ("start", aborter, 0)])
	
	with pytest.raises(PipelineAborted) as exc_info:
		asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert exc_info.value.updates == {"items": ["before"]}


def test_abort_with_overwrite_update() -> None:
	
	"""Abort 的 Overwrite 增量转成通道覆盖标记，并可由调用方应用到检查点"""
	
	async def before():
		return {"items": ["before"]}
	
	async def aborter():
		return Abort(reason="stop", updates={"items": Overwrite(["replaced"])})
	
	pipeline = make_pipeline(
		[("start", before, 10), ("start", aborter, 0)],
		checkpointer=InMemorySaver(),
	)
	
	with pytest.raises(PipelineAborted) as exc_info:
		asyncio.run(pipeline.ainvoke({"items": ["init"]}, thread_id="t", context=None))
	
	aborted = exc_info.value
	assert aborted.updates == {"items": {"__overwrite__": ["replaced"]}}
	
	async def apply_updates():
		config = {"configurable": {"thread_id": "t"}}
		await pipeline._app.aupdate_state(config, aborted.updates)
		return await pipeline._app.aget_state(config)
	
	snapshot = asyncio.run(apply_updates())
	assert snapshot.values["items"] == ["replaced"]


def test_abort_default_reason() -> None:
	
	"""Abort 不给 reason 时默认是 null"""
	
	async def aborter():
		return Abort()
	
	pipeline = make_pipeline([("start", aborter, 0)])
	
	with pytest.raises(PipelineAborted) as exc_info:
		asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert exc_info.value.reason == "null"


def test_handler_exception_is_isolated(caplog: pytest.LogCaptureFixture) -> None:
	
	"""处理器抛普通异常只记日志并跳过，后面的处理器照常执行"""
	
	async def broken():
		raise RuntimeError("boom")
	
	async def healthy():
		return {"items": ["ok"]}
	
	pipeline = make_pipeline([("start", broken, 10), ("start", healthy, 0)])
	
	with caplog.at_level(logging.ERROR, logger="GraphPipeline"):
		result = asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert result == {"items": ["ok"]}
	assert any("boom" in record.getMessage() for record in caplog.records)


def test_handler_graph_bubble_up_propagates() -> None:
	
	"""处理器抛 GraphBubbleUp（如 PipelineAborted）不会被吞掉"""
	
	called = []
	
	async def bubble():
		called.append("bubble")
		raise PipelineAborted(reason="inner")
	
	async def after():
		called.append("after")
		return {"items": ["after"]}
	
	pipeline = make_pipeline([("start", bubble, 10), ("start", after, 0)])
	
	with pytest.raises(PipelineAborted) as exc_info:
		asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert exc_info.value.reason == "inner"
	assert called == ["bubble"]


def test_register_node_undo() -> None:
	
	"""register_node 返回的撤销函数能移除该处理器"""
	
	called = []
	
	async def handler():
		called.append(True)
		return {"items": ["x"]}
	
	pipeline = GraphPipeline(State)
	undo = pipeline.register_node("start", handler)
	pipeline.wire(["start"])
	pipeline.compile()
	
	asyncio.run(pipeline.ainvoke({}, thread_id="t1", context=None))
	assert called == [True]
	
	undo()
	asyncio.run(pipeline.ainvoke({}, thread_id="t2", context=None))
	assert called == [True]


def test_wire_rejects_empty_events() -> None:
	
	"""wire 不接受空事件列表"""
	
	with pytest.raises(ValueError, match="events"):
		GraphPipeline(State).wire([])


def test_wire_can_only_be_called_once() -> None:
	
	"""wire 重复调用直接报错"""
	
	async def handler():
		return None
	
	pipeline = GraphPipeline(State)
	pipeline.register_node("start", handler)
	pipeline.wire(["start"])
	
	with pytest.raises(RuntimeError, match="wire"):
		pipeline.wire(["start"])


def test_wire_rejects_duplicate_events() -> None:
	
	"""同一次 wire 里事件名不能重复"""
	
	with pytest.raises(ValueError, match="重复"):
		GraphPipeline(State).wire(["start", "start"])


def test_ainvoke_before_compile_raises() -> None:
	
	"""未 compile 就 ainvoke 给出明确错误，而不是 AttributeError"""
	
	async def handler():
		return None
	
	pipeline = GraphPipeline(State)
	pipeline.register_node("start", handler)
	pipeline.wire(["start"])
	
	with pytest.raises(RuntimeError, match="compile"):
		asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))


def test_register_node_rejects_uninjectable_parameter() -> None:
	
	"""声明了无法注入的必填参数时，注册阶段直接报错"""
	
	async def legacy(state, runtime):
		return None
	
	pipeline = GraphPipeline(State)
	
	with pytest.raises(TypeError, match="runtime"):
		pipeline.register_node("start", legacy)


def test_register_node_rejects_positional_only_injection() -> None:
	
	"""state / context / thread_id 不能是位置专用参数"""
	
	async def positional(state, /):
		return None
	
	pipeline = GraphPipeline(State)
	
	with pytest.raises(TypeError, match="位置专用"):
		pipeline.register_node("start", positional)


def test_register_node_accepts_defaults_and_kwargs() -> None:
	
	"""带默认值的其他参数与 **kwargs 不参与注入，注册可以通过"""
	
	async def handler(state, extra=1, **kwargs):
		return {"items": [extra, len(kwargs)]}
	
	pipeline = make_pipeline([("start", handler, 0)])
	result = asyncio.run(pipeline.ainvoke({}, thread_id="t", context=None))
	
	assert result == {"items": [1, 0]}


def test_readme_example() -> None:
	
	"""README 里的最小示例能端到端跑通"""
	
	class ReadmeState(TypedDict, total=False):
		sections: Annotated[dict, lambda left, right: {**left, **right}]
	
	async def identity(state):
		return {"sections": {"identity": "你是喵璃"}}
	
	pipeline = GraphPipeline(ReadmeState)
	pipeline.register_node("start", identity, priority=10)
	pipeline.wire(["start"])
	pipeline.compile()
	
	result = asyncio.run(pipeline.ainvoke({}, thread_id="demo", context=None))
	assert result == {"sections": {"identity": "你是喵璃"}}
