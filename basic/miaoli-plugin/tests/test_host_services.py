from .cases.loader_cases	import make_plugins, write_plugin

from miaoli_plugin				import PluginLoader
from miaoli_plugin.errors		import NoServiceError, ServiceSameNameError
from miaoli_plugin.runtimes		import PluginContext
from miaoli_plugin.sentinels	import NoService

from pathlib	import Path
from typing		import Any, Dict, Iterator, List

import asyncio
import logging
import pytest
import sys


# 测试期间屏蔽加载器的报错日志 避免刷屏
logging.getLogger("miaoli_plugin.loader").setLevel(logging.CRITICAL)


def module_names(name: str) -> List[str]:
	
	"""列出 sys.modules 里属于 name 这个包的所有键"""
	
	return sorted(key for key in sys.modules if key == name or key.startswith(f"{name}."))

def clear_modules(*names: str) -> None:
	
	"""强行清掉指定包在 sys.modules 里的残留"""
	
	for name in names:
		for key in module_names(name):
			sys.modules.pop(key, None)

@pytest.fixture(autouse=True)
def clean_sys_modules() -> Iterator[None]:
	
	"""每个用例前后都清掉测试插件的 sys.modules 残留"""
	
	names = ("plain", "host_reader", "host_writer")
	clear_modules(*names)
	yield
	clear_modules(*names)


def run(coro):
	return asyncio.run(coro)


# 在 onload 里取宿主服务的插件体
host_reader_body = (
	"from miaoli_plugin import BasePlugin\n"
	"\n"
	"\n"
	"class P(BasePlugin):\n"
	"\n"
	"\tasync def onload(self) -> None:\n"
	"\t\tself.got = self.context.require(\"host.notify\", check=True)\n"
	"\n"
	"\tasync def unload(self) -> None:\n"
	"\t\tpass\n"
)

# 在 onload 里 provide 一个与宿主同名的服务的插件体
host_writer_body = (
	"from miaoli_plugin import BasePlugin\n"
	"\n"
	"\n"
	"class P(BasePlugin):\n"
	"\n"
	"\tasync def onload(self) -> None:\n"
	"\t\tself.context.provide(\"host.notify\", \"from plugin\")\n"
	"\n"
	"\tasync def unload(self) -> None:\n"
	"\t\tpass\n"
)


def test_host_services_required() -> None:
	
	"""测试 host_services 是必填参数 不传直接 TypeError"""
	
	with pytest.raises(TypeError):
		PluginLoader()

def test_host_services_empty_by_default_table(tmp_path: Path) -> None:
	
	"""测试传空字典时 两张表都建出来 且互不共享"""
	
	loader = PluginLoader(host_services={})
	
	assert loader._host_services == {}
	assert loader._services == {}
	assert loader._host_services is not loader._services

def test_host_services_copied_shallow(tmp_path: Path) -> None:
	
	"""测试 host_services 是浅拷贝 外部改原字典不影响 loader"""
	
	host	= {"host.notify": "NOTIFIER"}
	loader	= PluginLoader(host_services=host)
	
	host["host.late"] = "LATE"
	del host["host.notify"]
	
	assert loader._host_services == {"host.notify": "NOTIFIER"}

def test_host_services_value_shared(tmp_path: Path) -> None:
	
	"""测试浅拷贝只拷字典本身 值对象仍是同一引用"""
	
	notifier = object()
	loader	 = PluginLoader(host_services={"host.notify": notifier})
	
	assert loader._host_services["host.notify"] is notifier

def test_plugin_requires_host_service(tmp_path: Path) -> None:
	
	"""测试插件能通过 context.require 取到宿主注入的服务"""
	
	root	= write_plugin(tmp_path, "host_reader", entry_body=host_reader_body)
	loader	= PluginLoader(host_services={"host.notify": "NOTIFIER"})
	
	assert run(loader.load_all(make_plugins(root))) == []
	
	assert loader.instances["host_reader"].got == "NOTIFIER"

def test_plugin_requires_host_service_none_value(tmp_path: Path) -> None:
	
	"""测试宿主服务的值是 None 时 仍按存在处理 不会误判成缺服务"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		"\t\tself.got = self.context.require(\"host.maybe\", check=False)\n"
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	
	root	= write_plugin(tmp_path, "host_reader", entry_body=body)
	loader	= PluginLoader(host_services={"host.maybe": None})
	
	assert run(loader.load_all(make_plugins(root))) == []
	
	assert loader.instances["host_reader"].got is None

def test_plugin_requires_missing_host_service(tmp_path: Path) -> None:
	
	"""测试 check=False 时 宿主没有该服务返回 NoService 哨兵"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		"\t\tself.got = self.context.require(\"host.notify\", check=False)\n"
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	
	root	= write_plugin(tmp_path, "host_reader", entry_body=body)
	loader	= PluginLoader(host_services={})
	
	assert run(loader.load_all(make_plugins(root))) == []
	
	assert loader.instances["host_reader"].got is NoService

def test_plugin_requires_missing_host_service_raises(tmp_path: Path) -> None:
	
	"""测试 check=True 时 宿主没有该服务抛 NoServiceError 插件加载失败"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		"\t\tself.context.require(\"host.notify\", check=True)\n"
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	
	root	= write_plugin(tmp_path, "host_reader", entry_body=body)
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert len(failures) == 1
	assert isinstance(failures[0].exception, NoServiceError)
	assert loader.instances == {}

def test_host_services_survive_unload(tmp_path: Path) -> None:
	
	"""测试 unload_all 只清插件服务表 宿主服务表原样保留"""
	
	root	= write_plugin(tmp_path, "plain")
	loader	= PluginLoader(host_services={"host.notify": "NOTIFIER"})
	
	run(loader.load_all(make_plugins(root)))
	run(loader.unload_all())
	
	assert loader._services == {}
	assert loader._host_services == {"host.notify": "NOTIFIER"}

def test_host_services_usable_after_reload(tmp_path: Path) -> None:
	
	"""测试同一个 loader 卸载后再加载 宿主服务仍然可用"""
	
	root	= write_plugin(tmp_path, "host_reader", entry_body=host_reader_body)
	loader	= PluginLoader(host_services={"host.notify": "NOTIFIER"})
	
	run(loader.load_all(make_plugins(root)))
	run(loader.unload_all())
	run(loader.load_all(make_plugins(root)))
	
	assert loader.instances["host_reader"].got == "NOTIFIER"

def test_plugin_services_not_in_host_table(tmp_path: Path) -> None:
	
	"""测试插件 provide 的服务只写插件表 不污染宿主表"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		"\t\tself.context.provide(\"plugin.thing\", \"value\")\n"
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	
	root	= write_plugin(tmp_path, "host_reader", entry_body=body)
	loader	= PluginLoader(host_services={"host.notify": "NOTIFIER"})
	
	run(loader.load_all(make_plugins(root)))
	
	assert loader._services == {"plugin.thing": "value"}
	assert loader._host_services == {"host.notify": "NOTIFIER"}

def test_provide_collides_with_host_name() -> None:
	
	"""测试 provide 撞宿主服务名抛 ServiceSameNameError"""
	
	context = PluginContext.shared(host={"host.notify": "NOTIFIER"}, services={})
	
	with pytest.raises(ServiceSameNameError):
		context.provide("host.notify", "from plugin")

def test_provide_collides_with_plugin_name() -> None:
	
	"""测试 provide 撞已有插件服务名抛 ServiceSameNameError"""
	
	context = PluginContext.shared(host={}, services={})
	
	context.provide("thing", 1)
	
	with pytest.raises(ServiceSameNameError):
		context.provide("thing", 2)

def test_provide_collision_reports_source() -> None:
	
	"""测试 ServiceSameNameError 带 source 字段区分撞的是哪张表"""
	
	context = PluginContext.shared(host={"host.notify": "NOTIFIER"}, services={})
	
	with pytest.raises(ServiceSameNameError) as info:
		context.provide("host.notify", "from plugin")
	
	assert info.value.source == "host"

def test_shared_requires_both_tables() -> None:
	
	"""测试 shared 两个参数都是必填"""
	
	with pytest.raises(TypeError):
		PluginContext.shared(services={})
	
	with pytest.raises(TypeError):
		PluginContext.shared(host={})

def test_shared_references_external_dicts() -> None:
	
	"""测试 shared 只存引用 外部原地改字典对 context 生效"""
	
	host		: Dict[str, Any] = {}
	services	: Dict[str, Any] = {}
	context		= PluginContext.shared(host=host, services=services)
	
	host["host.notify"] = "NOTIFIER"
	services["plugin.thing"] = "value"
	
	assert context.require("host.notify", check=False) == "NOTIFIER"
	assert context.require("plugin.thing", check=False) == "value"

def test_bare_context_has_empty_tables() -> None:
	
	"""测试无参构造的 PluginContext 两张表都是空字典"""
	
	context = PluginContext()
	
	assert context._host == {}
	assert context._services == {}
	assert context.require("anything", check=False) is NoService

def test_plugin_table_takes_precedence() -> None:
	
	"""测试两张表出现同名键时 require 优先返回插件表的那个"""
	
	# provide 会查重 这里直接写表模拟插件绕过 provide 手动塞的情况
	context = PluginContext.shared(host={"thing": "host"}, services={"thing": "plugin"})
	
	assert context.require("thing", check=False) == "plugin"

def test_host_service_survives_failed_plugin(tmp_path: Path) -> None:
	
	"""测试插件加载失败时 宿主服务表不受影响"""
	
	root	= write_plugin(tmp_path, "plain", onload="raise RuntimeError('boom')")
	loader	= PluginLoader(host_services={"host.notify": "NOTIFIER"})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert len(failures) == 1
	assert loader._host_services == {"host.notify": "NOTIFIER"}
