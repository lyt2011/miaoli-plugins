from langchain_core.tools	import BaseTool

from typing	import Callable, Optional


SERVICE_NAME = "tool"


class SameToolNameError(ValueError):
	
	"""注册工具时工具名已被占用 existing 是列表中同名的工具"""
	
	def __init__(self, name: str, existing: Optional[BaseTool] = None) -> None:
		
		self.name		= name
		self.existing	= existing
		
		super().__init__(f"工具重名: {name}")


class ToolList(list[BaseTool]):
	
	"""
	工具服务：本身就是 List[BaseTool]，可直接当工具列表使用。
	按 tool.name 查重，按 tool 对象移除。
	"""
	
	def register_tool(self, tool: BaseTool) -> Callable[[], None]:
		
		"""
		注册工具并返回幂等的撤销函数。
		工具名已被占用时抛 SameToolNameError，不修改列表。
		"""
		
		tools = {t.name: t for t in self}
		if tool.name in tools:
			raise SameToolNameError(name=tool.name, existing=tools[tool.name])
		
		self.append(tool)
		
		def disposer() -> None:
			self.unregister_tool(tool)
		
		return disposer
	
	def unregister_tool(self, tool: BaseTool) -> None:
		
		"""按对象移除工具；工具不在列表里时不做任何事。"""
		
		for index, existing in enumerate(self):
			if existing is tool:
				del self[index]
				return
