from miaoli_plugin	import PluginLoader

from langchain_core.messages	import AIMessage, HumanMessage

from pathlib	import Path
from typing		import Iterator

import asyncio
import pytest
import sys


PLUGIN_ROOT	= Path(__file__).resolve().parents[1]
PLUGIN_NAME	= "basic_agent_loop"
SERVICE_NAME = "basic_agent_loop.loop"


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
	
	"""测试清单校验、加载成功与服务暴露"""
	
	loader = PluginLoader(host_services={})
	failures = run(loader.load_all({str(PLUGIN_ROOT): {}}))
	
	assert failures == []
	
	plugin = loader.instances[PLUGIN_NAME]
	assert plugin.manifest.entry == "main:BasicAgentLoop"
	assert plugin.manifest.metadata.name == PLUGIN_NAME
	assert plugin.manifest.metadata.version == "0.1.0"
	assert plugin.manifest.dependence.pip == {
		"miaoli-pipeline", "langchain-core", "langgraph"}
	assert plugin.manifest.service.provide == {SERVICE_NAME}
	assert plugin.context.require(SERVICE_NAME, check=True) is plugin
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
	
	failures = run(loader.unload_all())
	assert failures == []
	assert loader.instances == {}


def test_run_graph() -> None:
	
	"""测试注册处理器后跑图返回消息列表"""
	
	async def scenario() -> None:
		
		loader = PluginLoader(host_services={})
		failures = await loader.load_all({str(PLUGIN_ROOT): {}})
		assert failures == []
		
		plugin = loader.instances[PLUGIN_NAME]
		
		async def on_agent_start(state, thread_id):
			return {"messages": [AIMessage(content=f"hello from loop: {thread_id}")]}
		
		undo = plugin.register_node(plugin.ON_AGENT_START, on_agent_start)
		
		result = await plugin.run_graph(
			[HumanMessage(content="hi")], "thread-1")
		assert [message.content for message in result] == [
			"hi", "hello from loop: thread-1"]
		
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
		
		async def handler(state):
			return None
		
		with pytest.raises(ValueError):
			plugin.register_node("unknown", handler)
		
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
