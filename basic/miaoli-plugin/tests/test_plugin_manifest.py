from .cases.manifest_cases	import build_manifest, invalid_data, missing_data, type_data, valid_data

from miaoli_plugin.models	import PluginManifest

import copy
import pytest

from pydantic	import ValidationError


def test_callable() -> None:
	assert callable(PluginManifest)

def test_valid_entry() -> None:
	
	"""测试合法 entry 能通过校验 且 property 取到正确的 module 与 attr"""
	
	for name, (entry, module, attr) in valid_data.items():
		manifest = PluginManifest.model_validate(build_manifest(entry))
		
		assert manifest.module == module, name
		assert manifest.attr == attr, name

def test_invalid_entry() -> None:
	
	"""测试非法 entry 一律被拒绝"""
	
	for name, entry in invalid_data.items():
		with pytest.raises(ValidationError):
			PluginManifest.model_validate(build_manifest(entry))

def test_attr_required() -> None:
	
	"""测试只有 module 没有 attr 时报缺 attr"""
	
	with pytest.raises(ValidationError) as info:
		PluginManifest.model_validate(build_manifest("main"))
	
	assert "attr" in info.value.errors()[0]["msg"]

def test_format_error() -> None:
	
	"""测试正则匹配不上时报格式错误 而不是缺 attr"""
	
	with pytest.raises(ValidationError) as info:
		PluginManifest.model_validate(build_manifest("main:P[extra]"))
	
	assert "无法匹配" in info.value.errors()[0]["msg"]

def test_entry_type() -> None:
	
	"""测试 entry 不是字符串时被拒绝"""
	
	for bad in type_data:
		with pytest.raises(ValidationError):
			PluginManifest.model_validate(build_manifest(bad))

def test_missing_field() -> None:
	
	"""测试必填字段缺失时被拒绝"""
	
	for name, path in missing_data.items():
		
		data = build_manifest("main:P")
		
		# 逐层删掉目标字段
		target = data
		for key in path[:-1]:
			target = target[key]
		target.pop(path[-1])
		
		with pytest.raises(ValidationError):
			PluginManifest.model_validate(data)

def test_dependence_default() -> None:
	
	"""测试 dependence 给空表时 pip 与 mpm 都是空集合"""
	
	data = build_manifest("main:P")
	data["dependence"] = {}
	
	manifest = PluginManifest.model_validate(data)
	
	assert manifest.dependence.pip == set()
	assert manifest.dependence.mpm == set()

def test_dependence_dedup() -> None:
	
	"""测试重复的 pip 与 mpm 依赖会被去重成集合"""
	
	data = build_manifest("main:P")
	data["dependence"] = {"pip": ["a", "a", "b"], "mpm": ["x", "x"]}
	
	manifest = PluginManifest.model_validate(data)
	
	assert manifest.dependence.pip == {"a", "b"}
	assert manifest.dependence.mpm == {"x"}

def test_metadata_optional() -> None:
	
	"""测试 metadata 的 author 与 description 可省略 默认 None"""
	
	manifest = PluginManifest.model_validate(build_manifest("main:P"))
	
	assert manifest.metadata.author is None
	assert manifest.metadata.description is None

def test_entry_preserved() -> None:
	
	"""测试校验不改写原始 entry 字符串"""
	
	manifest = PluginManifest.model_validate(build_manifest("main:P "))
	
	assert manifest.entry == "main:P "

def test_no_mutation() -> None:
	
	"""测试校验不改动入参"""
	
	data	= build_manifest("main:P")
	before	= copy.deepcopy(data)
	
	PluginManifest.model_validate(data)
	
	assert data == before
