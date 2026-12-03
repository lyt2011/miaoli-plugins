from .fake_tool	import FakeTool


def test_registry_to_surface() -> None:
	
	"""验证 registry 转为 surface 的逻辑正确"""
	
	from miaoli_tool		import ToolRegistry
	
	tool_registry = ToolRegistry()
	
	tool_a_name = "tool_a"
	
	tool_a = FakeTool(tool_a_name)
	
	tool_registry.register(tool_a)
	
	# 转为 surface
	# 确保俩对象的映射表不是同一个对象 但是工具数量要对的上 对象引用也要正确
	tool_surface = tool_registry.to_surface()
	assert tool_surface.tools_mapping is not tool_registry._tools
	assert len(tool_surface.tools) == len(tool_registry._tools)
	assert tool_surface.tools[0] is list(tool_registry._tools.values())[-1]
