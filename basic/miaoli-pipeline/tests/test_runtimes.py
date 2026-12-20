from miaoli_pipeline.runtimes	import Handler, resolve_injected

import pytest


def test_handler() -> None:
	
	"""测试 Handler 的构建与属性声明"""
	
	assert "event" in Handler.__annotations__
	assert "priority" in Handler.__annotations__
	assert "function" in Handler.__annotations__
	assert "injected" in Handler.__annotations__
	
	handler = Handler(event="a", priority=1, function=lambda: None)
	assert handler.injected == ()


def test_resolve_injected_subsets() -> None:
	
	"""按声明顺序返回显式声明的可注入参数名"""
	
	async def full(state, context, thread_id):
		pass
	
	async def subset(context, state):
		pass
	
	async def only_thread(thread_id):
		pass
	
	async def nothing():
		pass
	
	assert resolve_injected(full) == ("state", "context", "thread_id")
	assert resolve_injected(subset) == ("context", "state")
	assert resolve_injected(only_thread) == ("thread_id",)
	assert resolve_injected(nothing) == ()


def test_resolve_injected_keyword_only_and_defaults() -> None:
	
	"""关键字专用参数可以注入；其他参数带默认值即可，不参与注入"""
	
	async def handler(state, *, context=None, extra=1, **kwargs):
		pass
	
	assert resolve_injected(handler) == ("state", "context")


def test_resolve_injected_rejects_required_extra_parameter() -> None:
	
	"""不在可注入名单里的必填参数在注册阶段就报错"""
	
	async def handler(state, runtime):
		pass
	
	with pytest.raises(TypeError, match="runtime"):
		resolve_injected(handler)


def test_resolve_injected_rejects_positional_only() -> None:
	
	"""可注入参数不能是位置专用参数"""
	
	async def handler(state, /):
		pass
	
	with pytest.raises(TypeError, match="位置专用"):
		resolve_injected(handler)
