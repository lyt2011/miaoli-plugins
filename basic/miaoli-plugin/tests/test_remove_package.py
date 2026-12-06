from miaoli_plugin.utils	import remove_package

import sys


def test_callable() -> None:	
	assert callable(remove_package)

def test_common_remove() -> None:
	
	"""测试正常逻辑移除"""
	
	fake_package	= "fakepackage"
	fake_subpack	= "fakepackage.fake"
	
	# 注入两个假包
	sys.modules[fake_package]	= object()
	sys.modules[fake_subpack]	= object()
	
	# 移除包
	remove_package(fake_package)
	
	# 这个时候假子包和假包本身都不应该在 sys.modules
	assert fake_package not in sys.modules
	assert fake_subpack not in sys.modules

def test_nested_remove() -> None:
	
	"""测试多层子包应被一并移除"""
	
	names = ("deep", "deep.a", "deep.a.b", "deep.a.b.c")
	
	for name in names:
		sys.modules[name] = object()
	
	remove_package("deep")
	
	for name in names:
		assert name not in sys.modules, name

def test_prefix_remove() -> None:
	
	"""测试只是前缀撞名的包不应被误删"""
	
	names = ("fake", "fake.child", "fakepackage", "fakepackage.child", "fake_other")
	
	for name in names:
		sys.modules[name] = object()
	
	remove_package("fake")
	
	# 自己和自己名下的一并移除
	assert "fake" not in sys.modules
	assert "fake.child" not in sys.modules
	
	# 这仨只是名字前缀撞了 不该被删
	assert "fakepackage" in sys.modules
	assert "fakepackage.child" in sys.modules
	assert "fake_other" in sys.modules
	
	# 收尾 免得污染其他测试
	for name in names:
		sys.modules.pop(name, None)

def test_unknown_remove() -> None:
	
	"""测试移除不存在的包 不应报错"""
	
	remove_package("unknown_package")
	
	assert "unknown_package" not in sys.modules

def test_empty_name_remove() -> None:
	
	"""测试移除空名字 不应波及其他包"""
	
	sys.modules[""] = object()
	
	remove_package("")
	
	assert "" not in sys.modules
	
	# 其他包都还在
	assert "sys" in sys.modules
