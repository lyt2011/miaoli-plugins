from .cases.loader_cases	import make_plugins, write_plugin

from miaoli_plugin			import BasePlugin, PluginLoader
from miaoli_plugin.errors	import (
	DependenceCircularError,
	DependenceMissingError,
	EntryPointNotFound,
	PluginSameNameError,
	ServiceSameNameError,
)
from miaoli_plugin.runtimes	import Failure, PluginContext

from pathlib	import Path
from typing		import Iterator, List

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
	
	names = (
		"plain", "onload_bad", "unload_bad", "no_entry", "dep_a", "dep_b", "dep_c", "dupe",
		"svc_a", "svc_b", "svc_c", "host_req", "leak", "cleanup", "cleanup_bad",
		"unload_a", "unload_b", "residual", "mpm_only", "init_entry", "prefixed", "no_mod",
		"no_init", "cancelled", "pkgplug",
	)
	clear_modules(*names)
	yield
	clear_modules(*names)


def run(coro):
	return asyncio.run(coro)


def test_callable() -> None:
	assert callable(PluginLoader)

def test_instances_snapshot(tmp_path: Path) -> None:
	
	"""测试 instances 属性返回字典副本 且是快照"""
	
	root	= write_plugin(tmp_path, "plain")
	loader	= PluginLoader(host_services={})
	
	assert loader.instances == {}
	
	run(loader.load_all(make_plugins(root)))
	
	snapshot = loader.instances
	assert isinstance(snapshot, dict)
	assert len(snapshot) == 1

def test_instances_is_list(tmp_path: Path) -> None:
	
	"""测试内部 _instances 是列表 而 instances 是由它派生的字典"""
	
	root	= write_plugin(tmp_path, "plain")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	
	assert isinstance(loader._instances, list)
	assert len(loader._instances) == 1
	assert loader.instances["plain"] is loader._instances[0]

def test_load_success_registers_modules(tmp_path: Path) -> None:
	
	"""测试加载成功后 包与入口子模块都注册进 sys.modules"""
	
	root	= write_plugin(tmp_path, "plain")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	
	assert module_names("plain") == ["plain", "plain.main"]

def test_load_success_passes_context(tmp_path: Path) -> None:
	
	"""测试加载成功后实例的 root 与 config 正确注入"""
	
	root	= write_plugin(tmp_path, "plain")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root, config={"k": 1})))
	
	instance = loader.instances["plain"]
	assert instance.root == str(root)
	assert instance.config == {"k": 1}
	assert instance.manifest.metadata.name == "plain"

def test_unload_removes_modules(tmp_path: Path) -> None:
	
	"""测试卸载成功后 sys.modules 里的包与子模块都被移除"""
	
	root	= write_plugin(tmp_path, "plain")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	run(loader.unload_all())
	
	assert module_names("plain") == []
	assert loader.instances == {}

def test_load_failure_does_not_raise(tmp_path: Path) -> None:
	
	"""测试单个插件 onload 报错时 load_all 不应抛出 而是返回 Failure"""
	
	root	= write_plugin(tmp_path, "onload_bad", onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert loader.instances == {}
	assert len(failures) == 1
	assert isinstance(failures[0], Failure)
	assert failures[0].name == "onload_bad"
	assert failures[0].reason == "插件加载失败"
	assert isinstance(failures[0].exception, RuntimeError)

def test_load_failure_removes_modules(tmp_path: Path) -> None:
	
	"""测试 onload 报错时该插件的 sys.modules 残留被清掉"""
	
	root	= write_plugin(tmp_path, "onload_bad", onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	
	assert module_names("onload_bad") == []

def test_load_failure_keeps_other_plugins(tmp_path: Path) -> None:
	
	"""测试后一个插件加载失败时 不应误删前一个成功插件的 sys.modules"""
	
	good	= write_plugin(tmp_path, "plain")
	bad		= write_plugin(tmp_path, "onload_bad", onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(good, bad)))
	
	assert len(loader.instances) == 1
	assert module_names("plain") == ["plain", "plain.main"]

def test_prepare_failure_removes_modules(tmp_path: Path) -> None:
	
	"""测试入口类不存在时 记 EntryPointNotFound 且 sys.modules 残留被清掉"""
	
	root	= write_plugin(
		tmp_path, "no_entry", entry="main:Nope",
		entry_body="class Other: pass\n")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert loader.instances == {}
	assert module_names("no_entry") == []
	assert len(failures) == 1
	assert isinstance(failures[0].exception, EntryPointNotFound)
	assert failures[0].exception.name == "no_entry"
	assert failures[0].exception.entry == "main:Nope"

def test_topological_order(tmp_path: Path) -> None:
	
	"""测试按服务提供与需求排序 提供者在先 与传入顺序无关"""
	
	root_a	= write_plugin(tmp_path, "dep_a", require=("dep_b.svc",))
	root_b	= write_plugin(tmp_path, "dep_b", provide=("dep_b.svc",))
	loader	= PluginLoader(host_services={})
	
	# 故意先传需求方
	run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert [type(i).__module__ for i in loader.instances.values()] == ["dep_b.main", "dep_a.main"]

def test_fast_fail_direct(tmp_path: Path) -> None:
	
	"""测试所需服务的提供者加载失败时 需求方被 fast-fail 且两者都进 failures"""
	
	root_a	= write_plugin(tmp_path, "dep_a", require=("dep_b.svc",))
	root_b	= write_plugin(tmp_path, "dep_b", provide=("dep_b.svc",),
		onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert sorted(failure.name for failure in failures) == ["dep_a", "dep_b"]
	assert loader.instances == {}
	assert module_names("dep_a") == []
	assert module_names("dep_b") == []

def test_fast_fail_chain(tmp_path: Path) -> None:
	
	"""测试失败沿服务依赖链传递 dep_c -> dep_a -> dep_b"""
	
	root_c	= write_plugin(tmp_path, "dep_c", require=("dep_a.svc",))
	root_a	= write_plugin(tmp_path, "dep_a", require=("dep_b.svc",), provide=("dep_a.svc",))
	root_b	= write_plugin(tmp_path, "dep_b", provide=("dep_b.svc",),
		onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root_c, root_a, root_b)))
	
	assert sorted(failure.name for failure in failures) == ["dep_a", "dep_b", "dep_c"]
	assert loader.instances == {}

def test_fast_fail_reason_mentions_service(tmp_path: Path) -> None:
	
	"""测试 fast-fail 的 Failure 记录里带着不可用的服务名"""
	
	root_a	= write_plugin(tmp_path, "dep_a", require=("dep_b.svc",))
	root_b	= write_plugin(tmp_path, "dep_b", provide=("dep_b.svc",),
		onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root_a, root_b)))
	
	fast_fail = next(failure for failure in failures if failure.name == "dep_a")
	assert fast_fail.reason == "插件所需服务不可用: ['dep_b.svc']"
	assert fast_fail.exception is None

def test_no_fast_fail_when_service_ok(tmp_path: Path) -> None:
	
	"""测试服务正常时 不应误触发 fast-fail"""
	
	root_a	= write_plugin(tmp_path, "dep_a", require=("dep_b.svc",))
	root_b	= write_plugin(tmp_path, "dep_b", provide=("dep_b.svc",))
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert failures == []
	assert sorted(loader.instances) == ["dep_a", "dep_b"]

def test_incremental_load(tmp_path: Path) -> None:
	
	"""测试重复 load_all 时已加载插件被静默跳过 不产生重复实例"""
	
	root	= write_plugin(tmp_path, "plain")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	failures = run(loader.load_all(make_plugins(root)))
	
	assert failures == []
	assert len(loader._instances) == 1

def test_empty_descriptors() -> None:
	
	"""测试空 descriptors 时什么都不做"""
	
	loader = PluginLoader(host_services={})
	
	failures = run(loader.load_all({}))
	
	assert failures == []
	assert loader.instances == {}
	
	run(loader.unload_all())
	
	assert loader.instances == {}

def test_missing_manifest(tmp_path: Path) -> None:
	
	"""测试插件目录没有 manifest.toml 时抛 FileNotFoundError"""
	
	empty = tmp_path / "nomanifest"
	empty.mkdir()
	loader = PluginLoader(host_services={})
	
	with pytest.raises(FileNotFoundError):
		run(loader.load_all({str(empty): {}}))

def test_duplicate_name(tmp_path: Path) -> None:
	
	"""测试两个插件重名时抛 PluginSameNameError"""
	
	root_a	= write_plugin(tmp_path / "one", "dupe")
	root_b	= write_plugin(tmp_path / "two", "dupe")
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(PluginSameNameError):
		run(loader.load_all(make_plugins(root_a, root_b)))

def test_duplicate_name_aborts_before_loading(tmp_path: Path) -> None:
	
	"""测试重名在收集期就报错 此时还没有任何插件被加载"""
	
	root_a	= write_plugin(tmp_path / "one", "dupe")
	root_b	= write_plugin(tmp_path / "two", "dupe")
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(PluginSameNameError):
		run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert loader.instances == {}
	assert module_names("dupe") == []

def test_disposers_sync_and_async() -> None:
	
	"""测试同步与异步 disposer 都被执行"""
	
	instance = _bare_plugin()
	log: List[str] = []
	
	def sync_disposer() -> None: log.append("sync")
	async def async_disposer() -> None: log.append("async")
	
	instance.context._disposers.extend([sync_disposer, async_disposer])
	
	run(instance.__unload__())
	
	assert sorted(log) == ["async", "sync"]

def test_disposers_reverse_order() -> None:
	
	"""测试 disposer 按加入顺序的逆序执行"""
	
	instance = _bare_plugin()
	log: List[str] = []
	
	for index in range(4):
		
		def disposer(index: int = index) -> None: log.append(index)
		
		instance.context._disposers.append(disposer)
	
	run(instance.__unload__())
	
	assert log == [3, 2, 1, 0]

def test_disposers_cleared() -> None:
	
	"""测试卸载后 context._disposers 被清空"""
	
	instance = _bare_plugin()
	instance.context._disposers.extend([lambda: None, lambda: None])
	
	run(instance.__unload__())
	
	assert instance.context._disposers == []

def test_disposer_error_aggregated() -> None:
	
	"""测试 disposer 报错时仍继续执行其余 disposer 并汇总为 ExceptionGroup"""
	
	instance = _bare_plugin()
	log: List[str] = []
	
	def bad() -> None: raise ValueError("disposer boom")
	
	instance.context._disposers.extend([lambda: log.append("first"), bad, lambda: log.append("last")])
	
	with pytest.raises(ExceptionGroup) as info:
		run(instance.__unload__())
	
	assert [type(exc) for exc in info.value.exceptions] == [ValueError]
	assert log == ["last", "first"]
	assert instance.context._disposers == []

def test_unload_error_aggregated() -> None:
	
	"""测试插件 unload 报错与 disposer 报错一起汇总"""
	
	class BadUnload(BasePlugin):
		
		async def onload(self) -> None: pass
		async def unload(self) -> None: raise RuntimeError("unload boom")
	
	instance = BadUnload()
	instance.context = PluginContext()
	instance.context._disposers.append(lambda: (_ for _ in ()).throw(ValueError("disposer boom")))
	
	with pytest.raises(ExceptionGroup) as info:
		run(instance.__unload__())
	
	names = sorted(type(exc).__name__ for exc in info.value.exceptions)
	
	assert names == ["RuntimeError", "ValueError"]

def test_unload_error_still_unregisters(tmp_path: Path) -> None:
	
	"""测试插件 unload 报错时 loader 仍会移除它的 sys.modules 与实例"""
	
	root	= write_plugin(tmp_path, "unload_bad", unload="raise RuntimeError('unload boom')")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	failures = run(loader.unload_all())
	
	assert loader.instances == {}
	assert module_names("unload_bad") == []
	assert len(failures) == 1
	assert failures[0].name == "unload_bad"
	assert failures[0].reason == "插件卸载失败"
	assert failures[0].exception is not None


def test_missing_service_raises(tmp_path: Path) -> None:
	
	"""测试需求的服务没人提供时 收集期抛 DependenceMissingError"""
	
	root	= write_plugin(tmp_path, "svc_a", require=("ghost.svc",))
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(DependenceMissingError) as info:
		run(loader.load_all(make_plugins(root)))
	
	assert info.value.missing == {"svc_a": {"ghost.svc"}}
	assert loader.instances == {}

def test_duplicate_provide_raises(tmp_path: Path) -> None:
	
	"""测试同一批两个插件提供同名服务 收集期抛 ServiceSameNameError"""
	
	root_a	= write_plugin(tmp_path, "svc_a", provide=("shared.svc",))
	root_b	= write_plugin(tmp_path, "svc_b", provide=("shared.svc",))
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(ServiceSameNameError) as info:
		run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert info.value.name == "shared.svc"
	assert info.value.source == "plugin"
	assert loader.instances == {}

def test_duplicate_agent_service_raises(tmp_path: Path) -> None:
	
	"""测试两个插件同时 provide 全局服务 agent 时 收集期抛 ServiceSameNameError"""
	
	root_a	= write_plugin(tmp_path, "svc_a", provide=("agent",))
	root_b	= write_plugin(tmp_path, "svc_b", provide=("agent",))
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(ServiceSameNameError) as info:
		run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert info.value.name == "agent"
	assert info.value.source == "plugin"
	assert loader.instances == {}

def test_service_cycle_raises(tmp_path: Path) -> None:
	
	"""测试服务互相需求成环 收集期抛 DependenceCircularError"""
	
	root_a	= write_plugin(tmp_path, "svc_a", require=("svc_b.svc",), provide=("svc_a.svc",))
	root_b	= write_plugin(tmp_path, "svc_b", require=("svc_a.svc",), provide=("svc_b.svc",))
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(DependenceCircularError) as info:
		run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert info.value.remaining == {"svc_a": {"svc_b.svc"}, "svc_b": {"svc_a.svc"}}

def test_provide_host_service_conflict(tmp_path: Path) -> None:
	
	"""测试声明提供的服务撞宿主服务 source 为 host"""
	
	root	= write_plugin(tmp_path, "svc_a", provide=("host.notify",))
	loader	= PluginLoader(host_services={"host.notify": "NOTIFIER"})
	
	with pytest.raises(ServiceSameNameError) as info:
		run(loader.load_all(make_plugins(root)))
	
	assert info.value.source == "host"

def test_provide_loaded_service_conflict(tmp_path: Path) -> None:
	
	"""测试声明提供的服务撞已加载插件提供的服务 source 为 plugin"""
	
	root_a	= write_plugin(tmp_path, "svc_a", provide=("svc_a.svc",),
		onload='self.context.provide("svc_a.svc", 1)')
	root_b	= write_plugin(tmp_path, "svc_b", provide=("svc_a.svc",))
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root_a)))
	
	with pytest.raises(ServiceSameNameError) as info:
		run(loader.load_all(make_plugins(root_b)))
	
	assert info.value.source == "plugin"

def test_declared_host_service_ok(tmp_path: Path) -> None:
	
	"""测试声明需要宿主服务且宿主已提供时可以正常加载"""
	
	root	= write_plugin(tmp_path, "host_req", require=("host.notify",))
	loader	= PluginLoader(host_services={"host.notify": "NOTIFIER"})
	
	assert run(loader.load_all(make_plugins(root))) == []
	assert "host_req" in loader.instances

def test_declared_host_service_missing_raises(tmp_path: Path) -> None:
	
	"""测试声明需要宿主服务但宿主没提供 收集期抛 DependenceMissingError"""
	
	root	= write_plugin(tmp_path, "host_req", require=("host.notify",))
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(DependenceMissingError) as info:
		run(loader.load_all(make_plugins(root)))
	
	assert info.value.missing == {"host_req": {"host.notify"}}

def test_incremental_require_loaded_service(tmp_path: Path) -> None:
	
	"""测试增量加载时 已加载插件提供的服务可以直接满足需求"""
	
	root_a	= write_plugin(tmp_path, "svc_a", provide=("svc_a.svc",),
		onload='self.context.provide("svc_a.svc", 42)')
	root_b	= write_plugin(tmp_path, "svc_b", require=("svc_a.svc",),
		onload='self.got = self.context.require("svc_a.svc", check=True)')
	loader	= PluginLoader(host_services={})
	
	assert run(loader.load_all(make_plugins(root_a))) == []
	assert run(loader.load_all(make_plugins(root_b))) == []
	assert loader.instances["svc_b"].got == 42

def test_incremental_reload_with_provided_service(tmp_path: Path) -> None:
	
	"""测试增量重复加载带 provide 的插件 不应误报服务重名"""
	
	root	= write_plugin(tmp_path, "svc_a", provide=("svc_a.svc",),
		onload='self.context.provide("svc_a.svc", 1)')
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert failures == []
	assert len(loader._instances) == 1
	assert loader._services == {"svc_a.svc": 1}

def test_mpm_ignored_for_order(tmp_path: Path) -> None:
	
	"""测试 dependence.mpm 不再参与加载排序 也不会因缺失报错"""
	
	root	= write_plugin(tmp_path, "mpm_only", mpm=("ghost",))
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert failures == []
	assert "mpm_only" in loader.instances

def test_plugin_service_shared(tmp_path: Path) -> None:
	
	"""测试插件间通过 provide 与 require 共享服务"""
	
	root_a	= write_plugin(tmp_path, "svc_a", provide=("svc_a.svc",),
		onload='self.context.provide("svc_a.svc", 42)')
	root_b	= write_plugin(tmp_path, "svc_b", require=("svc_a.svc",),
		onload='self.got = self.context.require("svc_a.svc", check=True)')
	loader	= PluginLoader(host_services={})
	
	assert run(loader.load_all(make_plugins(root_b, root_a))) == []
	assert loader.instances["svc_b"].got == 42

def test_unload_clears_plugin_services(tmp_path: Path) -> None:
	
	"""测试 unload_all 后插件提供的服务被清空"""
	
	root	= write_plugin(tmp_path, "svc_a", provide=("svc_a.svc",),
		onload='self.context.provide("svc_a.svc", 1)')
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	assert loader._services == {"svc_a.svc": 1}
	
	run(loader.unload_all())
	assert loader._services == {}

def test_failed_load_cleans_provided_service(tmp_path: Path) -> None:
	
	"""测试插件 provide 后 onload 失败 服务会被 disposer 清理不再残留"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		'\t\tself.context.provide("leak.svc", 1)\n'
		'\t\traise RuntimeError("boom")\n'
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	root	= write_plugin(tmp_path, "leak", provide=("leak.svc",), entry_body=body)
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert len(failures) == 1
	assert isinstance(failures[0].exception, RuntimeError)
	assert loader._services == {}
	assert loader.instances == {}

def test_failed_load_runs_disposer(tmp_path: Path) -> None:
	
	"""测试加载失败时注册的 disposer 会被执行"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		'\t\tlog = self.context.require("host.log", check=True)\n'
		'\t\tself.context.add_disposer(lambda: log.append("cleaned"))\n'
		'\t\traise RuntimeError("boom")\n'
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	log		= []
	root	= write_plugin(tmp_path, "cleanup", entry_body=body)
	loader	= PluginLoader(host_services={"host.log": log})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert len(failures) == 1
	assert log == ["cleaned"]

def test_failed_load_cleanup_error_does_not_mask(tmp_path: Path) -> None:
	
	"""测试清理时 disposer 报错不掩盖原始加载异常 且后续 disposer 照样执行"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		'\t\tself.context.provide("cleanup_bad.svc", 1)\n'
		"\n"
		"\t\tdef bad() -> None:\n"
		'\t\t\traise ValueError("cleanup boom")\n'
		"\n"
		"\t\tself.context.add_disposer(bad)\n"
		'\t\traise RuntimeError("boom")\n'
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	root	= write_plugin(tmp_path, "cleanup_bad", provide=("cleanup_bad.svc",), entry_body=body)
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert len(failures) == 1
	assert isinstance(failures[0].exception, RuntimeError)
	assert loader._services == {}

def test_unload_continues_after_failure(tmp_path: Path) -> None:
	
	"""测试单个插件卸载失败后继续卸载下一个"""
	
	log		= []
	root_a	= write_plugin(tmp_path, "unload_a",
		unload='self.context.require("host.log", check=True).append("a")')
	root_b	= write_plugin(tmp_path, "unload_b", unload='raise RuntimeError("unload boom")')
	loader	= PluginLoader(host_services={"host.log": log})
	
	run(loader.load_all(make_plugins(root_a, root_b)))
	failures = run(loader.unload_all())
	
	assert [failure.name for failure in failures] == ["unload_b"]
	assert log == ["a"]
	assert loader.instances == {}

def test_unload_residual_service_warns(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
	
	"""测试卸载后插件服务表仍有残留时只打 warning 不计入 Failure"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		'\t\tself.context._services["manual.svc"] = 1\n'
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	root	= write_plugin(tmp_path, "residual", entry_body=body)
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	
	with caplog.at_level(logging.WARNING, logger="miaoli_plugin.loader"):
		failures = run(loader.unload_all())
	
	assert failures == []
	assert "服务注册表残留" in caplog.text
	assert loader._services == {}

def test_entry_in_init(tmp_path: Path) -> None:
	
	"""测试 entry 指向插件名本身时 入口类在 __init__.py 里"""
	
	init = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		"\t\tpass\n"
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	root	= write_plugin(tmp_path, "init_entry", entry="init_entry:P", init=init, entry_body="")
	loader	= PluginLoader(host_services={})
	
	assert run(loader.load_all(make_plugins(root))) == []
	assert "init_entry" in loader.instances

def test_entry_prefixed_module(tmp_path: Path) -> None:
	
	"""测试 entry 已带插件名前缀时 原样使用不重复补前缀"""
	
	root	= write_plugin(tmp_path, "prefixed", entry="prefixed.sub:P")
	
	(root / "sub.py").write_text((root / "main.py").read_text(encoding="utf-8"), encoding="utf-8")
	
	loader = PluginLoader(host_services={})
	
	assert run(loader.load_all(make_plugins(root))) == []
	assert "prefixed" in loader.instances

def test_entry_relative_package(tmp_path: Path) -> None:
	
	"""测试 entry 的相对模块路径自动补插件名前缀"""
	
	root	= write_plugin(tmp_path, "pkgplug", entry="core.loop:P")
	sub		= root / "core"
	sub.mkdir()
	(sub / "__init__.py").write_text("", encoding="utf-8")
	(sub / "loop.py").write_text((root / "main.py").read_text(encoding="utf-8"), encoding="utf-8")
	
	loader = PluginLoader(host_services={})
	
	assert run(loader.load_all(make_plugins(root))) == []
	assert "pkgplug" in loader.instances

def test_missing_init_file(tmp_path: Path) -> None:
	
	"""测试插件目录缺 __init__.py 时记 FileNotFoundError"""
	
	root	= write_plugin(tmp_path, "no_init")
	(root / "__init__.py").unlink()
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert len(failures) == 1
	assert isinstance(failures[0].exception, FileNotFoundError)

def test_missing_entry_module(tmp_path: Path) -> None:
	
	"""测试入口模块不存在时记 ModuleNotFoundError"""
	
	root	= write_plugin(tmp_path, "no_mod", entry="nope:P")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root)))
	
	assert len(failures) == 1
	assert isinstance(failures[0].exception, ModuleNotFoundError)

def test_cancelled_error_propagates(tmp_path: Path) -> None:
	
	"""测试 CancelledError 等 BaseException 直接穿出不转成 Failure"""
	
	body = (
		"from miaoli_plugin import BasePlugin\n"
		"\n"
		"import asyncio\n"
		"\n"
		"\n"
		"class P(BasePlugin):\n"
		"\n"
		"\tasync def onload(self) -> None:\n"
		"\t\traise asyncio.CancelledError()\n"
		"\n"
		"\tasync def unload(self) -> None:\n"
		"\t\tpass\n"
	)
	root	= write_plugin(tmp_path, "cancelled", entry_body=body)
	loader	= PluginLoader(host_services={})
	
	with pytest.raises(asyncio.CancelledError):
		run(loader.load_all(make_plugins(root)))

def test_add_disposer_returns_revoker() -> None:
	
	"""测试 add_disposer 返回的撤销器可以提前移除 disposer"""
	
	instance	= _bare_plugin()
	log: List[str]	= []
	
	undo = instance.context.add_disposer(lambda: log.append("x"))
	undo()
	
	run(instance.__unload__())
	
	assert log == []


def _bare_plugin() -> BasePlugin:
	
	"""造一个不经过 loader 的最小插件实例 供 disposer 用例使用"""
	
	class Bare(BasePlugin):
		
		async def onload(self) -> None: pass
		async def unload(self) -> None: pass
	
	instance = Bare()
	instance.context = PluginContext()
	
	return instance
