from .fake_tool	import FakeTool


def test_tool_registry_registry() -> None:
	
	"""测试整个工具注册器"""
	
	from miaoli_tool		import ToolRegistry
	
	tool_registry = ToolRegistry()
	
	tool_a_name = "tool_a"
	tool_b_name = "tool_b"
	
	tool_a = FakeTool(tool_a_name)
	tool_b = FakeTool(tool_b_name)

	# 注册第一个工具
	tool_registry.register(tool_a)
	assert len(tool_registry._tools) == 1
	
	# 注册第二个工具
	tool_registry.register(tool_b)
	assert len(tool_registry._tools) == 2
	
	# 从 python 验证他们确实被注册了而且引用正确
	assert tool_registry._tools[tool_a_name] is tool_a
	assert tool_registry._tools[tool_b_name] is tool_b
	
	# 从 tool_registry 验证他们存在
	assert tool_registry.contains(tool_a)
	assert tool_registry.contains(tool_b)
	
	# 验证第二次注册相同名字的工具会被替换成新工具
	same_name_tool_a = FakeTool(tool_a_name)
	tool_registry.register(same_name_tool_a)
	assert tool_registry._tools[tool_a_name] is same_name_tool_a
