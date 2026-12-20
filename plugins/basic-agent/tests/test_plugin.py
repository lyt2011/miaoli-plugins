from miaoli_plugin	import PluginLoader

from langchain_core.messages	import AIMessage, HumanMessage

from pathlib	import Path
from typing		import Iterator

import asyncio
import pytest
import sys


PLUGIN_ROOT	= Path(__file__).resolve().parents[1]
PLUGIN_NAME	= "basic_agent"
SERVICE_NAME = "agent"


def clear_modules() -> None:
	
	"""清掉插件包在 sys.modules 里的全部条目"""
	
	for key in list(sys.modules):
		if key == PLUGIN_NAME or key.startswith(f"{PLUGIN_NAME}."):
			sys.modules.pop(key, None)


@pytest.fixture(autouse=True)
def clean_sys_modules() -> Iterator[None]:
	
	"""每个用例前后都清理插件包的 sys.modules 残留"""
	
	clear_modules()
	yield
	clear_modules()


def run(coro):
	return asyncio.run(coro)


def test_manifest_and_service() -> None:
	
	"""测试清单校验、加载成功与独立 Agent 服务暴露"""
	
	loader = PluginLoader(host_services={})
	failures = run(loader.load_all({str(PLUGIN_ROOT): {}}))
	
	assert failures == []
	
	plugin = loader.instances[PLUGIN_NAME]
	assert plugin.manifest.entry == "main:BasicAgent"
	assert plugin.manifest.metadata.name == PLUGIN_NAME
	assert plugin.manifest.metadata.version == "0.2.0"
	assert plugin.manifest.dependence.pip == {
		"miaoli-pipeline", "langchain-core", "langgraph"}
	assert plugin.manifest.service.provide == {SERVICE_NAME}
	
	service = plugin.context.require(SERVICE_NAME, check=True)
	assert service is not plugin
	assert service.SERVICE_NAME == SERVICE_NAME
	assert callable(service.register_node)
	assert callable(service.run_graph)
	assert plugin.GRAPH_EVENTS == [
		plugin.ON_AGENT_START,
		plugin.ON_TURN_START,
		plugin.ON_BEFORE_REQUEST,
		plugin.ON_REQUEST,
		plugin.ON_AFTER_REQUEST,
		plugin.ON_TOOL_CALLING,
		plugin.ON_TURN_END,
		plugin.ON_AGENT_END,
	]
	assert service.GRAPH_EVENTS == plugin.GRAPH_EVENTS
	
	from basic_agent.core.agent	import Agent
	from basic_agent.core.events	import ON_REQUEST
	
	assert isinstance(service, Agent)
	assert plugin.ON_REQUEST == service.ON_REQUEST == ON_REQUEST
	
	failures = run(loader.unload_all())
	assert failures == []
	assert loader.instances == {}


def test_run_graph() -> None:
	
	"""测试通过 Agent 服务注册处理器后跑图返回消息列表"""
	
	async def scenario() -> None:
		
		loader = PluginLoader(host_services={})
		failures = await loader.load_all({str(PLUGIN_ROOT): {}})
		assert failures == []
		
		plugin = loader.instances[PLUGIN_NAME]
		service = plugin.context.require(SERVICE_NAME, check=True)
		
		async def on_agent_start(state, thread_id):
			return {"messages": [AIMessage(content=f"hello from agent: {thread_id}")]}
		
		undo = service.register_node(service.ON_AGENT_START, on_agent_start)
		
		result = await service.run_graph(
			[HumanMessage(content="hi")], "thread-1")
		assert [message.content for message in result] == [
			"hi", "hello from agent: thread-1"]
		
		undo()
		
		failures = await loader.unload_all()
		assert failures == []
	
	run(scenario())


def test_register_unknown_event() -> None:
	
	"""测试未知事件名被拒绝"""
	
	async def scenario() -> None:
		
		loader = PluginLoader(host_services={})
		failures = await loader.load_all({str(PLUGIN_ROOT): {}})
		assert failures == []
		
		plugin = loader.instances[PLUGIN_NAME]
		service = plugin.context.require(SERVICE_NAME, check=True)
		
		async def handler(state):
			return None
		
		with pytest.raises(ValueError):
			service.register_node("unknown", handler)
		
		await loader.unload_all()
	
	run(scenario())


def test_invalid_checkpointer_config() -> None:
	
	"""测试 config.checkpointer 类型不对时加载失败且不留服务"""
	
	loader = PluginLoader(host_services={})
	failures = run(loader.load_all({
		str(PLUGIN_ROOT): {"checkpointer": object()},
	}))
	
	assert len(failures) == 1
	assert failures[0].name == PLUGIN_NAME
	assert isinstance(failures[0].exception, TypeError)
	assert loader.instances == {}
	assert SERVICE_NAME not in loader._services
	
	failures = run(loader.unload_all())
	assert failures == []
