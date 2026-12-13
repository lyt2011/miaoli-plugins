from .cases.loader_cases	import make_plugins, write_plugin

from miaoli_plugin		import BasePlugin, PluginLoader
from miaoli_plugin.errors	import PluginSameNameError
from miaoli_plugin.runtimes	import Failure, PluginContext

from pathlib	import Path
from typing	import Iterator, List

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
	
	names = ("plain", "onload_bad", "unload_bad", "no_entry", "dep_a", "dep_b", "dep_c", "dupe")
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
	
	"""测试入口类不存在时 该插件的 sys.modules 残留被清掉"""
	
	root	= write_plugin(
		tmp_path, "no_entry", entry="main:Nope",
		entry_body="class Other: pass\n")
	loader	= PluginLoader(host_services={})
	
	run(loader.load_all(make_plugins(root)))
	
	assert loader.instances == {}
	assert module_names("no_entry") == []

def test_topological_order(tmp_path: Path) -> None:
	
	"""测试依赖在前的加载顺序 与传入顺序无关"""
	
	root_a	= write_plugin(tmp_path, "dep_a", mpm=("dep_b",))
	root_b	= write_plugin(tmp_path, "dep_b")
	loader	= PluginLoader(host_services={})
	
	# 故意先传依赖方
	run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert [type(i).__module__ for i in loader.instances.values()] == ["dep_b.main", "dep_a.main"]

def test_fast_fail_direct(tmp_path: Path) -> None:
	
	"""测试直接依赖加载失败时 依赖方被 fast-fail 且两者都进 failures"""
	
	root_a	= write_plugin(tmp_path, "dep_a", mpm=("dep_b",))
	root_b	= write_plugin(tmp_path, "dep_b", onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root_a, root_b)))
	
	assert sorted(failure.name for failure in failures) == ["dep_a", "dep_b"]
	assert loader.instances == {}
	assert module_names("dep_a") == []
	assert module_names("dep_b") == []

def test_fast_fail_chain(tmp_path: Path) -> None:
	
	"""测试失败沿依赖链传递 dep_c -> dep_a -> dep_b"""
	
	root_c	= write_plugin(tmp_path, "dep_c", mpm=("dep_a",))
	root_a	= write_plugin(tmp_path, "dep_a", mpm=("dep_b",))
	root_b	= write_plugin(tmp_path, "dep_b", onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root_c, root_a, root_b)))
	
	assert sorted(failure.name for failure in failures) == ["dep_a", "dep_b", "dep_c"]
	assert loader.instances == {}

def test_fast_fail_reason_mentions_dependence(tmp_path: Path) -> None:
	
	"""测试 fast-fail 的 Failure 记录里带着是哪个依赖炸了"""
	
	root_a	= write_plugin(tmp_path, "dep_a", mpm=("dep_b",))
	root_b	= write_plugin(tmp_path, "dep_b", onload="raise RuntimeError('onload boom')")
	loader	= PluginLoader(host_services={})
	
	failures = run(loader.load_all(make_plugins(root_a, root_b)))
	
	fast_fail = next(failure for failure in failures if failure.name == "dep_a")
	assert "dep_b" in fast_fail.reason
	assert fast_fail.exception is None

def test_no_fast_fail_when_dependence_ok(tmp_path: Path) -> None:
	
	"""测试依赖正常时 不应误触发 fast-fail"""
	
	root_a	= write_plugin(tmp_path, "dep_a", mpm=("dep_b",))
	root_b	= write_plugin(tmp_path, "dep_b")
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
	assert failures[0].exception is not None


def _bare_plugin() -> BasePlugin:
	
	"""造一个不经过 loader 的最小插件实例 供 disposer 用例使用"""
	
	class Bare(BasePlugin):
		
		async def onload(self) -> None: pass
		async def unload(self) -> None: pass
	
	instance = Bare()
	instance.context = PluginContext()
	
	return instance
