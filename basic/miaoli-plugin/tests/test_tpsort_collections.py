from .cases.tpsort_collections_cases	import circular_data, common_data, missing_data

from miaoli_plugin.core		import tpsort_collections
from miaoli_plugin.errors	import DependenceCircularError, DependenceMissingError, PluginSameNameError
from miaoli_plugin.models	import PluginManifest
from miaoli_plugin.runtimes	import Collection

from typing	import List

import pytest


def make_collection(root: str, name: str, mpm: List[str]) -> Collection:
	
	"""造一个只用于拓扑排序的 Collection 不落盘"""
	
	manifest = PluginManifest.model_validate({
		"entry": "main:P",
		"metadata": {"name": name, "version": "0.1.0"},
		"dependence": {"pip": [], "mpm": mpm},
	})
	
	return Collection(root=root, config={}, manifest=manifest)

def build(pairs: List[tuple]) -> List[Collection]:
	
	"""把 (name, mpm) 列表转成 Collection 列表 root 用名字造 保证唯一"""
	
	return [make_collection(f"/plugins/{name}", name, mpm) for name, mpm in pairs]


def test_callable() -> None:
	assert callable(tpsort_collections)

def test_common_sort() -> None:
	
	"""测试普通排序"""
	
	for name, (pairs, correct) in common_data.items():
		assert [c.name for c in tpsort_collections(build(pairs))] == correct, name

def test_repeat_sort() -> None:
	
	"""测试多次排序 每次结果都应与第一次一致"""
	
	for name, (pairs, _) in common_data.items():
		
		first = [c.name for c in tpsort_collections(build(pairs))]
		
		assert [c.name for c in tpsort_collections(build(pairs))] == first, name
		assert [c.name for c in tpsort_collections(build(pairs))] == first, name
		assert [c.name for c in tpsort_collections(build(pairs))] == first, name

def test_empty_sort() -> None:
	
	"""测试空列表 应返回空列表"""
	
	assert tpsort_collections([]) == []

def test_count_preserved() -> None:
	
	"""测试返回的 Collection 数量与入参一致"""
	
	for name, (pairs, _) in common_data.items():
		assert len(tpsort_collections(build(pairs))) == len(pairs), name

def test_returns_same_objects() -> None:
	
	"""测试返回的是原来的 Collection 对象 而不是复制品"""
	
	collections = build([("a", []), ("b", ["a"])])
	result = tpsort_collections(collections)
	
	assert result[0] is collections[0]
	assert result[1] is collections[1]

def test_circular_sort() -> None:
	
	"""测试成环 含自环 双环 与部分成环"""
	
	for name, pairs in circular_data.items():
		with pytest.raises(DependenceCircularError):
			tpsort_collections(build(pairs))

def test_circular_remaining() -> None:
	
	"""测试成环报错只保留卡在环里的节点"""
	
	with pytest.raises(DependenceCircularError) as info:
		tpsort_collections(build(circular_data["partial"]))
	
	assert set(info.value.remaining) == {"c", "d"}

def test_missing_sort() -> None:
	
	"""测试依赖缺失"""
	
	for name, pairs in missing_data.items():
		with pytest.raises(DependenceMissingError):
			tpsort_collections(build(pairs))

def test_missing_detail() -> None:
	
	"""测试缺失报错只记录真的缺依赖的节点"""
	
	with pytest.raises(DependenceMissingError) as info:
		tpsort_collections(build(missing_data["single"]))
	
	assert info.value.missing == {"b": {"ghost"}}

def test_duplicate_name() -> None:
	
	"""测试同名不同目录的 Collection 抛 PluginSameNameError"""
	
	collections = [
		make_collection("/plugins/one", "dupe", []),
		make_collection("/plugins/two", "dupe", []),
	]
	
	with pytest.raises(PluginSameNameError):
		tpsort_collections(collections)

def test_duplicate_name_same_root() -> None:
	
	"""测试同一个 root 下同名 也要报错"""
	
	collections = [
		make_collection("/plugins/one", "dupe", []),
		make_collection("/plugins/one", "dupe", []),
	]
	
	with pytest.raises(PluginSameNameError):
		tpsort_collections(collections)

def test_no_mutation() -> None:
	
	"""测试排序不改动入参列表本身"""
	
	for name, (pairs, _) in common_data.items():
		
		collections = build(pairs)
		before = [c.name for c in collections]
		
		tpsort_collections(collections)
		
		assert [c.name for c in collections] == before, name

def test_no_mutation_on_error() -> None:
	
	"""测试报错时也不改动入参列表"""
	
	for pairs in circular_data.values():
		
		collections = build(pairs)
		before = [c.name for c in collections]
		
		with pytest.raises(DependenceCircularError):
			tpsort_collections(collections)
		
		assert [c.name for c in collections] == before

def test_no_mutation_on_duplicate() -> None:
	
	"""测试重名报错时也不改动入参列表"""
	
	collections = [
		make_collection("/plugins/one", "dupe", []),
		make_collection("/plugins/two", "dupe", []),
	]
	before = [c.name for c in collections]
	
	with pytest.raises(PluginSameNameError):
		tpsort_collections(collections)
	
	assert [c.name for c in collections] == before
