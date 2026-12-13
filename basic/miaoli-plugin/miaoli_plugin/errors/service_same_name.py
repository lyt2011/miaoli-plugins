from typing	import Literal


class ServiceSameNameError(RuntimeError):
	
	"""provide 注册服务时服务名已被占用 source 标明撞的是哪张表"""
	
	def __init__(self, name: str, source: Literal["plugin", "host"]) -> None:
		
		self.name	= name
		self.source	= source
		
		super().__init__(f"{source} 服务重名: {name}")
