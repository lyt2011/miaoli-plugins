from .core	import SERVICE_NAME, ToolList

from miaoli_plugin	import BasePlugin

from typing	import Optional


class BasicTool(BasePlugin):
	
	"""
	基础工具插件。
	
	onload 时创建 ToolList 并注册为服务 tool，
	其他插件通过 require("tool", check=True) 拿到列表并注册工具。
	"""
	
	SERVICE_NAME = SERVICE_NAME
	
	_tool_list: Optional[ToolList]
	
	def __init__(self) -> None:
		self._tool_list = None
	
	async def onload(self) -> None:
		
		# 先创建列表 再 provide 放最后 确保服务只在就绪后对外可见
		tool_list = ToolList()
		self.context.provide(SERVICE_NAME, tool_list)
		self._tool_list = tool_list
	
	async def unload(self) -> None:
		
		# 服务由 provide 自动挂的 disposer 移除 这里只清自己的引用
		self._tool_list = None
