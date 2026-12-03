class FakeTool:
	
	"""冒烟测试用的假工具 只需要 name 属性 鸭子类型满足 ToolRegistry 的键要求"""
	
	def __init__(self, name: str) -> None:
		self.name = name
