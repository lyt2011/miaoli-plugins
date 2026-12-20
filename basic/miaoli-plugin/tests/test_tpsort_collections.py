from .cases.tpsort_collections_cases	import circular_data, common_data, duplicate_data, missing_data

from miaoli_plugin.core		import tpsort_collections
from miaoli_plugin.errors	import (
	DependenceCircularError,
	DependenceMissingError,
	PluginSameNameError,
	ServiceSameNameError,
)
from miaoli_plugin.models	import PluginManifest
from miaoli_plugin.runtimes	import Collection

from typing	import Iterable, List

import pytest


def make_collection(
	root		: str,
	name		: str,
	require		: Iterable[str] = (),
	provide		: Iterable[str] = (),
) -> Collection:
	
	"""造一个只用于拓扑排序的 Collection 不落盘"""
	
	manifest = PluginManifest.model_validate({
		"entry": "main:P",
		"metadata": {"name": name, "version": "0.1.0"},
		"dependence": {"pip": [], "mpm": []},
		"service": {"require": list(require), "provide": list(provide)},
	})
	
	return Collection(root=root, config={}, manifest=manifest)

def build(pairs: List[tuple]) -> List[Collection]:
	
	"""把 (name, require, provide) 列表转成 Collection 列表 root 用名字造 保证唯一"""
	
	return [make_collection(f"/plugins/{name}", name, require, provide) for name, require, provide in pairs]


def test_callable() -> None:
	assert callable(tpsort_collections)

def test_common_sort() -> None:
	
	"""测试普通排序 提供者在先"""
	
	for name, (pairs, correct) in common_data.items():
		result = tpsort_collections(build(pairs), set(), set())
		
		assert [collection.name for collection in result] == correct, name

def test_repeat_sort() -> None:
	
	"""测试多次排序 每次结果都应与第一次一致"""
	
	for name, (pairs, _) in common_data.items():
		
		first = [collection.name for collection in tpsort_collections(build(pairs), set(), set())]
		
		assert [collection.name for collection in tpsort_collections(build(pairs), set(), set())] == first, name
		assert [collection.name for collection in tpsort_collections(build(pairs), set(), set())] == first, name
		assert [collection.name for collection in tpsort_collections(build(pairs), set(), set())] == first, name

def test_empty_sort() -> None:
	
	"""测试空列表 应返回空列表"""
	
	assert tpsort_collections([], set(), set()) == []

def test_count_preserved() -> None:
	
	"""测试返回的 Collection 数量与入参一致"""
	
	for name, (pairs, _) in common_data.items():
		assert len(tpsort_collections(build(pairs), set(), set())) == len(pairs), name

def test_returns_same_objects() -> None:
	
	"""测试返回的是原来的 Collection 对象 而不是复制品"""
	
	collections = build([("a", [], ["a.svc"]), ("b", ["a.svc"], ["b.svc"])])
	result = tpsort_collections(collections, set(), set())
	
	assert result[0] is collections[0]
	assert result[1] is collections[1]

def test_host_service_satisfies_require() -> None:
	
	"""测试宿主已提供的服务可以直接满足需求 不产生依赖边"""
	
	collections = build([("a", ["host.svc"], [])])
	result = tpsort_collections(collections, {"host.svc"}, set())
	
	assert [collection.name for collection in result] == ["a"]

def test_loaded_service_satisfies_require() -> None:
	
	"""测试已加载插件提供的服务可以直接满足需求"""
	
	collections = build([("a", ["old.svc"], [])])
	result = tpsort_collections(collections, set(), {"old.svc"})
	
	assert [collection.name for collection in result] == ["a"]

def test_provide_host_service_conflict() -> None:
	
	"""测试声明提供的服务撞宿主服务 source 为 host"""
	
	collections = build([("a", [], ["host.svc"])])
	
	with pytest.raises(ServiceSameNameError) as info:
		tpsort_collections(collections, {"host.svc"}, set())
	
	assert info.value.source == "host"

def test_provide_loaded_service_conflict() -> None:
	
	"""测试声明提供的服务撞已加载插件服务 source 为 plugin"""
	
	collections = build([("a", [], ["old.svc"])])
	
	with pytest.raises(ServiceSameNameError) as info:
		tpsort_collections(collections, set(), {"old.svc"})
	
	assert info.value.source == "plugin"

def test_duplicate_provide() -> None:
	
	"""测试同一批两个插件提供同名服务"""
	
	for name, pairs in duplicate_data.items():
		with pytest.raises(ServiceSameNameError) as info:
			tpsort_collections(build(pairs), set(), set())
		
		assert info.value.source == "plugin", name

def test_circular_sort() -> None:
	
	"""测试成环 含自环 双环 与部分成环"""
	
	for pairs, _ in circular_data.values():
		with pytest.raises(DependenceCircularError):
			tpsort_collections(build(pairs), set(), set())

def test_circular_remaining() -> None:
	
	"""测试成环报错 remaining 是插件 -> 尚未满足的服务名"""
	
	for name, (pairs, expected) in circular_data.items():
		
		with pytest.raises(DependenceCircularError) as info:
			tpsort_collections(build(pairs), set(), set())
		
		assert info.value.remaining == expected, name

def test_missing_sort() -> None:
	
	"""测试服务缺失"""
	
	for pairs in missing_data.values():
		with pytest.raises(DependenceMissingError):
			tpsort_collections(build(pairs), set(), set())

def test_missing_detail() -> None:
	
	"""测试缺失报错只记录真的缺服务的插件"""
	
	with pytest.raises(DependenceMissingError) as info:
		tpsort_collections(build(missing_data["single"]), set(), set())
	
	assert info.value.missing == {"b": {"ghost"}}

def test_duplicate_name() -> None:
	
	"""测试同名不同目录的 Collection 抛 PluginSameNameError"""
	
	collections = [
		make_collection("/plugins/one", "dupe"),
		make_collection("/plugins/two", "dupe"),
	]
	
	with pytest.raises(PluginSameNameError):
		tpsort_collections(collections, set(), set())

def test_duplicate_name_same_root() -> None:
	
	"""测试同一个 root 下同名 也要报错"""
	
	collections = [
		make_collection("/plugins/one", "dupe"),
		make_collection("/plugins/one", "dupe"),
	]
	
	with pytest.raises(PluginSameNameError):
		tpsort_collections(collections, set(), set())

def test_no_mutation() -> None:
	
	"""测试排序不改动入参列表本身"""
	
	for name, (pairs, _) in common_data.items():
		
		collections = build(pairs)
		before = [collection.name for collection in collections]
		
		tpsort_collections(collections, set(), set())
		
		assert [collection.name for collection in collections] == before, name

def test_no_mutation_on_error() -> None:
	
	"""测试报错时也不改动入参列表"""
	
	for pairs, _ in circular_data.values():
		
		collections = build(pairs)
		before = [collection.name for collection in collections]
		
		with pytest.raises(DependenceCircularError):
			tpsort_collections(collections, set(), set())
		
		assert [collection.name for collection in collections] == before

def test_no_mutation_on_duplicate() -> None:
	
	"""测试重名报错时也不改动入参列表"""
	
	collections = [
		make_collection("/plugins/one", "dupe"),
		make_collection("/plugins/two", "dupe"),
	]
	before = [collection.name for collection in collections]
	
	with pytest.raises(PluginSameNameError):
		tpsort_collections(collections, set(), set())
	
	assert [collection.name for collection in collections] == before
