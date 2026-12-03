from .fake_tool	import FakeTool


def test_tool_registry_unregister() -> None:
	
	"""测试工具注册器注销逻辑正确"""
	
	from miaoli_tool		import ToolRegistry
	
	tool_registry = ToolRegistry()
	
	tool_a_name = "tool_a"
	tool_b_name = "tool_b"
	
	tool_a = FakeTool(tool_a_name)
	tool_b = FakeTool(tool_b_name)
	
	# 先给他们注册好
	tool_registry.register(tool_a)
	tool_registry.register(tool_b)
	
	# 验证瞎注销不会报错且幂等
	tool_registry.unregister(FakeTool("unknown_tool"))
	assert len(tool_registry._tools) == 2
	
	# 验证注销工具只会注销相同名字+相同对象的工具
	
	# 注销一个名字一样但是对象引用不一样的工具
	tool_registry.unregister(FakeTool(tool_a_name))
	assert len(tool_registry._tools) == 2 # 还是 2，虽然工具名存在但是对象不一样
	assert tool_a in list(tool_registry._tools.values()) # 验证工具 tool_a 还在
	
	# 注销名字一样 引用也一样的
	tool_registry.unregister(tool_b)
	assert len(tool_registry._tools) == 1 # 应该正确减少
	assert tool_b not in list(tool_registry._tools.values()) # tool_b 也应该不存在于字典的值里面
	
	# REVIEW: 修完这个bug记得删掉这坨bug断言
	# 注意 这里有个很牛逼的地方 算是bug吧
	# 每次注销工具的时候是以 tool.name 为键来删的
	# 所以你修改 BaseTool.name 然后删同一个对象 删不掉 (这个时候字典键的 key 还是老 key)
	
	# 这会时候 tool_registry 还残留着 tool_a
	tool_a.name = "new_name"
	tool_registry.unregister(tool_a)
	assert len(tool_registry._tools) == 1 # 应该还是一个
	assert tool_a in list(tool_registry._tools.values()) # tool_a 也确实在值里面
