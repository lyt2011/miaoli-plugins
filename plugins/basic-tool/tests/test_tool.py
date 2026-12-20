from miaoli_plugin			import PluginLoader
from miaoli_plugin.errors	import NoServiceError, ServiceSameNameError

from langchain_core.tools	import BaseTool

from pathlib	import Path
from typing		import Iterator

import asyncio
import pytest
import sys


PLUGIN_ROOT		= Path(__file__).resolve().parents[1]
PLUGIN_NAME		= "basic_tool"
SERVICE_NAME	= "tool"
EXTRA_PLUGIN	= "extra_tool"


class EchoTool(BaseTool):
	
	"""测试用工具：回显输入"""
	
	name: str = "echo"
	description: str = "回显输入"
	
	def _run(self, text: str) -> str:
		return text


def clear_modules() -> None:
	
	"""清掉测试插件包在 sys.modules 里的全部条目"""
	
	for name in (PLUGIN_NAME, EXTRA_PLUGIN):
		for key in list(sys.modules):
			if key == name or key.startswith(f"{name}."):
				sys.modules.pop(key, None)


@pytest.fixture(autouse=True)
def clean_sys_modules() -> Iterator[None]:
	
	"""每个用例前后都清理插件包的 sys.modules 残留"""
	
	clear_modules()
	yield
	clear_modules()


def run(coro):
	return asyncio.run(coro)


def write_extra_plugin(root: Path, name: str, provide: str) -> Path:
	
	"""在 root 下写一个只声明服务的最小插件 返回插件目录"""
	
	plugin_root = root / name
	plugin_root.mkdir(parents=True, exist_ok=True)
	
	(plugin_root / "manifest.toml").write_text(
		'entry = "main:Extra"\n'
		"[metadata]\n"
		f'name = "{name}"\n'
		'version = "0.1.0"\n'
		"[dependence]\n"
		"pip = []\n"
		"mpm = []\n"
		"[service]\n"
		"require = []\n"
		f'provide = ["{provide}"]\n',
		encoding="utf-8",
	)
	(plugin_root / "__init__.py").write_text("", encoding="utf-8")
	(plugin_root / "main.py").write_text(
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class Extra(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		"\t\tpass\n"
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n",
		encoding="utf-8",
	)
	
	return plugin_root


@pytest.fixture
def loaded() -> Iterator[tuple]:
	
	"""加载 basic_tool 插件并返回 loader、插件实例与 tool 服务"""
	
	async def scenario():
		loader = PluginLoader(host_services={})
		failures = await loader.load_all({str(PLUGIN_ROOT): {}})
		assert failures == []
		plugin = loader.instances[PLUGIN_NAME]
		return loader, plugin
	
	loader, plugin = run(scenario())
	yield loader, plugin, plugin.context.require(SERVICE_NAME, check=True)
	run(loader.unload_all())


def test_manifest_and_service() -> None:
	
	"""测试清单字段、加载暴露 tool 服务与卸载移除服务"""
	
	async def scenario() -> None:
		
		loader = PluginLoader(host_services={})
		failures = await loader.load_all({str(PLUGIN_ROOT): {}})
		assert failures == []
		
		plugin = loader.instances[PLUGIN_NAME]
		assert plugin.manifest.entry == "main:BasicTool"
		assert plugin.manifest.metadata.name == PLUGIN_NAME
		assert plugin.manifest.metadata.version == "0.1.0"
		assert "工具" in (plugin.manifest.metadata.description or "")
		assert plugin.manifest.dependence.pip == {"langchain-core"}
		assert plugin.manifest.dependence.mpm == set()
		assert plugin.manifest.service.require == set()
		assert plugin.manifest.service.provide == {SERVICE_NAME}
		
		from basic_tool.core		import SameToolNameError, ToolList
		from basic_tool.main		import BasicTool
		
		assert isinstance(plugin, BasicTool)
		assert issubclass(SameToolNameError, ValueError)
		assert plugin.SERVICE_NAME == SERVICE_NAME
		
		tool_list = plugin.context.require(SERVICE_NAME, check=True)
		assert isinstance(tool_list, ToolList)
		assert isinstance(tool_list, list)
		assert tool_list == []
		
		failures = await loader.unload_all()
		assert failures == []
		assert loader.instances == {}
		assert SERVICE_NAME not in loader._services
		assert plugin._tool_list is None
		
		with pytest.raises(NoServiceError):
			plugin.context.require(SERVICE_NAME, check=True)
	
	run(scenario())


def test_register_and_unregister(loaded) -> None:
	
	"""测试注册工具进入列表 撤销函数与 unregister_tool 都能移除"""
	
	_, _, tool_list = loaded
	tool = EchoTool()
	
	undo = tool_list.register_tool(tool)
	assert callable(undo)
	assert list(tool_list) == [tool]
	
	undo()
	assert list(tool_list) == []
	
	tool_list.register_tool(tool)
	assert list(tool_list) == [tool]
	
	tool_list.unregister_tool(tool)
	assert list(tool_list) == []


def test_register_duplicate_name(loaded) -> None:
	
	"""测试重名工具抛 SameToolNameError 且不修改列表"""
	
	_, _, tool_list = loaded
	
	from basic_tool.core	import SameToolNameError
	
	first	= EchoTool()
	second	= EchoTool()
	
	tool_list.register_tool(first)
	
	with pytest.raises(SameToolNameError) as info:
		tool_list.register_tool(second)
	
	assert isinstance(info.value, ValueError)
	assert info.value.name == "echo"
	assert info.value.existing is first
	assert str(info.value) == "工具重名: echo"
	assert list(tool_list) == [first]


def test_disposer_idempotent(loaded) -> None:
	
	"""测试 disposer 重复调用不报错 且只移除自己注册的那个对象"""
	
	_, _, tool_list = loaded
	first	= EchoTool()
	
	undo = tool_list.register_tool(first)
	undo()
	undo()
	assert list(tool_list) == []
	
	# 注销后同名的新工具注册进来 旧 disposer 不应误删它
	tool_list.register_tool(first)
	tool_list.unregister_tool(first)
	replacement = EchoTool()
	tool_list.register_tool(replacement)
	undo()
	assert list(tool_list) == [replacement]


def test_unregister_idempotent(loaded) -> None:
	
	"""测试 unregister_tool 重复调用与未注册工具都不报错"""
	
	_, _, tool_list = loaded
	first	= EchoTool()
	second	= EchoTool(name="other")
	unknown	= EchoTool(name="unknown")
	
	tool_list.register_tool(first)
	tool_list.register_tool(second)
	
	tool_list.unregister_tool(first)
	tool_list.unregister_tool(first)
	tool_list.unregister_tool(unknown)
	
	assert list(tool_list) == [second]


def test_duplicate_tool_service_raises(tmp_path: Path) -> None:
	
	"""测试两个插件同时 provide tool 时收集期抛 ServiceSameNameError"""
	
	extra_root = write_extra_plugin(tmp_path, EXTRA_PLUGIN, SERVICE_NAME)
	loader = PluginLoader(host_services={})
	
	with pytest.raises(ServiceSameNameError) as info:
		run(loader.load_all({
			str(PLUGIN_ROOT): {},
			str(extra_root): {},
		}))
	
	assert info.value.name == SERVICE_NAME
	assert info.value.source == "plugin"
	assert loader.instances == {}
