from miaoli_plugin.errors	import DependenceCircularError, DependenceMissingError
from miaoli_plugin.utils	import tpsort

from typing	import Dict, List, Tuple

import copy
import pytest


# 正常用例 名字 -> (输入, 期望顺序)
common_data: Dict[str, Tuple[Dict[str, List[str]], List[str]]] = {
	
	"empty":		({}, []),
	"single":		({"a": []}, ["a"]),
	"chain":		({"a": ["b"], "b": ["c"], "c": []}, ["c", "b", "a"]),
	"diamond":		({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}, ["d", "b", "c", "a"]),
	"independent":	({"x": [], "y": [], "z": []}, ["x", "y", "z"]),
	"duplicate":	({"a": [], "b": ["a", "a", "a"]}, ["a", "b"]),
	"layer":		({"a": [], "b": [], "c": ["a", "b"], "d": ["c"]}, ["a", "b", "c", "d"]),
	
}

# 成环用例
circular_data: Dict[str, Dict[str, List[str]]] = {
	
	"self":		{"a": ["a"]},
	"pair":		{"a": ["b"], "b": ["a"]},
	"partial":	{"a": [], "b": ["a"], "c": ["d"], "d": ["c"]},
	
}

# 依赖缺失用例
missing_data: Dict[str, Dict[str, List[str]]] = {
	
	"single":	{"a": [], "b": ["ghost"]},
	"multiple":	{"a": ["x"], "b": ["y"]},
	"with_loop": {"a": ["b"], "b": ["a"], "c": ["ghost"]},
	
}


def test_callable() -> None:
	assert callable(tpsort)

def test_common_sort() -> None:
	
	"""测试普通排序"""
	
	for name, (data, correct) in common_data.items():
		assert tpsort(data) == correct, name

def test_repeat_sort() -> None:
	
	"""测试多次排序 每次结果都应与第一次一致"""
	
	for name, (data, _) in common_data.items():
		first = tpsort(data)
		
		assert tpsort(data) == first, name
		assert tpsort(data) == first, name
		assert tpsort(data) == first, name

def test_duplicate_sort() -> None:
	
	"""测试重复依赖 去重后不应被误判成环"""
	
	data	= common_data["duplicate"][0]
	correct	= common_data["duplicate"][1]
	
	assert tpsort(data) == correct

def test_empty_sort() -> None:
	
	"""测试空图 应返回空列表"""
	
	assert tpsort(common_data["empty"][0]) == []

def test_circular_sort() -> None:
	
	"""测试成环 含自环 双环 与部分成环"""
	
	for name, data in circular_data.items():
		with pytest.raises(DependenceCircularError):
			tpsort(data)

def test_circular_remaining() -> None:
	
	"""测试成环报错只保留卡在环里的节点 已排掉的节点不应出现"""
	
	with pytest.raises(DependenceCircularError) as info:
		tpsort(circular_data["partial"])
	
	assert set(info.value.remaining) == {"c", "d"}

def test_missing_sort() -> None:
	
	"""测试依赖缺失"""
	
	for name, data in missing_data.items():
		with pytest.raises(DependenceMissingError):
			tpsort(data)

def test_missing_detail() -> None:
	
	"""测试缺失报错只记录真的缺依赖的节点"""
	
	with pytest.raises(DependenceMissingError) as info:
		tpsort(missing_data["single"])
	
	assert info.value.missing == {"b": {"ghost"}}

def test_no_mutation() -> None:
	
	"""测试排序不改动入参"""
	
	for name, (data, _) in common_data.items():
		before = copy.deepcopy(data)
		
		tpsort(data)
		
		assert data == before, name

def test_no_mutation_on_error() -> None:
	
	"""测试报错时也不改动入参"""
	
	for data in circular_data.values():
		before = copy.deepcopy(data)
		
		with pytest.raises(DependenceCircularError):
			tpsort(data)
		
		assert data == before
