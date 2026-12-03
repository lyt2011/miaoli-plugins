from .fake_tool	import FakeTool


def test_surface_add() -> None:
	
	"""测试 surface 的工具增加逻辑正确"""
	
	from miaoli_tool		import ToolRegistry
	
	tool_registry = ToolRegistry()
	
	tool_a_name = "tool_a"
	tool_c_name = "tool_c"
	tool_d_name = "tool_d"
	
	tool_a = FakeTool(tool_a_name)
	tool_c = FakeTool(tool_c_name)
	tool_d = FakeTool(tool_d_name)
	
	# 先给他们注册好
	tool_registry.register(tool_a)
	
	# 转为 surface
	tool_surface = tool_registry.to_surface()
	
	# 添加工具 c
	# 并验证工具只在 surface 上存在 (检测工具数量与实际对象引用)
	tool_surface.add(tool_c)
	assert tool_c in tool_surface.tools
	assert tool_c not in list(tool_registry._tools.values())
	
	# 给 registry 注册工具 d
	# 验证工具 d 仅存在于 registry 不会影响 surface
	tool_registry.register(tool_d)
	assert tool_d in list(tool_registry._tools.values())
	assert tool_d not in tool_surface.tools
