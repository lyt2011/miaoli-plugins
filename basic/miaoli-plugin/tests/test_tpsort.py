from .cases.tpsort_cases	import circular_data, common_data, duplicate_data, missing_data

from miaoli_plugin.errors	import (
	DependenceCircularError,
	DependenceMissingError,
	ServiceSameNameError,
)
from miaoli_plugin.utils	import tpsort

import copy
import pytest


def test_callable() -> None:
	assert callable(tpsort)

def test_common_sort() -> None:
	
	"""测试普通服务依赖排序 提供者在先"""
	
	for name, (provides, requires, available, correct) in common_data.items():
		assert tpsort(provides, requires, available) == correct, name

def test_repeat_sort() -> None:
	
	"""测试多次排序 每次结果都应与第一次一致"""
	
	for name, (provides, requires, available, _) in common_data.items():
		first = tpsort(provides, requires, available)
		
		assert tpsort(provides, requires, available) == first, name
		assert tpsort(provides, requires, available) == first, name
		assert tpsort(provides, requires, available) == first, name

def test_available_skips_dependency() -> None:
	
	"""测试已可用的服务不产生依赖边"""
	
	provides	= {"a": set()}
	requires	= {"a": {"host.svc"}}
	
	assert tpsort(provides, requires, {"host.svc"}) == ["a"]

def test_empty_sort() -> None:
	
	"""测试空图 应返回空列表"""
	
	assert tpsort(common_data["empty"][0], common_data["empty"][1], set()) == []

def test_circular_sort() -> None:
	
	"""测试成环 含自环 双环 与部分成环"""
	
	for provides, requires, available, _ in circular_data.values():
		with pytest.raises(DependenceCircularError):
			tpsort(provides, requires, available)

def test_circular_remaining() -> None:
	
	"""测试成环报错 remaining 是插件 -> 尚未满足的服务名"""
	
	for name, (provides, requires, available, expected) in circular_data.items():
		
		with pytest.raises(DependenceCircularError) as info:
			tpsort(provides, requires, available)
		
		assert info.value.remaining == expected, name

def test_missing_sort() -> None:
	
	"""测试服务缺失"""
	
	for provides, requires, available in missing_data.values():
		with pytest.raises(DependenceMissingError):
			tpsort(provides, requires, available)

def test_missing_detail() -> None:
	
	"""测试缺失报错只记录真的缺服务的插件"""
	
	provides, requires, available = missing_data["single"]
	
	with pytest.raises(DependenceMissingError) as info:
		tpsort(provides, requires, available)
	
	assert info.value.missing == {"b": {"ghost"}}

def test_duplicate_provide() -> None:
	
	"""测试同一服务被多个插件提供 或与已可用服务撞名"""
	
	for name, (provides, requires, available) in duplicate_data.items():
		with pytest.raises(ServiceSameNameError) as info:
			tpsort(provides, requires, available)
		
		assert info.value.source == "plugin", name

def test_no_mutation() -> None:
	
	"""测试排序不改动入参"""
	
	for name, (provides, requires, available, _) in common_data.items():
		
		before = (copy.deepcopy(provides), copy.deepcopy(requires), copy.deepcopy(available))
		
		tpsort(provides, requires, available)
		
		assert (provides, requires, available) == before, name

def test_no_mutation_on_error() -> None:
	
	"""测试报错时也不改动入参"""
	
	for provides, requires, available, _ in circular_data.values():
		
		before = (copy.deepcopy(provides), copy.deepcopy(requires), copy.deepcopy(available))
		
		with pytest.raises(DependenceCircularError):
			tpsort(provides, requires, available)
		
		assert (provides, requires, available) == before
